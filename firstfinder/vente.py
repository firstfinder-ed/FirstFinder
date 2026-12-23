"""« Vendre au plus près » (1.1.22, demande de l'auteur) : bouton « Carte » de la fenetre EDMC (1.1.26).

Cherche sur Spansh, autour de la position actuelle, deux endroits qui rachetent a la fois les
donnees d'exploration (Cartographie universelle) et d'exobiologie (Vista Genomics), avec une
plateforme a la taille du vaisseau :
  1. la station fixe la plus proche (station, avant-poste, base planetaire, megavaisseau) ;
  2. le porte-vaisseaux de joueur le plus proche (choix de l'auteur : toujours les deux choix).
« Y aller » remplit la destination et calcule l'itineraire, comme « Partir explorer ».
Une mini carte (1.1.24) montre toi, la station et le porte-vaisseaux ; zoom et deplacement (1.1.25) ;
Sol et son « Y aller », bouton « Carte » de la fenetre EDMC (1.1.26) ; 3 choix de chaque (1.1.29),
un seul par systeme (1.1.30).
"""
from __future__ import annotations

from .i18n import _L, fix
import threading
import tkinter as tk
from datetime import datetime, timezone
from typing import Any

from .core import S, _data_dir, _notify, _setting_int, logger
from .constants import K_SELL_UC, K_SELL_VG

STATIONS_URL = "https://spansh.co.uk/api/stations/search"
SERVICE_UC, SERVICE_VG = "Universal Cartographics", "Vista Genomics"
# 1.2.0 (choix de l'auteur) : stations ou l'on s'est pose et que le jeu montre en construction,
# endommagees ou en reparation : on n'y vend rien (vu a Michael Caine Memorial, seul le plein
# marchait). Spansh ne connait pas cet etat : seul le journal (Docked) le donne.
BAD_STATES = {"Construction", "Damaged", "UnderRepairs", "UnderAttack"}
AVOID_FILE = "stations_a_eviter.json"
_avoid: dict[str, dict[str, Any]] | None = None
CARRIER_TYPES = ["Drake-Class Carrier"]
FIXED_TYPES = [
    "Coriolis Starport", "Orbis Starport", "Ocellus Starport", "Dodec Starport", "Asteroid base",
    "Outpost", "Planetary Outpost", "Planetary Port", "Mega ship", "Settlement",
    "Surface Settlement",
]
PAGE = 25
PAGES = 4  # au plus 100 resultats lus pour trouver une plateforme a la bonne taille
CHOICES = 3  # 1.1.29 (demande de l'auteur) : 3 stations et 3 porte-vaisseaux
CARRIER_FRESH_DAYS = 30  # porte-vaisseaux vu depuis moins longtemps : prefere (il bouge)

# taille de plateforme (S, M, L) par vaisseau (Loadout « Ship ») ; absent = M
_SMALL = {
    "sidewinder", "eagle", "empire_eagle", "hauler", "adder", "viper", "viper_mkiv",
    "cobramkiii", "cobramkiv", "cobramkv", "diamondback", "diamondbackxl", "dolphin",
    "empire_courier", "vulture",
}
_LARGE = {
    "anaconda", "federation_corvette", "cutter", "type9", "type9_military", "belugaliner",
    "panthermkii", "type7",
}

BG, CARD, CYAN, TXT, DIM, SEP = "#11171a", "#172126", "#3fd0e0", "#e6eef0", "#8aa0a8", "#2a3a40"
ORANGE, YELLOW = "#ffa04d", "#ffd54a"
FONT = "Segoe UI"

_w: dict[str, Any] = {}


def pad_size(ship: str | None = None) -> str:
    s = str(ship if ship is not None else S.ship_type or "").lower()
    if s in _LARGE:
        return "L"
    if s in _SMALL:
        return "S"
    return "M"


def _pad_ok(row: dict[str, Any], size: str) -> bool:
    large = int(row.get("large_pads") or 0)
    medium = int(row.get("medium_pads") or 0)
    small = int(row.get("small_pads") or 0)
    if size == "L":
        return large > 0
    if size == "M":
        return large + medium > 0
    return large + medium + small > 0


def _wanted() -> list[str]:
    """Services voulus (cases de la carte) ; aucune case = les deux."""
    out = [s for s, k in ((SERVICE_UC, K_SELL_UC), (SERVICE_VG, K_SELL_VG)) if _setting_int(k, 1)]
    return out or [SERVICE_UC, SERVICE_VG]


def _has_services(row: dict[str, Any], wanted: list[str] | None = None) -> bool:
    names = {str(s.get("name") if isinstance(s, dict) else s) for s in row.get("services") or []}
    return set(wanted or _wanted()) <= names


def _key(system: str, station: str) -> str:
    return f"{system}|{station}".lower()


def _load_avoid() -> dict[str, dict[str, Any]]:
    global _avoid
    if _avoid is None:
        import json
        path = _data_dir() / AVOID_FILE
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            _avoid = data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            _avoid = {}
            if not path.exists():
                _seed_from_journals()
    return _avoid


def _seed_from_journals() -> None:
    """Premiere fois : les escales des derniers journaux du jeu remplissent la liste."""
    import json
    from .honk import _journal_dir
    folder = _journal_dir()
    if folder is None:
        return
    files = sorted(folder.glob("Journal.*.log"), key=lambda f: f.stat().st_mtime)[-40:]
    for path in files:
        try:
            with open(path, encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    if '"event":"Docked"' in line:
                        try:
                            on_docked(json.loads(line))
                        except ValueError:
                            pass
        except OSError:
            continue
    _save_avoid()


def _save_avoid() -> None:
    import json
    try:
        (_data_dir() / AVOID_FILE).write_text(
            json.dumps(_avoid or {}, ensure_ascii=False, indent=1), encoding="utf-8")
    except OSError as ex:
        logger.debug("Stations a eviter non enregistrees", exc_info=ex)


def on_docked(entry: dict[str, Any]) -> None:
    """Journal « Docked » : retient une station ou la vente est impossible, l'oublie des
    qu'elle refonctionne."""
    system, station = str(entry.get("StarSystem") or ""), str(entry.get("StationName") or "")
    if not system or not station:
        return
    services = {str(s).lower() for s in entry.get("StationServices") or []}
    state = str(entry.get("StationState") or "")
    info = {"system": system, "station": station, "state": state,
            "uc": "exploration" in services, "vg": "vistagenomics" in services,
            "at": str(entry.get("timestamp") or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))}
    avoid = _load_avoid()
    key = _key(system, station)
    if state in BAD_STATES or not (info["uc"] and info["vg"]):
        if avoid.get(key, {}).get("state") != state or key not in avoid:
            logger.info(f"Vente : {station} ({system}) retenue ({state or 'services'})")
        avoid[key] = info
        _save_avoid()
    elif key in avoid:
        avoid.pop(key, None)
        logger.info(f"Vente : {station} ({system}) refonctionne, retiree des stations a eviter")
        _save_avoid()


def _avoided(system: str, station: str, wanted: list[str]) -> str:
    """Raison d'ecarter cette station (vide si elle convient)."""
    info = _load_avoid().get(_key(system, station))
    if not info:
        return ""
    if info.get("state") in BAD_STATES:
        return str(info["state"])
    if (SERVICE_UC in wanted and not info.get("uc")) or (SERVICE_VG in wanted and not info.get("vg")):
        return "services"
    return ""


def _days(updated: str) -> float | None:
    try:
        t = datetime.fromisoformat(updated.replace("Z", "+00:00").replace(" ", "T"))
        if t.tzinfo is None:
            t = t.replace(tzinfo=timezone.utc)
        return (datetime.now(timezone.utc) - t).total_seconds() / 86400
    except (ValueError, TypeError):
        return None


def _search(session, xyz, carriers: bool, size: str) -> list[dict[str, Any]]:
    """Les CHOICES endroits les plus proches (stations fixes ou porte-vaisseaux) qui conviennent.
    Porte-vaisseaux : d'abord ceux vus depuis moins de CARRIER_FRESH_DAYS jours, completes au
    besoin par les plus proches tout court (ils ont pu partir : leur date est affichee)."""
    fresh: list[dict[str, Any]] = []
    stale: list[dict[str, Any]] = []
    wanted = _wanted()
    for page in range(PAGES):
        payload = {
            "filters": {"services": [{"name": s} for s in wanted],
                        "type": {"value": CARRIER_TYPES if carriers else FIXED_TYPES}},
            "sort": [{"distance": {"direction": "asc"}}], "size": PAGE, "page": page,
            "reference_coords": {"x": xyz[0], "y": xyz[1], "z": xyz[2]},
        }
        resp = session.post(STATIONS_URL, json=payload, timeout=30)
        resp.raise_for_status()
        rows = (resp.json() or {}).get("results") or []
        for r in rows:
            if not _has_services(r, wanted) or not _pad_ok(r, size):
                continue
            why = _avoided(str(r.get("system_name") or ""), str(r.get("name") or ""), wanted)
            if why:
                _w["skipped"] = _w.get("skipped", 0) + 1
                logger.info(f"Vente : {r.get('name')} ecartee ({why}, vu par toi)")
                continue
            if ("Carrier" in str(r.get("type") or "")) != carriers:
                continue
            found = {
                "station": str(r.get("name") or "?"), "system": str(r.get("system_name") or "?"),
                "xyz": (float(r.get("system_x") or 0), float(r.get("system_y") or 0),
                        float(r.get("system_z") or 0)),
                "dist": float(r.get("distance") or 0),
                "ls": float(r.get("distance_to_arrival") or 0),
                "type": str(r.get("type") or ""), "planet": bool(r.get("is_planetary")),
                "pads": (int(r.get("large_pads") or 0), int(r.get("medium_pads") or 0),
                         int(r.get("small_pads") or 0)),
                "updated": str(r.get("updated_at") or ""),
            }
            # 1.1.30 (demande de l'auteur) : un seul endroit par systeme, le plus pres de l'arrivee
            same = next((f for f in fresh + stale if f["system"] == found["system"]), None)
            if same is not None:
                if found["ls"] < same["ls"]:
                    (fresh if same in fresh else stale)[(fresh if same in fresh else stale)
                                                       .index(same)] = found
                continue
            age = _days(found["updated"])
            if not carriers or (age is not None and age <= CARRIER_FRESH_DAYS):
                fresh.append(found)
            else:
                stale.append(found)
        if len(fresh) >= CHOICES:  # page finie : les autres stations du dernier systeme vues
            return fresh[:CHOICES]
        if len(rows) < PAGE:
            break
    return sorted(fresh + stale[:CHOICES - len(fresh)], key=lambda f: f["dist"])


def _worker(xyz, size: str, gen: int = 0) -> None:
    from .net import _new_session
    out: dict[str, Any] = {}
    try:
        session = _new_session()
        out["fixed"] = _search(session, xyz, False, size)
        out["carrier"] = _search(session, xyz, True, size)
    except Exception as ex:
        logger.info(f"Vendre au plus près : recherche Spansh impossible ({str(ex)[:80]})")
        out["error"] = _L('Spansh is not answering, try again in a moment.')
    logger.info(
        "Vendre au plus près : "
        + " ; ".join(f"{k} = " + ", ".join(f"{v['station']} ({v['system']}, {v['dist']:.0f} al)"
                                           for v in lst)
                     for k, lst in out.items() if isinstance(lst, list))
    )
    if gen == _w.get("gen", 0):  # une recherche plus recente (case changee) l'emporte
        _w["result"] = out


# ----------------------------------------------------------------- textes
def _age(updated: str) -> str:
    days = _days(updated)
    if days is None:
        return ""
    if days < 1:
        return _L('seen today')
    return _L('seen {days:.0f} d ago').format(days=days)


def _kind(r: dict[str, Any]) -> str:
    t = r["type"]
    if "Carrier" in t:
        return _L("fleet carrier")
    if r["planet"] or "Planetary" in t or "Settlement" in t:
        return _L('planetary base')
    if "Mega" in t:
        return _L('megaship')
    if "Outpost" in t:
        return _L("outpost")
    return _L("station")


def _pads(r: dict[str, Any]) -> str:
    large, medium, small = r["pads"]
    return _L('L pad') if large else _L('M pad') if medium else _L('S pad')


def _lines(r: dict[str, Any]) -> list[tuple[str, str]]:
    ls = f"{r['ls']:,.0f} ls".replace(",", " ")
    al = f"{r['dist']:,.0f} {_L('ly')}".replace(",", " ")
    extra = [_kind(r), _pads(r), _L('{ls} from arrival').format(ls=ls)]
    if "Carrier" in r["type"]:
        extra.append(_age(r["updated"]))
    return [(r["station"], "name"), (f"{r['system']}  ·  {al}", "sys"),
            (" · ".join(x for x in extra if x), "dim")]


# ----------------------------------------------------------------- mini carte (1.1.24)
# Demande de l'auteur : voir ou l'on part avant de cliquer « Y aller », comme dans Partir explorer.
MAP_W, MAP_H = 900, 300
SPACE = "#05080a"
VIOLET = "#d78cff"
SEP = "#2a3a40"
_cols: dict[tuple[int, int], dict[str, Any]] = {}


def _sector_cols() -> dict[tuple[int, int], dict[str, Any]]:
    """Fond de la carte : secteur le moins parcouru de chaque colonne (vue de dessus)."""
    from . import secteurs
    if not _cols and secteurs.ready():
        for s in secteurs.sectors():
            key = (s["cell"][0], s["cell"][2])
            if key not in _cols or s["note"] < _cols[key]["note"]:
                _cols[key] = s
    return _cols


def _fit(points: list) -> None:
    """Cadre la vue sur les points (toi, station, porte-vaisseaux) avec de la marge."""
    xs = [p[0] for p in points]
    zs = [p[2] for p in points]
    span = max((max(xs) - min(xs)) * 1.45, (max(zs) - min(zs)) * 1.5 * MAP_W / MAP_H, 600.0)
    _w["view"] = ((min(xs) + max(xs)) / 2, (min(zs) + max(zs)) / 2, span)


def _px(x: float, z: float) -> tuple[float, float]:
    cx, cz, span = _w["view"]
    k = MAP_W / span
    return MAP_W / 2 + (x - cx) * k, MAP_H / 2 - (z - cz) * k


def _al(v: float) -> str:
    return f"{v:,.0f} {_L('ly')}".replace(",", " ")


def _tag(c, x: float, y: float, text: str, color: str) -> None:
    """Etiquette sur un cartouche sombre borde de sa couleur (meme style que Partir explorer).
    Les etiquettes ne se chevauchent pas : a droite ou a gauche du point, decalees en hauteur,
    reliees au point par un trait (1.1.26, 1.1.29)."""
    boxes = _w.setdefault("boxes", [])
    tries = [(dy, side) for dy in (0, -24, 24, -48, 48, -72, 72, -96, 96) for side in (1, -1)]
    for k, (dy, side) in enumerate(tries):
        item = c.create_text(x + 10 * side, y + dy, text=text, fill=color,
                             anchor=(tk.W if side > 0 else tk.E), font=(FONT, 9, "bold"))
        x1, y1, x2, y2 = c.bbox(item)
        box = (x1 - 6, y1 - 3, x2 + 6, y2 + 3)
        inside = box[0] >= 2 and box[2] <= MAP_W - 2 and box[1] >= 2 and box[3] <= MAP_H - 2
        free = not any(box[0] < o[2] and o[0] < box[2] and box[1] < o[3] and o[1] < box[3]
                       for o in boxes)
        if (inside and free) or k == len(tries) - 1:
            break
        c.delete(item)
    boxes.append(box)
    if dy:
        c.create_line(x, y, (box[0] if side > 0 else box[2]), (box[1] + box[3]) / 2, fill=color)
    c.create_rectangle(*box, fill=BG, outline=color)
    c.tag_raise(item)


def _scale(c) -> None:
    span = _w["view"][2]
    step = next((v for v in (50, 100, 200, 250, 500, 1000, 2000, 5000, 10000, 20000)
                 if v * MAP_W / span >= 70), 20000)
    w = step * MAP_W / span
    y = MAP_H - 14
    c.create_line(12, y, 12 + w, y, fill=DIM, width=2)
    c.create_line(12, y - 4, 12, y + 4, fill=DIM)
    c.create_line(12 + w, y - 4, 12 + w, y + 4, fill=DIM)
    c.create_text(18 + w, y, text=_al(step), fill=DIM, anchor=tk.W, font=(FONT, 8))


def _core_arrow(c) -> None:
    """Petite fleche dans le coin : direction du centre de la galaxie (Sgr A*)."""
    from . import secteurs
    cx, cz, _span = _w["view"]
    dx, dz = secteurs.SGR_A[0] - cx, secteurs.SGR_A[2] - cz
    n = (dx * dx + dz * dz) ** 0.5
    if n < 1:
        return
    ox, oy = MAP_W - 34, 24
    ux, uy = dx / n, -dz / n
    c.create_line(ox - ux * 12, oy - uy * 12, ox + ux * 12, oy + uy * 12, fill=DIM, width=2,
                  arrow=tk.LAST)
    c.create_text(ox, oy + 20, text="Sgr A*", fill=DIM, font=(FONT, 8))


def _draw_map(res: dict[str, Any] | None) -> None:
    """Prepare les reperes (toi, station, porte-vaisseaux), cadre la vue sur eux, puis dessine."""
    if _w.get("canvas") is None or not S.pos:
        return
    me = tuple(S.pos)
    marks = []  # (point, couleur, etiquette)
    for key, color, label in (("fixed", ORANGE, "Station"), ("carrier", VIOLET, _L('Fleet carrier'))):
        for n, r in enumerate((res or {}).get(key) or [], 1):
            if r.get("xyz"):
                marks.append((tuple(r["xyz"]), color, f"{label} {n} · {_al(r['dist'])}", n == 1))
    _w["marks"] = marks
    _w["waiting"] = res is None
    _recenter()


def _recenter() -> None:
    """Vue cadree sur toi, Sol et les reperes (a l'ouverture et au double-clic) : les points
    restent tous visibles (1.1.26, demande de l'auteur)."""
    me = tuple(S.pos)
    marks = _w.get("marks") or []
    _fit([me, SOL] + [m[0] for m in marks])
    _redraw()


# zoom a la molette et deplacement a la souris (1.1.25, demande de l'auteur), comme Partir explorer
SPAN_MIN, SPAN_MAX = 150.0, 120000.0


def _world(px: float, py: float) -> tuple[float, float]:
    cx, cz, span = _w["view"]
    k = span / MAP_W
    return cx + (px - MAP_W / 2) * k, cz - (py - MAP_H / 2) * k


def _zoom(ev, direction: int) -> None:
    cx, cz, span = _w["view"]
    wx, wz = _world(ev.x, ev.y)
    new = max(SPAN_MIN, min(SPAN_MAX, span * (0.8 if direction > 0 else 1.25)))
    k = new / span
    _w["view"] = (wx - (wx - cx) * k, wz - (wz - cz) * k, new)  # le point sous la souris reste
    _redraw()


def _on_press(ev) -> None:
    _w["drag"] = (ev.x, ev.y, _w["view"])


def _on_drag(ev) -> None:
    d = _w.get("drag")
    if not d:
        return
    x0, y0, (cx, cz, span) = d
    k = span / MAP_W
    _w["view"] = (cx - (ev.x - x0) * k, cz + (ev.y - y0) * k, span)
    _redraw()


SOL = (0.0, 0.0, 0.0)
WHITE = "#e8eef0"


def _sol_dist(me) -> float:
    return sum((me[i] - SOL[i]) ** 2 for i in range(3)) ** 0.5


def _sol(c, me) -> None:
    """Sol sur la carte (1.1.26, demande de l'auteur) ; hors de la vue : fleche au bord vers Sol."""
    x, y = _px(SOL[0], SOL[2])
    label = _L('Sol · {v1}').format(v1=_al(_sol_dist(me)))
    if 0 <= x <= MAP_W and 0 <= y <= MAP_H:
        c.create_oval(x - 5, y - 5, x + 5, y + 5, fill=WHITE, outline=BG, width=2)
        _tag(c, x, y, label, WHITE)
        return
    cx, cy = MAP_W / 2, MAP_H / 2
    dx, dy = x - cx, y - cy
    k = min((MAP_W / 2 - 22) / abs(dx) if dx else 1e9, (MAP_H / 2 - 22) / abs(dy) if dy else 1e9)
    ex, ey = cx + dx * k, cy + dy * k
    n = (dx * dx + dy * dy) ** 0.5
    ux, uy = dx / n, dy / n
    c.create_line(ex - ux * 16, ey - uy * 16, ex + ux * 6, ey + uy * 6, fill=WHITE, width=2,
                  arrow=tk.LAST)
    item = c.create_text(ex - ux * 22, ey - uy * 22, text=label, fill=WHITE, font=(FONT, 8, "bold"),
                         anchor=("e" if ux > 0.3 else "w" if ux < -0.3 else "center"))
    x1, y1, x2, y2 = c.bbox(item)
    c.create_rectangle(x1 - 4, y1 - 2, x2 + 4, y2 + 2, fill=BG, outline=WHITE)
    c.tag_raise(item)


def _redraw() -> None:
    c = _w.get("canvas")
    if c is None or not S.pos or "view" not in _w:
        return
    from . import secteurs
    from .carte_explorer import _color
    me = tuple(S.pos)
    marks = _w.get("marks") or []
    c.delete("all")
    _w["boxes"] = []
    span = _w["view"][2]
    edge = SPACE if MAP_W * secteurs.SECTOR / span > 6 else ""
    for (gx, gz), sec in _sector_cols().items():
        x0 = secteurs.ORIGIN[0] + gx * secteurs.SECTOR
        z0 = secteurs.ORIGIN[2] + gz * secteurs.SECTOR
        a, b = _px(x0, z0 + secteurs.SECTOR)
        d, e = _px(x0 + secteurs.SECTOR, z0)
        if d < 0 or a > MAP_W or e < 0 or b > MAP_H:
            continue
        c.create_rectangle(a, b, d, e, fill=_color(sec["note"]), outline=edge)
    mx, my = _px(me[0], me[2])
    for p, color, _label, first in marks:
        if first:  # pointilles vers le plus proche de chaque sorte seulement (lisibilite)
            x, y = _px(p[0], p[2])
            c.create_line(mx, my, x, y, fill=color, width=2, dash=(6, 4))
    for p, color, label, first in marks:
        x, y = _px(p[0], p[2])
        r = 6 if first else 4
        c.create_oval(x - r, y - r, x + r, y + r, fill=color, outline=BG, width=2)
        _tag(c, x, y, label, color)
    _sol(c, me)
    for rad in (11, 6):
        c.create_oval(mx - rad, my - rad, mx + rad, my + rad, outline=CYAN, width=2)
    c.create_oval(mx - 2, my - 2, mx + 2, my + 2, fill=CYAN, outline=CYAN)
    _tag(c, mx, my, _L('You'), CYAN)
    if _w.get("waiting"):
        c.create_text(MAP_W / 2, MAP_H - 30, text=_L('Searching Spansh...'), fill=DIM,
                      font=(FONT, 10))
    _scale(c)
    _core_arrow(c)
    c.create_text(MAP_W - 8, MAP_H - 8, anchor=tk.SE, fill=DIM, font=(FONT, 8),
                  text=_L('wheel: zoom · drag: move · double-click: reset view'))


# ----------------------------------------------------------------- fenetre
def open_window(parent) -> None:
    from .core import _set_message
    if not S.pos:
        _set_message(_L('Refuel nearby: position unknown, make a jump first'))
        return
    top = _w.get("top")
    try:
        if top is not None:
            top.destroy()
    except tk.TclError:
        pass
    top = tk.Toplevel(parent, background=BG)
    top.title(_L('FirstFinder - Refuel nearby'))
    top.attributes("-topmost", True)
    _w.clear()
    _w["top"] = top
    size = pad_size()
    tk.Label(top, text=_L('Refuel nearby'), bg=BG, fg=TXT, font=(FONT, 14, "bold")).pack(
        anchor="w", padx=12, pady=(10, 0))
    # 1.2.0 (choix de l'auteur) : ce que l'on veut vendre, avec les noms du jeu
    checks = tk.Frame(top, bg=BG)
    checks.pack(anchor="w", padx=12, pady=(4, 0))
    tk.Label(checks, text=_L('I want to sell:'), bg=BG, fg=TXT, font=(FONT, 10)).pack(side="left")
    _w["vars"] = {}
    for key, label in ((K_SELL_UC, _L('Universal Cartographics (exploration data)')),
                       (K_SELL_VG, _L('Vista Genomics (exobiology)'))):
        var = tk.IntVar(value=1 if _setting_int(key, 1) else 0)
        _w["vars"][key] = var
        tk.Checkbutton(checks, text=label, variable=var, bg=BG, fg=TXT, selectcolor=CARD,
                       activebackground=BG, activeforeground=TXT, font=(FONT, 10), highlightthickness=0,
                       command=lambda k=key: _on_check(k)).pack(side="left", padx=(8, 0))
    sub_lbl = tk.Label(top, bg=BG, fg=DIM, font=(FONT, 9), justify="left")
    sub_lbl.pack(anchor="w", padx=12, pady=(2, 8))
    _w["sub"] = sub_lbl
    row = tk.Frame(top, bg=BG)
    row.pack(padx=12, pady=(0, 6))
    _w["cards"] = {}
    for key, title in (("fixed", "Station"), ("carrier", _L('Fleet carrier'))):
        card = tk.Frame(row, bg=CARD, highlightthickness=1, highlightbackground=CYAN)
        card.pack(side="left", padx=6, fill="y")
        tk.Label(card, text=title, bg=CARD, fg=CYAN, font=(FONT, 11, "bold")).pack(
            anchor="w", padx=10, pady=(8, 2))
        body = tk.Frame(card, bg=CARD, width=320, height=90)
        body.pack(anchor="w", padx=10, pady=(0, 8), fill="x")
        tk.Label(body, text=_L('Searching Spansh...'), bg=CARD, fg=DIM, font=(FONT, 10)).pack(
            anchor="w")
        _w["cards"][key] = body
    canvas = tk.Canvas(top, width=MAP_W, height=MAP_H, bg=SPACE, highlightthickness=1,
                       highlightbackground=CYAN)
    canvas.pack(padx=12, pady=(4, 6))
    _w["canvas"] = canvas
    canvas.bind("<ButtonPress-1>", _on_press)
    canvas.bind("<B1-Motion>", _on_drag)
    canvas.bind("<ButtonRelease-1>", lambda _e: _w.__setitem__("drag", None))
    canvas.bind("<Double-Button-1>", lambda _e: _recenter())
    canvas.bind("<MouseWheel>", lambda e: _zoom(e, 1 if e.delta > 0 else -1))
    canvas.bind("<Button-4>", lambda e: _zoom(e, 1))   # molette sous Linux
    canvas.bind("<Button-5>", lambda e: _zoom(e, -1))
    sol_row = tk.Frame(top, bg=BG)
    sol_row.pack(fill="x", padx=12, pady=(0, 4))
    tk.Label(sol_row, bg=BG, fg=WHITE, font=(FONT, 10, "bold"),
             text=_L('Sol · {v1}').format(v1=_al(_sol_dist(tuple(S.pos))))).pack(side="left")
    tk.Label(sol_row, bg=BG, fg=DIM, font=(FONT, 9),
             text=_L('  back to the centre of the bubble')).pack(side="left")
    tk.Button(sol_row, text=_L('Go'), command=_go_sol).pack(side="left", padx=(10, 0))
    _draw_map(None)
    tk.Label(top, bg=BG, fg=DIM, font=(FONT, 9), justify="left", text=(
        _L('A fleet carrier belongs to a player: it may have moved since the date shown and may take a tax on the sale.'))).pack(anchor="w", padx=12, pady=(0, 10))
    _launch()


def _subtitle() -> str:
    wanted = _wanted()
    where = S.current or _L('your position')
    size = pad_size()
    if len(wanted) == 2:
        return _L('Exploration and exobiology in the same place, pad {size} or larger, from {where}.').format(size=size, where=where)
    if wanted == [SERVICE_UC]:
        return _L('Exploration data, pad {size} or larger, from {where}.').format(size=size, where=where)
    return _L('Exobiology, pad {size} or larger, from {where}.').format(size=size, where=where)


def _launch() -> None:
    """(Re)lance la recherche Spansh avec les cases actuelles."""
    top = _w.get("top")
    if top is None:
        return
    _w["result"] = None
    _w["skipped"] = 0
    _w["gen"] = _w.get("gen", 0) + 1
    try:
        _w["sub"].configure(text=_subtitle())
        for body in _w["cards"].values():
            for child in body.winfo_children():
                child.destroy()
            tk.Label(body, text=_L('Searching Spansh...'), bg=CARD, fg=DIM, font=(FONT, 10)).pack(
                anchor="w")
    except (tk.TclError, KeyError):
        return
    threading.Thread(target=_worker, args=(S.pos, pad_size(), _w["gen"]),
                     name="FirstFinder-vente", daemon=True).start()
    top.after(300, _poll)


def _on_check(key: str) -> None:
    """Case cochee ou decochee : reglage enregistre, nouvelle recherche. Au moins une case reste
    cochee (rien a vendre n'a pas de sens)."""
    from config import config
    vars_ = _w.get("vars") or {}
    if not any(v.get() for v in vars_.values()):
        vars_[key].set(1)
        return
    for k, v in vars_.items():
        config.set(k, int(v.get()))
    _launch()


def _poll() -> None:
    top = _w.get("top")
    if top is None:
        return
    try:
        if not top.winfo_exists():
            return
    except tk.TclError:
        return
    res = _w.get("result")
    if res is None:
        top.after(300, _poll)
        return
    colors = {"name": ORANGE, "sys": TXT, "dim": DIM}
    fonts = {"name": (FONT, 11, "bold"), "sys": (FONT, 10), "dim": (FONT, 9)}
    for key, body in _w["cards"].items():
        for child in body.winfo_children():
            child.destroy()
        found = res.get(key) or []
        if not found:
            text = res.get("error") or _L('Nothing found nearby.')
            tk.Label(body, text=text, bg=CARD, fg=DIM, font=(FONT, 10)).pack(anchor="w")
            continue
        for n, r in enumerate(found, 1):  # 1.1.29 : 3 choix, chacun avec son « Y aller »
            if n > 1:
                tk.Frame(body, bg=SEP, height=1).pack(fill="x", pady=6)
            entry = tk.Frame(body, bg=CARD)
            entry.pack(fill="x")
            text_col = tk.Frame(entry, bg=CARD)
            text_col.pack(side="left", anchor="w")
            for i, (text, role) in enumerate(_lines(r)):
                tk.Label(text_col, text=f"{n}. {text}" if i == 0 else text, bg=CARD,
                         fg=colors[role], font=fonts[role]).pack(anchor="w")
            tk.Button(entry, text=_L('Go'), command=lambda r=r: _go(r)).pack(
                side="right", anchor="center", padx=(10, 0))
    n = _w.get("skipped", 0)
    if n:
        try:
            _w["sub"].configure(text=_subtitle() + "\n" + fix(_L('{n} station(s) left out: under construction, damaged or without these services when you docked there.').format(n=n)))
        except (tk.TclError, KeyError):
            pass
    _draw_map(res)


def _go_sol() -> None:
    """« Y aller » vers Sol (1.1.26, demande de l'auteur)."""
    _go({"station": "Sol", "system": "Sol", "xyz": SOL, "dist": _sol_dist(tuple(S.pos)),
         "type": "Sol", "planet": False})


def _go(r: dict[str, Any]) -> None:
    """Destination = le systeme de la station, puis itineraire (comme Partir explorer)."""
    from . import itineraire
    from .constants import K_ROUTE_SPANSH
    from .core import _setting_int
    from .route import _request_route_scan
    S.dest = {"name": r["system"], "xyz": list(r["xyz"])}
    if r["type"] == "Sol":
        S.dest_msg = _L('Sale: Sol ({v1:.0f} ly)').format(v1=r['dist'])
    else:
        S.dest_msg = _L('Sale: {v1} ({v2}, {v3}, {v4:.0f} ly)').format(v1=r['station'], v2=_kind(r), v3=r['system'], v4=r['dist'])
    S.explore_name = r["system"]  # repris par le thread Tk (champ Destination + reglage)
    with S.lock:
        S.route_spheres = []
    _request_route_scan(force=True)
    if _setting_int(K_ROUTE_SPANSH, 1):
        itineraire.plot(r["system"], tuple(r["xyz"]))
    logger.info(f"Vendre au plus près : départ vers {r['station']} ({r['system']})")
    _notify()
    try:
        _w["top"].destroy()
    except (tk.TclError, KeyError, AttributeError):
        pass
