"""Trous noirs proches (1.2.24, demande de l'auteur) : trouver les trous noirs a moins de
RADIUS al, et surtout ceux qui ne sont pas encore decouverts. 1.2.27 (demande de l'auteur) :
memes regles pour les Wolf-Rayet ; un son par sorte a chaque nouvelle etoile reperee ; les
deux sortes passent en tete de la carte « À découvrir près de toi » (filtres : onglet
« À découvrir » des reglages).

Deux sources (choix de l'auteur, « Bases + route du jeu ») :
  1) les bases : Spansh (recherche de corps « Black Hole »), autour de la position actuelle.
     Elles ne connaissent que les trous noirs deja visites ;
  2) le jeu : la route tracee dans la carte galactique (NavRoute) et le systeme vise
     (FSDTarget) donnent le type de l'etoile principale de chaque systeme, meme jamais visite.
     C'est la seule facon de voir un trou noir non decouvert. Chaque trou noir vu ainsi est
     verifie dans les bases (comme les boxels) : « inconnu des bases » = probablement vierge.
Les trous noirs de la route apparaissent aussi dans « À voir » (★★), jusqu'a leur visite.
"""
from __future__ import annotations

from .i18n import _L
import math
import threading
import time
import tkinter as tk
from typing import Any

from .constants import K_SND_BH, K_SND_WR, K_TD_BH, K_TD_WR, TD_DEFAULTS
from .core import S, _data_dir, _notify, _setting_int, logger

BODIES_URL = "https://spansh.co.uk/api/bodies/search"
RADIUS = 500  # al (demande de l'auteur)
MAX_KNOWN = 30  # au plus 30 trous noirs connus listes
REFRESH_LY = 50.0  # nouvelle recherche Spansh si l'on a bouge de plus de 50 al
REFRESH_S = 1800.0  # ... ou au bout de 30 min
BH_SUBTYPES = ["Black Hole", "Supermassive Black Hole"]
WR_SUBTYPES = ["Wolf-Rayet Star", "Wolf-Rayet C Star", "Wolf-Rayet N Star", "Wolf-Rayet NC Star",
               "Wolf-Rayet O Star"]
HEARD_FILE = "etoiles_rares_signalees.json"
_heard: set[str] | None = None

_lock = threading.RLock()
_game: dict[str, dict[str, Any]] = {}   # nom -> {name, xyz, cls, src, jump, seen}
_known: dict[str, Any] = {"at": None, "time": 0.0, "list": [], "busy": False, "error": ""}

BG, CARD, CYAN, TXT, DIM, SEP = "#11171a", "#172126", "#3fd0e0", "#e6eef0", "#8aa0a8", "#2a3a40"
ORANGE, YELLOW, VIOLET, WR_BLUE = "#ffa04d", "#ffd54a", "#b09cff", "#ffe14d"
FONT = "Segoe UI"
_w: dict[str, Any] = {}

# 1.2.66 (demande de l'auteur : « il faut que tu me le dises quelque part [...] pour que je puisse
# les reselectionner ») : chaque trou noir / Wolf-Rayet vu par le jeu est garde dans
# donnees/FOUND_FILE, meme apres une relance d'EDMC ; liste dans la fenetre « Trous noirs »
# (bouton « Y aller ») et, s'il n'est pas encore visite, dans « À découvrir près de toi ».
FOUND_FILE = "etoiles_rares_trouvees.json"
FOUND_MAX = 60
_found: dict[str, dict[str, Any]] | None = None
_found_loaded = [False]


def _found_data() -> dict[str, dict[str, Any]]:
    global _found
    if _found is None:
        _found = {}
        try:
            import json
            path = _data_dir() / FOUND_FILE
            if path.exists():
                _found = dict(json.loads(path.read_text(encoding="utf-8")).get("stars", {}))
        except Exception as ex:
            logger.debug("Etoiles rares trouvees illisibles", exc_info=ex)
    return _found


def _found_save() -> None:
    try:
        import json
        data = _found_data()
        if len(data) > FOUND_MAX:  # les plus anciennes partent
            for k in sorted(data, key=lambda k: data[k].get("found", 0))[:len(data) - FOUND_MAX]:
                del data[k]
        (_data_dir() / FOUND_FILE).write_text(json.dumps({"stars": data}, ensure_ascii=False),
                                              encoding="utf-8")
    except Exception as ex:
        logger.debug("Etoiles rares trouvees : ecriture impossible", exc_info=ex)


def _found_add(name: str, xyz: Any, cls: str, kind: str) -> None:
    with _lock:
        data = _found_data()
        old = data.get(name)
        if old is None:
            data[name] = {"name": name, "xyz": list(xyz) if xyz else None, "cls": cls,
                          "kind": kind, "found": time.time(), "visited": None}
            logger.info(f"Etoile rare gardee dans la liste des trouvees : {name} ({kind})")
        elif xyz and not old.get("xyz"):
            old["xyz"] = list(xyz)
        else:
            return
        _found_save()


def _found_load_game() -> None:
    """Une fois par session : les etoiles trouvees pas encore visitees reviennent dans les
    « vues par le jeu » (carte « À découvrir près de toi », Alt+n)."""
    if _found_loaded[0]:
        return
    _found_loaded[0] = True
    with _lock:
        items = [dict(v) for v in _found_data().values() if not v.get("visited")]
        for v in items:
            if v["name"] not in _game:
                _game[v["name"]] = {"name": v["name"], "xyz": v.get("xyz"), "cls": v.get("cls", ""),
                                    "src": "saved", "jump": None, "seen": v.get("found", 0),
                                    "kind": v.get("kind") or "bh"}
    try:
        from .verify import _verify_boxel
        for v in items:
            _verify_boxel(v["name"])
    except Exception as ex:
        logger.debug("Etoiles trouvees : verification impossible", exc_info=ex)


def found_list() -> list[dict[str, Any]]:
    """Etoiles rares trouvees (gardees), pas encore visitees d'abord, puis par distance."""
    with _lock:
        items = [dict(v) for v in _found_data().values() if enabled(v.get("kind") or "bh")]
    for v in items:
        v["dist"] = _dist(v.get("xyz"))
        v["status"] = _status(v["name"])
    items.sort(key=lambda v: (bool(v.get("visited")), v["dist"] if v["dist"] is not None else 1e12))
    return items


def found_remove(name: str) -> None:
    with _lock:
        if _found_data().pop(name, None) is None:
            return
        _found_save()
        if (_game.get(name) or {}).get("src") == "saved":
            _game.pop(name, None)
    logger.info(f"Etoile rare retiree de la liste des trouvees : {name}")
    _w["sig"] = None
    S.native_dirty = True


def rare_kind(cls: Any) -> str:
    """« bh » trou noir, « wr » Wolf-Rayet, « » sinon (classe du journal ou texte Spansh/EDSM)."""
    from .scoring import star_class
    code = star_class(str(cls or ""))
    if code in ("H", "SMBH"):
        return "bh"
    if code.startswith("W"):
        return "wr"
    return ""


def enabled(kind: str) -> bool:
    key = {"bh": K_TD_BH, "wr": K_TD_WR}.get(kind)
    return bool(key) and bool(_setting_int(key, TD_DEFAULTS[key]))


def show_status(st: str, kind: str = "bh") -> bool:
    """1.2.46 (demande de l'auteur) : etoile rare montree selon son etat dans les bases, avec des
    cases propres aux trous noirs et aux Wolf-Rayet : « known » = deja decouverte ; le reste
    (inconnue, verification...) = non decouverte."""
    from .constants import K_TD_BH_KNOWN, K_TD_BH_NEW, K_TD_WR_KNOWN, K_TD_WR_NEW
    if kind == "wr":
        key = K_TD_WR_KNOWN if st == "known" else K_TD_WR_NEW
    else:
        key = K_TD_BH_KNOWN if st == "known" else K_TD_BH_NEW
    return bool(_setting_int(key, TD_DEFAULTS[key]))


def label(kind: str) -> str:
    return _L('black hole') if kind == "bh" else "Wolf-Rayet"


def _heard_set() -> set[str]:
    global _heard
    if _heard is None:
        _heard = set()
        try:
            import json
            path = _data_dir() / HEARD_FILE
            if path.exists():
                _heard = set(json.loads(path.read_text(encoding="utf-8")))
        except Exception as ex:
            logger.debug("Etoiles rares signalees illisibles", exc_info=ex)
    return _heard


def announce(name: str, kind: str) -> None:
    """Son d'une nouvelle etoile rare (une seule fois par systeme, retenu entre deux relances)."""
    if not name or not enabled(kind) or not show_status("unknown", kind):
        return  # 1.2.46 : pas de son pour une sorte cachee (case « non decouverts » decochee)
    with _lock:
        heard = _heard_set()
        if name in heard:
            return
        heard.add(name)
        try:
            import json
            (_data_dir() / HEARD_FILE).write_text(json.dumps(sorted(heard)), encoding="utf-8")
        except Exception as ex:
            logger.debug("Etoiles rares signalees : ecriture impossible", exc_info=ex)
    key = K_SND_BH if kind == "bh" else K_SND_WR
    logger.info(f"Nouvelle etoile rare reperee : {name} ({kind})")
    if _setting_int(key, TD_DEFAULTS[key]):
        try:
            from . import sons
            sons.play(kind)
        except Exception as ex:
            logger.debug("Son etoile rare rate", exc_info=ex)


def _ly(v: float) -> str:
    return _L('{v} ly').format(v=f"{v:,.0f}".replace(",", " "))


def _dist(xyz: Any) -> float | None:
    if not S.pos or not isinstance(xyz, (list, tuple)) or len(xyz) != 3:
        return None
    try:
        return math.dist(tuple(S.pos), tuple(float(v) for v in xyz))
    except (TypeError, ValueError):
        return None


# ----------------------------------------------------------------- 2) le jeu
def _add_game(name: str, xyz: Any, cls: str, src: str, jump: int | None = None) -> bool:
    kind = rare_kind(cls)
    if not name or not kind:
        return False
    with _lock:
        new = name not in _game
        _game[name] = {"name": name, "xyz": list(xyz) if xyz else None, "cls": cls, "src": src,
                       "jump": jump, "seen": time.time(), "kind": kind}
    _found_add(name, xyz, cls, kind)  # 1.2.66 : gardee pour la reselectionner plus tard
    if new:
        logger.info(f"Etoile rare vue par le jeu : {name} ({kind}, {src})")
        # 1.2.34 (demande de l'auteur) : le son part quand l'etoile est vraiment listee non
        # decouverte (inconnue des bases), plus des qu'elle est vue : voir check_sounds()
        if _status(name) == "unknown":
            announce(name, kind)
        try:
            from .verify import _verify_boxel
            _verify_boxel(name)  # connu des bases ? (reponse en cache, non bloquant)
        except Exception as ex:
            logger.debug("Trou noir : verification impossible", exc_info=ex)
    return new


def on_navroute(route: list[dict[str, Any]]) -> None:
    """NavRoute : chaque systeme de la route a son type d'etoile (StarClass)."""
    with _lock:  # route retracee : on oublie les trous noirs de l'ancienne route
        for k in [k for k, v in _game.items() if v["src"] == "route"]:
            del _game[k]
    for n, item in enumerate(route):
        note_target(str(item.get("StarSystem") or ""), str(item.get("StarClass") or ""))
        if n == 0:
            continue  # systeme de depart
        _add_game(str(item.get("StarSystem") or ""), item.get("StarPos"),
                  str(item.get("StarClass") or ""), "route", n)
    S.native_dirty = True


def on_target(entry: dict[str, Any]) -> None:
    """FSDTarget : systeme vise dans la carte galactique."""
    name = str(entry.get("Name") or "")
    note_target(name, str(entry.get("StarClass") or ""))  # 1.2.29 : probable ecarte si pas rare
    kind = rare_kind(entry.get("StarClass"))
    if kind:
        xyz = None
        with _lock:
            old = _game.get(name)
            if old:
                xyz = old.get("xyz")
        if xyz is None:
            try:
                from .sources import _cand_pos, _pos_from_name
                xyz = _cand_pos(name) or _pos_from_name(name)
            except Exception:
                xyz = None
        if not (old and old["src"] == "route"):
            _add_game(name, xyz, str(entry.get("StarClass")), "target")
        S.native_dirty = True
        if S.gui_focus == 6:  # 1.2.36 : vise dans la carte galactique -> verdict immediat
            verdict(name, kind)


# 1.2.36 (choix de l'auteur « Filtre carte + probables ameliores ») : un trou noir / une
# Wolf-Rayet vise dans la carte galactique (filtre par type d'etoile) recoit aussitot un
# bandeau : non decouvert, deja decouvert, ou verification en cours (mis a jour ensuite).
_VERDICT: dict[str, dict[str, Any]] = {}
VERDICT_SECS = 5.0
KNOWN_GREY = "#9aa6ae"


def _verdict_text(kind: str, st: str) -> tuple[str, str]:
    bh = kind == "bh"
    if st == "unknown":
        return (_L('● BLACK HOLE · UNDISCOVERED') if bh else _L('✦ WOLF-RAYET · UNDISCOVERED'),
                VIOLET if bh else WR_BLUE)
    if st == "known":
        return (_L('● BLACK HOLE · ALREADY DISCOVERED') if bh else _L('✦ WOLF-RAYET · ALREADY DISCOVERED'),
                KNOWN_GREY)
    if st == "pending":
        return (_L('● BLACK HOLE · CHECKING…') if bh else _L('✦ WOLF-RAYET · CHECKING…'),
                VIOLET if bh else WR_BLUE)
    return (_L('● BLACK HOLE · DATABASES NOT REACHED') if bh else _L('✦ WOLF-RAYET · DATABASES NOT REACHED'),
            VIOLET if bh else WR_BLUE)


def _show_verdict(name: str) -> None:
    v = _VERDICT.get(name)
    if not v:
        return
    st = _status(name)
    if st == "off" and name in S.verifying:
        st = "pending"
    if st == v.get("st"):
        return
    v["st"] = st
    title, color = _verdict_text(v["kind"], st)
    secs = VERDICT_SECS if st != "pending" else 12.0
    S.banner = (title, name, time.time() + secs, color)
    if st != "pending":
        _VERDICT.pop(name, None)


def verdict(name: str, kind: str) -> None:
    """Bandeau de verdict pour une etoile rare visee (carte galactique)."""
    if not name or not kind or not enabled(kind):
        return
    if _status(name) == "off":
        try:
            from .verify import _verify_boxel
            _verify_boxel(name)
        except Exception as ex:
            logger.debug("Verdict : verification impossible", exc_info=ex)
    _VERDICT[name] = {"kind": kind, "st": "", "at": time.time()}
    _show_verdict(name)


def on_arrival(system: str) -> None:
    """Arrivee dans un systeme : son trou noir n'est plus « a trouver »."""
    with _lock:
        if _game.pop(system, None) is not None:
            S.native_dirty = True
        v = _found_data().get(system)  # 1.2.66 : trouvee puis visitee -> reste listee, marquee
        if v is not None and not v.get("visited"):
            v["visited"] = time.time()
            if S.pos and S.current == system:
                v["xyz"] = [float(c) for c in S.pos]
            _found_save()
            _w["sig"] = None


def _status(name: str) -> str:
    """known / unknown / pending / error / off (verification des bases)."""
    with S.lock:
        if name in S.known:
            return "known"
        cached = S.boxel_cache.get(name)
        if cached:
            return cached[0]
        if name in S.verifying:
            return "pending"
    return "off"


def _status_text(name: str) -> str:
    st = _status(name)
    if st == "unknown":
        return _L('unknown to the databases: probably undiscovered')
    if st == "known":
        return _L('already known')
    if st == "pending":
        return _L('checking...')
    return ""


_last_check = [0.0]


def check_sounds() -> None:
    """1.2.34 (demande de l'auteur) : son trou noir / Wolf-Rayet des qu'une etoile vue par le
    jeu (carte galactique : systeme vise ou route tracee) est confirmee inconnue des bases,
    meme si l'overlay est masque. Appele par la boucle de l'overlay, une fois par seconde."""
    now = time.time()
    if now - _last_check[0] < 1.0:
        return
    _last_check[0] = now
    for name in list(_VERDICT):  # 1.2.36 : verdict « verification… » -> resultat
        if now - _VERDICT[name]["at"] > 30:
            _VERDICT.pop(name, None)
        else:
            _show_verdict(name)
    with _lock:
        items = [(v["name"], v.get("kind", "bh")) for v in _game.values() if v["name"] != S.current]
    for name, kind in items:
        if _status(name) == "unknown":
            announce(name, kind)  # une seule fois par etoile


def game_list() -> list[dict[str, Any]]:
    _found_load_game()  # 1.2.66
    with _lock:
        items = [dict(v) for v in _game.values()
                 if v["name"] != S.current and enabled(v.get("kind", "bh"))]
    for v in items:
        v["dist"] = _dist(v.get("xyz"))
        v["status"] = _status(v["name"])
    items.sort(key=lambda v: (v["status"] == "known", v["dist"] if v["dist"] is not None else 1e12))
    return items


def poi_points() -> list[dict[str, Any]]:
    """Lignes « À voir » (★★) : trous noirs et Wolf-Rayet de la route du jeu ou du systeme vise."""
    out = []
    for v in game_list():
        if v.get("kind") == "wr":
            detail = _L('Wolf-Rayet on your route') if v["src"] == "route" else _L('Wolf-Rayet targeted')
        else:
            detail = _L('black hole on your route') if v["src"] == "route" else _L('black hole targeted')
        if v["status"] == "unknown":
            detail += " · " + _L('probably undiscovered')
        elif v["status"] == "known":
            detail += " · " + _L('already known')
        d = v["dist"]
        out.append({"key": f"bh:{v['name']}", "name": v["name"], "detail": detail,
                    "score": 86 if v["status"] != "known" else 70, "tier": 2,
                    "distv": d if d is not None else 1e12,
                    "dist": _ly(d) if d is not None else "", "rare": False})
    return out


# ----------------------------------------------------------------- 1) les bases (Spansh)
def _search_worker(xyz: tuple[float, float, float]) -> None:
    from .net import _new_session
    found: list[dict[str, Any]] = []
    err = ""
    try:
        session = _new_session()
        payload = {
            "filters": {"subtype": {"value": [*(BH_SUBTYPES if enabled("bh") else []),
                                              *(WR_SUBTYPES if enabled("wr") else [])]},
                        "distance": {"min": "0", "max": str(RADIUS)}},
            "sort": [{"distance": {"direction": "asc"}}], "size": 50, "page": 0,
            "reference_coords": {"x": xyz[0], "y": xyz[1], "z": xyz[2]},
        }
        resp = session.post(BODIES_URL, json=payload, timeout=30)
        resp.raise_for_status()
        seen: dict[str, dict[str, Any]] = {}
        for r in (resp.json() or {}).get("results") or []:
            system = str(r.get("system_name") or "")
            if not system:
                continue
            item = seen.get(system)
            if item is None:
                item = {"system": system, "count": 0, "kind": rare_kind(r.get("subtype")), "ls": float(r.get("distance_to_arrival") or 0),
                        "dist": float(r.get("distance") or 0),
                        "xyz": (float(r.get("system_x") or 0), float(r.get("system_y") or 0),
                                float(r.get("system_z") or 0)),
                        "updated": str(r.get("updated_at") or "")[:10]}
                seen[system] = item
                found.append(item)
            item["count"] += 1
            item["ls"] = min(item["ls"], float(r.get("distance_to_arrival") or 0))
        found = found[:MAX_KNOWN]
        logger.info(f"Etoiles rares connues a moins de {RADIUS} al : {len(found)}"
                    + (f" (1er : {found[0]['system']}, {found[0]['dist']:.0f} al)" if found else ""))
    except Exception as ex:
        logger.info(f"Trous noirs : recherche Spansh impossible ({str(ex)[:80]})")
        err = _L('Spansh is not answering, try again in a moment.')
    with _lock:
        _known.update({"list": found, "busy": False, "error": err, "time": time.time(), "at": xyz})
    _notify()


def refresh_known(force: bool = False) -> None:
    if not S.pos:
        return
    if not (enabled("bh") or enabled("wr")):
        with _lock:
            _known.update({"list": [], "error": "", "time": 0.0, "at": None})
        return
    xyz = tuple(float(v) for v in S.pos)
    with _lock:
        if _known["busy"]:
            return
        at = _known["at"]
        fresh = at is not None and math.dist(at, xyz) < REFRESH_LY and \
            time.time() - _known["time"] < REFRESH_S
        if fresh and not force:
            return
        _known["busy"] = True
    threading.Thread(target=_search_worker, args=(xyz,), name="FirstFinder-trous-noirs",
                     daemon=True).start()


# ----------------------------------------------------------------- fenetre
def _go(system: str, xyz: Any, dist: float | None) -> None:
    """Destination = ce systeme, puis itineraire (comme « Vendre au plus près »)."""
    from . import itineraire
    from .constants import K_ROUTE_SPANSH
    from .core import _setting_int
    from .route import _request_route_scan
    if not xyz:
        S.explore_name = system
        S.dest_msg = _L('Rare star: {v1}').format(v1=system)
        _notify()
        return
    S.dest = {"name": system, "xyz": list(xyz)}
    S.dest_msg = _L('Rare star: {v1}').format(v1=system) + (f" ({_ly(dist)})" if dist else "")
    S.explore_name = system
    with S.lock:
        S.route_spheres = []
    _request_route_scan(force=True)
    if _setting_int(K_ROUTE_SPANSH, 1):
        # 1.2.66 (demande de l'auteur) : vers une etoile rare de la liste, itineraire « rapide »
        # par defaut (sans autoroute a neutrons ni mode economique), sans changer le reglage
        itineraire.plot(system, tuple(xyz), highway=False,
                        options={"mode": "rapide", "economique": False})
    logger.info(f"Trous noirs : depart vers {system} (itineraire rapide)")
    _notify()


# 1.2.67 (demande de l'auteur) : cases de la fenetre « non decouverts » / « deja decouverts »
K_WIN_NEW = "firstfinder_td_win_new"
K_WIN_KNOWN = "firstfinder_td_win_known"


def _win_show(st: str, visited: bool) -> bool:
    if visited or st == "known":
        return bool(_setting_int(K_WIN_KNOWN, 1))
    return bool(_setting_int(K_WIN_NEW, 1))


def _win_toggle(key: str, var) -> None:
    try:
        from config import config
        config.set(key, int(var.get()))
    except Exception as ex:
        logger.debug("Fenetre trous noirs : case non enregistree", exc_info=ex)
    _w["sig"] = None
    _draw(again=False)


def open_window(parent) -> None:
    top = _w.get("top")
    try:
        if top is not None and top.winfo_exists():
            top.lift()
            refresh_known(force=True)
            return
    except tk.TclError:
        pass
    top = tk.Toplevel(parent, background=BG)
    top.title(_L('FirstFinder - Black holes and Wolf-Rayet nearby'))
    top.attributes("-topmost", True)
    _w.clear()
    _w["top"] = top
    tk.Label(top, text=_L('Black holes and Wolf-Rayet'), bg=BG, fg=TXT,
             font=(FONT, 14, "bold"), anchor="w").pack(anchor="w", padx=12, pady=(10, 0))
    tk.Label(top, text=_L('Undiscovered black holes and Wolf-Rayet are in no database: only the game sees them. In the galaxy map, filter the stars by type, then target one (Alt+1, auto jump or by hand) or plot a route: it shows here, with a sound.'),
             bg=BG, fg=DIM, font=(FONT, 9), anchor="w", justify="left", wraplength=600).pack(
        anchor="w", padx=12, pady=(2, 6))
    # 1.2.67 (demande de l'auteur : « pouvoir cocher une option [...] entre les decouverts et
    # non les decouverts ») : deux cases, retenues d'une fois a l'autre
    row = tk.Frame(top, bg=BG)
    row.pack(anchor="w", padx=12, pady=(0, 8))
    for key, text, col in ((K_WIN_NEW, _L('Undiscovered'), YELLOW),
                           (K_WIN_KNOWN, _L('Already discovered (by players or by you)'), DIM)):
        var = tk.IntVar(value=1 if _setting_int(key, 1) else 0)
        _w["var_" + key] = var
        tk.Checkbutton(row, text=text, variable=var, bg=BG, fg=col, selectcolor=CARD,
                       activebackground=BG, activeforeground=col, font=(FONT, 10),
                       highlightthickness=0, bd=0,
                       command=lambda k=key, v=var: _win_toggle(k, v)).pack(side="left", padx=(0, 16))
    tk.Label(top, text=_L('Seen by the game (route or target)'), bg=BG, fg=ORANGE,
             font=(FONT, 10, "bold"), anchor="w").pack(anchor="w", padx=12)
    game = tk.Frame(top, bg=CARD, highlightthickness=1, highlightbackground=CYAN)
    game.pack(fill="x", padx=12, pady=(2, 10))
    _w["game"] = game
    # 1.2.67 (demande de l'auteur) : une seule liste, les etoiles trouvees par FirstFinder
    # (gardees, meme apres une relance) et celles deja decouvertes par les joueurs (Spansh)
    tk.Label(top, text=_L('Found by FirstFinder, and known to players within {n} ly').format(n=RADIUS),
             bg=BG, fg=ORANGE, font=(FONT, 10, "bold"), anchor="w").pack(anchor="w", padx=12)
    known = tk.Frame(top, bg=CARD, highlightthickness=1, highlightbackground=CYAN)
    known.pack(fill="both", expand=True, padx=12, pady=(2, 12))
    _w["known"] = known
    _w["sig"] = None
    refresh_known(force=True)
    _draw()


BADGES = {"unknown": ('UNDISCOVERED', YELLOW), "known": ('ALREADY DISCOVERED', KNOWN_GREY),
          "visited": ('VISITED BY YOU', "#8fd18f"), "pending": ('CHECKING…', DIM)}


def _row(frame, r: int, last: bool, name: str, dist: str, detail: str, color: str, go,
         kind: str = "bh", remove=None, badge: str = "") -> None:
    pad = (8 if r == 0 else 2, 8 if last else 2)
    mark, mcol = ("✦", WR_BLUE) if kind == "wr" else ("●", VIOLET)
    if badge in ("known", "visited"):
        mcol = KNOWN_GREY  # 1.2.46 : deja decouverte = repere gris
    tk.Label(frame, text=mark, bg=CARD, fg=mcol, font=(FONT, 10)).grid(
        row=r, column=0, padx=(10, 4), pady=pad, sticky="w")
    tk.Label(frame, text=name, bg=CARD, fg=TXT, font=(FONT, 10, "bold"), anchor="w").grid(
        row=r, column=1, padx=(0, 10), pady=pad, sticky="w")
    tk.Label(frame, text=dist, bg=CARD, fg=DIM, font=(FONT, 10), anchor="e").grid(
        row=r, column=2, padx=(0, 10), pady=pad, sticky="e")
    # 1.2.67 (demande de l'auteur) : la sorte d'etoile ecrite sur chaque ligne
    tk.Label(frame, text=_L('Black hole') if kind != "wr" else "Wolf-Rayet", bg=CARD,
             fg=WR_BLUE if kind == "wr" else VIOLET, font=(FONT, 9, "bold"), anchor="w").grid(
        row=r, column=3, padx=(0, 10), pady=pad, sticky="w")
    if badge in BADGES:
        text, bcol = BADGES[badge]
        tk.Label(frame, text=_L(text), bg=CARD, fg=bcol, font=(FONT, 8, "bold"), anchor="w").grid(
            row=r, column=4, padx=(0, 8), pady=pad, sticky="w")
    tk.Label(frame, text=detail, bg=CARD, fg=color, font=(FONT, 9), anchor="w").grid(
        row=r, column=5, padx=(0, 10), pady=pad, sticky="w")
    tk.Button(frame, text=_L('Go'), command=go).grid(row=r, column=6, padx=(0, 6), pady=pad)
    if remove is not None:  # 1.2.66 : retirer de la liste des trouvees
        tk.Button(frame, text="✕", command=remove).grid(row=r, column=7, padx=(0, 10), pady=pad)
    frame.grid_columnconfigure(5, weight=1)


def _empty(frame, text: str) -> None:
    tk.Label(frame, text=text, bg=CARD, fg=DIM, font=(FONT, 10), anchor="w", justify="left",
             wraplength=580).grid(row=0, column=0, padx=10, pady=8, sticky="w")


def _badge(st: str, visited: bool) -> str:
    if visited:
        return "visited"
    return st if st in ("unknown", "known") else "pending"


def merged_list() -> list[dict[str, Any]]:
    """1.2.67 : etoiles trouvees (gardees) + deja decouvertes connues de Spansh, sans doublon."""
    rows = []
    for v in found_list():
        rows.append({"name": v["name"], "xyz": v.get("xyz"), "dist": v["dist"],
                     "kind": v.get("kind") or "bh", "badge": _badge(v["status"], bool(v.get("visited"))),
                     "found": v.get("found"), "saved": True})
    names = {v["name"] for v in rows}
    with _lock:
        known = list(_known["list"])
    for k in known:
        if k["system"] in names or not enabled(k.get("kind") or "bh"):
            continue
        d = _dist(k.get("xyz"))
        rows.append({"name": k["system"], "xyz": k.get("xyz"), "dist": d if d is not None else k["dist"],
                     "kind": k.get("kind") or "bh", "badge": "known", "count": k.get("count", 1),
                     "ls": k.get("ls", 0), "saved": False})
    order = {"unknown": 0, "pending": 1, "known": 2, "visited": 3}
    rows.sort(key=lambda v: (order.get(v["badge"], 4), v["dist"] if v["dist"] is not None else 1e12))
    return [v for v in rows if _win_show("known" if v["badge"] == "known" else "new",
                                         v["badge"] == "visited")]


def _draw(again: bool = True) -> None:
    top = _w.get("top")
    try:
        if top is None or not top.winfo_exists():
            return
    except tk.TclError:
        return
    try:
        glist = [v for v in game_list() if v.get("src") != "saved"
                 and _win_show(v["status"], False)]  # 1.2.66 : les gardees sont dans la liste
        shown = {v["name"] for v in glist}
        mlist = [v for v in merged_list() if v["name"] not in shown]  # pas deux fois la meme
        with _lock:
            busy, err = _known["busy"], _known["error"]
        sig = (tuple((v["name"], v["status"], round(v["dist"] or 0)) for v in glist),
               tuple((v["name"], v["badge"], round(v["dist"] or 0)) for v in mlist), busy, err)
        if sig != _w.get("sig"):
            _w["sig"] = sig
            game = _w["game"]
            for child in game.winfo_children():
                child.destroy()
            if not glist:
                _empty(game, _L('None for now. Target a black hole or a Wolf-Rayet in the galaxy map, or plot a route that goes through one.'))
            for r, v in enumerate(glist):
                st = v["status"]
                color = YELLOW if st == "unknown" else DIM
                where = _L('jump {n}').format(n=v["jump"]) if v.get("jump") else _L('targeted')
                d = v["dist"]
                _row(game, r, r == len(glist) - 1, v["name"], _ly(d) if d is not None else "",
                     where, color, lambda v=v: _go(v["name"], v.get("xyz"), v["dist"]),
                     v.get("kind", "bh"), badge=_badge(st, False))
            frame = _w["known"]
            for child in frame.winfo_children():
                child.destroy()
            if not mlist:
                if busy:
                    _empty(frame, _L('Searching Spansh...'))
                elif err:
                    _empty(frame, err)
                else:
                    _empty(frame, _L('None yet. Every black hole and Wolf-Rayet seen by the game is kept here, even after a restart.'))
            for r, v in enumerate(mlist):
                if v["saved"]:
                    when = time.strftime("%d/%m", time.localtime(v.get("found") or time.time()))
                    detail = _L('found {date}').format(date=when)
                else:
                    detail = "Spansh"
                    if v.get("count", 1) > 1:
                        detail += " · " + (_L('{n} black holes').format(n=v["count"]) if v["kind"] != "wr"
                                           else _L('{n} Wolf-Rayet').format(n=v["count"]))
                    if v.get("ls", 0) > 0:
                        detail += " · " + f"{v['ls']:,.0f} ls".replace(",", " ")
                d = v["dist"]
                _row(frame, r, r == len(mlist) - 1, v["name"], _ly(d) if d is not None else "",
                     detail, DIM, lambda v=v: _go(v["name"], v.get("xyz"), v["dist"]), v["kind"],
                     remove=(lambda v=v: found_remove(v["name"])) if v["saved"] else None,
                     badge=v["badge"])
    except Exception as ex:
        logger.debug("Fenetre trous noirs", exc_info=ex)
    if again:
        top.after(2000, _draw)


def discover_rows(reach: float) -> list[dict[str, Any]]:
    """1.2.27 : etoiles rares vues par le jeu (route, cible) et pas connues des bases, pour la
    carte « À découvrir près de toi » (seulement a portee : reach al)."""
    out = []
    for v in game_list():
        if not show_status(v["status"], v.get("kind", "bh")):  # 1.2.46 : avant, les deja decouvertes etaient toujours cachees
            continue
        d = v["dist"]
        if d is not None and d > max(reach, RADIUS):
            continue
        out.append(v)
    return out


def alt_entries() -> list[dict[str, Any]]:
    """1.2.27 (demande de l'auteur) : trous noirs et Wolf-Rayet vus par le jeu, en tete des
    raccourcis Alt+1, Alt+2... (avant les noms devines)."""
    out = []
    for v in discover_rows(9999.0):
        out.append({"name": v["name"], "xyz": v.get("xyz"), "dist": v["dist"] or 0.0,
                    "vstate": "game", "rare": v["kind"], "jump": v.get("jump"),
                    "status": v["status"]})
    return out


RARE_POS = 1  # 1.2.33 (choix de l'auteur) : la ligne etoile rare en 2e position (Alt+2), visible repliee


def known_entries() -> list[dict[str, Any]]:
    """1.2.46 (demande de l'auteur) : trous noirs / Wolf-Rayet deja decouverts a moins de RADIUS al
    (liste Spansh), quand la case « deja decouverts » est cochee."""
    if not (show_status("known", "bh") or show_status("known", "wr")):
        return []
    refresh_known()  # nouvelle recherche seulement apres 50 al ou 30 min
    with _lock:
        known = list(_known["list"])
    out = []
    for k in known:
        kind = k.get("kind") or "bh"
        if k["system"] == S.current or not enabled(kind) or not show_status("known", kind):
            continue
        d = _dist(k.get("xyz"))
        out.append({"name": k["system"], "xyz": k.get("xyz"), "dist": d if d is not None else k["dist"],
                    "vstate": "game", "rare": kind, "jump": None, "status": "known", "src": "bases"})
    out.sort(key=lambda e: e["dist"])
    return out


def rare_head() -> list[dict[str, Any]]:
    """1.2.33 (cas de l'auteur, 3 trous noirs avec 3 resultats : plus aucun systeme ordinaire) :
    une seule ligne trou noir / Wolf-Rayet, le confirme d'abord, sinon le probable le plus
    proche. Les autres viennent ensuite, un par un, une fois celui-ci visite ou ecarte.
    1.2.46 : non decouverte confirmee, puis deja decouverte (si cochee), puis probable."""
    # demande de l'auteur : une Wolf-Rayet confirmee passe devant un trou noir
    conf = alt_entries()
    new = sorted((e for e in conf if e["status"] != "known"), key=lambda e: e.get("rare") != "wr")
    names = {e["name"] for e in conf}
    known = [e for e in conf if e["status"] == "known"] + \
        [e for e in known_entries() if e["name"] not in names]
    known.sort(key=lambda e: (e.get("rare") != "wr", e["dist"] if e["dist"] is not None else 1e12))
    prob = probable_entries() if (show_status("unknown", "bh") or show_status("unknown", "wr")) else []
    return (new or known or prob)[:1]


def alt_list() -> list[dict[str, Any]]:
    """Liste des raccourcis Alt+n : etoiles rares vues par le jeu, puis probables (1.2.29),
    puis noms devines."""
    from .verify import _boxel_list
    rare = rare_head()
    names = {e["name"] for e in rare}
    rest = [e for e in _boxel_list(filter_stars=False) if e.get("name") not in names]
    return rest[:RARE_POS] + rare + rest[RARE_POS:]


# ----------------------------------------------------------------- 1.2.29 : probables
# Demande de l'auteur (« comme les boxels, qui scanne en permanence la ou je suis ») : le nom
# d'un systeme procedural donne sa lettre de masse (a..h). Releve Spansh du 2026-12-20 : sur 900
# trous noirs connus (etoile principale), 36 % en e, 36 % en f, 20 % en g, 7 % en h ; les
# Wolf-Rayet sont a 92 % en h. La masse e est trop commune (0 trou noir sur 100 systemes e) :
# on guette les boxels f, g et h qui touchent une sphere de PROB_RADIUS al (choix de l'auteur).
# Le vrai type ne se confirme qu'en visant le systeme (FSDTarget) : il passe alors en « vus par
# le jeu » (trou noir / Wolf-Rayet confirme, avec son) ou est ecarte (« pas rare »).
PROB_RADIUS = 1000.0  # 1.2.47 : valeur par defaut ; le reglage td_prob_ly (100-1000) la remplace


# 1.2.48 (demande de l'auteur, case « portee automatique ») : la portee part de 500 al (ou du
# reglage s'il est plus petit), monte de 100 al toutes les 30 s quand les verifications sont au
# calme, et redescend (jusqu'a 300 al) quand elles saturent. Le reglage reste le maximum.
AUTO_STEP, AUTO_EVERY, AUTO_MIN = 100.0, 30.0, 300.0
AUTO_BUSY, AUTO_IDLE = 20, 5  # noms en attente de verification
_AUTO: dict[str, Any] = {"r": None, "at": 0.0}


def prob_radius() -> float:
    from .constants import K_TD_PROB_AUTO, K_TD_PROB_LY
    top = float(max(100, min(1000, _setting_int(K_TD_PROB_LY, int(PROB_RADIUS)))))
    if not _setting_int(K_TD_PROB_AUTO, 0):
        _AUTO["r"] = None
        return top
    now = time.time()
    r = _AUTO["r"] if _AUTO["r"] is not None else min(top, 500.0)
    if now - _AUTO["at"] >= AUTO_EVERY:
        _AUTO["at"] = now
        try:
            from .net import LIMITER
            paused = LIMITER.paused_for("spansh") > 0
        except Exception:
            paused = False
        waiting = S.verify_queue.qsize()
        old = r
        if paused or waiting > AUTO_BUSY:
            r = max(min(AUTO_MIN, top), r - AUTO_STEP)
        elif waiting < AUTO_IDLE:
            r = r + AUTO_STEP
        r = min(r, top)
        if r != old:
            logger.info(f"Probables : portee automatique {old:.0f} -> {r:.0f} al "
                        f"({waiting} en attente{', Spansh en pause' if paused else ''})")
    r = min(r, top)
    _AUTO["r"] = r
    return r
PROB_MASSES = {"f": 6, "g": 4, "h": 3}  # boxels les plus proches gardes par masse
PROB_PER_BOXEL = 2                        # numeros proposes par boxel
PROB_MAX_N = 12                           # numeros essayes au plus par boxel
PROB_SHOW = 4                             # probables montres au plus (Alt+n)
# 1.2.66 (choix de l'auteur « Seuil de chance + 15 noms max », 39 scans pour rien le 22/12) :
# une lettre de masse dont la chance apprise est sous ce seuil n'est plus proposee
PROB_MIN_CHANCE = 0.02
NOT_RARE_FILE = "etoiles_pas_rares.json"
# 1.2.36 (choix de l'auteur) : chances apprises par lettre de masse. Chaque probable vise est
# note (absent du jeu / etoile ordinaire / trou noir ou Wolf-Rayet) ; les probables sont
# classes par chance estimee. Depart : estimation tiree de Spansh (poids PRIOR_N essais).
CHANCES_FILE = "probables_chances.json"
PRIOR = {"f": 0.30, "g": 0.20, "h": 0.35}
PRIOR_N = 4.0
_chances: dict[str, Any] | None = None


def _chances_data() -> dict[str, Any]:
    global _chances
    if _chances is None:
        _chances = {"masses": {}, "done": []}
        try:
            import json
            path = _data_dir() / CHANCES_FILE
            if path.exists():
                _chances = json.loads(path.read_text(encoding="utf-8"))
        except Exception as ex:
            logger.debug("Chances des probables illisibles", exc_info=ex)
    return _chances


def _mass_of(name: str) -> str:
    import re
    m = re.search(r" [A-Z]{2}-[A-Z] ([a-h])(?:\d+-)?\d+$", name or "")
    return m.group(1) if m else ""


def note_result(name: str, result: str) -> None:
    """result : « absent » (le jeu ne le trouve pas), « other » (etoile ordinaire), « rare »."""
    mass = _mass_of(name)
    if mass not in PRIOR or not is_probable(name):
        return
    with _lock:
        data = _chances_data()
        res = data.setdefault("res", {})
        row = data["masses"].setdefault(mass, {"n": 0, "rare": 0, "absent": 0, "other": 0})
        if name in data["done"]:
            # 1.2.44 (cas de l'auteur, 2026-12-21 08:32) : un nom note « absent » dont le jeu trace
            # la route plus tard existait bien : le resultat est corrige (sinon les chances
            # apprises baissent a tort)
            if result == "absent" or res.get(name, "absent") != "absent" or row.get("absent", 0) <= 0:
                return
            row["absent"] -= 1
        else:
            data["done"].append(name)
            row["n"] += 1
        res[name] = result
        row[result] = row.get(result, 0) + 1
        try:
            import json
            (_data_dir() / CHANCES_FILE).write_text(json.dumps(data), encoding="utf-8")
        except Exception as ex:
            logger.debug("Chances des probables : ecriture impossible", exc_info=ex)
    logger.info(f"Probable {name} ({mass}) : {result} ; chance {mass} = {chance(mass):.0%}")


def chance(mass: str) -> float:
    """Chance estimee qu'un nom devine de cette masse soit un trou noir / une Wolf-Rayet."""
    row = _chances_data()["masses"].get(mass) or {}
    return (row.get("rare", 0) + PRIOR.get(mass, 0.1) * PRIOR_N) / (row.get("n", 0) + PRIOR_N)
_prob: dict[str, Any] = {"at": None, "cells": []}
_not_rare: set[str] | None = None


def _not_rare_set() -> set[str]:
    global _not_rare
    if _not_rare is None:
        _not_rare = set()
        try:
            import json
            path = _data_dir() / NOT_RARE_FILE
            if path.exists():
                _not_rare = set(json.loads(path.read_text(encoding="utf-8")))
        except Exception as ex:
            logger.debug("Etoiles pas rares illisibles", exc_info=ex)
    return _not_rare


def is_probable(name: str) -> bool:
    """Nom propose comme probable (boxel f, g ou h guette) ?"""
    with _lock:
        cells = list(_prob["cells"])
    return any(name.startswith(prefix) and name[len(prefix):].isdigit() for _m, prefix, _c, _d in cells)


def note_target(name: str, cls: str) -> None:
    """Systeme vise : un probable dont l'etoile n'est ni trou noir ni Wolf-Rayet est ecarte."""
    if not name or not cls:
        return
    if cls != "?":
        note_result(name, "rare" if rare_kind(cls) else "other")  # 1.2.36 : chances apprises
    if rare_kind(cls):
        return
    with _lock:
        nr = _not_rare_set()
        if name in nr:
            return
        nr.add(name)
        try:
            import json
            (_data_dir() / NOT_RARE_FILE).write_text(json.dumps(sorted(nr)), encoding="utf-8")
        except Exception as ex:
            logger.debug("Etoiles pas rares : ecriture impossible", exc_info=ex)


def _cells(pos) -> list[tuple[str, str, tuple[float, float, float], float]]:
    """(masse, prefixe « Secteur AB-C h », centre, distance) des boxels f, g, h proches."""
    from . import secteurs
    if not secteurs._SECTORS:
        return []
    out = []
    radius = prob_radius()
    for mass, keep in PROB_MASSES.items():
        size = 10.0 * (1 << secteurs._MASS.index(mass))
        lo = [int((pos[i] - radius - secteurs.ORIGIN[i]) // size) for i in range(3)]
        hi = [int((pos[i] + radius - secteurs.ORIGIN[i]) // size) for i in range(3)]
        found = []
        for a in range(lo[0], hi[0] + 1):
            for b in range(lo[1], hi[1] + 1):
                for c in range(lo[2], hi[2] + 1):
                    k = (a, b, c)
                    lo_c = [secteurs.ORIGIN[i] + k[i] * size for i in range(3)]
                    near = [min(max(pos[i], lo_c[i]), lo_c[i] + size) for i in range(3)]
                    if math.dist(pos, near) > radius:
                        continue  # le cube ne touche pas la sphere
                    centre = tuple(lo_c[i] + size / 2 for i in range(3))
                    sec = secteurs.sector_at(centre)
                    if not sec:
                        continue
                    found.append((mass, f"{sec['name']} {secteurs.boxel_prefix(centre, mass)}",
                                  centre, math.dist(pos, centre)))
        found.sort(key=lambda f: f[3])
        # 1.2.47 : plus de boxels gardes quand la portee grandit (6 f / 4 g / 3 h a 500 al,
        # le double a 1000 al), sans exploser le nombre de verifications Spansh
        out += found[:max(keep, round(keep * radius / 500.0))]
    return out


# 1.2.36 (cas de l'auteur, 2026-12-20 19:13-19:16) : un probable non confirme par le jeu n'est
# plus marque introuvable pour toujours (des caracteres parasites dans le nom tape faisaient
# ecarter des boxels entiers) : il est seulement saute jusqu'a la prochaine relance d'EDMC.
SKIPPED: set[str] = set()


def skip(name: str) -> None:
    SKIPPED.add(name)
    TRIED_AT[name.lower()] = time.time()
    note_result(name, "absent")
    S.native_dirty = True


# 1.2.44 (cas de l'auteur, 2026-12-21 08:32) : la route vers un probable lointain (6 sauts) peut
# arriver bien apres l'abandon du nom (calcul du jeu lent, fini a la reouverture de la carte).
# Un probable tente il y a moins de LATE_SECS est reconnu quand sa route arrive en retard.
TRIED_AT: dict[str, float] = {}
LATE_SECS = 300.0


def late_probable(name: str) -> bool:
    t = TRIED_AT.get((name or "").lower())
    if t and time.time() - t < LATE_SECS:
        return True
    # 1.2.56 : apres une relance d'EDMC, TRIED_AT est vide : un probable note « absent » dont le
    # jeu trace la route existait bien, c'est aussi une route tardive
    if not is_probable(name):
        return False
    data = _chances_data()
    return name in data.get("done", []) and data.get("res", {}).get(name, "absent") == "absent"


def late_route(name: str, cls: str) -> bool:
    """Route du jeu arrivee en retard vers un probable deja abandonne. Renvoie True si c'est une
    etoile rare (trouvee apres coup : le saut auto se met en pause, la route du jeu est gardee)."""
    TRIED_AT.pop((name or "").lower(), None)
    kind = rare_kind(cls)
    note_result(name, "rare" if kind else "other")  # corrige le « absent » note trop tot
    if not kind:
        return False
    SKIPPED.discard(name)
    title = _L('● BLACK HOLE FOUND') if kind == "bh" else _L('✦ WOLF-RAYET FOUND')
    S.banner = (title, name, time.time() + 6.0, VIOLET if kind == "bh" else WR_BLUE, 3.0)  # 1.2.65
    S.native_dirty = True
    return True


def probable_entries() -> list[dict[str, Any]]:
    """Noms des boxels f, g, h proches, pas encore connus des bases ni ecartes."""
    from .constants import K_TD_PROB
    if not _setting_int(K_TD_PROB, TD_DEFAULTS[K_TD_PROB]) or not S.pos:
        return []
    want_bh, want_wr = enabled("bh"), enabled("wr")
    if not (want_bh or want_wr):
        return []
    pos = tuple(float(v) for v in S.pos)
    with _lock:
        radius = prob_radius()
        if _prob["at"] is None or math.dist(_prob["at"], pos) > 20.0 or _prob.get("r") != radius:
            try:
                _prob["cells"] = _cells(pos)
            except Exception as ex:
                logger.debug("Boxels probables : calcul impossible", exc_info=ex)
                _prob["cells"] = []
            _prob["at"] = pos
            _prob["r"] = radius  # 1.2.47 : portee changee dans les reglages -> nouveau calcul
        cells = list(_prob["cells"])
        nr = set(_not_rare_set())
        # 1.2.49 (cas de l'auteur, 2026-12-21 14:30 : 6 noms sur 15 deja essayes avant la relance
        # d'EDMC) : un nom note « absent » n'est plus repropose, meme apres une relance
        data = _chances_data()
        res = data.get("res", {})
        absent = {n for n in data.get("done", []) if res.get(n, "absent") == "absent"}
    from .verify import _verify_boxel
    with S.lock:
        dead = set(S.dead)
        mine = set(S.my_discovered)
        game = set(_game)
    out = []
    low = {m for m in PRIOR if chance(m) < PROB_MIN_CHANCE}  # 1.2.66
    for mass, prefix, centre, _d in cells:
        if mass in ("f", "g") and not want_bh:
            continue
        if mass in low:
            continue
        kept = 0
        for n in range(PROB_MAX_N):
            if kept >= PROB_PER_BOXEL:
                break
            name = f"{prefix}{n}"
            if name in nr or name in mine or name in game:
                continue
            # 1.2.38 : les numeros se suivent a partir de 0 ; un numero absent du jeu (saute) ->
            # les suivants n'existent pas non plus (cas de l'auteur : ZU-Y f0, f1, f2 essayes)
            if name in dead or name in SKIPPED or name in absent:
                break  # le jeu ne connait pas ce numero : les suivants non plus
            st = _verify_boxel(name)
            if st == "known":
                continue  # deja visite (connu des bases) : pas a decouvrir
            kept += 1
            if st not in ("unknown", "pending"):
                continue
            out.append({"name": name, "xyz": list(centre), "dist": math.dist(pos, centre),
                        "vstate": "unknown" if st == "unknown" else "pending",
                        "mass": mass, "prob": True,
                        "rare": "wr" if mass == "h" and not want_bh else "bh"})
    out.sort(key=lambda e: e["dist"])
    # chaque masse a sa place (sinon les boxels f, plus proches, prendraient tout et les h,
    # ou sont les Wolf-Rayet, ne sortiraient jamais), puis les plus proches
    picked: list[dict[str, Any]] = []
    for mass in ("h", "g", "f"):
        first = next((e for e in out if e["mass"] == mass), None)
        if first is not None:
            picked.append(first)
    picked += [e for e in out if e not in picked]
    # 1.2.36 : la meilleure chance apprise d'abord (Alt+n, ligne unique), puis la plus proche
    return sorted(picked[:PROB_SHOW], key=lambda e: (-round(chance(e["mass"]), 2), e["dist"]))


def prob_text(e: dict[str, Any]) -> str:
    if e.get("mass") == "h":
        what = _L('black hole or Wolf-Rayet?') if enabled("bh") and enabled("wr") else (
            _L('black hole?') if enabled("bh") else _L('Wolf-Rayet?'))
    else:
        what = _L('black hole?')
    pct = f"≈{chance(e.get('mass', '')) * 100:.0f} %"
    text = _L('{what} ({mass} boxel, {pct})').format(mass=e.get("mass", "?"), what=what, pct=pct)
    return text + (" · " + _L('checking...') if e.get("vstate") == "pending" else "")
