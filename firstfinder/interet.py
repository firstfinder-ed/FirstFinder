"""Points d'interet du systeme actuel (0.69.0, demande de l'auteur).

A l'arrivee dans un systeme (et pendant les scans), FirstFinder signale ce qui vaut le detour :
  1) signaux du systeme (FSSSignalDiscovered) : phenomenes stellaires notables, signaux non
     humains, emissions de haute qualite, megavaisseaux, installations, postes d'ecoute...
     Les signaux de combat et de detresse (USS) sont ignores (souhait de l'auteur) ;
  2) signaux sur les planetes : Guardian, Thargoid, geologie, sites humains ;
  3) planetes remarquables : mondes rares et terraformables, anneaux, lunes de lunes, orbites
     tres serrees (corps presque colles), rotation rapide, posables avec atmosphere, gravite forte ;
  4) etoiles rares : trou noir, etoile a neutrons, Wolf-Rayet, carbonee, naine blanche, geantes ;
  5) systemes deja connus : les corps fournis par Spansh comptent aussi (sinon, journal seul).

Les corps viennent du dump du systeme actuel (filters : Spansh + scans du journal convertis au
format Spansh). Les signaux du systeme et les lieux deja visites sont relus dans le journal, pour
survivre a une relance d'EDMC en plein systeme. Un point disparait quand on y est alle
(approche de la planete, sortie de supercroisiere, sonde, atterrissage, arrivee sur le signal).
"""
from __future__ import annotations

from .i18n import _L, tt, dsep
from datetime import datetime, timezone
from typing import Any
import json
import threading
import time

from .constants import (
    K_POI, K_POI_ATMO, K_POI_CLOSE, K_POI_FAST, K_POI_GRAV, K_POI_MATS, K_POI_MOON,
    K_POI_PLAN, K_POI_RARE, K_POI_RINGS, K_POI_SND, K_POI_SPANSH, K_POI_STAR, K_POI_SURF,
    K_POI_SYS, POI_DEFAULTS,
)
from .core import S, _setting_int, logger

RARE_SCORE = 80  # ancien seuil du son (avant 1.2.19), garde pour compatibilite
# 1.2.19 (demande de l'auteur) : 4 niveaux qui ne se melangent jamais. Un point d'un niveau
# plus bas ne passe jamais devant un niveau plus haut, quels que soient ses bonus.
#   1 incontournable ★★★ (Guardian, Thargoid, Titan, non humain, phenomene stellaire) : son ;
#   2 rare ★★ (mondes rares et terraformables, etoiles rares) ;
#   3 a voir ★ (megavaisseaux, installations, orbites serrees, anneaux vus du sol...) ;
#   4 si tu passes a cote (sans etoile).
T_MUST, T_RARE, T_SEE, T_PASS = 1, 2, 3, 4
AU_KM = 149_597_870.7
SUN_KM = 695_700.0

_lock = threading.RLock()
_st: dict[str, Any] = {}  # etat du systeme actuel (voir reset)


def _opt(key: str) -> bool:
    return bool(_setting_int(key, POI_DEFAULTS[key]))


# ----------------------------------------------------------------- Etat et journal
def _new_state(system: str, address: Any) -> dict[str, Any]:
    return {
        "system": system, "address": address,
        "signals": {},       # cle -> {label, detail, score, count, until, names}
        "visited": set(),    # noms de corps visites (nom complet)
        "left": set(),       # 1.2.20 : corps visites puis quittes (LeaveBody)
        "sig_visited": set(),  # SignalName (ou USSType) des signaux visites
        "journal": set(),    # noms des corps scannes dans le journal (option Spansh coupee)
        "announced": set(),  # cles deja signalees par le son
        "quiet_until": 0.0,
    }


def reset(system: str, address: Any, quiet: bool = False) -> None:
    """Nouveau systeme actuel : etat vide, puis relecture du journal en arriere-plan."""
    with _lock:
        _st.clear()
        _st.update(_new_state(system, address))
        # relance d'EDMC / chargement de partie : pas de son pour ce qui etait deja la
        _st["quiet_until"] = time.time() + (25.0 if quiet else 0.0)
    if not system or not isinstance(address, int):
        return
    threading.Thread(
        target=_replay, args=(system, address), name="FirstFinder-interet", daemon=True
    ).start()


def _ts(entry: dict[str, Any]) -> float:
    try:
        return datetime.strptime(str(entry.get("timestamp")), "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=timezone.utc).timestamp()
    except (TypeError, ValueError):
        return time.time()


def _replay(system: str, address: int) -> None:
    """Relit les derniers journaux : signaux du systeme et lieux visites depuis l'arrivee."""
    try:
        from .honk import _journal_dir
        folder = _journal_dir()
        if folder is None:
            return
        tmp = _new_state(system, address)
        inside = False
        for path in sorted(folder.glob("Journal.*.log"), key=lambda p: p.stat().st_mtime)[-3:]:
            try:
                with open(path, encoding="utf-8", errors="replace") as fh:
                    for line in fh:
                        try:
                            e = json.loads(line)
                        except ValueError:
                            continue
                        ev = e.get("event")
                        if ev in ("FSDJump", "Location", "CarrierJump"):
                            if e.get("SystemAddress") == address and not inside:
                                tmp["signals"].clear()  # nouvelle visite : signaux frais
                                tmp["sig_visited"].clear()
                            inside = e.get("SystemAddress") == address
                            continue
                        if inside:
                            _apply(tmp, e)
            except OSError:
                continue
        with _lock:
            if _st.get("address") != address:
                return
            for key in ("signals", "visited", "left", "sig_visited", "journal"):
                # le direct (deja recu) prime ; le journal complete
                if isinstance(_st[key], dict):
                    for k, v in tmp[key].items():
                        _st[key].setdefault(k, v)
                else:
                    _st[key] |= tmp[key]
        S.native_dirty = True
        from .core import _notify
        _notify()  # redessine l'overlay (fil Tk)
    except Exception as ex:
        logger.debug("Points d'interet : relecture du journal impossible", exc_info=ex)


# signaux USS ignores : combat, detresse, convois (souhait de l'auteur)
_USS_SKIP = ("distress", "weaponsfire", "aftermath", "convoy", "power", "combat")
_USS = {
    "$uss_type_nonhuman;": (_L('Non-human signal'), 85, False, T_MUST),
    "$uss_type_veryvaluablesalvage;": (_L('High grade emissions'), 60, False, T_SEE),
    "$uss_type_valuablesalvage;": (_L('Encoded emissions'), 30, True, T_PASS),
    "$uss_type_salvage;": (_L('Degraded emissions'), 15, True, T_PASS),
    "$uss_type_missiontarget;": (_L('Mission target'), 50, False, T_PASS),
    "$uss_type_ceremonial;": (_L('Ceremonial comms'), 20, False, T_PASS),
    "$uss_type_tradingbeacon;": (_L('Trade beacon'), 20, False, T_PASS),
}
_SKIP_TYPES = {"fleetcarrier", "navbeacon", "outpost", "stationcoriolis", "stationoneilcylinder",
               "stationoneilorbis", "stationbernalsphere", "stationasteroid", "stationmegaship",
               "stationdodec", "combat", "resourceextraction", "squadroncarrier"}


def _signal(e: dict[str, Any]) -> tuple[str, dict[str, Any]] | None:
    """FSSSignalDiscovered -> (cle, point) ; None si ignore."""
    name = str(e.get("SignalName") or "")
    low = name.lower()
    stype = str(e.get("SignalType") or "").lower()
    loc = str(e.get("SignalName_Localised") or "")
    if e.get("IsStation") or stype in _SKIP_TYPES or "warzone" in low or "$multiplayer_scenario" in low:
        return None
    mats = False
    if e.get("USSType") or stype == "uss" or low.startswith("$uss"):
        uss = str(e.get("USSType") or name).lower()
        if any(k in uss for k in _USS_SKIP):
            return None
        label, score, mats, tier = _USS.get(
            uss, (str(e.get("USSType_Localised") or loc or "Signal"), 20, False, T_PASS))
        key = uss
    elif low.startswith("$fixed_event_life_"):
        label, score, key, tier = _L('Notable stellar phenomenon'), 90, name, T_MUST
        loc = loc if loc and "notable" not in loc.lower() else ""
    elif stype == "titan" or "titan" in low:
        label, score, key, tier = loc or _L('Thargoid Titan'), 95, name, T_MUST
        loc = ""
    elif stype == "megaship" or "megaship" in low:
        label, score, key, tier = _L('Megaship'), 45, name, T_SEE
        # 1.2.25 (cas de l'auteur, MU Cassiopeia, 2026-12-19) : le nom du mégavaisseau
        # (« Generation Ship Artemis ») n'etait pas affiche : SignalName sans _Localised
        if not loc and name and not name.startswith("$"):
            loc = name
    elif stype == "installation":
        label, score, key, tier = "Installation", 45, name, T_SEE
    elif stype == "touristbeacon" or "tourist" in low:
        label, score, key, tier = _L('Tourist beacon'), 35, name, T_SEE
    elif "numberstation" in low or "listeningpost" in low:
        label, score, key, tier = _L('Listening post'), 45, name, T_SEE
    elif "ancient" in low or "guardian" in low:
        label, score, key, tier = loc or _L('Guardian site'), 95, name, T_MUST
        loc = ""
    else:
        if not (loc or name):
            return None
        label, score, key, tier = loc or name.strip("$;"), 30, name, T_PASS
        loc = ""
    if mats and not _opt(K_POI_MATS):
        return None
    detail = loc if loc and loc != label else ""
    left = e.get("TimeRemaining")
    until = _ts(e) + float(left) if isinstance(left, (int, float)) else 0.0
    return key, {"label": label, "detail": detail, "score": score, "tier": tier, "count": 1,
                 "until": until, "ship": stype == "megaship" or "megaship" in low,
                 "sname": name,
                 "names": {name.lower(), str(e.get("USSType") or "").lower()} - {""}}


def _apply(st: dict[str, Any], e: dict[str, Any]) -> bool:
    """Applique un evenement du journal a l'etat ; True si quelque chose a change."""
    ev = e.get("event")
    addr = e.get("SystemAddress")
    if isinstance(addr, int) and isinstance(st.get("address"), int) and addr != st["address"]:
        return False
    if ev == "FSSSignalDiscovered":
        res = _signal(e)
        if not res:
            return False
        key, p = res
        old = st["signals"].get(key)
        if old is None:
            st["signals"][key] = p
        else:
            # meme type deja vu (les USS se repetent, et une relance du jeu les renvoie) :
            # un seul point, on garde la plus longue duree
            if old["until"] and p["until"] and p["until"] > old["until"]:
                old["until"] = p["until"]
            return False
        return True
    if ev in ("SupercruiseDestinationDrop", "USSDrop"):
        name = str(e.get("Type") or e.get("USSType") or "").lower()
        if name:
            st["sig_visited"].add(name)
            return True
        return False
    if ev in ("ApproachBody", "Touchdown", "SAAScanComplete") or (
        ev == "SupercruiseExit" and str(e.get("BodyType") or "") in ("Planet", "Star")
    ):
        body = str(e.get("BodyName") or e.get("Body") or "")
        if body and body not in st["visited"]:
            st["visited"].add(body)
            return True
        return False
    if ev == "LeaveBody":
        # 1.2.20 (choix de l'auteur) : un site incontournable reste affiche tant qu'on est sur
        # sa planete (sonde, approche, au sol) et part quand on la quitte
        body = str(e.get("Body") or "")
        if body and body in st["visited"] and body not in st["left"]:
            st["left"].add(body)
            return True
        return False
    if ev in ("Scan", "FSSBodySignals", "SAASignalsFound") and e.get("BodyName"):
        st["journal"].add(str(e["BodyName"]))
        return False  # le corps lui-meme arrive par le dump du systeme (filters)
    return False


def on_event(entry: dict[str, Any]) -> bool:
    """Evenement en direct ; True si l'affichage doit etre rafraichi."""
    with _lock:
        if not _st:
            return False
        changed = _apply(_st, entry)
        try:
            if _opt(K_POI):
                keys = _must_keys(_st, entry)
                if keys:
                    _ring(_st, keys)
        except Exception as ex:
            logger.debug("Son des sites incontournables rate", exc_info=ex)
    if changed:
        S.native_dirty = True
    return changed


# ----------------------------------------------------------------- Corps remarquables
def _num(v: Any) -> float | None:
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _radius_km(b: dict[str, Any]) -> float | None:
    r = _num(b.get("radius"))
    if r:
        return r
    sr = _num(b.get("solarRadius"))
    return sr * SUN_KM if sr else None


def _first_parent(b: dict[str, Any]) -> tuple[str, Any] | None:
    parents = b.get("parents")
    if isinstance(parents, list) and parents and isinstance(parents[0], dict):
        k, v = next(iter(parents[0].items()))
        return str(k), v
    return None


def _peri_km(b: dict[str, Any]) -> float | None:
    a = _num(b.get("semiMajorAxis"))
    if not a:
        return None
    ecc = _num(b.get("orbitalEccentricity")) or 0.0
    return a * (1.0 - ecc) * AU_KM


def _star_feature(b: dict[str, Any]) -> tuple[str, int, int] | None:
    st = str(b.get("subType") or "")
    low = st.lower()
    if st in ("H", "SupermassiveBlackHole") or "black hole" in low:
        return _L('black hole'), 85, T_RARE
    if st == "X" or "exotic" in low:
        return _L('exotic star'), 90, T_RARE
    if st == "N" or "neutron" in low:
        return _L('neutron star'), 60, T_RARE
    if (st.startswith("W") and len(st) <= 3) or "wolf-rayet" in low:
        return "Wolf-Rayet", 75, T_RARE
    if st in ("C", "CN", "CJ", "CH", "CHd", "CS") or low in (
            "c star", "cn star", "cj star", "ch star", "chd star", "cs star"):
        return _L('carbon star'), 60, T_RARE
    if st in ("MS", "S") or low in ("ms-type star", "s-type star"):
        return _L('S-type star'), 55, T_PASS
    if (st.startswith("D") and len(st) <= 3) or "white dwarf" in low:
        return _L('white dwarf'), 50, T_PASS
    if "supergiant" in low.replace(" ", "").replace("-", ""):
        return _L('supergiant'), 55, T_PASS
    if "giant" in low:
        return _L('giant'), 45, T_PASS
    if st == "AeBe" or "herbig" in low:
        return _L('Herbig Ae/Be star'), 35, T_PASS
    return None


_SURF = (
    ("guardian", "Guardian", 95, T_MUST), ("thargoid", "Thargoid", 90, T_MUST),
    ("geological", _L('geology'), 45, T_PASS), ("human", _L('human sites'), 40, T_PASS),
    ("other", _L('other signals'), 50, T_PASS),
)


def _planet_features(b: dict[str, Any], by_id: dict[Any, dict], siblings: dict[Any, list]) -> list[tuple[str, int, int]]:
    out: list[tuple[str, int, int]] = []
    st = str(b.get("subType") or "").lower()
    gas = "gas giant" in st or "giant" in st
    tf = str(b.get("terraformingState") or "")
    terra = bool(tf) and "not" not in tf.lower()
    land = bool(b.get("isLandable"))
    if _opt(K_POI_RARE):
        if "earth" in st:
            out.append(("tellurique" + (" terraformable" if terra else ""), 88, T_RARE))
        elif "water world" in st:
            out.append(("aquatique" + (" terraformable" if terra else ""), 78 if terra else 70, T_RARE))
        elif "ammonia world" in st:
            out.append(("ammoniaque", 70, T_RARE))
        elif terra:
            out.append(("terraformable", 55, T_RARE))
    if _opt(K_POI_RINGS):
        rings = b.get("rings")
        if isinstance(rings, list) and any(
                isinstance(r, dict) and "belt" not in str(r.get("name") or "").lower() for r in rings):
            out.append((_L('rings seen from the ground') if land else _L('rings'), 55 if land else 15 if gas else 25,
                        T_SEE if land else T_PASS))
    parents = b.get("parents") if isinstance(b.get("parents"), list) else []
    if _opt(K_POI_MOON) and sum(1 for p in parents if isinstance(p, dict) and "Planet" in p) >= 2:
        out.append((_L('moon of a moon'), 40, T_PASS))
    if _opt(K_POI_CLOSE):
        close = _close_orbit(b, by_id, siblings)
        if close:
            out.append(close)
    if _opt(K_POI_FAST) and not gas:
        rot = _num(b.get("rotationalPeriod"))
        if rot and abs(rot) * 24 < 2.0:
            h = abs(rot) * 24
            txt = f"{h * 60:.0f} min" if h < 1 else f"{h:.1f} h".replace(".", dsep())
            out.append((f"rotation {txt}", 50 if land else 35, T_PASS))
    if land and _opt(K_POI_ATMO):
        atmo = str(b.get("atmosphereType") or "")
        if atmo and atmo.lower() not in ("none", "no atmosphere"):
            oxy = "oxygen" in atmo.lower()
            out.append((_L('landable, {v1} atm.').format(v1=_atmo_fr(atmo)), 50 if oxy else 25 if any(
                k in atmo.lower() for k in ("argon", "neon")) else 35, T_SEE if oxy else T_PASS))
    if land and _opt(K_POI_GRAV):
        g = _num(b.get("gravity"))
        if g and g >= 2.5:
            out.append((_L('gravity {g:.1f} g').format(g=g).replace(".", dsep()), 30, T_PASS))
    return out


# 1.2.23 : noms traduits par _L ; « ammonia » et « earth-like » existent deja comme types de
# planetes (ammoniaque, tellurique) : l'espace final donne une cle a part (ammoniac, terrestre).
_ATMO_FR = (
    ("carbondioxide", "CO₂"), ("sulphurdioxide", "SO₂"), ("ammonia", _L('ammonia ').strip()),
    ("methane", _L('methane')), ("nitrogen", _L('nitrogen')), ("oxygen", _L('oxygen')), ("helium", _L('helium')),
    ("argon", _L('argon')), ("neon", _L('neon')), ("water", _L('water vapour')), ("earthlike", _L('earth-like ').strip()),
    ("silicate", _L('silicates')), ("iron", _L('iron')),
)


def _atmo_fr(atmo: str) -> str:
    """« Thin Neon Rich » (Spansh) ou « NeonRich » (journal) -> « néon riche »."""
    low = atmo.lower().replace(" ", "").replace("thin", "").replace("thick", "").replace("hot", "")
    for k, fr in _ATMO_FR:
        if k in low:
            return fr + (_L(' rich') if "rich" in low else "")
    return atmo.lower()


def _close_orbit(b: dict[str, Any], by_id: dict[Any, dict], siblings: dict[Any, list]) -> tuple[str, int, int] | None:
    """Corps presque colle a son parent (ou a son jumeau autour d'un barycentre)."""
    fp = _first_parent(b)
    rb = _radius_km(b)
    if not fp or not rb:
        return None
    kind, pid = fp
    if kind == "Null":
        pair = siblings.get(pid) or []
        if len(pair) != 2:
            return None
        other = pair[1] if pair[0] is b else pair[0]
        ro, pa, po = _radius_km(other), _num(b.get("semiMajorAxis")), _num(other.get("semiMajorAxis"))
        if not (ro and pa and po):
            return None
        ecc = _num(b.get("orbitalEccentricity")) or 0.0
        gap = (pa + po) * (1 - ecc) * AU_KM / (rb + ro)
        if gap < 1.6:
            return _L('nearly colliding twins'), 75, T_SEE
        if gap < 4:
            return _L('very tight twins'), 65, T_SEE
        return None
    parent = by_id.get(pid)
    peri = _peri_km(b)
    rp = _radius_km(parent) if parent else None
    if not (peri and rp):
        return None
    ratio = peri / (rp + rb)
    if kind == "Star":
        return (_L('grazes its star'), 60, T_SEE) if ratio < 5 else None
    if ratio < 1.6:
        return _L('nearly colliding'), 75, T_SEE
    if ratio < 3:
        return _L('very tight orbit'), 65, T_SEE
    return None


def _body_points(dump: dict[str, Any], st: dict[str, Any]) -> list[dict[str, Any]]:
    system = str(dump.get("name") or st.get("system") or "")
    bodies = [b for b in dump.get("bodies") or [] if isinstance(b, dict) and b.get("name")]
    if not _opt(K_POI_SPANSH):
        bodies = [b for b in bodies if str(b["name"]) in st["journal"]]
    by_id = {b.get("bodyId"): b for b in dump.get("bodies") or [] if isinstance(b, dict)}
    siblings: dict[Any, list] = {}
    for b in by_id.values():
        fp = _first_parent(b)
        if fp and fp[0] == "Null":
            siblings.setdefault(fp[1], []).append(b)
    virgin = S.arrival_disc.get(system) is False
    out = []
    for b in bodies:
        name = str(b["name"])
        if name in st["left"]:
            continue
        feats: list[tuple[str, int, int]] = []
        if b.get("type") == "Star":
            if _opt(K_POI_STAR):
                f = _star_feature(b)
                if f:
                    feats.append(f)
                if _opt(K_POI_CLOSE):
                    fp = _first_parent(b)
                    if fp and fp[0] == "Null":
                        c = _close_orbit(b, by_id, siblings)
                        if c:
                            feats.append((_L('stars ') + c[0].replace("jumeaux ", "").replace(" twins", ""), c[1], c[2]))
        elif b.get("type") == "Planet":
            if _opt(K_POI_PLAN):
                feats += _planet_features(b, by_id, siblings)
        if _opt(K_POI_SURF):
            sig = (b.get("signals") or {}).get("signals") or {}
            for key, label, score, ftier in _SURF:
                n = sum(int(v or 0) for k, v in sig.items() if key in str(k).lower())
                if n > 0:
                    feats.append((f"{label} {n}", score, ftier))
        if not feats:
            continue
        # 1.2.19 : le niveau du corps est celui de son meilleur detail ; les autres details
        # ajoutent un petit bonus, mais ne font jamais changer de niveau
        feats.sort(key=lambda f: (f[2], -f[1]))
        short = name[len(system) + 1:] if name.startswith(system + " ") else (
            _L('main star') if name == system else name)
        if b.get("type") == "Planet":
            from .filters import planet_label
            short = planet_label(short)  # 1.1.16 : « n°7 »
        tier = feats[0][2]
        here = name in st["visited"]
        if here and tier != T_MUST:
            continue  # deja visite ; seuls les sites incontournables restent jusqu'au depart
        score = feats[0][1] + 3 * (len(feats) - 1)
        detail = " · ".join(tt(f[0]) for f in feats)
        if b.get("type") == "Planet" and any(f[1] >= 55 and ("terraform" in f[0] or f[0] in (
                "ammoniaque",) or f[0].startswith(("tellurique", "aquatique"))) for f in feats):
            try:
                from .biorules import carto_value
                from .filters import _fmt_cr
                fd = b.get("wasDiscovered") is False or (b.get("wasDiscovered") is None and virgin)
                fm = b.get("wasMapped") is False or (b.get("wasMapped") is None and virgin)
                v = carto_value(b, fd, fm)
                if v:
                    detail += _L(' · {v1} cr').format(v1=_fmt_cr(v))
            except Exception:
                pass
        dist = _num(b.get("distanceToArrival"))
        out.append({
            "key": f"body:{name}", "name": short, "detail": detail, "score": score,
            "tier": tier, "distv": -1.0 if here else dist if dist is not None else 1e12,
            "dist": _L('here') if here else f"{dist:,.0f} ls".replace(",", " ") if dist is not None else "",
            "rare": tier == T_MUST,
        })
    return out


def _ship_distance(name: str) -> float | None:
    """1.2.25 : distance (ls) d'un megavaisseau depuis l'etoile d'arrivee, d'apres les stations
    du systeme dans Spansh (type « Mega ship »), sinon None."""
    here = S.here_bio
    dump = here.get("dump") if here and here.get("system") == S.current else None
    if not isinstance(dump, dict) or not name:
        return None
    low = name.lower()
    # stations du systeme, puis celles rattachees a un corps (distance du corps en secours)
    places = [(st, None) for st in dump.get("stations") or []]
    for b in dump.get("bodies") or []:
        if isinstance(b, dict):
            places += [(st, b.get("distanceToArrival")) for st in b.get("stations") or []]
    for st, body_d in places:
        if not isinstance(st, dict) or str(st.get("name") or "").lower() != low:
            continue
        d = st.get("distanceToArrival", st.get("distance_to_arrival", body_d))
        if isinstance(d, (int, float)):
            return float(d)
    return None


# ----------------------------------------------------------------- Liste affichee
def points() -> list[dict[str, Any]]:
    """Points d'interet du systeme actuel, du plus interessant au moins interessant."""
    if not _opt(K_POI):
        return []
    with _lock:
        if not _st or _st.get("system") != S.current:
            return []
        st = _st
        out: list[dict[str, Any]] = []
        now = time.time()
        if _opt(K_POI_SYS):
            for key, p in st["signals"].items():
                if p["until"] and p["until"] < now:
                    continue  # signal temporaire disparu
                if p["names"] & st["sig_visited"]:
                    continue
                label = p["label"]
                tier = p.get("tier", T_PASS)
                detail, dist, distv = p["detail"], "", 0.0
                if p.get("ship"):
                    # 1.2.25 (demande de l'auteur : « je ne vois pas la position du mégavaisseau ») :
                    # le journal ne la donne pas ; distance depuis l'arrivee si Spansh la connait
                    d = _ship_distance(p.get("sname") or "")
                    if d is not None:
                        dist, distv = f"{d:,.0f} ls".replace(",", " "), d
                    else:
                        detail = (detail + " · " if detail else "") + _L('position: navigation panel')
                out.append({"key": f"sig:{key}", "name": label, "detail": detail,
                            "score": p["score"], "tier": tier, "distv": distv, "dist": dist,
                            "rare": tier == T_MUST})
        here = S.here_bio
        dump = here.get("dump") if here and here.get("system") == S.current else None
        if dump:
            try:
                out += _body_points(dump, st)
            except Exception as ex:
                logger.debug("Points d'interet : corps illisibles", exc_info=ex)
        if _opt(K_POI_STAR):
            try:  # 1.2.24 (demande de l'auteur) : trous noirs de la route du jeu / vise
                from . import trous_noirs
                out += trous_noirs.poi_points()
            except Exception as ex:
                logger.debug("Points d'interet : trous noirs illisibles", exc_info=ex)
        # 1.2.19 : niveau d'abord, puis le plus interessant, puis le plus proche
        out.sort(key=lambda p: (p["tier"], -p["score"], p["distv"]))
        _announce(st, out)
    return out


def _ring(st: dict[str, Any], keys: list[str]) -> None:
    """Son des sites incontournables (niveau 1), une seule fois par site et par visite.
    1.2.19 : les mondes rares (niveau 2) ne sonnent plus ici, ils ont deja le son des mondes."""
    new = [k for k in keys if k not in st["announced"]]
    if not new:
        return
    st["announced"].update(new)
    if time.time() < st["quiet_until"] or not _opt(K_POI_SND):
        return
    try:
        from . import sons
        sons.play("poi")
    except Exception as ex:
        logger.debug("Son des points d'interet rate", exc_info=ex)


def _announce(st: dict[str, Any], pts: list[dict[str, Any]]) -> None:
    """Son quand un site incontournable apparait dans la liste (corps connus de Spansh...)."""
    _ring(st, [p["key"] for p in pts if p.get("tier") == T_MUST])


def _must_keys(st: dict[str, Any], e: dict[str, Any]) -> list[str]:
    """1.2.19 : sites incontournables annonces des l'evenement du journal, sans attendre que
    la carte se redessine (elle est cachee pendant le FSS, ou peut etre desactivee)."""
    ev = e.get("event")
    if ev == "FSSSignalDiscovered":
        if not _opt(K_POI_SYS):
            return []
        res = _signal(e)
        if res and res[1].get("tier") == T_MUST:
            return [f"sig:{res[0]}"]
        return []
    if ev in ("FSSBodySignals", "SAASignalsFound") and _opt(K_POI_SURF):
        body = str(e.get("BodyName") or "")
        if not body or body in st["left"]:
            return []
        for s in e.get("Signals") or []:
            if not isinstance(s, dict):
                continue
            typ = str(s.get("Type") or "").lower()
            if ("guardian" in typ or "thargoid" in typ) and int(s.get("Count") or 0) > 0:
                return [f"body:{body}"]
    return []


def stars(tier: int) -> str:
    """Classement par niveau (1.2.19, demande de l'auteur) : ★★★ incontournable, ★★ rare,
    ★ a voir, rien : si tu passes a cote."""
    return {T_MUST: "★★★", T_RARE: "★★", T_SEE: "★"}.get(tier, "")


_last_log: dict[str, Any] = {}


def rows() -> tuple[list[tuple], int]:
    """Lignes de la carte « À voir », du plus important au moins important :
    (classement, nom, distance, detail, badge) et le total."""
    pts = points()
    sig = (S.current, len(pts))
    if _last_log.get("sig") != sig:  # diagnostic : une ligne quand le nombre change
        _last_log["sig"] = sig
        logger.info(f"Points d'interet : {len(pts)} dans {S.current}"
                    + (f" (1er : {pts[0]['name']} {pts[0]['detail']})" if pts else ""))
    return [(stars(p.get("tier", T_PASS)), p["name"], p["dist"], p["detail"], None) for p in pts], len(pts)
