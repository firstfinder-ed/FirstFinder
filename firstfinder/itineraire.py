"""Itineraire saut par saut vers la destination.

1. Trajet de base : le traceur « exact » de Spansh (portee et carburant reels du vaisseau,
   etoiles a neutrons en option), ou la route tracee dans la carte galactique (NavRoute).
2. Remplacements : chaque systeme du trajet est remplace, si possible, par un systeme non
   decouvert, a defaut partiellement decouvert ; sinon le systeme connu reste. Un trajet de
   Spansh fait des sauts presque a portee maximale : un remplacement « gratuit » est rare. Un
   budget de sauts en plus (reglage, en %) permet donc d'inserer un detour d'un saut par un
   systeme non decouvert / partiel, reparti le long du trajet. Tout changement doit garder une
   simulation du carburant correcte (pleins seulement sur des etoiles ravitaillables connues).
3. Chaque itineraire calcule est enregistre dans donnees/itineraires/ et peut etre rejoue.
4. Autoroute a neutrons (0.39.0) : au-dela d'un seuil (1000 al par defaut) ou avec le bouton
   « Retour bulle », le traceur « neutron » de Spansh (portee + efficacite) donne seulement les
   etoiles a neutrons a viser, avec le nombre de sauts entre elles : bien plus rapide a calculer
   et a voler. Pas de remplacements ni de simulation du carburant sur ce mode (etapes de
   plusieurs sauts : fais le plein en route, sur les etoiles ravitaillables).

Calcul du FSD : consommation d'un saut = carburant max par saut x (distance / portee a cette
masse) ^ puissance, portee = masse optimale / masse x (carburant max / multiplicateur) ^
(1 / puissance) + annees-lumiere du booster guardian. Caracteristiques des FSD : EDCD
coriolis-data (licence MIT), dans ressources/fsd.json. Code ecrit pour FirstFinder.
"""
from __future__ import annotations

from .i18n import _L, fix, dsep
from pathlib import Path
from typing import Any
import json
import math
import re
import threading
import time

from config import config

from .constants import (
    K_CHANCE_MIN,
    NEUTRON_WAIT,
    K_HIGHWAY_EFF,
    K_HIGHWAY_MIN,
    K_NEUTRON,
    K_ROUTE_AUTOCOPY,
    K_ROUTE_HIGHWAY,
    K_ROUTE_AHEAD,
    K_ROUTE_ECO,
    K_ROUTE_EXTRA,
    K_ROUTE_GAME,
    K_ROUTE_SCOOPONLY,
    K_ROUTE_SPANSH,
    K_ROUTE_SUBST,
    K_ROUTE_SUPER,
    PLUGIN_NAME,
    SCOOPABLE,
    SPANSH_SEARCH_URL,
)
from .core import S, _data_dir, _notify, _setting_int, logger

SPANSH_ROUTE_URL = "https://spansh.co.uk/api/generic/route"
SPANSH_RESULTS_URL = "https://spansh.co.uk/api/results/{}"
SPANSH_NEUTRON_URL = "https://spansh.co.uk/api/route"   # traceur « neutron » (autoroute)
EDSM_SYSTEMS_URL = "https://www.edsm.net/api-v1/systems"  # plusieurs systemes en une requete
PLOT_WAIT_S = 150          # attente maximale du calcul Spansh
POLL_S = 3.0               # intervalle entre deux interrogations du resultat
REFUEL_MARGIN = 1.15       # on refait le plein si le carburant ne couvre pas 115 % du besoin
SEARCH_SIZE = 200          # systemes demandes a Spansh autour de chaque saut
GAME_DETOUR_MAX = 2         # 1.2.8 : route du jeu de 2 sauts au plus = detour, itineraire garde
SCOOP_SEARCH_SIZE = 100    # 1.2.7 : plein necessaire, systemes les plus proches (tri par distance)
_SCOOP_CACHE: dict[tuple, tuple[float, list]] = {}
TRY_PER_JUMP = 12          # candidats essayes (simulation) par saut
ROUTES_DIR = "itineraires"
ACTIVE_FILE = "actif.json"
SHIP_FILE = "vaisseau_fsd.json"

_FSD: dict[str, Any] | None = None
_GEN = 0                   # change a chaque nouvel itineraire : les anciens fils s'arretent
_PLOT_GEN = 0              # 1.2.7 : change a chaque calcul demande ; un calcul perime est jete
_LOCK = threading.Lock()


# ----------------------------------------------------------------- Modele du FSD
def _fsd_table() -> dict[str, Any]:
    global _FSD
    if _FSD is None:
        try:
            path = Path(__file__).parent / "ressources" / "fsd.json"
            _FSD = json.loads(path.read_text(encoding="utf-8"))
        except Exception as ex:
            logger.warning(f"Table des FSD illisible : {ex}")
            _FSD = {"fsd": {}, "boosters": {}}
    return _FSD


def _modules(raw: Any) -> list[dict[str, Any]]:
    """Modules du Loadout (liste) ou de l'etat EDMC (dict emplacement -> module)."""
    if isinstance(raw, dict):
        return [dict(m, Slot=m.get("Slot") or slot) for slot, m in raw.items() if isinstance(m, dict)]
    return [m for m in raw or [] if isinstance(m, dict)]


def ship_model(
    modules: Any, unladen: float | None, tank: float | None, reserve: float | None,
    max_range: float | None,
) -> dict[str, Any] | None:
    """Caracteristiques de saut du vaisseau, ou None si le FSD est inconnu."""
    mods = _modules(modules)
    table = _fsd_table()
    fsd = next((m for m in mods if str(m.get("Slot", "")).lower() == "frameshiftdrive"), None)
    if not fsd or not unladen or not tank:
        return None
    item = str(fsd.get("Item", "")).lower()
    data = table["fsd"].get(item)
    if not data:
        return None
    opt, maxfuel, mul, power = (float(v) for v in data)
    for mod in ((fsd.get("Engineering") or {}).get("Modifiers") or []):
        label, value = mod.get("Label"), mod.get("Value")
        if not isinstance(value, (int, float)):
            continue
        if label == "FSDOptimalMass":
            opt = float(value)
        elif label == "MaxFuelPerJump":
            maxfuel = float(value)
    boost = sum(
        float(table["boosters"].get(str(m.get("Item", "")).lower(), 0)) for m in mods
    )
    model = {
        "item": item, "opt": opt, "maxfuel": maxfuel, "mul": mul, "power": power,
        "boost": boost, "unladen": float(unladen), "tank": float(tank),
        "reserve": float(reserve or 0.0), "mult": 6 if "mkii" in item else 4,
    }
    # Controle avec la portee annoncee par le jeu (a vide + un saut de carburant) :
    # au-dela de 1 % d'ecart, la masse optimale est recalee sur cette portee.
    if max_range and max_range > boost:
        mass = model["unladen"] + maxfuel
        base = (max_range - boost) * mass / (maxfuel / mul) ** (1 / power)
        if abs(base / opt - 1) > 0.01:
            model["opt"] = base
            model["recale"] = True
    return model


def _mass(m: dict[str, Any], fuel: float, cargo: float) -> float:
    return m["unladen"] + max(0.0, fuel) + m["reserve"] + max(0.0, cargo)


def full_range(m: dict[str, Any], fuel: float, cargo: float = 0.0) -> float:
    """Portee d'un saut complet (carburant max par saut) a la masse donnee."""
    return m["opt"] / _mass(m, fuel, cargo) * (m["maxfuel"] / m["mul"]) ** (1 / m["power"]) + m["boost"]


def hop_fuel(
    m: dict[str, Any], d: float, fuel: float, cargo: float = 0.0, boosted: bool = False,
) -> float | None:
    """Carburant d'un saut de d al (None : hors de portee). boosted = FSD surcharge (neutron)."""
    if boosted:
        d = d / m["mult"]
    rng = full_range(m, fuel, cargo)
    if d > rng + 1e-6:
        return None
    return m["maxfuel"] * (d / rng) ** m["power"]


def load_ship() -> None:
    """Dernier vaisseau connu (enregistre) : sert tant que le jeu n'a pas envoye de Loadout."""
    try:
        data = json.loads((_data_dir() / SHIP_FILE).read_text(encoding="utf-8"))
        if isinstance(data, dict) and data.get("opt"):
            S.fsd_model = data
    except FileNotFoundError:
        pass
    except Exception as ex:
        logger.debug("Vaisseau enregistre illisible", exc_info=ex)


def apply_loadout(entry: dict[str, Any]) -> None:
    cap = entry.get("FuelCapacity") if isinstance(entry.get("FuelCapacity"), dict) else {}
    model = ship_model(
        entry.get("Modules"), entry.get("UnladenMass"), cap.get("Main"), cap.get("Reserve"),
        entry.get("MaxJumpRange"),
    )
    if not model:
        return
    model["ship"] = str(entry.get("ShipName") or entry.get("Ship") or "")
    S.fsd_model = model
    try:
        (_data_dir() / SHIP_FILE).write_text(json.dumps(model, ensure_ascii=False), encoding="utf-8")
    except Exception as ex:
        logger.debug("Vaisseau non enregistre", exc_info=ex)


def apply_state(state: dict[str, Any]) -> None:
    cargo = state.get("Cargo")
    if isinstance(cargo, dict):
        S.cargo = float(sum(v for v in cargo.values() if isinstance(v, (int, float))))


# ----------------------------------------------------------------- Simulation du carburant
def _xyz(node: dict[str, Any]) -> tuple[float, float, float]:
    return tuple(node["xyz"])  # type: ignore[return-value]


def _dist(a: dict[str, Any], b: dict[str, Any]) -> float:
    return math.dist(_xyz(a), _xyz(b))


def _boosts(neutron: bool, node: dict[str, Any]) -> bool:
    """Saut booste depuis cette etape : etoile a neutrons d'un trajet avec neutrons, ou (1.1.36)
    depart d'un trajet calcule alors que le FSD etait deja surcharge (« boosted »)."""
    return bool((neutron and node.get("neutron")) or node.get("boosted"))


def _boosted_here(name: str) -> bool:
    """1.1.36 : FSD surcharge (JetConeBoost) dans ce systeme, pas encore utilise."""
    return bool(name) and (S.boosted_in or "").lower() == name.lower() \
        and (S.current or "").lower() == name.lower()


def simulate(
    m: dict[str, Any], jumps: list[dict[str, Any]], start: int, fuel: float,
    cargo: float, neutron: bool,
) -> tuple[bool, int | None]:
    """Simule le carburant de jumps[start] a la fin ; marque « refuel » et « fuel » (a l'arrivee).

    Plein sur une etoile ravitaillable connue quand le carburant ne couvre pas le trajet jusqu'a
    la prochaine etoile ravitaillable : seulement la quantite utile (marge 15 %), sans depasser
    la masse qui permet encore le saut suivant. Renvoie (faisable, saut en echec)."""
    tank = m["tank"]
    f = min(fuel, tank)
    if 0 <= start < len(jumps):
        jumps[start]["fuel"] = f
    for i in range(start, len(jumps) - 1):
        a = jumps[i]
        a["refuel"] = False
        a.pop("refuel_to", None)
        if a.get("scoop") and f < tank - 0.01:
            need, g = 0.0, f
            for k in range(i, len(jumps) - 1):
                use = hop_fuel(m, _dist(jumps[k], jumps[k + 1]), g, cargo,
                               _boosts(neutron, jumps[k]))
                if use is None:
                    need = float("inf")
                    break
                need += use
                g -= use
                if jumps[k + 1].get("scoop"):
                    break
            # plein si on arriverait a la prochaine etoile ravitaillable avec moins d'un saut
            # complet de carburant en reserve
            if need * REFUEL_MARGIN + m["maxfuel"] > f:
                # on ne remplit que ce qu'il faut : un reservoir plein alourdit le vaisseau
                # et peut rendre le saut suivant trop long
                target = tank if need == float("inf") else min(tank, need * REFUEL_MARGIN + m["maxfuel"])
                d_next = _dist(a, jumps[i + 1])
                boost_next = _boosts(neutron, a)
                if hop_fuel(m, d_next, target, cargo, boost_next) is None:
                    lo, hi = f, target
                    for _ in range(30):
                        mid = (lo + hi) / 2
                        if hop_fuel(m, d_next, mid, cargo, boost_next) is None:
                            hi = mid
                        else:
                            lo = mid
                    target = lo
                if target > f + 0.05:
                    f = target
                    a["refuel"] = True
                    a["refuel_to"] = round(target, 1)
        if a.get("scoop") and i > start:
            # en vrai l'ecope remplit le reservoir a l'arrivee (journal FuelScoop de l'auteur,
            # 2026-12-09) : le saut suivant doit passer reservoir plein (plus lourd)
            f = tank
        use = hop_fuel(m, _dist(a, jumps[i + 1]), f, cargo, _boosts(neutron, a))
        if use is None or use > f + 1e-6:
            return False, i
        f -= use
        jumps[i + 1]["fuel"] = f
    return True, None


# ----------------------------------------------------------------- Itineraire courant
def _routes_dir() -> Path:
    path = _data_dir() / ROUTES_DIR
    try:
        path.mkdir(exist_ok=True)
    except OSError as ex:
        logger.debug("Dossier des itineraires", exc_info=ex)
    return path


def route_mode() -> str:
    """Mode choisi dans la fenetre : auto, rapide, eco ou neutrons. Sans choix enregistre :
    deduit des anciennes cases des reglages (economique, autoroute automatique)."""
    from .constants import K_ROUTE_MODE
    from .core import _setting_str
    mode = (_setting_str(K_ROUTE_MODE, "") or "").strip()
    if mode in ("auto", "rapide", "eco", "neutrons"):
        return mode
    if _setting_int(K_ROUTE_ECO, 0):
        return "eco"
    return "auto" if _setting_int(K_ROUTE_HIGHWAY, 1) else "rapide"


def set_mode(mode: str) -> None:
    from .constants import K_ROUTE_MODE
    try:
        config.set(K_ROUTE_MODE, mode)
        config.set(K_ROUTE_ECO, 1 if mode == "eco" else 0)
        config.set(K_ROUTE_HIGHWAY, 0 if mode == "rapide" else 1)
    except Exception as ex:
        logger.debug("Mode d'itineraire non enregistre", exc_info=ex)
    _notify()


def _options() -> dict[str, Any]:
    return {
        "economique": route_mode() == "eco",
        "supercharge": bool(_setting_int(K_ROUTE_SUPER, 0)),
        "neutrons": bool(_setting_int(K_NEUTRON, 0)),
        "remplacements": bool(_setting_int(K_ROUTE_SUBST, 1)),
        "sauts_en_plus_pct": max(0, min(100, _setting_int(K_ROUTE_EXTRA, 20))),
        "ravitaillables": bool(_setting_int(K_ROUTE_SCOOPONLY, 0)),
        "autoroute": False,
    }


def _safe(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]+", "_", name)[:40].strip("_") or "itineraire"


def save(itin: dict[str, Any]) -> None:
    """Enregistre l'itineraire (meme fichier a chaque mise a jour) et le marque actif.

    1.2.7 (cas de l'auteur, 2026-12-15) : seul l'itineraire en cours (S.itin) est marque actif.
    Un fil de remplacements encore au travail sur un ANCIEN itineraire (trajet Auto) finissait
    son etape apres le calcul d'une autoroute a neutrons et remettait l'ancien trajet dans
    actif.json ; a la relance d'EDMC, c'est lui qui etait recharge puis recalcule en mode Auto."""
    if not itin.get("file"):
        stamp = time.strftime("%Y%m%d-%H%M%S")
        itin["file"] = f"{stamp}_{_safe(itin['dest']['name'])}.json"
    keep = {k: v for k, v in itin.items() if k not in ("busy", "msg")}
    try:
        folder = _routes_dir()
        (folder / itin["file"]).write_text(json.dumps(keep, ensure_ascii=False, indent=1), encoding="utf-8")
        with _LOCK:  # meme verrou que _activate / clear : pas de changement d'itineraire entre-temps
            if S.itin is itin:
                (folder / ACTIVE_FILE).write_text(json.dumps({"file": itin["file"]}), encoding="utf-8")
            else:
                logger.debug(f"Itineraire {itin['file']} enregistre sans etre marque actif (remplace)")
    except Exception as ex:
        logger.warning(f"Itineraire non enregistre : {ex}")


def saved_routes() -> list[dict[str, Any]]:
    """Itineraires enregistres, le plus recent d'abord : {file, label}."""
    out = []
    for path in sorted(_routes_dir().glob("*.json"), reverse=True):
        if path.name == ACTIVE_FILE:
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            jumps = data.get("jumps") or []
            when = time.strftime("%d/%m %H:%M", time.localtime(path.stat().st_mtime))
            src = {"spansh": "Spansh", "jeu": _L('galaxy map'), "voyage": _L('long voyage'),
                   "autoroute": _L('neutron highway')}.get(data.get("source"), "?")
            subs = sum(1 for j in jumps if j.get("orig") or j.get("inserted"))
            label = (_L('{when} | {v2} → {v3} | {v4} jumps, {subs} to discover | {src}').format(when=when, v2=jumps[0]['name'] if jumps else '?', v3=data['dest']['name'], v4=max(0, len(jumps) - 1), subs=subs, src=src))
            out.append({"file": path.name, "label": label})
        except Exception as ex:
            logger.debug(f"Itineraire illisible : {path.name}", exc_info=ex)
    return out


def load(file: str, replay: bool = True) -> bool:
    try:
        data = json.loads((_routes_dir() / file).read_text(encoding="utf-8"))
    except Exception as ex:
        logger.warning(f"Itineraire illisible : {ex}")
        return False
    if not isinstance(data.get("jumps"), list) or len(data["jumps"]) < 2:
        return False
    data["file"] = file
    data["busy"] = False
    data["msg"] = _L('route replayed') if replay else ""
    _activate(data)
    locate()
    if replay:
        save(data)
        start_substitutions()
    return True


def load_active() -> None:
    try:
        active = json.loads((_routes_dir() / ACTIVE_FILE).read_text(encoding="utf-8"))
        if active.get("file"):
            load(active["file"], replay=False)
            if _at_destination(S.itin):  # deja arrive (ancienne version, ou relance du jeu)
                finish(S.itin, toast=False)
            elif S.itin and S.itin.get("source") not in ("voyage", "jeu"):
                global _RESTART_REPLOT
                _RESTART_REPLOT = True  # EDMC relance : nouveau calcul des que la position est connue
    except FileNotFoundError:
        pass
    except Exception as ex:
        logger.debug("Itineraire actif illisible", exc_info=ex)


def clear() -> None:
    global _GEN, _PLOT_GEN
    with _LOCK:
        _GEN += 1
        _PLOT_GEN += 1  # 1.2.7 : un calcul encore en cours ne remet pas l'itineraire efface
        S.itin = None
    try:
        (_routes_dir() / ACTIVE_FILE).unlink()
    except FileNotFoundError:
        pass
    except Exception as ex:
        logger.debug("Itineraire actif non efface", exc_info=ex)
    _notify()


def _activate(itin: dict[str, Any]) -> None:
    global _GEN
    with _LOCK:
        _GEN += 1
        S.itin = itin
    S.dest = {"name": itin["dest"]["name"], "xyz": tuple(itin["dest"]["xyz"])}
    S.dest_msg = ""
    S.explore_name = itin["dest"]["name"]  # champ Destination de la fenetre EDMC (fil Tk)
    _notify()


def locate() -> None:
    """Place l'index sur le systeme actuel (ou le plus proche du trajet, devant)."""
    it = S.itin
    if not it:
        return
    if it.get("source") == "voyage":
        it.setdefault("index", 0)  # boucle : le depart est aussi l'arrivee ; avance par etapes
        return
    names = [j["name"].lower() for j in it["jumps"]]
    cur = (S.current or "").lower()
    for k, j in enumerate(it["jumps"]):  # 1.1.43 : etape d'origine d'un boxel remplace
        if cur and cur not in names and str((j.get("orig_node") or {}).get("name") or "").lower() == cur:
            names[k] = cur
    if cur in names:
        it["index"] = max(i for i, n in enumerate(names) if n == cur)
    elif S.pos:
        start = it.get("index", 0)
        best = min(range(start, len(names)), key=lambda i: math.dist(S.pos, _xyz(it["jumps"][i])))
        # 1.2.54 (cas de l'auteur, 2026-12-21 17:21, Phoo Phlai BC-Y b42-0) : hors trajet, l'etape
        # la plus proche etait la destination (37 al) ; l'index y allait, comme si on y etait, et
        # la reprise du saut auto ne visait plus rien. La destination reste toujours a viser.
        it["index"] = min(best, len(names) - 2) if len(names) > 1 else best
    else:
        it.setdefault("index", 0)


def finish(it: dict[str, Any] | None = None, toast: bool = True) -> None:
    """Destination atteinte : l'itineraire reste sauvegarde (rejouable) mais n'est plus
    actif ; destination et champ Destination de la fenetre EDMC sont vides."""
    name = (it["dest"]["name"] if it else (S.dest or {}).get("name")) or ""
    S.autojump_armed = False  # trajet suivant : saut auto a redemarrer a la main
    S.autojump_paused = False
    if it:
        it["msg"] = _L('destination reached')
        save(it)
    clear()
    S.dest = None
    S.dest_msg = ""
    try:
        from .constants import K_DEST
        config.set(K_DEST, "")
        if S.dest_var is not None:
            S.dest_var.set("")
    except Exception as ex:
        logger.debug("Destination non effacee", exc_info=ex)
    if toast and name:
        S.toast = (_L('Destination reached: {name}').format(name=name), time.time() + 8)
    _notify()


def _at_destination(it: dict[str, Any] | None) -> bool:
    if not it or not it.get("jumps"):
        return False
    if it.get("index", 0) >= len(it["jumps"]) - 1:
        return True
    return bool(S.current) and S.current.lower() == it["dest"]["name"].lower()


def on_system(name: str) -> None:
    """Arrivee dans un systeme : avance sur le trajet ; hors trajet, recalcule si possible."""
    it = S.itin
    if not it:
        # destination simple (sans itineraire calcule) atteinte
        dest = (S.dest or {}).get("name", "")
        if dest and name and dest.lower() == name.lower():
            finish(None)
        return
    if it.get("source") == "voyage":
        _voyage_arrival(it, name)
        return
    names = [j["name"].lower() for j in it["jumps"]]
    low = (name or "").lower()
    idx = it.get("index", 0)
    if low not in names[idx:]:
        # 1.1.43 (cas de l'auteur, PJ-L a21-3) : boxel devine introuvable, le jeu a vise l'etape
        # d'origine ; l'arrivee n'etait pas reconnue et le saut auto s'arretait
        for k in range(idx, len(names)):
            orig = it["jumps"][k].get("orig_node") or {}
            if not orig and low and str(it["jumps"][k].get("orig") or "").lower() == low and S.pos:
                # 1.2.53 (cas de l'auteur, 2026-12-21 17:12, Phoo Phlai UQ-O b35-0) : etape remplacee
                # (etoile ravitaillable) pendant que le saut auto visait deja l'ancienne ; l'arrivee
                # n'etait pas reconnue et le saut auto s'arretait. On reprend l'etape d'origine.
                js = getattr(S, "jump_star", ("", "")) or ("", "")
                cls = S.arrival_class or (js[1] if str(js[0]).lower() == low else "")
                orig = {"name": name, "xyz": list(S.pos), "star": cls,
                        "scoop": cls[:1] in SCOOPABLE and len(cls) == 1, "neutron": cls == "N",
                        "kind": "known"}
            if str(orig.get("name") or "").lower() == low and low:
                node = it["jumps"][k]
                logger.info(f"Itineraire : arrivee a {orig['name']} (etape d'origine) au lieu de "
                            f"{node['name']}")
                S.dead[node["name"]] = time.time()
                fuel = node.get("fuel")
                for key in [key for key in node if key not in ("refuel", "refuel_to")]:
                    node.pop(key)
                node.update(orig, fuel=fuel, seen=True)
                names[k] = low
                break
    if low in names[idx:]:
        it["index"] = idx + names[idx:].index(low)
        if it["index"] >= len(names) - 1:
            finish(it)
            return
        save(it)
        if check_reach():
            return  # etape suivante hors de portee : nouveau calcul (puis nouveau ciblage)
        start_substitutions()
        copy_next()
        if S.autojump_armed:  # saut auto lance a la main par l'auteur
            target_next()
        _notify()
        return
    nxt = it["jumps"][min(idx + 1, len(names) - 1)]
    m = S.fsd_model
    reach = full_range(m, m["tank"], S.cargo or 0) if m else 0.0
    if it.get("source") == "autoroute":
        # etapes de plusieurs sauts : on est entre deux etoiles a neutrons ; nouveau calcul
        # seulement si l'on s'eloigne nettement de la prochaine etape
        far = bool(S.pos and reach) and (
            math.dist(S.pos, _xyz(nxt)) > _dist(it["jumps"][idx], nxt) + 2 * reach
        )
        if far and _setting_int(K_ROUTE_SPANSH, 1):
            it["msg"] = _L('off highway: replotting')
            plot(it["dest"]["name"], tuple(it["dest"]["xyz"]), highway=True)
        else:
            if S.autojump_armed:
                target_next()  # 1.2.25 : retour de l'etoile ravitaillable : on repart vers l'etape
            _notify()
        return
    far = S.pos and m and math.dist(S.pos, _xyz(nxt)) > reach
    if far and _setting_int(K_ROUTE_SPANSH, 1):
        it["msg"] = _L('off route: replotting')
        plot(it["dest"]["name"], tuple(it["dest"]["xyz"]))
    else:
        locate()
        _notify()


def _voyage_hit(node: dict[str, Any], name: str) -> bool:
    """Arrivee a une etape du grand voyage : le nom vise (ou un nom de secours), ou a moins
    de 200 al du point choisi dans le secteur."""
    low = (name or "").lower()
    names = {node["name"].lower(), str(node.get("target") or "").lower()}
    names |= {a.lower() for a in node.get("alts") or []}
    if low in names:
        return True
    return bool(S.pos) and math.dist(S.pos, _xyz(node)) < 200


def _voyage_arrival(it: dict[str, Any], name: str) -> None:
    """Grand voyage : les sauts entre deux etapes suivent la route du jeu ; on avance quand
    une etape (ou une etape plus loin) est atteinte."""
    idx = it.get("index", 0)
    for k in range(idx + 1, len(it["jumps"])):
        if _voyage_hit(it["jumps"][k], name):
            it["index"] = k
            if k >= len(it["jumps"]) - 1:
                finish(it)
                return
            save(it)
            copy_next()
            target_next()
            break
    _notify()


def _read_navroute() -> list[dict[str, Any]]:
    """1.2.14 : route actuellement tracee dans le jeu (NavRoute.json ; vide apres NavRouteClear).
    1.2.28 : une route ecrite avant le dernier chargement du jeu (LoadGame) est perimee : vide."""
    from .honk import _journal_dir
    folder = _journal_dir()
    if not folder:
        return []
    try:
        data = json.loads((folder / "NavRoute.json").read_text(encoding="utf-8"))
    except Exception:
        return []
    route = data.get("Route") if isinstance(data, dict) else None
    route = [r for r in route or [] if isinstance(r, dict) and r.get("StarSystem")]
    stamp = str(data.get("timestamp") or "") if isinstance(data, dict) else ""
    loaded = _last_loadgame(folder)
    if route and stamp and loaded and stamp < loaded:
        logger.info(f"Saut auto : NavRoute.json ({stamp}) ecrite avant le chargement du jeu ({loaded}), ignoree")
        return []
    return route


def _last_loadgame(folder: Any) -> str:
    """1.2.28 : horodatage du dernier LoadGame (journal le plus recent), '' si inconnu.
    Le jeu ecrit un nouveau journal a chaque lancement, LoadGame est dans ses premieres lignes."""
    try:
        logs = sorted(folder.glob("Journal.*.log"), key=lambda f: f.stat().st_mtime)
        if not logs:
            return ""
        found = ""
        with open(logs[-1], encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if '"event":"LoadGame"' in line.replace(" ", ""):
                    found = str(json.loads(line).get("timestamp") or "")
        return found
    except Exception:
        return ""


def _already_plotted(nxt: dict[str, Any], args: dict[str, Any] | None = None) -> bool:
    """1.2.14 (cas de l'auteur, 2026-12-16 07:08 UTC) : la route du jeu va deja vers l'etape
    visee. Valider de nouveau ce systeme dans la carte EFFACE la route (NavRouteClear) au lieu
    de la confirmer : on ne cible pas, l'etape compte comme visee, et le carburant est controle
    sur cette route. Accepte aussi une route qui va plus loin sur l'itineraire."""
    it = S.itin
    here = (S.current or "").lower()
    if not it or not here:
        return False
    route = _read_navroute()
    names = [str(r["StarSystem"]).lower() for r in route]
    if here not in names:
        return False
    i = names.index(here)
    ahead = names[i + 1:]
    target = str(nxt.get("name") or "").lower()
    idx = it.get("index", 0)
    later = [str(j.get("name") or "").lower() for j in it["jumps"][idx + 1:]]
    hit = target in ahead or (bool(ahead) and ahead[-1] in later)
    if not hit:
        return False
    # 1.2.26 (cas de l'auteur, 2026-12-20 16:46) : apres une relance du JEU, NavRoute.json garde
    # la route de la session precedente. 1.2.28 : ce controle se fait maintenant dans
    # _read_navroute (horodatage avant LoadGame). L'ancien test sur la cible du jeu (Status.json)
    # etait faux juste apres un saut (cible = systeme d'arrivee) : la route valide etait
    # abandonnee et la fin de route (83 al, hors portee) ciblee directement (2026-12-20 17:02).
    last = route[-1]["StarSystem"]
    logger.info(f"Saut auto : route du jeu deja tracee vers {last} ({len(ahead)} saut(s) d'ici), "
                f"{nxt.get('name')} non reciblee")
    from . import autotarget
    autotarget.confirm(str(nxt.get("name") or ""))
    S.toast = (_L('Target: {got} ✓ (route already plotted)').format(got=nxt.get("name")), time.time() + 6)
    done = (args or {}).get("on_done")
    if done:
        try:
            done(str(nxt.get("name") or ""))
        except Exception as ex:
            logger.debug("Suite du ciblage en erreur", exc_info=ex)
    global _ROUTE_CHECKED
    _ROUTE_CHECKED = ""
    try:
        check_game_route(route[i:])
    except Exception as ex:
        logger.debug("Controle carburant de la route du jeu impossible", exc_info=ex)
    _notify()
    return True


# ----------------------------------------------------------------- Trajet de base
def target_next(delay: float | None = None, patience: float = 60) -> None:
    """Ciblage automatique : trace dans la carte galactique la route vers la prochaine etape
    (systeme suivant, ou prochaine etoile a neutrons en autoroute). Rien pour une route deja
    tracee dans la carte du jeu, sauf si le plugin l'a reprise en main (1.2.11)."""
    it = S.itin
    if not it or (it.get("source") == "jeu" and not it.get("managed")):
        return
    idx = it.get("index", 0)
    if idx + 1 >= len(it["jumps"]):
        return
    nxt = it["jumps"][idx + 1]
    cur = it["jumps"][idx]
    # 1.1.9 (demande de l'auteur) : etape sur une etoile a neutrons dont le trajet compte sur le
    # saut booste -> le ciblage attend que le FSD soit surcharge (JetConeBoost) ; jusqu'a
    # NEUTRON_WAIT s pour ecoper le cone, puis abandon (Ctrl+Maj+J vise tout de suite)
    S.boost_wait = ""
    try:
        from .spectre import neutron_here
        # 1.2.50 (demande de l'auteur, 2026-12-21 16:21, Hypau Phlai UJ-I d9-32) : arrive sur une
        # etoile a neutrons qui n'est pas une etape a neutrons du trajet (mode Auto, systeme de
        # remplacement) : le saut auto visait tout de suite. On attend aussi la surcharge, puis
        # on_boost recalcule avec le 1er saut x4.
        real_neutron = bool(S.current) and neutron_here()
    except Exception:
        real_neutron = False
    if S.boosted_in != S.current and (real_neutron or (
        ((it.get("options") or {}).get("neutrons") or it.get("source") == "jeu") and cur.get("neutron")
        and str(cur.get("name") or "").lower() == (S.current or "").lower()
    )):
        S.boost_wait = S.current
        patience = max(patience, NEUTRON_WAIT)
        logger.info(f"Saut auto : attente de la surcharge du FSD dans {S.current} avant de viser {nxt['name']}")
        S.toast = (_L('Neutron star: scoop the cone, auto jump will target {v1} once the FSD is supercharged').format(v1=nxt['name']),
                   time.time() + 15)
    # 1.1.42 (panne de l'auteur, 2026-12-15) : jamais viser une etape non ravitaillable ou l'on
    # arriverait avec moins d'un saut complet de carburant
    # 1.2.13 (cas de l'auteur, 2026-12-16) : en autoroute, ou quand l'etape suivante est a plus
    # d'un saut (reservoir plein), ce controle portait sur toute la distance (388 al pour 92 al
    # de portee) -> None -> cible refusee, saut auto arrete. Le jeu tracera les sauts
    # intermediaires : c'est sa route (NavRoute) qui est controlee, par check_game_route.
    m = S.fsd_model
    boosted_now = _boosted_here(S.current or "") or bool(cur.get("boosted"))
    # 1.2.64 (panne evitee de justesse, 2026-12-22 03:04-03:23, autoroute a neutrons : 8 etoiles a
    # neutrons de suite, 32 t -> 1,8 t) : ce controle tournait AVANT la surcharge (attente du
    # cone) ; le saut x4 etait alors juge « plusieurs sauts » et le controle sautait a chaque
    # etoile. Une surcharge attendue compte comme un saut booste.
    boosted_now = boosted_now or S.boost_wait == (S.current or "") != ""
    highway = it.get("source") == "autoroute" or bool((it.get("options") or {}).get("autoroute"))
    multi = highway
    if m and nxt.get("xyz") and cur.get("xyz"):
        one_jump = full_range(m, m["tank"], S.cargo or 0) * (m["mult"] if boosted_now else 1)
        multi = multi or _dist(cur, nxt) > one_jump + 1e-6
        # 1.2.25 (panne de l'auteur, Oochoss, 2026-12-19 04:12-04:21) : en autoroute, l'etoile a
        # neutrons suivante est souvent a UN saut (surcharge) ; le controle sautait quand meme et
        # le saut auto a enchaine 6 etoiles non ravitaillables (27,8 t -> 1,9 t). Etape d'un seul
        # saut : controle comme hors autoroute.
        if highway and _dist(cur, nxt) <= one_jump + 1e-6:
            multi = False
    if m and not multi and S.fuel_level is not None and not nxt.get("scoop") and idx + 2 < len(it["jumps"]) \
            and str(cur.get("name") or "").lower() == (S.current or "").lower():
        use = hop_fuel(m, _dist(cur, nxt), S.fuel_level, S.cargo or 0, boosted_now)
        left = None if use is None else S.fuel_level - use
        # 1.2.64 : reserve de DEUX sauts complets (regle 1.1.42 du trajet) ; avec un seul, le
        # detour pour ecoper partait a 5,6 t, trop tard pour une chaine de neutrons
        if left is None or left < 2 * m["maxfuel"]:
            # 1.2.15 (demande de l'auteur : « sans blocage ») : la cible n'est plus refusee ;
            # alerte rouge dans la carte Itineraire et etoile ravitaillable la plus proche
            logger.warning(f"Saut auto : {nxt['name']} visee malgre le carburant, arrivee a "
                           f"{'?' if left is None else f'{left:.1f}'} t sans pouvoir ecoper")
            it["msg"] = _L('fuel too low for {v1} (not scoopable): scoop first').format(v1=nxt['name'])
            set_fuel_warn(_L('SCOOP BEFORE JUMPING: {v1} not scoopable, arrival with {v2} t').format(
                v1=nxt['name'], v2='?' if left is None else f'{left:.1f}'.replace(".", dsep())))
            S.toast = (_L('FUEL: {v1} is not scoopable, you would arrive with {v2} t. Target a K G B F O A M star.').format(v1=nxt['name'], v2='?' if left is None else f'{left:.1f}'),
                       time.time() + 30)
            _notify()
            if S.autojump_armed:
                # 1.2.25 : moins d'un saut complet a l'arrivee : le saut auto vise l'etoile
                # ravitaillable la plus proche au lieu de l'etape (detour pour ecoper ; le saut
                # auto repart vers l'etape a l'arrivee la-bas)
                _scoop_hint(nxt["name"], left, redirect=True)
                return
            _scoop_hint(nxt["name"], left)
    from . import autotarget
    args = _voyage_args(nxt) or _boxel_args(nxt)
    if not nxt.get("voyage") and _already_plotted(nxt, args):
        return
    if not nxt.get("voyage") and not args.get("on_fail"):
        args["on_fail"] = lambda name, node=nxt: _unfound(node, name)
    autotarget.request(nxt["name"], nxt.get("xyz"), delay, patience, **args)


def _unfound(node: dict[str, Any], name: str) -> None:
    """1.2.5 (choix de l'auteur) : le jeu ne cible pas une etape du trajet -> elle est remplacee
    par un systeme voisin a portee de l'etape actuelle et de la suivante, puis le saut auto
    continue. Une seule tentative : au second echec, le nom est copie et le saut auto s'arrete."""
    threading.Thread(target=_replace_unfound, args=(node, name),
                     name=f"{PLUGIN_NAME}-etape-introuvable", daemon=True).start()


def _replace_unfound(node: dict[str, Any], name: str) -> None:
    from . import autotarget

    def give_up(why: str) -> None:
        logger.info(f"Itineraire : {name} non ciblee par le jeu, pas de remplacement ({why})")
        autotarget._copy_name(name)
        S.toast = (_L('Auto-targeting of {name} not confirmed by the game: Shift+1 pastes the name').format(name=name),
                   time.time() + 12)
        _notify()

    it, m = S.itin, S.fsd_model
    if not it or not m:
        return give_up("pas d'itineraire ou de vaisseau")
    if node.get("unfound_tried"):
        return give_up("deja remplacee une fois")
    jumps = it["jumps"]
    idx = it.get("index", 0)
    k = next((i for i, j in enumerate(jumps) if j is node), -1)
    if k != idx + 1:
        return give_up("etape changee entre-temps")
    if k + 1 >= len(jumps):
        return give_up("destination finale")
    cur, after = jumps[idx], jumps[k + 1]
    if not cur.get("xyz") or not after.get("xyz"):
        return give_up("position inconnue")
    if str(cur.get("name") or "").lower() != (S.current or "").lower():
        return give_up("vaisseau hors de l'etape actuelle")
    if it.get("source") == "autoroute" or (it.get("options") or {}).get("autoroute"):
        # 1.2.15 (cas de l'auteur, Praea Euq QO-Z d13-46 et JC-D d12-109, 2026-12-16) : en
        # autoroute les etapes sont a 300 al et plus ; la zone commune aux deux portees n'existe
        # pas. Repli : on retire l'etape introuvable et on trace la route du jeu vers la suivante
        node["unfound_tried"] = True
        logger.info(f"Itineraire : {name} non ciblee par le jeu (autoroute), route tracee vers "
                    f"l'etape suivante {after['name']}")

        def skipped(actual: str, node=node, after=after) -> None:
            it2 = S.itin
            if not it2 or actual.lower() != str(after.get("name") or "").lower():
                return
            it2["jumps"][:] = [j for j in it2["jumps"] if j is not node]
            save(it2)
            _notify()

        S.toast = (_L('{name} not found by the game: route plotted to the next step {new}').format(
            name=name, new=after["name"]), time.time() + 12)
        _notify()
        autotarget.request(after["name"], after.get("xyz"), 1, 60, on_done=skipped)
        return
    fuel = S.fuel_level if S.fuel_level is not None else m["tank"]
    cargo = S.cargo or 0
    boosted = _boosted_here(S.current or "") or bool(cur.get("boosted"))
    reach_now = full_range(m, fuel, cargo) * (m["mult"] if boosted else 1) * 0.97
    reach = full_range(m, m["tank"], cargo) * 0.97
    span = _dist(cur, after)
    if span >= reach_now + reach:
        return give_up("aucune zone a portee des deux etapes")
    # zone commune aux deux spheres de portee : cercle d'intersection sur le segment
    x = (span ** 2 + reach_now ** 2 - reach ** 2) / (2 * span) if span > 0 else 0.0
    if 0.0 <= x <= span:
        radius = math.sqrt(max(reach_now ** 2 - x ** 2, 1.0))
    else:
        x = 0.0 if x < 0 else span
        radius = min(reach_now, reach)
    t = x / span if span > 0 else 0.0
    center = [a + (b - a) * t for a, b in zip(cur["xyz"], after["xyz"])]
    try:
        from .net import _new_session
        cands = _search(_new_session(), center, radius)
    except Exception as ex:
        logger.debug("Recherche d'un remplacant impossible", exc_info=ex)
        return give_up("recherche Spansh impossible")
    bad = {name.lower(), str(node.get("name") or "").lower(), (S.current or "").lower()}
    ok = []
    for c in cands:
        if c["name"].lower() in bad or c["name"] in S.dead or not c.get("xyz"):
            continue
        d1, d2 = _dist(cur, c), _dist(c, after)
        if d1 > reach_now or d2 > reach:
            continue
        if not c.get("scoop"):
            use = hop_fuel(m, d1, fuel, cargo, boosted)
            if use is None or fuel - use < m["maxfuel"]:
                continue
        ok.append(c)
    if not ok:
        return give_up("aucun voisin a portee")
    want_scoop = bool(node.get("scoop"))
    ok.sort(key=lambda c: (want_scoop and not c.get("scoop"), _RANK_ALL.get(c.get("kind"), 5),
                           _dist(cur, c) + _dist(c, after)))
    best = ok[0]
    if S.itin is not it or it.get("index", 0) != idx:
        return give_up("itineraire change pendant la recherche")
    orig = node.get("orig_node") or {kk: v for kk, v in node.items() if kk != "orig_node"}
    keep = {kk: node[kk] for kk in ("fuel", "refuel", "refuel_to") if kk in node}
    node.clear()
    node.update(best, **keep, orig_node=orig, seen=True, unfound_tried=True)
    save(it)
    logger.info(f"Itineraire : {name} non ciblee par le jeu, remplacee par {best['name']} "
                f"({best.get('kind')}, {_dist(cur, best):.1f} al)")
    S.toast = (_L('{name} not found by the game: replaced by {new}, auto jump continues').format(
        name=name, new=best["name"]), time.time() + 12)
    _notify()
    autotarget.request(best["name"], best.get("xyz"), 1, 60)


def _boxel_args(node: dict[str, Any]) -> dict[str, Any]:
    """1.1.0 : etape « boxel devine » : si le jeu ne trouve pas le nom, l'etape d'origine du
    trajet Spansh est visee a la place (et le boxel est ecarte)."""
    if node.get("kind") != "boxel":
        return _replaced_args(node)
    if node.get("inserted") and node.get("skip_to"):
        nxt = node["skip_to"]

        def skipped(actual: str, node=node, nxt=nxt) -> None:
            # detour vers un boxel introuvable : on le retire, l'etape suivante est visee
            it = S.itin
            if actual.lower() != nxt.lower() or not it:
                return
            logger.info(f"Itineraire : boxel {node['name']} introuvable, detour annule")
            S.dead[node["name"]] = time.time()
            it["jumps"][:] = [j for j in it["jumps"] if j is not node]
            save(it)
            _notify()
        return {"alts": [nxt], "on_done": skipped}
    orig = node.get("orig_node")
    if not orig:
        return {}

    def done(actual: str, node=node, orig=orig) -> None:
        if actual.lower() != orig["name"].lower():
            return
        logger.info(f"Itineraire : boxel {node['name']} introuvable, retour a {orig['name']}")
        S.dead[node["name"]] = time.time()
        fuel = node.get("fuel")
        for k in [k for k in node if k not in ("refuel", "refuel_to")]:
            node.pop(k)
        node.update(orig, fuel=fuel, seen=True)
        if S.itin:
            save(S.itin)
        _notify()
    return {"alts": [orig["name"]], "on_done": done}


def _orig_safe(orig: dict[str, Any]) -> bool:
    """1.2.4 : l'etape d'origine (souvent non ravitaillable, c'est pour ca qu'elle a ete
    remplacee) n'est visee en secours que si l'on y arrive avec au moins un saut complet."""
    if orig.get("scoop"):
        return True
    it, m = S.itin, S.fsd_model
    if not it or not m or S.fuel_level is None:
        return False
    idx = it.get("index", 0)
    if idx >= len(it["jumps"]):
        return False
    cur = it["jumps"][idx]
    if str(cur.get("name") or "").lower() != (S.current or "").lower():
        return False
    use = hop_fuel(m, _dist(cur, orig), S.fuel_level, S.cargo or 0,
                   _boosted_here(S.current or "") or bool(cur.get("boosted")))
    return use is not None and S.fuel_level - use >= m["maxfuel"]


def _replaced_args(node: dict[str, Any]) -> dict[str, Any]:
    """1.2.4 (cas de l'auteur, Byeia Euq AC-M b21-7) : une etape remplacee par un systeme
    connu que le jeu ne cible pas -> l'etape d'origine du trajet est visee a la place."""
    orig = node.get("orig_node")
    if not orig or not orig.get("name") or not _orig_safe(orig):
        return {}

    def done(actual: str, node=node, orig=orig) -> None:
        if actual.lower() != orig["name"].lower():
            return
        logger.info(f"Itineraire : {node['name']} non ciblee par le jeu, retour a {orig['name']}")
        fuel = node.get("fuel")
        for k in [k for k in node if k not in ("refuel", "refuel_to")]:
            node.pop(k)
        node.update(orig, fuel=fuel, seen=True)
        if S.itin:
            save(S.itin)
        _notify()
    return {"alts": [orig["name"]], "on_done": done}


def _voyage_args(node: dict[str, Any]) -> dict[str, Any]:
    """Grand voyage : noms de secours, secteur accepte, et nom vraiment cible memorise."""
    if not node.get("voyage"):
        return {}

    def done(actual: str, node=node) -> None:
        node["target"] = actual
        if S.itin:
            save(S.itin)
    return {"alts": node.get("alts") or [], "prefix": node.get("prefix") or "", "on_done": done,
            "on_fail": lambda name, node=node: threading.Thread(
                target=_voyage_unfound, args=(node, name), name=f"{PLUGIN_NAME}-voyage-voisin",
                daemon=True).start()}


def _voyage_unfound(node: dict[str, Any], name: str) -> None:
    """1.2.59 (demande de l'auteur, 2026-12-21) : etape du grand voyage que le jeu ne trace pas
    (nom devine absent, ou systeme sous autorisation, cas de Pra Dryue KT-O d7-0) -> systeme
    connu de Spansh le plus proche (150 al au plus), vise a sa place. Une seule fois par etape."""
    it = S.itin
    if not it or it.get("source") != "voyage" or node not in it.get("jumps", []):
        return
    refused = list(node.get("refused") or []) + [name]
    node["refused"] = refused
    if len(refused) > 3:
        logger.info(f"Grand voyage : {name} non trace, 3 systemes voisins deja essayes")
        S.toast = (_L('Auto-targeting of {name} not confirmed by the game: Shift+1 pastes the name')
                   .format(name=name), time.time() + 12)
        _notify()
        return
    tried = {name.lower(), str(node.get("name") or "").lower()} | {
        str(a).lower() for a in (node.get("alts") or []) + refused}
    # 1.2.61 (cas de l'auteur, Pra Dryue KT-O d7-0 : « autorisation manquante ») : apres deux
    # refus dans le meme secteur (zone sous autorisation), le voisin est pris dans un autre secteur
    def sector_of(n: str) -> str:
        m = re.match(r"^(.*?) [A-Z]{2}-[A-Z] [a-h]", n or "")
        return (m.group(1) if m else n or "").lower()
    bad_sectors = [sector_of(n) for n in refused] if len(refused) >= 2 else []
    near = None
    try:
        from .net import _new_session
        payload = {
            "filters": {"distance": {"min": "0", "max": "150" if len(refused) < 2 else "500"}},
            "sort": [{"distance": {"direction": "asc"}}], "size": 40, "page": 0,
            "reference_coords": {"x": node["xyz"][0], "y": node["xyz"][1], "z": node["xyz"][2]},
        }
        resp = _new_session(priority=True).post(SPANSH_SEARCH_URL, json=payload, timeout=30)
        resp.raise_for_status()
        for row in (resp.json() or {}).get("results") or []:
            nm = str(row.get("name") or "")
            if row.get("needs_permit") or row.get("needsPermit"):
                continue
            if bad_sectors and sector_of(nm) in bad_sectors:
                continue
            if nm and nm.lower() not in tried and row.get("x") is not None:
                near = {"name": nm, "xyz": [row["x"], row["y"], row["z"]]}
                break
    except Exception as ex:
        logger.debug("Grand voyage : recherche d'un voisin impossible", exc_info=ex)
    if not near or S.itin is not it:
        logger.info(f"Grand voyage : {name} non trace, aucun systeme voisin connu de Spansh")
        S.toast = (_L('{name}: the game does not plot it and no known neighbour was found').format(name=name),
                   time.time() + 12)
        _notify()
        return
    logger.info(f"Grand voyage : {name} non trace par le jeu, systeme voisin {near['name']} vise")
    try:
        from . import permis
        permis.note_refused(name, node.get("xyz"), "etape du grand voyage non tracee")
    except Exception as ex:
        logger.debug("Refus non retenu", exc_info=ex)
    node.update(fallback=near["name"], refused=refused, name=near["name"], xyz=near["xyz"], alts=[], prefix="",
                target="", kind="known")
    if node is it["jumps"][-1]:
        it["dest"] = {"name": near["name"], "xyz": near["xyz"]}
    save(it)
    S.toast = (_L('{name} cannot be plotted (permit or unknown name): heading to {near}')
               .format(name=name, near=near["name"]), time.time() + 10)
    if S.autojump_armed:
        target_next(delay=0.5)
    _notify()


def _autojump_hint() -> None:
    """Rappel en jeu : le saut auto attend le raccourci pour demarrer."""
    try:
        from . import autotarget
        from .constants import K_KEY_TARGET
        from .core import _setting_str
        if not autotarget.enabled():
            return
        key = _setting_str(K_KEY_TARGET, "Ctrl+Shift+J") or _L('the “target now” shortcut')
        S.toast = (_L('Auto jump ready: {key} to start').format(key=key), time.time() + 10)
        _notify()
    except Exception as ex:
        logger.debug("Rappel du saut auto impossible", exc_info=ex)


def target_now() -> None:
    """Raccourci « viser maintenant » : prochaine etape ciblee tout de suite. Demarre aussi le
    saut auto pour la suite du trajet (auteur : demarrage toujours manuel).
    0.74.1 (auteur) : le meme raccourci l'arrete s'il est deja enclenche."""
    from . import autotarget
    if S.autojump_armed:
        S.autojump_armed = False
        autotarget.cancel()  # ciblage en cours dans la carte : arrete aussi
        S.toast = (_L('Auto jump stopped'), time.time() + 6)
        _notify()
        return
    resumed = S.autojump_paused
    S.autojump_armed = True
    S.autojump_paused = False
    it = S.itin
    if not it:
        S.toast = (_L('Auto jump: no route in progress'), time.time() + 6)
        _notify()
        return
    if it.get("source") == "jeu" and not it.get("managed"):
        # 1.2.11 (cas de l'auteur, 2026-12-16) : route tracee dans la carte du jeu, mais le plugin
        # vise lui-meme une etape. Ce ciblage remplace la route du jeu par un seul saut : le jeu
        # n'enchaine plus rien. Le plugin reprend donc la route en main et vise les etapes
        # suivantes comme pour ses propres itineraires (attente de surcharge comprise).
        it["managed"] = True
        save(it)
        logger.info(f"Route du jeu vers {(it.get('dest') or {}).get('name')} reprise en main par le saut auto")
    if resumed and it.get("source") != "voyage":
        # 1.2.10 : reprise apres une pause (recherche manuelle) : on repart d'ici. Hors du trajet,
        # l'index va a l'etape la plus proche devant ; si l'etape suivante est hors de portee,
        # nouveau calcul (le saut auto reste enclenche et vise la 1re etape du nouveau trajet)
        locate()
        idx = it.get("index", 0)
        if idx + 1 < len(it["jumps"]) and it.get("source") not in ("autoroute", "jeu"):
            nxt = it["jumps"][idx + 1]
            m = S.fsd_model
            reach = full_range(m, m["tank"], S.cargo or 0) if m else 0.0
            try:
                # 1.2.74 (cas de l'auteur, 23/12 05:40 : chasse aux trous noirs lancee pendant
                # l'attente de surcharge sur une etoile a neutrons) : l'etape suivante se fait FSD
                # surcharge (portee x4) ; avant, elle etait jugee hors de portee et le trajet
                # etait recalcule au lieu de reprendre l'attente de surcharge
                from .spectre import neutron_here
                if reach and neutron_here():
                    reach *= 4.0
            except Exception as ex:
                logger.debug("Reprise : etoile a neutrons inconnue", exc_info=ex)
            if S.pos and reach and math.dist(S.pos, _xyz(nxt)) > reach and _setting_int(K_ROUTE_SPANSH, 1):
                logger.info(f"Saut auto repris : {nxt['name']} hors de portee d'ici, nouveau calcul")
                S.toast = (_L('Auto jump resumed: replotting from here…'), time.time() + 8)
                _notify()
                replot_current("reprise du saut auto")
                return
        logger.info("Saut auto repris")
    idx = it.get("index", 0)
    if idx + 1 >= len(it["jumps"]):
        # 1.2.54 : plus rien devant (avant : retour sans rien dire)
        logger.info(f"Saut auto : aucune etape apres {it['jumps'][idx]['name']}")
        S.toast = (_L('Auto jump: no step left on the route'), time.time() + 8)
        _notify()
        return
    nxt = it["jumps"][idx + 1]
    from . import autotarget
    args = _voyage_args(nxt) or _boxel_args(nxt)
    if not nxt.get("voyage") and _already_plotted(nxt, args):
        return
    S.toast = (_L('Auto jump: targeting {v1}…').format(v1=nxt['name']), time.time() + 6)
    _notify()
    autotarget.request(nxt["name"], nxt.get("xyz"), delay=0.3, patience=8, force=True, **args)


def copy_next() -> None:
    """Copie le prochain systeme de l'itineraire dans le presse-papiers (fil Tk) ; Maj+1 le
    colle ensuite dans la recherche de la carte galactique."""
    it = S.itin
    if not it or not _setting_int(K_ROUTE_AUTOCOPY, 1):
        return
    from . import autotarget
    if autotarget.enabled():
        # 1.1.5 (auteur) : le saut auto tape le nom touche par touche ; la copie ne servait
        # a rien et Windows gardait quand meme les noms dans l'historique Win+V
        return
    idx = it.get("index", 0)
    if idx + 1 >= len(it["jumps"]):
        return
    nxt = it["jumps"][idx + 1]
    from .actions import _clip
    if _clip(nxt["name"]):
        more = _L(' ({v1} jumps)').format(v1=nxt['jumps']) if it.get("source") in ("autoroute", "voyage") and nxt.get("jumps") else ""
        S.toast = (_L('Next: {v1}{more} copied').format(v1=nxt['name'], more=more), time.time() + 8)


_REPLOT: tuple[str | None, float] = (None, 0.0)


_BOOST_REPLOT: list[str] = [""]


def on_boost() -> None:
    """1.1.36 (cas de l'auteur, Lysoorb LI-B d13-13) : FSD surcharge sur une etoile a neutrons alors
    que le trajet (mode Auto, Rapide, Eco) ne s'en sert pas : prochaine etape a 44 al au lieu de
    ~300. Nouveau calcul depuis ici avec le 1er saut x4, une fois par systeme."""
    it = S.itin
    m = S.fsd_model
    if not it or not m or it.get("source") != "spansh" or not _setting_int(K_ROUTE_SPANSH, 1):
        return
    idx = it.get("index", 0)
    jumps = it["jumps"]
    if idx + 1 >= len(jumps):
        return
    on_step = (S.current or "").lower() == jumps[idx]["name"].lower()
    if not on_step and not S.pos:
        return
    # 1.2.50 : hors trajet (systeme de remplacement sur une etoile a neutrons, cas de l'auteur
    # 2026-12-21 16:21) : nouveau calcul depuis ici aussi, distance mesuree depuis la position
    if (on_step and jumps[idx].get("boosted")) or _BOOST_REPLOT[0] == S.current:
        return
    reach = full_range(m, S.fuel_level if S.fuel_level is not None else m["tank"], S.cargo or 0)
    leg = _dist(jumps[idx], jumps[idx + 1]) if on_step else math.dist(tuple(S.pos), _xyz(jumps[idx + 1]))
    too_far = leg > reach * m["mult"] * 1.01
    if leg > reach * 1.2 and not too_far:
        return  # le trajet utilise deja la surcharge (1.2.57 : 1 % de tolerance sur la portee x4)
    _BOOST_REPLOT[0] = S.current
    if too_far:
        # 1.2.57 : etape hors de portee meme surcharge : nouveau calcul, cette fois avec la surcharge
        logger.info(f"FSD surcharge dans {S.current} : {jumps[idx + 1]['name']} hors de portee "
                    f"({leg:.1f} al > {reach * m['mult']:.1f} al), nouveau calcul")
    else:
        logger.info(f"FSD surcharge dans {S.current} : nouveau calcul pour profiter du saut x{m['mult']:g}")
    it["msg"] = _L('FSD supercharged: replotting with a longer first jump')
    try:
        from . import autotarget
        autotarget.cancel()  # 1.2.50 : la cible prevue (ancienne etape) attendra le nouveau trajet
    except Exception as ex:
        logger.debug("Annulation du ciblage ratee", exc_info=ex)
    plot(it["dest"]["name"], tuple(it["dest"]["xyz"]), options=dict(it.get("options") or {}))
    _notify()


def check_reach() -> bool:
    """Prochaine etape hors de portee avec le carburant ACTUEL (plein fait, reservoir lourd) :
    nouveau calcul depuis ici. True si un calcul est lance."""
    it = S.itin
    m = S.fsd_model
    # (0.49.2) sans condition « busy » : pendant les remplacements (lances a chaque arrivee) la
    # verification sautait, et le saut auto visait une etape hors de portee (CH-X -> HK-A)
    if not it or not m or it.get("source") in ("voyage", "jeu", "autoroute"):
        return False
    idx = it.get("index", 0)
    if idx + 1 >= len(it["jumps"]) or not S.pos or S.fuel_level is None:
        return False
    nxt = it["jumps"][idx + 1]
    if (S.current or "").lower() != it["jumps"][idx]["name"].lower():
        return False
    reach = full_range(m, S.fuel_level, S.cargo or 0)
    try:
        from .spectre import neutron_here
        # 1.2.52 (cas de l'auteur, 2026-12-21 16:41, Hypau Phlai BB-F d11-17) : a l'arrivee sur
        # une etoile a neutrons, le FSD n'est pas encore surcharge ; l'etape suivante (322 al)
        # etait jugee hors de portee et un nouveau calcul partait, ce qui retardait la visee de
        # ~20 s apres la surcharge. La surcharge a venir compte comme deja faite.
        neutron_ahead = neutron_here()
    except Exception:
        neutron_ahead = False
    if neutron_ahead and not _boosted_here(S.current or ""):
        # 1.2.57 (cas de l'auteur, 2026-12-21 17:47, Phoo Phlai DB-F d11-9) : avant la surcharge, un
        # recalcul partait (336,0 al > 335,7 al) et le nouveau trajet ignorait la surcharge (saut
        # suivant de 43 al). La decision attend la surcharge : on_boost recalcule si besoin.
        return False
    if _boosted_here(S.current or "") or it["jumps"][idx].get("boosted") or neutron_ahead:
        reach *= m["mult"]  # 1.1.36 : FSD surcharge, le prochain saut va bien plus loin
    d = math.dist(S.pos, _xyz(nxt))
    if d <= reach + 0.05:
        return False  # (0.48.2 : marge de 0,5 % trop large -> recalculs inutiles, 87,2 < 87,6 al)
    global _REPLOT
    if _REPLOT[0] == S.current and time.time() - _REPLOT[1] < 120:
        return False  # deja relance ici (l'ecope envoie plusieurs FuelScoop)
    _REPLOT = (S.current, time.time())
    logger.info(f"Etape {nxt['name']} hors de portee ({d:.1f} al > {reach:.1f} al avec "
                f"{S.fuel_level:.1f} t) : nouveau calcul")
    it["msg"] = _L('{v1} out of range with {level:.0f} t: replotting').format(v1=nxt['name'], level=S.fuel_level)
    S.toast = (_L('Next step too far ({d:.0f} ly > {reach:.1f} ly, full tank): replotting').format(d=d, reach=reach), time.time() + 10)
    if _setting_int(K_ROUTE_SPANSH, 1):
        plot(it["dest"]["name"], tuple(it["dest"]["xyz"]))
    _notify()
    return True


def copy_here() -> None:
    """Copie le systeme actuel dans le presse-papiers (menu Plus ou raccourci)."""
    if not S.current:
        S.toast = (_L('Current system unknown (make a jump)'), time.time() + 6)
        _notify()
        return
    from .actions import _clip
    if _clip(S.current):
        S.toast = (_L('Current system copied: {current}').format(current=S.current), time.time() + 6)
    _notify()


def copy_dest() -> None:
    """Copie la destination finale (itineraire ou champ Destination) dans le presse-papiers."""
    name = ((S.itin or {}).get("dest") or {}).get("name") or (S.dest or {}).get("name") or ""
    if not name:
        S.toast = (_L('No destination'), time.time() + 6)
        _notify()
        return
    from .actions import _clip
    if _clip(name):
        S.toast = (_L('Destination copied: {name}').format(name=name), time.time() + 6)
    _notify()


_RESTART_REPLOT = False


def replot_after_restart() -> None:
    """EDMC ferme puis rouvert (souhait de l'auteur) : relance le calcul de l'itineraire actif depuis
    le systeme actuel, une seule fois, des que la position et le FSD sont connus."""
    global _RESTART_REPLOT
    it = S.itin
    if not _RESTART_REPLOT or not it or not S.current or not S.fsd_model:
        return
    _RESTART_REPLOT = False
    _boost_from_journal()  # 1.1.38 : surcharge du FSD faite avant la relance
    if _at_destination(it):
        return
    dest = it.get("dest") or {}
    if not dest.get("name"):
        return
    # vaisseau toujours au meme endroit du trajet (meme systeme, ou etape suivante rattrapee
    # par catch_up) : l'itineraire enregistre est garde tel quel, sans nouveau calcul (auteur)
    jumps = it.get("jumps") or []
    idx = min(it.get("index", 0), len(jumps) - 1) if jumps else -1
    if (idx >= 0 and str(jumps[idx].get("name") or "").lower() == S.current.lower()
            and _boosted_here(S.current) and not jumps[idx].get("boosted")):
        # 1.1.38 (cas de l'auteur, Lysoorb LI-B d13-13) : FSD surcharge avant la relance, le trajet
        # enregistre ne s'en sert pas (1re etape a 44 al) -> nouveau calcul avec le saut x4
        logger.info(f"Relance d'EDMC : FSD surcharge dans {S.current}, recalcul avec le 1er saut x4")
        idx = -1
    if (idx >= 0 and it.get("source") == "autoroute"
            and str(jumps[idx].get("name") or "").lower() == S.current.lower()):
        # 1.2.7 : autoroute a neutrons = etapes de plusieurs sauts, sans simulation du carburant :
        # pas de test « trop juste », le trajet enregistre (mode Neutrons) est garde
        logger.info(f"Relance d'EDMC : toujours dans {S.current}, autoroute enregistree gardee")
        return
    if idx >= 0 and str(jumps[idx].get("name") or "").lower() == S.current.lower():
        # sauf si le trajet enregistre passe trop bas en carburant (calcule avant la securite
        # de la 0.56.0) : moins de 2 sauts complets a l'arrivee d'une etape
        m = S.fsd_model
        low = min((j["fuel"] for j in jumps[idx + 1:-1] if isinstance(j.get("fuel"), (int, float))),
                  default=None)
        if low is None or low >= 2 * m["maxfuel"]:
            logger.info(f"Relance d'EDMC : toujours dans {S.current}, itineraire enregistre garde")
            return
        logger.info(f"Relance d'EDMC : itineraire enregistre trop juste en carburant ({low:.1f} t), recalcul")
    logger.info(f"Relance d'EDMC : nouveau calcul de l'itineraire {S.current} -> {dest['name']}")
    xyz = tuple(dest["xyz"]) if isinstance(dest.get("xyz"), (list, tuple)) and len(dest["xyz"]) == 3 else None
    plot(dest["name"], xyz, highway=it.get("source") == "autoroute",
         options=dict(it.get("options") or {}))


def _boost_from_journal() -> None:
    """1.1.38 : la surcharge du FSD (JetConeBoost) n'est connue qu'en memoire ; apres une relance
    d'EDMC on la relit dans les journaux : surcharge apres le dernier saut, pas encore utilisee."""
    if not S.current or (S.boosted_in or "").lower() == S.current.lower():
        return
    import json
    from .honk import _journal_dir
    folder = _journal_dir()
    if folder is None:
        return
    try:
        files = sorted(folder.glob("Journal.*.log"), key=lambda f: f.stat().st_mtime)[-2:]
    except OSError:
        return
    sysname, boosted = "", False
    for path in files:
        try:
            with open(path, encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    if '"JetConeBoost"' in line:
                        boosted = True
                    elif '"event":"FSDJump"' in line or '"event":"CarrierJump"' in line \
                            or '"event":"Location"' in line:
                        try:
                            sysname = str(json.loads(line).get("StarSystem") or "")
                        except ValueError:
                            continue
                        boosted = False
        except OSError:
            continue
    if boosted and sysname.lower() == S.current.lower():
        S.boosted_in = S.current
        logger.info(f"Relance d'EDMC : FSD toujours surcharge dans {S.current} (journal)")


def replot_current(why: str = "") -> None:
    """Recalcule l'itineraire en cours depuis le systeme actuel avec les reglages du moment."""
    it = S.itin
    if not it or not S.current or not S.fsd_model or it.get("source") in ("voyage", "jeu"):
        return
    if _at_destination(it):
        return
    dest = it.get("dest") or {}
    if not dest.get("name"):
        return
    logger.info(f"Itineraire recalcule ({why}) : {S.current} -> {dest['name']}")
    xyz = tuple(dest["xyz"]) if isinstance(dest.get("xyz"), (list, tuple)) and len(dest["xyz"]) == 3 else None
    plot(dest["name"], xyz, highway=it.get("source") == "autoroute",
         options=dict(it.get("options") or {}))


def catch_up() -> None:
    """EDMC relance en cours de route : le systeme actuel est connu mais l'itineraire charge
    n'a pas vu les arrivees manquees. Avance l'index une fois si le systeme est plus loin sur
    le trajet (sans nouveau calcul)."""
    it = S.itin
    cur = (S.current or "").lower()
    if not it or not cur or it.get("_vu") == cur or it.get("source") == "voyage":
        return
    it["_vu"] = cur
    names = [j["name"].lower() for j in it["jumps"]]
    idx = it.get("index", 0)
    if cur in names[idx + 1:]:
        on_system(S.current)


def _t(tonnes: float) -> str:
    """Tonnes de carburant au format court francais : « 15,4 t »."""
    return f"{tonnes:.1f}".replace(".", dsep()) + " t"


def set_fuel_warn(text: str) -> None:
    """1.2.15 : alerte carburant rouge de la carte Itineraire, valable dans le systeme actuel."""
    S.fuel_warn = (S.current or "", text)


def card_fuel_alert() -> str:
    """1.2.15 (demande de l'auteur) : alerte rouge de la carte Itineraire quand il faut ecoper
    avant le saut pour continuer. Ne bloque rien. "" si le carburant suffit (ou inconnu)."""
    it, m = S.itin, S.fsd_model
    if not it or not m or S.fuel_level is None:
        return ""
    warn = getattr(S, "fuel_warn", ("", ""))
    if warn[1] and warn[0] and warn[0] == (S.current or ""):
        if S.fuel_level < m["tank"] * 0.97:
            return warn[1]
        S.fuel_warn = ("", "")  # reservoir refait : l'alerte tombe
    if it.get("source") == "voyage":
        return ""
    jumps = it["jumps"]
    idx = min(it.get("index", 0), len(jumps) - 1)
    if it.get("source") != "autoroute" and not (it.get("options") or {}).get("autoroute"):
        return fuel_alert()
    if idx + 1 >= len(jumps):
        return ""
    # autoroute : etoiles des sauts intermediaires inconnues -> pire cas, un saut complet de
    # carburant par saut jusqu'a l'etape suivante (le 1er booste ici consomme moins), plus un
    # saut de reserve pour atteindre une etoile ravitaillable
    nxt = jumps[idx + 1]
    # 1.2.22 (cas de l'auteur, HIP 31223 -> Sol) : si la route tracee par le jeu vers cette
    # etape (ou plus loin) a ete jugee bonne par check_game_route, c'est elle qui decide :
    # le pire cas ci-dessous ne sert que tant qu'aucune route n'est tracee
    ok_here, ok_to = getattr(S, "game_route_ok", ("", ""))
    if ok_here and ok_here == (S.current or "").lower() and ok_to in (
            str(nxt.get("name") or "").lower(), str((it.get("dest") or {}).get("name") or "").lower()):
        return ""
    n = max(1, int(nxt.get("jumps") or 1))
    first = m["maxfuel"]
    cur = jumps[idx]
    if _boosted_here(S.current or "") and cur.get("xyz") and nxt.get("xyz") \
            and str(cur.get("name") or "").lower() == (S.current or "").lower():
        use = hop_fuel(m, _dist(cur, nxt), S.fuel_level, S.cargo or 0, True)
        if use is not None:
            first = use
    need = first + (n - 1) * m["maxfuel"] + m["maxfuel"]
    if S.fuel_level + 1e-6 >= need:
        return ""
    star = (S.arrival_class or "").upper()
    if star in SCOOPABLE:
        return fix(_L('Fuel to check: {v1}, up to {v2} t for {v3} ({v4} jump(s)). Scoopable star here: fill up to be safe').format(
            v1=_t(S.fuel_level), v2=f"{need:.1f}".replace(".", dsep()), v3=nxt["name"], v4=n))
    return fix(_L('Fuel to check: {v1}, up to {v2} t for {v3} ({v4} jump(s)). Plot the route to check it').format(
        v1=_t(S.fuel_level), v2=f"{need:.1f}".replace(".", dsep()), v3=nxt["name"], v4=n))


def fuel_alert() -> str:
    """Alerte carburant liee a l'itineraire (mode Spansh / carte du jeu) : le carburant actuel
    suffit-il pour atteindre la prochaine etoile ravitaillable du trajet ? "" si oui ou si on ne
    peut pas le savoir (autoroute : etapes de plusieurs sauts)."""
    it, m = S.itin, S.fsd_model
    if not it or not m or S.fuel_level is None or it.get("source") in ("autoroute", "voyage"):
        return ""
    jumps = it["jumps"]
    idx = min(it.get("index", 0), len(jumps) - 1)
    neutron = bool(it["options"].get("neutrons"))
    fuel = start = float(S.fuel_level)
    here = jumps[idx]
    for k in range(idx, len(jumps) - 1):
        a, b = jumps[k], jumps[k + 1]
        use = hop_fuel(m, _dist(a, b), fuel, S.cargo or 0, _boosts(neutron, a))
        if use is None:
            return ""  # saut hors de portee a cette masse : question de portee, pas de carburant
        if use > fuel + 1e-6:
            star = (S.arrival_class or "").upper()
            if star in SCOOPABLE or here.get("scoop"):
                return _L('FUEL {v1}: scoop HERE, or you run dry before {v2}').format(v1=_t(start), v2=b['name'])
            if k == idx:
                return _L('FUEL {v1}: {v2} out of reach, nothing to scoop here').format(v1=_t(start), v2=b['name'])
            return _L('FUEL {v1}: scoop before {v2}').format(v1=_t(start), v2=b['name'])
        fuel -= use
        if b.get("scoop"):
            return ""  # on atteint une etoile ravitaillable : ok
    return ""


def target_text() -> str:
    """Cible du jeu (Status.json) comparee au prochain systeme de l'itineraire."""
    it = S.itin
    if not it:
        return ""
    idx = it.get("index", 0)
    if idx + 1 >= len(it["jumps"]):
        return ""
    nxt = it["jumps"][idx + 1]
    want = nxt["name"]
    got = S.game_target
    if not got:
        return _L('no target')
    if got.lower() == want.lower():
        return _L('target OK')
    if nxt.get("voyage") and (got.lower() == str(nxt.get("target") or "").lower()
                              or (nxt.get("prefix") and got.lower().startswith(nxt["prefix"].lower()))):
        return _L('target OK')
    return _L('target: {got}').format(got=got)


def _use_highway(dest_xyz) -> bool:
    """Autoroute a neutrons seulement si le mode « Neutrons » est choisi : en « Auto », l'auteur veut
    aller tout droit (les neutrons de Spansh envoyaient a 1000 al de cote, 2026-12-09)."""
    return route_mode() == "neutrons"


def plot(
    dest_name: str, dest_xyz: tuple[float, float, float] | None = None, highway: bool | None = None,
    options: dict[str, Any] | None = None,
) -> None:
    """Demande a Spansh le trajet depuis le systeme actuel (fil separe). highway : autoroute a
    neutrons (None : automatique selon la distance et les reglages)."""
    global _PLOT_GEN, _RESTART_REPLOT
    # 1.2.7 (cas de l'auteur, 2026-12-15) : tout nouveau calcul rend les precedents perimes et
    # annule le recalcul prevu a la relance d'EDMC. Avant, le recalcul Auto de la relance (lent)
    # finissait apres l'autoroute a neutrons demandee par l'auteur et la remplacait.
    _RESTART_REPLOT = False
    if not _setting_int(K_ROUTE_SPANSH, 1):
        return
    if not S.current:
        S.dest_msg = _L('Route: position unknown (make a jump or restart the game)')
        _notify()
        return
    if not S.fsd_model:
        S.dest_msg = _L('Route: FSD unknown (the game must send the Loadout: switch ship or restart)')
        _notify()
        return
    if highway is None:
        highway = _use_highway(dest_xyz)
    if options:
        # relance d'EDMC : memes options que l'itineraire en cours (mode, neutrons, eco...)
        # le mode (rapide, eco, neutrons, supercharge) vient de l'itineraire enregistre ; les
        # cases des Reglages (ravitaillables, remplacements, % de sauts) sont celles du moment
        keep = ("economique", "supercharge", "neutrons", "mode")
        opts = dict(_options(), **{k: v for k, v in options.items() if k in keep})
        opts["autoroute"] = bool(highway)
    else:
        opts = _options()
        opts["autoroute"] = bool(highway)
        opts["mode"] = route_mode()
        if route_mode() == "auto" and not highway:
            opts["neutrons"] = False  # tout droit : pas de detour par les etoiles a neutrons
    kind = _L('neutron highway') if highway else "Spansh"
    S.dest_msg = _L('Plotting the route to {name} ({kind})…').format(name=dest_name, kind=kind)
    logger.info(f"Itineraire : calcul vers {dest_name} ({'autoroute' if highway else 'spansh'}, "
                f"mode {opts.get('mode') or '?'})")  # 1.2.61 : trace de chaque calcul
    S.plot_busy = dest_name  # 1.1.28 (demande de l'auteur) : « Calcul en cours… » aussi en jeu
    _notify()
    with _LOCK:
        _PLOT_GEN += 1
        gen = _PLOT_GEN
    threading.Thread(
        target=_plot_worker, args=(S.current, dest_name, dest_xyz, dict(S.fsd_model), opts, gen),
        name=f"{PLUGIN_NAME}-itineraire", daemon=True,
    ).start()


def _plot_params(m: dict[str, Any], src: str, dst: str, opts: dict[str, Any]) -> dict[str, Any]:
    return {
        "source": src, "destination": dst,
        # 1.1.36 (cas de l'auteur) : FSD deja surcharge au depart -> 1er saut x4, meme en mode Auto
        "is_supercharged": int(bool(opts["supercharge"]) or _boosted_here(src)),
        "use_supercharge": int(opts["neutrons"]),
        "use_injections": 0, "use_injections_when_required": 0, "exclude_secondary": 0,
        "refuel_every_scoopable": 1,  # l'auteur ecope jusqu'au plein : sauts calcules reservoir plein
        "fuel_power": m["power"], "fuel_multiplier": m["mul"], "optimal_mass": round(m["opt"], 3),
        "base_mass": round(m["unladen"] + m["reserve"], 3), "tank_size": m["tank"],
        "internal_tank_size": m["reserve"], "reserve_size": 0,
        "max_fuel_per_jump": m["maxfuel"], "range_boost": m["boost"], "max_time": 60,
        "cargo": int(S.cargo or 0), "algorithm": "fuel_jumps" if opts["economique"] else "beam",
        "supercharge_multiplier": m["mult"], "injection_multiplier": 2,
    }


def _spansh_job(session, url: str, params: dict[str, Any]) -> dict[str, Any]:
    """Envoie un calcul a Spansh puis attend son resultat."""
    resp = session.post(url, data=params, timeout=30)
    data = resp.json()
    job = data.get("job") if isinstance(data, dict) else None
    if not job:
        raise RuntimeError(str(data.get("error") if isinstance(data, dict) else data)[:120])
    deadline = time.time() + PLOT_WAIT_S
    while time.time() < deadline and not S.stop.is_set():
        time.sleep(POLL_S)
        res = session.get(SPANSH_RESULTS_URL.format(job), timeout=30).json()
        status = res.get("status") if isinstance(res, dict) else None
        if status == "queued":
            continue
        if status == "ok" or res.get("result"):
            return res.get("result") or {}
        raise RuntimeError(str(res.get("error") or status)[:120])
    raise RuntimeError(_L('Spansh did not answer in time'))


def _nearest_known(session, xyz, exclude: str = "", radius: float = 50) -> str | None:
    """Systeme connu de Spansh le plus proche d'un point (destination inconnue : boxel devine).
    1.2.61 (demande de l'auteur, Pra Dryue KT-O d7-0 « il faut une permission ») : exclude = la
    destination refusee elle-meme ; les systemes sous autorisation (needs_permit) sont ecartes."""
    payload = {
        "filters": {"distance": {"min": "0", "max": str(radius)}},
        "sort": [{"distance": {"direction": "asc"}}], "size": 10, "page": 0,
        "reference_coords": {"x": xyz[0], "y": xyz[1], "z": xyz[2]},
    }
    resp = session.post(SPANSH_SEARCH_URL, json=payload, timeout=30)
    resp.raise_for_status()
    for row in (resp.json() or {}).get("results") or []:
        name = str(row.get("name") or "")
        if not name or (exclude and name.lower() == exclude.lower()):
            continue
        if row.get("needs_permit") or row.get("needsPermit"):
            continue
        return name
    return None


def _exact_jumps(result: dict[str, Any]) -> list[dict[str, Any]]:
    jumps = []
    for j in result.get("jumps") or []:
        if not j.get("name") or j.get("x") is None:
            continue
        jumps.append({
            "name": j["name"], "xyz": [j["x"], j["y"], j["z"]],
            "scoop": bool(j.get("is_scoopable")), "neutron": bool(j.get("has_neutron")),
            "refuel": bool(j.get("must_refuel")), "fuel": j.get("fuel_in_tank"),
            "kind": "known", "orig": "",
        })
    return jumps


def _highway_jumps(result: dict[str, Any], reach: float = 0.0) -> list[dict[str, Any]]:
    """Etapes du traceur neutron : etoiles a neutrons a viser (« jumps » = sauts pour y aller ;
    un seul saut plus long que la portee = saut booste par le cone du neutron precedent)."""
    jumps = []
    for j in result.get("system_jumps") or []:
        if not j.get("system") or j.get("x") is None:
            continue
        n = int(j.get("jumps") or 0)
        dist = float(j.get("distance_jumped") or 0)
        jumps.append({
            "name": j["system"], "xyz": [j["x"], j["y"], j["z"]],
            "neutron": bool(j.get("neutron_star")), "jumps": n, "waypoint": True,
            "boost": n == 1 and bool(reach) and dist > reach * 1.02,
            "scoop": False, "refuel": False, "fuel": None, "kind": "known", "orig": "",
        })
    return jumps


def _plot_worker(src: str, dst: str, dst_xyz, m: dict[str, Any], opts: dict[str, Any],
                 gen: int | None = None) -> None:
    from .net import _new_session

    def stale() -> bool:
        # 1.2.7 : un calcul plus recent a ete demande (ou l'itineraire efface) : resultat jete
        return gen is not None and gen != _PLOT_GEN
    highway = bool(opts.get("autoroute"))
    try:
        session = _new_session(priority=True)  # 1.2.51 : avant les verifications de noms

        def run(target: str, start: str = src) -> list[dict[str, Any]]:
            if highway:
                params = {
                    "from": start, "to": target,
                    "range": round(full_range(m, m["tank"], S.cargo or 0), 2),
                    "efficiency": max(1, min(100, _setting_int(K_HIGHWAY_EFF, 60))),
                    "supercharge_multiplier": m["mult"],
                }
                return _highway_jumps(_spansh_job(session, SPANSH_NEUTRON_URL, params), params["range"])
            return _exact_jumps(_spansh_job(session, SPANSH_ROUTE_URL, _plot_params(m, start, target, opts)))

        def run_any(target: str) -> list[dict[str, Any]]:
            """Depart inconnu de Spansh (systeme non decouvert, cas de l'auteur 2026-12-09) : calcul
            depuis le systeme connu le plus proche (moins de 50 al), le systeme actuel en tete."""
            try:
                return run(target)
            except RuntimeError as ex:
                pos = S.pos if src == S.current else None
                if "starting system" not in str(ex).lower() or not pos:
                    raise
                near = _nearest_known(session, pos)
                if not near or near.lower() == src.lower():
                    raise
                logger.info(f"Itineraire : {src} inconnu de Spansh, depart calcule depuis {near}")
                first = {"name": src, "xyz": list(pos), "scoop": False, "neutron": False,
                         "refuel": False, "fuel": None, "kind": "known", "orig": ""}
                if highway:
                    first.update(waypoint=True, jumps=0, boost=False)
                route = run(target, near)
                # le systeme connu de depart sert seulement au calcul : on ne revient pas vers
                # lui si l'etape suivante est deja a portee d'ici (ciblage vers l'arriere vu par
                # l'auteur le 2026-12-10)
                reach = full_range(m, m["tank"], S.cargo or 0) * 0.97
                while len(route) > 2 and math.dist(pos, route[1]["xyz"]) <= reach:
                    route.pop(0)
                return [first] + route

        try:
            jumps = run_any(dst)
        except RuntimeError:
            # destination inconnue de Spansh (nom de boxel devine) : systeme connu le plus proche
            stand = _nearest_known(session, dst_xyz, exclude=dst) if dst_xyz else None
            if not stand:
                raise
            logger.info(f"Itineraire : {dst} refuse par Spansh (inconnu ou sous autorisation), "
                        f"calcul vers le voisin {stand}")
            jumps = run_any(stand)
            S.toast = (_L('{dst} unknown to Spansh: route up to {stand}').format(dst=dst, stand=stand), time.time() + 8)
        if len(jumps) < 2:
            raise RuntimeError(_L('empty route'))
        if not highway and _boosted_here(jumps[0]["name"]):
            jumps[0]["boosted"] = True  # 1.1.36 : 1er saut calcule avec le FSD surcharge
        dest = {"name": jumps[-1]["name"], "xyz": jumps[-1]["xyz"]}
        if stale():
            logger.info(f"Itineraire vers {dst} ({'autoroute' if highway else 'spansh'}) jete : "
                        "un calcul plus recent a ete demande")
            return
        _new_itinerary("autoroute" if highway else "spansh", dest, jumps, opts, m)
    except Exception as ex:
        logger.debug("Itineraire Spansh impossible", exc_info=ex)
        logger.info(f"Itineraire vers {dst} impossible : {str(ex)[:120]}")  # 1.2.61 : visible
        if not stale():
            S.dest_msg = _L('Spansh route impossible: {v1} (previous plot used)').format(v1=str(ex)[:90])
            _notify()
            if S.autojump_armed and S.current:
                # 1.2.50 : on_boost avait annule le ciblage ; 1.2.51 (cas de l'auteur, 16:30) :
                # tout calcul rate (Spansh en pause) laissait le saut auto sans cible. L'etape
                # prevue est visee quand meme (le jeu trace lui-meme les sauts intermediaires).
                logger.info(f"Saut auto : calcul Spansh rate ({str(ex)[:80]}), etape prevue visee")
                target_next(delay=1)
    finally:
        if not stale() and S.plot_busy == dst:
            S.plot_busy = ""
        _notify()


def from_game_route(route: list[dict[str, Any]]) -> None:
    """Route tracee dans la carte galactique (NavRoute) : nouveau trajet de base, sauf si ce
    n'est que le prochain saut de l'itineraire en cours."""
    if not _setting_int(K_ROUTE_GAME, 1) or len(route) < 2:
        return
    names = [str(r.get("StarSystem") or "") for r in route]
    it = S.itin
    from . import autotarget
    from . import trous_noirs
    if trous_noirs.late_probable(names[-1]):
        # 1.2.44 (cas de l'auteur, 2026-12-21 08:32) : route vers un probable deja abandonne
        # (Hypau Phlai LM-W f1-0, 6 sauts, etoile B), arrivee a la reouverture de la carte. Elle
        # remplacait l'itineraire. Etoile rare : trouvee apres coup, la route du jeu est gardee
        # et le saut auto se met en pause. Sinon : route ignoree, l'itineraire reprend la main.
        cls = str(route[-1].get("StarClass") or "")
        if trous_noirs.late_route(names[-1], cls):
            logger.info(f"Route du jeu vers {names[-1]} ({cls}) : etoile rare trouvee apres coup")
            from .hotkeys import cancel_resume
            cancel_resume()
            if S.autojump_armed:
                S.autojump_armed = False
                S.autojump_paused = True
            autotarget.cancel()
            _notify()
            return
        logger.info(f"Route du jeu vers {names[-1]} ({cls}) : probable trace en retard, "
                    "etoile ordinaire, ignoree")
        S.toast = (_L('{name}: route plotted late by the game, ordinary star ({cls}): ignored')
                   .format(name=names[-1], cls=cls or "?"), time.time() + 8)
        autotarget.HOLD_FIRST[0] = True  # 1.2.55 : la prochaine etape remplacera cette route
        if not S.autojump_armed:
            # 1.2.56 : saut auto arrete -> la cible d'avant la chasse est remise
            from .hotkeys import restore_after_late
            restore_after_late(names[-1])
        elif S.autojump_armed and it and not autotarget.busy():
            target_next(delay=0.5)  # la route du jeu ne mene plus a l'etape : elle est revisee
        elif S.autojump_armed and it and S.frame is not None:
            # 1.2.55 : un ciblage tourne (etape visee par les icones, route tardive gardee) :
            # l'etape est retracee par l'appui long des qu'il a fini (30 s au plus)
            def later(n: int = 0) -> None:
                if not (S.autojump_armed and S.itin and autotarget.HOLD_FIRST[0]):
                    return
                if autotarget.busy() and n < 15:
                    S.frame.after(2000, lambda: later(n + 1))
                    return
                logger.info("Route tardive : etape retracee par l'appui long")
                target_next(delay=0.5)
            S.frame.after(2000, later)
        _notify()
        return
    if it and autotarget.busy():
        # 1.1.1 (cas de l'auteur 2026-12-13) : a l'ouverture de la carte par le saut auto, le jeu a
        # retrace son ancienne route vers Sifi MJ-H d10-18, qui a remplace l'autoroute vers
        # Phiele JT-O d7-0 : une route ecrite pendant le ciblage n'est jamais un nouveau trajet
        if autotarget.is_ours(names[-1]):
            logger.info(f"Route du jeu vers {names[-1]} ignoree : ecrite pendant le ciblage auto")
            return
        # 1.2.25 (cas de l'auteur, 2026-12-19 11:22) : destination choisie par le joueur pendant
        # le ciblage (NGC 957 Sector XF-C b14-0 au lieu de Phroea Phoe SA-Z b33-0) : c'est un
        # detour, le ciblage s'arrete et le saut auto se coupe
        mine = set()
        for j in it["jumps"][it.get("index", 0):]:
            mine |= {str(j.get("name") or "").lower(), str(j.get("target") or "").lower(),
                     str(j.get("fallback") or "").lower()}
            mine |= {str(a).lower() for a in j.get("alts") or []}
        mine.add(str((it.get("dest") or {}).get("name") or "").lower())
        if names[-1].lower() in mine:
            # 1.2.60 (cas de l'auteur, 2026-12-21 18:12) : a l'ouverture de la carte, le jeu a retrace
            # sa route vers Pra Dryue KT-O d7-0, la destination du grand voyage. Prise pour un
            # detour, elle coupait le saut auto et laissait la carte ouverte. Ciblage continue.
            logger.info(f"Route du jeu vers {names[-1]} (etape du trajet) retracee par le jeu pendant "
                        "le ciblage auto : ignoree")
            return
        logger.info(f"Route du jeu vers {names[-1]} choisie par le joueur pendant le ciblage auto")
        detour_pause(names[-1])
    if it and it.get("source") == "voyage":
        return  # grand voyage : la route du jeu sert a atteindre l'etape, on la garde
    if it:
        ahead = {j["name"].lower() for j in it["jumps"][it.get("index", 0):]}
        if all(n.lower() in ahead or n == S.current for n in names):
            return  # tu suis l'itineraire : rien a changer
        if names[-1].lower() in ahead:
            # route du jeu vers une etape a venir (autoroute : la prochaine etoile a neutrons,
            # plusieurs sauts) : c'est l'itineraire suivi, on le garde
            return
        dest_name = str((it.get("dest") or {}).get("name") or "")
        if len(names) - 1 <= GAME_DETOUR_MAX and names[-1].lower() != dest_name.lower():
            # 1.2.8 (cas de l'auteur, 2026-12-16) : une cible voisine posee a la main dans la carte
            # (1 saut vers Thaileia XG-A b6-1) remplacait l'autoroute vers Sol, puis l'arrivee la
            # terminait : itineraire perdu. Petite route du jeu = detour, l'itineraire est garde et
            # repart de l'endroit ou tu arrives.
            logger.info(f"Route du jeu vers {names[-1]} ({len(names) - 1} saut(s)) : detour, "
                        f"itineraire vers {dest_name} garde")
            detour_pause(names[-1])  # 1.2.25 (demande de l'auteur) : detour = saut auto coupe
            return
        logger.info(f"Route du jeu vers {names[-1]} ({len(names) - 1} sauts) : remplace "
                    f"l'itineraire vers {dest_name}")
    jumps = []
    for r in route:
        pos = r.get("StarPos")
        if not r.get("StarSystem") or not isinstance(pos, list) or len(pos) != 3:
            continue
        cls = str(r.get("StarClass") or "")
        jumps.append({
            "name": r["StarSystem"], "xyz": list(pos), "star": cls,
            "scoop": cls[:1] in SCOOPABLE and len(cls) == 1, "neutron": cls == "N",
            "refuel": False, "fuel": None, "kind": "known", "orig": "",
        })
    if len(jumps) < 2:
        return
    dest = {"name": jumps[-1]["name"], "xyz": jumps[-1]["xyz"]}
    _new_itinerary("jeu", dest, jumps, _game_options(jumps), S.fsd_model)


def detour_pause(target: str) -> None:
    """1.2.25 (demande de l'auteur, 2026-12-19 : « quand je fais un detour, enleve le saut
    automatique de l'itineraire ») : une cible posee a la main hors du trajet coupe le saut auto.
    L'itineraire est garde ; le raccourci « viser maintenant » le relance depuis l'endroit ou l'on
    est (comme la pause des raccourcis de choix, 1.2.10)."""
    if not S.autojump_armed:
        return
    from . import autotarget
    S.autojump_armed = False
    S.autojump_paused = True
    autotarget.cancel()
    logger.info(f"Saut auto coupe : detour vers {target}")
    from .overlay import _paused_text
    S.toast = (_L('Auto jump stopped: detour to {v1}.').format(v1=target) + " " + _paused_text(),
               time.time() + 12)
    _notify()


def _game_options(jumps: list[dict[str, Any]]) -> dict[str, Any]:
    """Options de la route du jeu : le journal ne les donne pas, on les deduit des sauts.
    Un saut plus long que la portee normale = boost neutron / naine blanche utilise ;
    des sauts nettement plus courts que la portee = route economique."""
    opts = _options()
    m = S.fsd_model
    legs = [_dist(a, b) for a, b in zip(jumps, jumps[1:])]
    if not m or not legs:
        return opts
    reach = full_range(m, m["tank"], S.cargo or 0)
    opts["neutrons"] = any(d > reach * 1.05 for d in legs)
    opts["economique"] = sum(legs) / len(legs) < 0.6 * reach and not opts["neutrons"]
    opts["deduit_du_jeu"] = True
    return opts


def _new_itinerary(source: str, dest, jumps, opts, m) -> None:
    itin = {
        "source": source, "created": time.strftime("%Y-%m-%d %H:%M:%S"), "dest": dest,
        "options": opts, "ship": (m or {}).get("ship", ""), "jumps": jumps, "index": 0,
        "base_jumps": len(jumps) - 1, "busy": False, "msg": "",
    }
    if m and not opts.get("autoroute") and source != "voyage":  # etapes de plusieurs sauts : pas de simulation
        ok, fail = simulate(m, jumps, 0, S.fuel_level if S.fuel_level is not None else m["tank"],
                            S.cargo or 0, opts["neutrons"])
        if not ok:
            itin["msg"] = _L('warning: not enough fuel to reach {v1}').format(v1=jumps[fail + 1]['name'])
    _activate(itin)
    locate()
    save(itin)
    start_substitutions()
    # saut auto : jamais seul a l'ouverture du jeu ou a un nouvel itineraire (auteur, 2026-12-10) ;
    # il demarre au raccourci « viser maintenant », puis continue d'etape en etape (meme apres
    # un recalcul)
    if S.autojump_armed:
        target_next(delay=2, patience=180)
    elif source != "voyage":
        _autojump_hint()


# ----------------------------------------------------------------- Remplacements
def start_substitutions() -> None:
    it = S.itin
    if not it or it.get("busy") or not _setting_int(K_ROUTE_SUBST, 1) or not S.fsd_model:
        return
    if it.get("source") in ("autoroute", "voyage"):
        return  # autoroute : vitesse ; voyage : la route du jeu passe deja par l'inconnu
    it["busy"] = True
    threading.Thread(
        target=_subst_worker, args=(it, _GEN), name=f"{PLUGIN_NAME}-remplacements", daemon=True,
    ).start()


def _star_of(item: dict[str, Any]) -> str:
    """Classe de l'etoile principale d'un resultat de recherche Spansh ("" si inconnue)."""
    for b in item.get("bodies") or []:
        if b.get("is_main_star"):
            sub = str(b.get("subtype") or "")
            if sub.startswith("Neutron"):
                return "N"
            head = sub.split(" ", 1)[0]
            return head if len(head) == 1 else head[:2]
    return ""


def _classify(item: dict[str, Any]) -> str:
    bodies = item.get("bodies") or []
    total = item.get("body_count")
    if not bodies:
        return "undisc?"  # aucun corps connu de Spansh : probablement jamais scanne
    if isinstance(total, int) and len(bodies) < total:
        return "partial"
    return "known"


def _search(session, center, radius: float) -> list[dict[str, Any]]:
    key = (round(center[0], 1), round(center[1], 1), round(center[2], 1), round(radius, 1))
    hit = _SEARCH_CACHE.get(key)
    if hit and time.time() - hit[0] < 600:
        return hit[1]
    out = _search_net(session, center, radius)
    if len(_SEARCH_CACHE) > 200:
        _SEARCH_CACHE.clear()
    _SEARCH_CACHE[key] = (time.time(), out)
    return out


def _search_net(session, center, radius: float) -> list[dict[str, Any]]:
    payload = {
        "filters": {"distance": {"min": "0", "max": str(round(radius, 2))}},
        # valeur estimee croissante : les systemes sans corps connu (valeur 0) puis les
        # moins bien connus viennent en premier
        "sort": [{"estimated_scan_value": {"direction": "asc"}}],
        "size": SEARCH_SIZE, "page": 0,
        "reference_coords": {"x": center[0], "y": center[1], "z": center[2]},
    }
    resp = session.post(SPANSH_SEARCH_URL, json=payload, timeout=30)
    resp.raise_for_status()
    return _search_nodes((resp.json() or {}).get("results") or [])


def _scoop_search(session, center, radius: float) -> list[dict[str, Any]]:
    """1.2.7 (panne evitee de justesse par l'auteur, Thaileia, 2026-12-15) : etoiles
    ravitaillables pour un plein. La recherche habituelle est triee par valeur estimee
    croissante : dans une zone dense, sa page ne contient que des naines brunes peu connues et
    les etoiles M ou K connues (a 7-13 al) n'y figuraient pas. Ici : une petite requete triee
    par distance, seulement quand un plein est necessaire, gardee 10 min."""
    key = (round(center[0], 1), round(center[1], 1), round(center[2], 1), round(radius, 1))
    hit = _SCOOP_CACHE.get(key)
    if hit and time.time() - hit[0] < 600:
        return hit[1]
    payload = {
        "filters": {"distance": {"min": "0", "max": str(round(radius, 2))}},
        "sort": [{"distance": {"direction": "asc"}}],
        "size": SCOOP_SEARCH_SIZE, "page": 0,
        "reference_coords": {"x": center[0], "y": center[1], "z": center[2]},
    }
    resp = session.post(SPANSH_SEARCH_URL, json=payload, timeout=30)
    resp.raise_for_status()
    out = [n for n in _search_nodes((resp.json() or {}).get("results") or []) if n["scoop"]]
    if len(_SCOOP_CACHE) > 100:
        _SCOOP_CACHE.clear()
    _SCOOP_CACHE[key] = (time.time(), out)
    return out


_HINT_DONE = ""  # systeme ou l'etoile ravitaillable la plus proche a deja ete cherchee


def _scoop_hint(blocked: str, left: float | None, redirect: bool = False) -> None:
    """1.2.7 (cas de l'auteur, Thaileia WQ-H a23-6, 2026-12-15) : le saut auto refuse une etape
    non ravitaillable faute de carburant ; on cherche (une fois par systeme, en arriere-plan)
    l'etoile ravitaillable la plus proche a portee du carburant actuel, et on la nomme.
    redirect (1.2.25) : le saut auto la vise aussitot (sinon, l'etape bloquee reste visee)."""
    global _HINT_DONE
    here, pos, m, fuel = S.current or "", S.pos, S.fsd_model, S.fuel_level
    if not here or not pos or not m or fuel is None or (_HINT_DONE == here and not redirect):
        return
    _HINT_DONE = here

    def work() -> None:
        from .net import _new_session
        try:
            rng = full_range(m, fuel, S.cargo or 0)
            # portee d'un saut avec le carburant restant (moins qu'un saut complet possible)
            reach = rng if fuel >= m["maxfuel"] else rng * (max(fuel, 0.0) / m["maxfuel"]) ** (1 / m["power"])
            reach = min(reach * 0.97, rng)
            if reach < 1:
                return
            stars = [c for c in _scoop_search(_new_session(), pos, reach)
                     if c["name"].lower() != here.lower() and math.dist(pos, c["xyz"]) <= reach]
            if S.current != here:
                return
            if not stars:
                logger.warning(f"Saut auto : aucune etoile ravitaillable connue a {reach:.0f} al de {here}")
                if redirect and S.autojump_armed and S.current == here and S.itin:
                    # 1.2.25 : rien a portee : l'etape reste visee (comme avant), alerte affichee
                    from . import autotarget
                    nxt = next((j for j in S.itin["jumps"] if j["name"] == blocked), None)
                    autotarget.request(blocked, (nxt or {}).get("xyz"), 0.5, 60)
                return
            best = min(stars, key=lambda c: math.dist(pos, c["xyz"]))
            d = math.dist(pos, best["xyz"])
            logger.info(f"Saut auto : etoile ravitaillable la plus proche de {here} : {best['name']} "
                        f"({best.get('star')}, {d:.1f} al)")
            S.toast = (_L('FUEL: {v1} is not scoopable, you would arrive with {v2} t. Nearest scoopable star: {v3} (class {v4}, {v5} ly).').format(
                v1=blocked, v2='?' if left is None else f'{left:.1f}', v3=best["name"],
                v4=best.get("star") or "?", v5=f"{d:.1f}"), time.time() + 60)
            if redirect and S.autojump_armed and S.current == here:
                # 1.2.25 : le saut auto vise l'etoile ravitaillable (detour pour ecoper)
                from . import autotarget
                logger.info(f"Saut auto : {blocked} remplacee par {best['name']} pour ecoper")
                S.toast = (_L('FUEL: auto jump targets {v1} (scoopable, {v2} ly) to refuel before {v3}.').format(
                    v1=best["name"], v2=f"{d:.1f}".replace(".", dsep()), v3=blocked), time.time() + 30)
                autotarget.request(best["name"], best.get("xyz"), 0.5, 60)
            if S.itin:
                S.itin["msg"] = _L('nearest scoopable star: {v1} ({v2} ly)').format(v1=best["name"], v2=f"{d:.1f}")
            warn = S.fuel_warn
            # 1.2.18 (demande de l'auteur) : le morceau ajoute n'a pas de verbe (avant « ÉCOPE ICI
            # ... → écope à Y » : deux fois le meme mot) ; rien d'ajoute quand l'alerte dit deja
            # de faire le plein ici
            here_txt = _L('Scoop here before jumping.').rstrip(".").lower()
            if warn[0] == here and warn[1] and "→" not in warn[1] and here_txt not in warn[1].lower():
                set_fuel_warn(warn[1] + " → " + _L('nearest scoopable star: {v1} ({v2} ly)').format(v1=best["name"], v2=f"{d:.1f}"))
            _notify()
        except Exception as ex:
            logger.debug("Etoile ravitaillable la plus proche introuvable", exc_info=ex)

    threading.Thread(target=work, name=f"{PLUGIN_NAME}-plein", daemon=True).start()


_ROUTE_CHECKED = ""  # derniere route du jeu controlee (depart, arrivee, nombre de sauts)


def simulate_game_route(
    m: dict[str, Any], route: list[dict[str, Any]], fuel: float, cargo: float,
    boosted_start: bool, final_ok: bool,
) -> dict[str, Any]:
    """1.2.13 : simule le carburant saut par saut sur la route tracee par le jeu (NavRoute).

    Plein suppose a chaque etoile ravitaillable (KGBFOAM, StarClass du jeu). Saut booste
    seulement au depart si le FSD y est surcharge, ou depuis une etoile a neutrons quand le saut
    depasse la portee normale (le jeu a trace la route en comptant sur elle). Danger : arriver
    sur une etoile non ravitaillable avec moins d'un saut complet de carburant (regle 1.1.42),
    ou tomber en panne. final_ok : la derniere etoile est la destination finale (pas de saut
    apres). Renvoie {"ok", "at", "left", "index", "jumps", "end"}."""
    f = min(fuel, m["tank"])
    pts = []
    for r in route:
        pos = r.get("StarPos")
        if not isinstance(pos, (list, tuple)) or len(pos) != 3:
            return {"ok": True, "at": "", "left": None, "index": -1, "jumps": 0, "end": None,
                    "why": "position manquante"}
        cls = str(r.get("StarClass") or "")
        pts.append((str(r.get("StarSystem") or ""), tuple(pos), cls in SCOOPABLE, cls == "N"))
    normal = full_range(m, m["tank"], cargo)
    for i in range(1, len(pts)):
        name, pos, scoop, _neutron = pts[i]
        d = math.dist(pts[i - 1][1], pos)
        boosted = (i == 1 and boosted_start) or (pts[i - 1][3] and d > normal + 1e-6)
        use = hop_fuel(m, d, f, cargo, boosted)
        if use is None:
            return {"ok": True, "at": name, "left": None, "index": i, "jumps": len(pts) - 1,
                    "end": f, "why": f"saut de {d:.1f} al hors de portee (non evalue)"}
        left = f - use
        if left < 0 or (not scoop and left < m["maxfuel"] and not (final_ok and i == len(pts) - 1)):
            return {"ok": False, "at": name, "left": left, "index": i, "jumps": len(pts) - 1,
                    "end": left}
        f = m["tank"] if scoop else left
    return {"ok": True, "at": "", "left": None, "index": -1, "jumps": len(pts) - 1, "end": f}


def check_game_route(route: list[dict[str, Any]]) -> None:
    """1.2.13 (choix de l'auteur) : controle carburant sur la route reellement tracee par le jeu
    (NavRoute), y compris celle ecrite pendant le ciblage auto. Alerte seulement : toast,
    message de l'itineraire et etoile ravitaillable la plus proche."""
    global _ROUTE_CHECKED
    m, fuel = S.fsd_model, S.fuel_level
    if not m or fuel is None or len(route) < 2:
        return
    start = str(route[0].get("StarSystem") or "")
    if S.current and start.lower() != S.current.lower():
        return
    last = str(route[-1].get("StarSystem") or "")
    key = f"{start}|{last}|{len(route)}"
    it = S.itin
    dest = str(((it or {}).get("dest") or {}).get("name") or "")
    res = simulate_game_route(m, route, fuel, S.cargo or 0, _boosted_here(start),
                              bool(dest) and dest.lower() == last.lower())
    if res["ok"]:
        S.game_route_ok = ((S.current or "").lower(), last.lower())  # 1.2.22 : voir card_fuel_alert
        if getattr(S, "fuel_warn", ("", ""))[0] == (S.current or ""):
            S.fuel_warn = ("", "")  # 1.2.15 : nouvelle route du jeu suffisante
        if key != _ROUTE_CHECKED:
            extra = f", {res['why']} a {res['at']}" if res.get("why") else ""
            end = "?" if res["end"] is None else f"{res['end']:.1f} t"
            logger.info(f"Route du jeu vers {last} ({res['jumps']} sauts) : carburant OK "
                        f"(depart {fuel:.1f} t, fin {end}{extra})")
        _ROUTE_CHECKED = key
        return
    S.game_route_ok = ("", "")
    if _ROUTE_CHECKED == key + "!":
        return
    _ROUTE_CHECKED = key + "!"
    at, left = res["at"], res["left"]
    start_scoop = str(route[0].get("StarClass") or "") in SCOOPABLE
    logger.warning(f"Route du jeu vers {last} ({res['jumps']} sauts) : carburant insuffisant, "
                   f"{at} (saut {res['index']}, non ravitaillable) atteinte avec {left:.1f} t "
                   f"(depart {fuel:.1f} t{', etoile ravitaillable ici' if start_scoop else ''})")
    if left < 0:
        toast = _L('FUEL: on the route plotted by the game, you would run out of fuel before {v1}.').format(v1=at)
    else:
        toast = _L('FUEL: the route plotted by the game reaches {v1} (not scoopable) with {v2} t.').format(
            v1=at, v2=f"{left:.1f}")
    if start_scoop:
        toast += " " + _L('Scoop here before jumping.')
    if it is not None:
        it["msg"] = _L('plotted route: {v1} reached with {v2} t (not scoopable)').format(
            v1=at, v2=f"{max(left, 0.0):.1f}")
    set_fuel_warn(_L('SCOOP HERE before jumping: {v1} reached with {v2} t').format(v1=at, v2=f"{max(left, 0.0):.1f}".replace(".", dsep()))
                  if start_scoop else
                  _L('SCOOP BEFORE JUMPING: {v1} reached with {v2} t (not scoopable)').format(v1=at, v2=f"{max(left, 0.0):.1f}".replace(".", dsep())))
    S.toast = (toast, time.time() + 30)
    _notify()
    if not start_scoop:
        _scoop_hint(at, left)


def _search_nodes(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Resultats de recherche Spansh -> candidats (nom, position, etat, etoile)."""
    out = []
    for item in items:
        if not item.get("name") or item.get("x") is None:
            continue
        star = _star_of(item)
        kind = _classify(item)
        xyz = [item["x"], item["y"], item["z"]]
        node = {
            "name": item["name"], "xyz": xyz, "kind": kind, "star": star,
            "scoop": star in SCOOPABLE, "neutron": star == "N",
        }
        if item.get("needs_permit"):
            node["permit"] = True  # 1.2.63 : systeme sous autorisation (Spansh)
        if kind == "undisc?":
            from .chances import chance
            node["chance"] = round(chance(item["name"], xyz), 3)
        out.append(node)
    return out


_EDSM_SEEN: dict[str, bool] = {}   # nom -> visite (coordonnees verrouillees sur EDSM)


def drop_visited(session, cands: list[dict[str, Any]], limit: int = 12) -> list[dict[str, Any]]:
    """Retire des candidats « aucun corps connu » ceux qu'un joueur a deja visites : EDSM a
    alors des coordonnees verrouillees (venues d'un vrai saut). Une seule requete EDSM pour
    tous les noms ; en cas d'echec, les candidats restent tels quels."""
    from .net import _get_json
    todo = [c["name"] for c in cands[:limit] if c.get("kind") == "undisc?" and c["name"] not in _EDSM_SEEN]
    if todo:
        try:
            data = _get_json(session, EDSM_SYSTEMS_URL, {"systemName[]": todo, "showCoordinates": 1}, 20)
            for n in todo:
                _EDSM_SEEN[n] = False
            for item in data if isinstance(data, list) else []:
                if item.get("name"):
                    _EDSM_SEEN[item["name"]] = item.get("coordsLocked") is True
        except Exception as ex:
            logger.debug("Verification EDSM des candidats impossible", exc_info=ex)
    return [c for c in cands if not (c.get("kind") == "undisc?" and _EDSM_SEEN.get(c["name"]))]


def _lens(a: dict[str, Any], b: dict[str, Any], reach: float) -> tuple[list[float], float] | None:
    """Zone ou un systeme est a portee de a et de b : (centre, rayon) ou None."""
    span = _dist(a, b)
    if span >= 2 * reach:
        return None
    return [(x + y) / 2 for x, y in zip(a["xyz"], b["xyz"])], math.sqrt(reach ** 2 - (span / 2) ** 2)


# 1.1.0 (audit du 2026-12-13 sur les journaux de l'auteur) : boxels devines 61 % vierges, systemes
# sans corps connu ~50 %, partiels et connus 0 % ; une etape n'est remplacee que par mieux
_RANK = {"undisc": 0, "boxel": 1, "undisc?": 2, "partial": 3}
_RANK_SCOOP = {**_RANK, "known": 4}   # « que des ravitaillables » : une etoile connue convient
_RANK_ALL = {**_RANK, "known": 4}
BOXEL_PER_JUMP = 2     # boxels devines verifies (requetes) par saut
BOXEL_MASS = "abc"     # au-dela de c (40 al), la position devinee est trop floue pour la portee
_SEARCH_CACHE: dict[tuple, tuple[float, list[dict[str, Any]]]] = {}
_BOXEL_STATE: dict[str, str] = {}   # nom devine -> "known" / "unknown" (verifie une fois)


def _min_fuel(m: dict[str, Any], jumps: list[dict[str, Any]], start: int, fuel: float,
              cargo: float, neutron: bool) -> float | None:
    """Carburant le plus bas a l'arrivee d'un saut, de start a la fin (None : infaisable)."""
    trial = [dict(j) for j in jumps]
    ok, _bad = simulate(m, trial, start, fuel, cargo, neutron)
    if not ok:
        return None
    vals = [j["fuel"] for j in trial[start + 1:] if isinstance(j.get("fuel"), (int, float))]
    return min(vals) if vals else fuel


def _fuel_profile(m: dict[str, Any], jumps: list[dict[str, Any]], start: int, fuel: float,
                  cargo: float, neutron: bool) -> tuple[int, float | None]:
    """1.1.42 : (etapes impossibles a atteindre, carburant le plus bas avant la panne)."""
    trial = [dict(j) for j in jumps]
    ok, bad = simulate(m, trial, start, fuel, cargo, neutron)
    last = len(trial) - 1 if ok else (bad if bad is not None else start)
    vals = [j["fuel"] for j in trial[start + 1:last + 1] if isinstance(j.get("fuel"), (int, float))]
    return (0 if ok else len(trial) - 1 - last), (min(vals) if vals else fuel)


def _pick(
    session, a: dict[str, Any], b: dict[str, Any], reach: float, jumps: list[dict[str, Any]],
    skip: set[str], scoop_only: bool, need_scoop: bool = False, orig_kind: str | None = None,
    boxels: bool = True, refuel: bool = False,
) -> list[dict[str, Any]]:
    """Candidats (non decouverts puis partiels) a portee de a et de b, du meilleur au moins bon.
    scoop_only (option « que des ravitaillables ») : seulement des etoiles ravitaillables, et une
    etoile connue convient aussi (pour remplacer une etape non ravitaillable du trajet Spansh).
    need_scoop : l'etape remplacee etait ravitaillable, le remplacant doit l'etre aussi.
    orig_kind (1.1.0) : etat de l'etape remplacee ; seuls les candidats strictement meilleurs
    sont gardes (avant, une etape vierge pouvait etre remplacee par un partiel ou un connu)."""
    rank = _RANK_SCOOP if scoop_only else _RANK
    scoop_only = scoop_only or need_scoop
    zone = _lens(a, b, reach)
    if not zone or zone[1] < 2.0:
        return []
    names = {j["name"].lower() for j in jumps}
    limit = _RANK_ALL.get(orig_kind, 99) if orig_kind else 99
    found = _search(session, zone[0], zone[1])
    if refuel:
        # 1.2.7 : plein necessaire : aussi les etoiles ravitaillables les plus proches
        have = {c["name"].lower() for c in found}
        found = found + [c for c in _scoop_search(session, zone[0], zone[1])
                         if c["name"].lower() not in have]
    cands = [
        c for c in found
        if c["kind"] in rank and _RANK_ALL[c["kind"]] < limit and c["name"].lower() not in names
        and (c["kind"] == "known" or c["name"].lower() not in skip)
        and (c["scoop"] or not scoop_only)
        and math.dist(a["xyz"], c["xyz"]) <= reach and math.dist(c["xyz"], b["xyz"]) <= reach
    ]
    # sans corps connu mais chance trop faible (pres de la bulle) : un detour pour rien
    floor = max(0, min(90, _setting_int(K_CHANCE_MIN, 5))) / 100
    cands = [c for c in cands if c["kind"] != "undisc?" or c.get("chance", 1) >= floor]
    # boxels : etoile inconnue, donc comptes NON ravitaillables dans la simulation du carburant
    # (_safe_trial) ; ils restent permis avec « ravitaillables » tant que la reserve tient
    if boxels and limit > _RANK_ALL["boxel"]:
        # pas de seuil de chance : le modele vaut pour les systemes sans corps connu ; un nom
        # absent de toutes les bases est vierge bien plus souvent (61 % mesure, 44 % < 3000 al)
        cands += _boxel_cands(session, found, a, b, reach, names, skip)
    cands.sort(key=lambda c: (rank[c["kind"]], -c.get("chance", 0),
                              math.dist(a["xyz"], c["xyz"]) + math.dist(c["xyz"], b["xyz"])))
    return drop_visited(session, cands, TRY_PER_JUMP)[:TRY_PER_JUMP]


def _boxel_cands(session, found: list[dict[str, Any]], a: dict[str, Any], b: dict[str, Any],
                 reach: float, names: set[str], skip: set[str]) -> list[dict[str, Any]]:
    """1.1.0 : boxels devines (noms absents des bases) a portee de a et de b, deduits des
    systemes connus de la zone. Position exacte du cube d'apres le nom ; la marge (demi-
    diagonale du cube) garantit la portee ou que soit l'etoile dans le boxel. Les numeros
    intermediaires (existence quasi certaine) passent avant le numero suivant."""
    from .constants import BOXEL_RE
    from .secteurs import xyz_of_name
    from .verify import _check_boxel_known
    groups: dict[str, dict[str, Any]] = {}
    for c in found:
        m = BOXEL_RE.match(c["name"])
        if not m or m.group(3) not in BOXEL_MASS:
            continue
        # 1.2.37 (cas de l'auteur, 2026-12-21 04:40 heure de Paris) : « Pha Aeb OA-Z b0 » = N1 omis
        # (0) et numero 0 : le suivant est « b1 », pas « b0-1 » (nom inexistant, 70 s perdues)
        has_n2 = m.group(5) is not None
        if not has_n2 and not m.group(4):
            continue
        prefix = c["name"][:m.start(5)] if has_n2 else c["name"][:m.start(4)]
        g = groups.setdefault(prefix, {"mc": m.group(3), "ns": set()})
        g["ns"].add(int(m.group(5)) if has_n2 else int(m.group(4)))
    dead = {n.lower() for n in list(S.dead)}
    wanted: list[tuple[int, float, str, tuple[float, float, float], float]] = []
    for prefix, g in groups.items():
        size = 10.0 * 2 ** (ord(g["mc"]) - ord("a"))
        margin = size * 0.87
        top = max(g["ns"])
        nums = [(k, 0) for k in range(top) if k not in g["ns"]][:3] + [(top + 1, 1)]
        for k, later in nums:
            name = f"{prefix}{k}"
            low = name.lower()
            if low in names or low in skip or low in dead or name in S.known \
                    or _BOXEL_STATE.get(name) == "known":
                continue
            xyz = xyz_of_name(name)
            if not xyz:
                continue
            da, db = math.dist(a["xyz"], xyz), math.dist(xyz, b["xyz"])
            if da + margin > reach or db + margin > reach:
                continue
            wanted.append((later, da + db, name, xyz, size))
    wanted.sort(key=lambda w: (w[0], w[1]))
    out: list[dict[str, Any]] = []
    checks = 0
    for later, _d, name, xyz, size in wanted:
        state = _BOXEL_STATE.get(name)
        if state is None:
            if checks >= BOXEL_PER_JUMP:
                break
            checks += 1
            try:
                state = _check_boxel_known(session, name)
            except Exception as ex:
                logger.debug(f"Boxel devine {name} non verifie", exc_info=ex)
                continue
            _BOXEL_STATE[name] = state
            if state == "known":
                with S.lock:
                    S.known.add(name)
        if state != "unknown":
            continue
        out.append({
            "name": name, "xyz": list(xyz), "kind": "boxel", "star": "", "scoop": False,
            "neutron": False, "edge": size, "guess": "next" if later else "gap",
        })
    return out


def _classify_step(session, node: dict[str, Any], a: dict[str, Any], b: dict[str, Any],
                   reach: float) -> str:
    """1.1.0 : etat reel d'une etape du trajet Spansh (avant, toute etape etait « connue »,
    et un systeme vierge du trajet pouvait etre remplace par un partiel)."""
    if node.get("checked") or node.get("kind") in ("undisc", "boxel") or node.get("orig"):
        return node.get("kind") or "known"
    low = node["name"].lower()
    zone = _lens(a, b, reach)
    pool = _search(session, zone[0], zone[1]) if zone and zone[1] >= 2.0 else []
    item = next((c for c in pool if c["name"].lower() == low), None)
    if item is None:
        payload = {"filters": {"name": {"value": node["name"]}}, "size": 5}
        resp = session.post(SPANSH_SEARCH_URL, json=payload, timeout=30)
        resp.raise_for_status()
        rows = [r for r in (resp.json() or {}).get("results") or []
                if str(r.get("name") or "").lower() == low]
        kind = _classify(rows[0]) if rows else "undisc?"
        chance_ = None
        if kind == "undisc?":
            from .chances import chance
            chance_ = round(chance(node["name"], node["xyz"]), 3)
    else:
        kind, chance_ = item["kind"], item.get("chance")
    if kind == "undisc?":
        kept = drop_visited(session, [{"name": node["name"], "kind": kind}])
        if not kept:
            kind = "known"  # coordonnees verrouillees sur EDSM : un joueur y est deja passe
    node["kind"] = kind
    node["checked"] = True
    if kind == "undisc?" and chance_ is not None:
        node["chance"] = chance_
    return kind


def _subst_worker(it: dict[str, Any], gen: int) -> None:
    from .net import _RateLimited, _new_session
    try:
        session = _new_session()
        m = S.fsd_model
        opts = it["options"]
        neutron = bool(opts.get("neutrons"))
        scoop_only = bool(_setting_int(K_ROUTE_SCOOPONLY, 0))
        ahead = max(3, min(60, _setting_int(K_ROUTE_AHEAD, 15)))
        pct = max(0, min(100, _setting_int(K_ROUTE_EXTRA, 20)))
        jumps = it["jumps"]
        cargo = S.cargo or 0
        reach = full_range(m, m["tank"], cargo)
        base = it.get("base_jumps") or (len(jumps) - 1)
        budget = int(base * pct / 100)
        spacing = max(2, round(100 / pct)) if pct else 0
        skip = {n.lower() for n in (S.visited | S.my_discovered)}
        i = it.get("index", 0) + 1
        floor_fuel = None
        last_insert = max([k for k, j in enumerate(jumps) if j.get("inserted")] or [-99])
        while i < len(jumps) and i <= it.get("index", 0) + ahead:
            if gen != _GEN or S.stop.is_set():
                return
            node = jumps[i]
            if node.get("seen"):
                i += 1
                continue
            # 1.1.33 (cas de l'auteur 2026-12-15, naines brunes T/L gardees) : l'etape n'est marquee
            # « vue » qu'une fois traitee ; avant, une pause EDSM en cours de recherche la
            # marquait pour toujours et elle n'etait plus jamais remplacee
            start = it.get("index", 0)
            fuel = S.fuel_level if S.fuel_level is not None else m["tank"]
            # reserve : jamais moins d'un saut complet a l'arrivee (ou pas pire que le trajet
            # Spansh s'il descend deja plus bas) ; avant, un remplacement pouvait finir a 2 t
            if floor_fuel is None:  # fixe une fois : sinon chaque remplacement baisserait le seuil
                base_min = _min_fuel(m, jumps, start, fuel, cargo, neutron)
                floor_fuel = min(m["maxfuel"], base_min) if base_min is not None else 0.0

            def _safe_trial(trial: list[dict[str, Any]]) -> bool:
                # 1.1.42 (panne de l'auteur, Flyooe Hypue) : sur un trajet deja infaisable (carburant
                # insuffisant plus loin), tout essai etait refuse, meme celui qui ajoutait un
                # plein. On compare maintenant le nombre d'etapes impossibles a atteindre.
                rem_t, low_t = _fuel_profile(m, trial, start, fuel, cargo, neutron)
                rem_c, _low_c = _fuel_profile(m, jumps, start, fuel, cargo, neutron)
                if rem_t > rem_c:
                    return False
                if rem_t == rem_c and (low_t is None or low_t + 1e-6 < floor_fuel):
                    return False
                simulate(m, trial, start, fuel, cargo, neutron)
                return True

            it["msg"] = _L('looking for systems to discover: jump {i}/{v2}').format(i=i, v2=len(jumps) - 1)
            _notify()
            done = False
            # 0) securite carburant (auteur) : meme case « ravitaillables » decochee, une etape non
            #    ravitaillable a laquelle on arriverait avec moins de 2 sauts complets de carburant
            #    est remplacee par une etoile ravitaillable a portee (connue ou non)
            if not scoop_only and not node.get("scoop") and i < len(jumps) - 1 \
                    and not (neutron and node.get("neutron")):
                cur = [dict(j) for j in jumps]
                simulate(m, cur, start, fuel, cargo, neutron)
                low = cur[i].get("fuel")
                if isinstance(low, (int, float)) and low < 2 * m["maxfuel"]:
                    r_prev = reach * (m["mult"] if _boosts(neutron, jumps[i - 1]) else 1)
                    for c in _pick(session, jumps[i - 1], jumps[i + 1], min(r_prev, reach), jumps, skip,
                                   True, boxels=False, refuel=True):
                        trial = [dict(j) for j in jumps]
                        trial[i] = dict(c, refuel=False, fuel=None, orig=node["name"], seen=True,
                                        reserve=True)
                        if _safe_trial(trial):
                            jumps[:] = trial
                            node = jumps[i]
                            done = True
                            logger.info(f"Itineraire : {c['name']} (ravitaillable) au lieu de "
                                        f"{trial[i]['orig']}, arrivee prevue a {low:.1f} t")
                            break
            # 1) remplacement sans saut en plus (rare : sauts proches de la portee maximale)
            if i < len(jumps) - 1 and not node.get("orig") and not (neutron and node.get("neutron")):
                r_prev = reach * (m["mult"] if _boosts(neutron, jumps[i - 1]) else 1)
                r_step = min(r_prev, reach)
                try:
                    kind = _classify_step(session, node, jumps[i - 1], jumps[i + 1], r_step)
                except _RateLimited:
                    raise
                except Exception as ex:
                    logger.debug(f"Etape {node['name']} non classee", exc_info=ex)
                    kind = "known"
                # « ravitaillables » : une etape non ravitaillable peut prendre n'importe quelle
                # etoile ravitaillable (0.54.6) ; sinon, seulement mieux qu'elle (1.1.0)
                orig_kind = None if (scoop_only and not node.get("scoop")) else kind
                orig_node = {k: node[k] for k in ("name", "xyz", "star", "scoop", "neutron", "kind",
                                                  "chance", "checked") if k in node}
                for c in _pick(session, jumps[i - 1], jumps[i + 1], r_step, jumps, skip,
                               scoop_only, need_scoop=bool(node.get("scoop")), orig_kind=orig_kind):
                    trial = [dict(j) for j in jumps]
                    trial[i] = dict(c, refuel=False, fuel=None, orig=node["name"], seen=True,
                                    orig_node=orig_node)
                    if _safe_trial(trial):
                        jumps[:] = trial
                        done = True
                        break
            # 1b) 1.1.42 (panne de l'auteur, 2026-12-15) : etape non ravitaillable atteinte avec moins
            #     de 2 sauts de carburant (ou pas atteinte du tout) et aucun remplacement trouve :
            #     un saut de plus vers une etoile ravitaillable connue, hors budget des detours.
            #     Avant, seuls des systemes a decouvrir pouvaient etre ajoutes, et la recherche
            #     n'acceptait que des etoiles a portee des DEUX etapes voisines.
            if not done and not jumps[i].get("scoop") and i < len(jumps) - 1 \
                    and not (neutron and jumps[i].get("neutron")):
                cur = [dict(j) for j in jumps]
                ok_c, bad_c = simulate(m, cur, start, fuel, cargo, neutron)
                low_i = cur[i].get("fuel") if (ok_c or (bad_c is not None and bad_c >= i)) else None
                if low_i is None or low_i < 2 * m["maxfuel"]:
                    r_prev = reach * (m["mult"] if _boosts(neutron, jumps[i - 1]) else 1)
                    for c in _pick(session, jumps[i - 1], jumps[i], min(r_prev, reach), jumps,
                                   skip, True, boxels=False, refuel=True):
                        trial = [dict(j) for j in jumps]
                        trial.insert(i, dict(c, refuel=False, fuel=None, orig="", inserted=True,
                                             seen=True, skip_to=jumps[i]["name"], refuel_stop=True))
                        if _safe_trial(trial):
                            jumps[:] = trial
                            done = True
                            logger.info(f"Itineraire : plein ajoute a {c['name']} avant "
                                        f"{trial[i + 1]['name']} (arrivee prevue a "
                                        f"{'?' if low_i is None else f'{low_i:.1f}'} t)")
                            i += 1  # l'etape d'origine est maintenant en i + 1
                            break
                    else:
                        logger.warning(f"Itineraire : carburant trop bas vers {jumps[i]['name']} "
                                       "et aucune etoile ravitaillable trouvee pour un plein")
            # 2) detour d'un saut (budget en %), reparti le long du trajet
            inserted = sum(1 for j in jumps if j.get("inserted"))
            if not done and pct and inserted < budget and i - last_insert >= spacing \
                    and not (neutron and jumps[i - 1].get("neutron")):
                # 1.1.0 : un saut de plus seulement pour un systeme a decouvrir (jamais un connu)
                for c in _pick(session, jumps[i - 1], node, reach, jumps, skip, scoop_only,
                               orig_kind="known"):
                    trial = [dict(j) for j in jumps]
                    trial.insert(i, dict(c, refuel=False, fuel=None, orig="", inserted=True, seen=True,
                                         skip_to=node["name"]))
                    if _safe_trial(trial):
                        jumps[:] = trial
                        last_insert = i
                        i += 1  # le systeme d'origine est maintenant en i + 1
                        break
            jumps[i]["seen"] = True
            if scoop_only and not jumps[i].get("scoop") and i < len(jumps) - 1 \
                    and not jumps[i].get("orig") and not jumps[i].get("neutron"):
                logger.info(f"Itineraire : {jumps[i]['name']} non ravitaillable gardée "
                            "(aucune étoile ravitaillable à portée des deux étapes voisines)")
            i += 1
            save(it)
            _notify()
            # 1.2.57 (cas de l'auteur, 2026-12-21 17:47-17:49) : la nouvelle visee de la 1.2.53 apres un
            # remplacement partait pendant le saut, depuis un ancien itineraire deja remplace, et
            # visait des etapes deja passees. Retiree : l'arrivee dans l'etape d'origine est
            # reconnue par on_system, cela suffit.
        it["msg"] = ""
    except _RateLimited as ex:
        it["msg"] = _L('search paused: {ex}').format(ex=ex)
    except Exception as ex:
        logger.debug("Remplacements impossibles", exc_info=ex)
        it["msg"] = _L('search impossible: {v1}').format(v1=str(ex)[:60])
    finally:
        it["busy"] = False
        if gen == _GEN:
            save(it)
        _notify()


# ----------------------------------------------------------------- Affichage
_KIND_LABEL = {
    "undisc": _L('undiscovered'), "undisc?": _L('no known body (undiscovered?)'),
    "partial": _L('partially discovered'), "known": _L('already known'),
    "boxel": _L('guessed boxel, unknown to the databases'),
}


def exam_on() -> bool:
    """1.1.37 : l'itineraire est examine etape par etape (remplacements actifs, trajet Spansh)."""
    it = S.itin
    return bool(it) and it.get("source") == "spansh" and bool(_setting_int(K_ROUTE_SUBST, 1))


def exam_state() -> tuple[bool, int, int] | None:
    """1.1.37 (choix de l'auteur) : (prochaine etape examinee, etapes examinees, total) ou None."""
    if not exam_on():
        return None
    it = S.itin
    jumps = it["jumps"]
    idx = it.get("index", 0)
    if idx + 1 >= len(jumps):
        return None
    done = sum(1 for j in jumps[1:] if _examined(j))
    return _examined(jumps[idx + 1]), done, len(jumps) - 1


def _examined(node: dict[str, Any]) -> bool:
    return bool(node.get("seen") or node.get("orig") or node.get("inserted"))


def _label(node: dict[str, Any]) -> str:
    if node.get("voyage"):
        n = node.get("jumps") or 0
        where = (_L('sector {v1} · {v2} known systems').format(v1=node['sector'], v2=node.get('known', 0))
                 if node.get("sector") else _L('back to start'))
        return where + (_L(' | ≈{n} jumps: game route').format(n=n) if n else _L(' | game route'))
    if node.get("waypoint"):
        # autoroute : etape de plusieurs sauts (ou un saut booste) jusqu'a une etoile a neutrons
        n = node.get("jumps") or 1
        if node.get("boost"):
            # 1.2.17 : phrase courte ; FSD deja surcharge ici -> coche
            if S.current and getattr(S, "boosted_in", "") == S.current:
                parts = [_L('1 BOOSTED jump: FSD supercharged ✓')]
            else:
                parts = [_L('1 BOOSTED jump: scoop the cone first')]
        elif n > 1:
            parts = [_L('{n} jumps: plot the route to it in the galaxy map').format(n=n)]
        else:
            parts = [_L('1 jump')]
        if node.get("neutron"):
            parts.append(_L('then scoop its cone (x4)'))
        return " | ".join(parts)
    parts = [_KIND_LABEL.get(node.get("kind"), _L('already known'))]
    if node.get("kind") in (None, "known") and not _examined(node) and exam_on():
        parts[0] = _L('not examined yet')  # 1.1.37 : « connu » n'est qu'une valeur d'attente
    if node.get("kind") == "undisc?" and isinstance(node.get("chance"), (int, float)):
        from .chances import pct_text
        parts[0] = _L('undiscovered {v1}').format(v1=pct_text(node['chance']))
    if node.get("orig"):
        if node.get("kind") == "boxel":
            parts.append(_L('instead of {v1} (targeted if not found)').format(v1=node['orig']))
        else:
            parts.append(_L('instead of {v1}').format(v1=node['orig']))
    if node.get("inserted"):
        parts.append(_L('detour +1 jump') + (_L(' (skipped if not found)') if node.get("kind") == "boxel" else ""))
    if node.get("neutron"):
        parts.append("neutron")
    if node.get("jumps", 0) > 1:
        parts.append(_L("{n} jumps").format(n=node['jumps']))
    if node.get("refuel"):
        to = node.get("refuel_to")
        parts.append(_L('REFUEL HERE up to {to:.0f} t').format(to=to) if isinstance(to, (int, float)) else _L('REFUEL HERE'))
    if isinstance(node.get("fuel"), (int, float)):
        parts.append(_L('{v1:.0f} t on arrival').format(v1=node['fuel']))
    return " | ".join(parts)


def plan() -> dict[str, Any] | None:
    """Itineraire courant au format des etapes de route.py (un saut par etape)."""
    it = S.itin
    if not it:
        return None
    jumps = it["jumps"]
    idx = min(it.get("index", 0), len(jumps) - 1)
    upcoming = jumps[idx + 1:]
    if not upcoming:
        return None
    neutron = bool(it["options"].get("neutrons"))
    prev = jumps[idx]
    stops, legs, boost = [], [], [_boosts(neutron, prev)]
    auto = it.get("source") == "autoroute"
    m = S.fsd_model
    reach = full_range(m, m["tank"], S.cargo or 0) if (auto and m) else 0.0
    # 1.2.35 (cas de l'auteur, 2026-12-20 18:08-18:12) : etape de 5 sauts vers Pha Aeb AA-A h0, le
    # 1er trajet partait de l'etape atteinte (pas de la position) : « 5 sauts » jusqu'a l'arrivee.
    # Parti de l'etape, le 1er trajet se mesure depuis la position actuelle, sans surcharge.
    moved = bool(S.pos) and (S.current or "").lower() != str(prev.get("name") or "").lower()
    if moved:
        boost[0] = False
    for k, node in enumerate(upcoming):
        leg = math.dist(tuple(S.pos), _xyz(node)) if (moved and k == 0) else _dist(prev, node)
        legs.append(leg)
        if auto:  # itineraires enregistres avant 0.42.2 : etapes reconnues ici
            node = dict(node, waypoint=True,
                        boost=node.get("boost") or (node.get("jumps") == 1 and bool(reach) and leg > reach * 1.02))
        stops.append(dict(
            node, xyz=tuple(node["xyz"]), leg=leg, label=_label(node), score=100,
            undisc=node.get("kind") in ("undisc", "undisc?", "boxel"), est=False, fallback=False,
        ))
        boost.append(_boosts(neutron, node))
        prev = node
    dest = stops.pop()
    pos = S.pos or tuple(jumps[idx]["xyz"])
    return {
        "itin": True, "stops": stops, "dest": it["dest"], "legs": legs, "boost": boost[:len(legs)],
        "direct": math.dist(pos, tuple(it["dest"]["xyz"])), "total": sum(legs),
        "last_leg": dest["leg"], "undiscovered": sum(1 for s in stops if s["undisc"]),
        "partial": sum(1 for s in stops if s.get("kind") == "partial"),
        "dest_label": dest["label"],
    }


def row_kind(st: dict[str, Any]) -> str:
    if st.get("refuel"):
        return "refuel"
    if st.get("kind") in ("undisc", "undisc?", "partial"):
        return st["kind"]
    if st.get("kind") == "boxel":
        return "undisc?"
    if st.get("neutron"):
        return "neutron"
    return ""


def next_refuel() -> tuple[str, int] | None:
    it = S.itin
    if not it:
        return None
    idx = it.get("index", 0)
    for k, node in enumerate(it["jumps"][idx:], 0):
        if node.get("refuel"):
            return node["name"], k
    return None


def _left_jumps(it: dict[str, Any], idx: int) -> int:
    """Sauts restants d'un itineraire a etapes de plusieurs sauts. 1.2.35 : l'etape en cours se
    recompte depuis la position actuelle (avant, son nombre restait fige jusqu'a l'arrivee)."""
    jumps = it["jumps"]
    rest = jumps[idx + 1:]
    left = sum(max(1, j.get("jumps") or 1) for j in rest)
    here = (S.current or "").lower()
    if rest and S.pos and here != str(jumps[idx].get("name") or "").lower() and (rest[0].get("jumps") or 1) > 1:
        try:
            from .scoring import _leg_jumps
            now = _leg_jumps(math.dist(tuple(S.pos), _xyz(rest[0])))
            left -= max(0, (rest[0].get("jumps") or 1) - max(1, now))
        except Exception as ex:
            logger.debug("Sauts restants non recalcules", exc_info=ex)
    return left


def status_text() -> str:
    """Etat court de l'itineraire, une ligne : sauts restants, mode, cible, prochain plein."""
    it = S.itin
    if not it:
        return ""
    idx = it.get("index", 0)
    o = it.get("options") or {}
    if it.get("source") == "voyage":
        left = _left_jumps(it, idx)
        steps = len(it["jumps"]) - 1
        parts = [_L('long voyage, step {v1}/{steps}').format(v1=min(idx + 1, steps), steps=steps), _L('≈{left} jumps').format(left=left)]
    elif it.get("source") == "autoroute":
        left = _left_jumps(it, idx)
        parts = [_L('≈{left} jumps').format(left=left), "neutrons"]
    else:
        left = max(0, len(it["jumps"]) - 1 - idx)
        mode = ("neutrons" if o.get("neutrons") and it.get("source") == "jeu"
                else _L('economical') if o.get("economique") else _L("fast"))
        parts = [_L("{n} jumps").format(n=left), _L('game route ({mode})').format(mode=mode) if it.get("source") == "jeu" else mode]
        if o.get("supercharge") and it.get("source") != "jeu":
            parts.append(_L('supercharged'))
    tgt = target_text()
    if tgt == _L('target OK'):
        parts.append(_L('target ✓'))
    elif tgt:
        parts.append(tgt)
    refuel = next_refuel()
    if refuel:
        name, k = refuel
        parts.append(_L('REFUEL HERE') if k == 0 else _L('refuel: {name} ({k})').format(name=name, k=k))
    if it.get("msg"):
        parts.append(it["msg"])
    return " · ".join(parts)


# ----------------------------------------------------------------- Rejouer un itineraire
def routes_dialog() -> None:
    """Petite fenetre : liste des itineraires enregistres, Rejouer / Oublier l'itineraire actif."""
    import tkinter as tk

    if S.frame is None:
        return
    win = tk.Toplevel(S.frame)
    win.title(_L('FirstFinder - saved routes'))
    win.attributes("-topmost", True)
    routes = saved_routes()
    tk.Label(win, text=fix(_L('{v1} saved route(s), most recent first:').format(v1=len(routes)))).pack(
        anchor="w", padx=8, pady=(8, 2))
    body = tk.Frame(win)
    body.pack(fill="both", expand=True, padx=8)
    box = tk.Listbox(body, width=90, height=min(22, max(12, len(routes))), exportselection=False)
    for r in routes:
        box.insert("end", r["label"])
    if routes:
        box.selection_set(0)
    box.pack(side="left", fill="both", expand=True)
    # 1.2.70 (demande de l'auteur) : l'itineraire selectionne s'affiche sur une carte
    from . import carte_itin, secteurs
    if not secteurs.ready():
        secteurs.load()
    side = tk.Frame(body)
    side.pack(side="left", padx=(8, 0), anchor="n")
    cv = tk.Canvas(side, width=carte_itin.SIZE, height=carte_itin.SIZE, highlightthickness=0, bg="#05080a")
    cv.pack()
    tk.Label(side, text=_L('wheel: zoom · drag: move · double-click: whole route')).pack(anchor="w")
    carte = carte_itin.Interactive(cv)

    def show(_e=None, tries: int = 0) -> None:
        sel = box.curselection()
        jumps: list[dict[str, Any]] = []
        if sel:
            try:
                data = json.loads((_routes_dir() / routes[sel[0]]["file"]).read_text(encoding="utf-8"))
                jumps = data.get("jumps") or []
            except Exception as ex:
                logger.debug("Itineraire illisible pour la carte", exc_info=ex)
        carte.show(jumps)
        if not secteurs.ready() and tries < 20:  # fond des secteurs pas encore charge
            win.after(500, lambda: show(tries=tries + 1))

    box.bind("<<ListboxSelect>>", show)
    win.after(50, show)
    info = tk.Label(win, text="")
    info.pack(anchor="w", padx=8)
    bar = tk.Frame(win)
    bar.pack(anchor="e", padx=8, pady=8)

    def replay() -> None:
        sel = box.curselection()
        if not sel:
            return
        if load(routes[sel[0]]["file"], replay=True):
            info.config(text=_L('Route replayed: follow the overlay (steps) or Ctrl+Shift+n.'))
            win.after(800, win.destroy)
        else:
            info.config(text=_L('Unreadable file.'))

    def forget() -> None:
        clear()
        info.config(text=_L('No active route any more (saved files are kept).'))

    tk.Button(bar, text=_L('Replay'), command=replay).pack(side="left", padx=4)
    tk.Button(bar, text=_L('Stop the active route'), command=forget).pack(side="left", padx=4)
    tk.Button(bar, text=_L('Close'), command=win.destroy).pack(side="left", padx=4)
    box.bind("<Double-Button-1>", lambda _e: replay())
