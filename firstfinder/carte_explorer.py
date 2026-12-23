"""Fenetre « Partir explorer » (0.73.0, aperçu valide par l'auteur) : carte de la galaxie et
trois propositions de voyage, du plus pres au plus loin, plus un point choisi a la main.

- Carte vue de dessus (secteurs EDAstro, comme le grand voyage) : vert = peu parcouru,
  rouge = tres parcouru. Molette = zoom autour de la souris, glisser = deplacer, survol =
  nom du secteur et nombre de systemes connus.
- 1 Proche : un systeme probablement vierge dans un secteur peu parcouru (2 500 - 9 000 al).
- 2 Moyen : voyage d'environ 10 000 al de secteurs peu parcourus.
- 3 Lointain : voyage d'environ 40 000 al.
- 4 Manuel : « Choisir sur la carte » puis clic sur un point de la galaxie.
« Precedent / Suivant » parcourent les propositions de chaque type, « Y aller » lance
l'itineraire (saut auto). Les calculs sont ceux de `voyage.py` et de `route._explore_worker`.
Code ecrit pour FirstFinder.
"""
from __future__ import annotations

from .i18n import _L, fix
import math
import threading
import tkinter as tk
from typing import Any

from . import secteurs, voyage
from .constants import ED_ORANGE_LIGHT
from .core import S, logger

MAP = 600
BG, CARD, CYAN, TXT, DIM, SEP = "#11171a", "#172126", "#3fd0e0", "#e6eef0", "#8aa0a8", "#2a3a40"
SPACE = "#05080a"
COLORS = ("#4fd8ff", "#ffa04d", "#d78cff", "#ffffff")
TITLES = (_L('Near'), _L('Medium'), _L('Far'), _L('Manual'))
LENGTHS = (0, 10000.0, 40000.0)
GALAXY = (0.0, 25000.0, 92000.0)  # centre x, centre z, largeur : galaxie entiere
SPAN_MIN, SPAN_MAX = 2500.0, 120000.0
FONT = "Segoe UI"

_w: dict[str, Any] = {}


# ----------------------------------------------------------------- geometrie de la vue
def _px(x: float, z: float) -> tuple[float, float]:
    cx, cz, span = _w["view"]
    return ((x - (cx - span / 2)) / span * MAP, ((cz + span / 2) - z) / span * MAP)


def _world(px: float, py: float) -> tuple[float, float]:
    cx, cz, span = _w["view"]
    return (cx - span / 2 + px / MAP * span, cz + span / 2 - py / MAP * span)


def _color(note: float, muted: bool = True) -> str:
    """-3 (vierge) -> vert ; +1,5 (tres parcouru) -> rouge. Attenuee sur la carte (0.73.1) :
    le fond ne doit pas couvrir ta position ni les trajets."""
    t = max(0.0, min(1.0, (note + 3.0) / 4.5))
    if t < 0.5:
        r, g = int(510 * t), 230
    else:
        r, g = 230, int(230 * (1 - t) * 2)
    r, g, b = min(r, 255), max(g, 0), 0x30
    if muted:
        r, g, b = (int(v * 0.55 + 0x0b * 0.45) for v in (r, g, b))
    return f"#{r:02x}{g:02x}{b:02x}"


def _dim(hexcol: str) -> str:
    """Couleur d'un trajet non choisi : meme teinte, bien plus sombre."""
    r, g, b = (int(hexcol[k:k + 2], 16) for k in (1, 3, 5))
    return f"#{int(r * .45):02x}{int(g * .45):02x}{int(b * .45):02x}"


def _ensure_pos() -> None:
    """Position connue meme si le jeu n'a encore rien ecrit depuis le lancement d'EDMC : on
    relit le dernier saut (FSDJump, Location, CarrierJump) des journaux du jeu."""
    if S.pos:
        return
    import json
    from .honk import _journal_dir
    folder = _journal_dir()
    if folder is None:
        return
    files = sorted(folder.glob("Journal.*.log"), key=lambda f: f.stat().st_mtime, reverse=True)
    for path in files[:4]:
        last = None
        try:
            with open(path, encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    if '"StarPos"' in line:
                        last = line
        except OSError:
            continue
        if last:
            try:
                e = json.loads(last)
            except ValueError:
                continue
            pos = e.get("StarPos")
            if pos and len(pos) == 3:
                S.pos = (float(pos[0]), float(pos[1]), float(pos[2]))
                if not S.current and e.get("StarSystem"):
                    S.current = str(e["StarSystem"])
                return


def _al(v: float) -> str:
    return f"{v:,.0f} {_L('ly')}".replace(",", " ")


# ----------------------------------------------------------------- fenetre
def open_window(parent) -> None:
    top = _w.get("top")
    if top is not None:
        try:
            top.deiconify()
            top.lift()
            return
        except tk.TclError:
            pass
    top = tk.Toplevel(parent, background=BG)
    top.title(_L('FirstFinder - Map'))
    top.protocol("WM_DELETE_WINDOW", _close)
    _w.clear()
    _w.update(top=top, view=GALAXY, lists=[[], [], [], []], idx=[0, 0, 0, 0], manual=None,
              picking=False, ready=False, busy=False, result=None, cols=None, drag=None,
              fitted=False, sel=0)
    _ensure_pos()
    tk.Label(top, text=_L('Map'), bg=BG, fg=TXT, font=(FONT, 14, "bold")).grid(
        row=0, column=0, sticky=tk.W, padx=12, pady=(10, 0))
    where = tk.Frame(top, bg=BG)
    where.grid(row=1, column=0, columnspan=2, sticky=tk.W, padx=12, pady=(2, 8))
    tk.Label(where, text="●", bg=BG, fg=CYAN, font=(FONT, 11)).pack(side=tk.LEFT)
    _w["where"] = tk.Label(where, text="", bg=BG, fg=TXT, font=(FONT, 10))
    _w["where"].pack(side=tk.LEFT, padx=(4, 16))
    tk.Label(where, bg=BG, fg=DIM, font=(FONT, 9), text=(
        _L('Click a suggestion to see it on the map · wheel: zoom · drag: move'))).pack(side=tk.LEFT)
    _where_text()
    c = tk.Canvas(top, width=MAP, height=MAP, background=SPACE, highlightthickness=1,
                  highlightbackground=CYAN)
    c.grid(row=2, column=0, padx=(12, 8), pady=4)
    _w["canvas"] = c
    c.bind("<ButtonPress-1>", _on_press)
    c.bind("<B1-Motion>", _on_drag)
    c.bind("<ButtonRelease-1>", _on_release)
    c.bind("<Motion>", _on_motion)
    c.bind("<Leave>", lambda _e: c.delete("tip"))
    c.bind("<MouseWheel>", lambda e: _zoom(e, 1 if e.delta > 0 else -1))
    c.bind("<Button-4>", lambda e: _zoom(e, 1))   # molette sous Linux
    c.bind("<Button-5>", lambda e: _zoom(e, -1))
    legend = tk.Canvas(top, width=MAP, height=24, background=BG, highlightthickness=0)
    legend.grid(row=3, column=0, padx=(12, 8), sticky=tk.W)
    legend.create_text(2, 12, text=_L("pristine"), fill=DIM, anchor=tk.W, font=(FONT, 9))
    for i in range(200):
        legend.create_rectangle(58 + i, 6, 59 + i, 18, fill=_color(-3 + 4.5 * i / 199), outline="")
    legend.create_text(264, 12, text=_L('heavily travelled'), fill=DIM, anchor=tk.W, font=(FONT, 9))
    bar = tk.Frame(top, bg=BG)
    bar.grid(row=4, column=0, sticky=tk.W, padx=12, pady=(2, 10))
    _button(bar, _L('Center on me'), _center_me).pack(side=tk.LEFT, padx=(0, 6))
    _button(bar, _L('Whole galaxy'), _whole).pack(side=tk.LEFT)
    side = tk.Frame(top, bg=BG)
    side.grid(row=2, column=1, rowspan=3, sticky=tk.N, padx=(0, 12), pady=4)
    # 1.2.71 (auteur) : titre « Itineraire » au-dessus des propositions
    tk.Label(side, text=_L('Route'), bg=BG, fg=TXT, font=(FONT, 12, "bold")).pack(anchor=tk.W, pady=(0, 6))
    _w["cards"] = [_card(side, i) for i in range(4)]
    opts = tk.Frame(side, bg=BG)
    opts.pack(fill=tk.X)
    _w["loop"] = tk.IntVar(value=0)
    for text, val in ((_L('One way'), 0), (_L('Loop (back to start)'), 1)):
        tk.Radiobutton(opts, text=text, value=val, variable=_w["loop"], command=_recompute,
                       bg=BG, fg=TXT, selectcolor=CARD, activebackground=BG,
                       activeforeground=TXT, highlightthickness=0, borderwidth=0,
                       font=(FONT, 9)).pack(anchor=tk.W)
    _w["status"] = tk.Label(side, bg=BG, fg=DIM, font=(FONT, 9), justify=tk.LEFT,
                            wraplength=280, text="")
    _w["status"].pack(fill=tk.X, pady=(8, 0))
    secteurs.load()
    _poll()


def _close() -> None:
    top = _w.pop("top", None)
    if top is not None:
        try:
            top.destroy()
        except tk.TclError:
            pass


def _button(parent, text: str, command, accent: bool = False):
    return tk.Button(
        parent, text=text, command=command, relief=tk.FLAT, padx=10, cursor="hand2",
        bg=CYAN if accent else SEP, fg=SPACE if accent else TXT,
        activebackground="#6fe3ef" if accent else "#3a4d55",
        activeforeground=SPACE if accent else TXT,
        font=(FONT, 9, "bold") if accent else (FONT, 9),
    )


def _card(parent, i: int) -> dict[str, Any]:
    f = tk.Frame(parent, bg=CARD, highlightthickness=2, highlightbackground=SEP, cursor="hand2")
    f.pack(fill=tk.X, pady=(0, 10))
    head = tk.Frame(f, bg=CARD)
    head.pack(fill=tk.X, padx=10, pady=(8, 2))
    tk.Label(head, text=str(i + 1), bg=COLORS[i], fg=SPACE, width=2,
             font=(FONT, 10, "bold")).pack(side=tk.LEFT)
    tk.Label(head, text=TITLES[i], bg=CARD, fg=TXT, font=(FONT, 11, "bold")).pack(
        side=tk.LEFT, padx=6)
    sub = tk.Label(head, text="", bg=CARD, fg=DIM, font=(FONT, 9))
    sub.pack(side=tk.LEFT)
    lines = []
    for k in range(3):
        lab = tk.Label(f, text="", bg=CARD, fg=TXT if k == 0 else DIM, font=(FONT, 9),
                       anchor=tk.W, justify=tk.LEFT, wraplength=270)
        lab.pack(fill=tk.X, padx=10)
        lines.append(lab)
    row = tk.Frame(f, bg=CARD)
    row.pack(fill=tk.X, padx=10, pady=(6, 8))
    if i < 3:
        _button(row, _L('◂ Previous'), lambda: _step(i, -1)).pack(side=tk.LEFT)
        _button(row, _L('Next ▸'), lambda: _step(i, 1)).pack(side=tk.LEFT, padx=(4, 0))
    else:
        _w["pick"] = _button(row, _L('⌖ Pick on the map'), _start_pick)
        _w["pick"].pack(side=tk.LEFT)
    go = _button(row, _L('Go'), lambda: _go(i), accent=True)
    go.pack(side=tk.RIGHT)
    card = {"frame": f, "sub": sub, "lines": lines, "go": go, "row": row}
    for w in (f, head, sub, *lines, *head.winfo_children()):
        w.bind("<Button-1>", lambda _e, k=i: _select(k))
    return card


# ----------------------------------------------------------------- calculs (fil a part)
def _poll() -> None:
    """Attend les secteurs EDAstro, puis les propositions calculees dans un fil a part."""
    top = _w.get("top")
    if top is None:
        return
    if _w.get("checked"):
        _after_check()
    if _w.get("dirty"):
        _w["dirty"] = False
        _update_cards()
        _draw()
    if _w.get("result") is not None:
        near, mid, far = _w.pop("result")
        _w["result"] = None
        _w["lists"][0], _w["lists"][1], _w["lists"][2] = near, mid, far
        _w["idx"][:3] = [0, 0, 0]
        _w["busy"] = False
        if not _w["fitted"]:
            if not _fit_itin():  # 1.2.73 (auteur) : zoom de depart sur l'itineraire actuel
                _fit(only=_w.get("sel", 0))
            _w["fitted"] = True
        _where_text()
        _update_cards()
        _draw()
    elif not _w["ready"] and secteurs.ready() and not secteurs._STATE["loading"]:
        _w["ready"] = True
        _recompute()
    elif not _w["ready"]:
        _w["status"].configure(text=_L('Downloading EDAstro sectors (1.5 MB)…'))
    top.after(300, _poll)


def _recompute() -> None:
    if not _w.get("ready") or _w.get("busy"):
        return
    if not S.pos:
        _w["status"].configure(text=_L('Position unknown: make a jump first.'))
        _draw()
        return
    _w["busy"] = True
    _w["status"].configure(text=_L('Computing suggestions…'))
    start, loop = tuple(S.pos), bool(_w["loop"].get())

    def work() -> None:
        try:
            res = (voyage.near_targets(start), voyage.propose_all(start, LENGTHS[1], loop),
                   voyage.propose_all(start, LENGTHS[2], loop))
        except Exception as ex:
            logger.debug("Propositions d'exploration en erreur", exc_info=ex)
            res = ([], [], [])
        _w["result"] = res  # repris par _poll dans le fil Tk

    threading.Thread(target=work, name="FirstFinder-carte", daemon=True).start()


def _current(i: int):
    if i == 3:
        return _w.get("manual")
    lst = _w["lists"][i]
    return lst[_w["idx"][i] % len(lst)] if lst else None


def _step(i: int, delta: int) -> None:
    lst = _w["lists"][i]
    if not lst:
        return
    _w["idx"][i] = (_w["idx"][i] + delta) % len(lst)
    _select(i)


def _select(i: int) -> None:
    """Proposition choisie : cadre cyan, trajet en avant sur la carte, vue recadree."""
    _w["sel"] = i
    if _route_pts(i):
        _fit(only=i)
    _update_cards()
    _draw()


def _where_text() -> None:
    lab = _w.get("where")
    if lab is None:
        return
    if S.pos:
        sol = math.dist(S.pos, (0.0, 0.0, 0.0))
        lab.configure(text=_L('You are at {v1}, {v2} from Sol').format(v1=S.current or _L('unknown position'), v2=_al(sol)))
    else:
        lab.configure(text=_L('Position unknown: make a jump, then reopen the map.'))


def _resolve(cur: dict[str, Any]) -> None:
    """1.1.3 : cherche tout de suite le systeme exact de la proposition « Proche » (le plus
    vierge pres du point), pour l'afficher et y aller sans nouvelle recherche."""
    if cur.get("resolving") or not S.pos:
        return
    cur["resolving"] = True

    def work(cur=cur, pos=tuple(S.pos)) -> None:
        from .net import _new_session
        from .route import explore_pick
        try:
            res, _msg = explore_pick(_new_session(), pos, tuple(cur["xyz"]))
        except Exception as ex:
            logger.debug("Arrivee « Proche » non trouvee", exc_info=ex)
            res = None
        cur["dest"] = res or {}
        cur["resolving"] = False
        _w["dirty"] = True
    threading.Thread(target=work, name="FirstFinder-explorer-arrivee", daemon=True).start()


def _dest_text(dest: dict[str, Any]) -> str:
    from . import chances
    kind = dest.get("kind")
    if kind == "undisc?" and isinstance(dest.get("chance"), (int, float)):
        what = _L('no known body · pristine {v1}').format(v1=chances.pct_text(dest['chance']))
    else:
        what = {"partial": _L('partially discovered')}.get(kind, _L('already known'))
    return what


def _arrival(i: int) -> str:
    """Nom du systeme vise a l'arrivee de la proposition i."""
    cur = _current(i)
    if not cur:
        return ""
    if i == 0 and cur.get("dest"):
        return cur["dest"]["name"]
    if i in (0, 3):
        return cur["name"]
    names = secteurs.guessed_names(tuple(cur["steps"][-1]["xyz"]), 1) if cur["steps"] else []
    return names[0] if names else cur["steps"][-1]["sector"]["name"]


def _route_pts(i: int) -> list[tuple[float, float, float]]:
    cur = _current(i)
    if not cur or not S.pos:
        return []
    if i in (0, 3):
        return [tuple(S.pos), tuple(cur["xyz"])]
    pts = [tuple(S.pos)] + [tuple(st["xyz"]) for st in cur["steps"]]
    if cur.get("loop"):
        pts.append(tuple(S.pos))
    return pts


# ----------------------------------------------------------------- cartes de droite
def _update_cards() -> None:
    from . import chances
    cards = _w["cards"]
    for i in range(4):
        cur = _current(i)
        c = cards[i]
        n = len(_w["lists"][i]) if i < 3 else 0
        texts = ["", "", ""]
        if i == 0 and cur:
            c["sub"].configure(text=f"{_al(cur['dist'])} · {_w['idx'][0] % n + 1}/{n}")
            dest = cur.get("dest")
            if dest is None:
                _resolve(cur)
            sector = _L('sector {v1}, {v2} known systems').format(v1=cur['sector']['name'], v2=cur['sector']['known'])
            if dest:
                texts = [_L('Arrival: {v1}').format(v1=dest['name']), sector, _dest_text(dest)]
            elif dest is None:
                texts = [_L('Arrival: looking for the most pristine system…'), sector, ""]
            else:  # recherche impossible : le systeme sera choisi au depart
                p = chances.chance(cur["name"], cur["xyz"])
                texts = [_L('Arrival: near {v1}').format(v1=cur['name']), sector,
                         _L('chance of being pristine {v1}').format(v1=chances.pct_text(p))]
        elif i in (1, 2) and cur:
            steps = cur["steps"]
            c["sub"].configure(text=f"≈{_al(cur['dist'])} · {_w['idx'][i] % n + 1}/{n}")
            secs = [st["sector"]["name"] for st in steps]
            names = " → ".join(secs if len(secs) <= 3 else [secs[0], "…", secs[-1]])
            texts = [_L('Arrival: {v1}').format(v1=_arrival(i)) if not cur.get("loop") else
                     _L('Loop, farthest point: {v1}').format(v1=_arrival(i)),
                     _L('{v1} little-travelled sectors').format(v1=len(steps))
                     + (_L(' (return included)') if cur.get("loop") else ""), names]
        elif i == 3 and cur:
            c["sub"].configure(text=_al(cur["dist"]))
            texts = [_L('Arrival: {v1}').format(v1=cur['name']),
                     _L('chosen point: X {v1:,.0f}, Z {v2:,.0f}').format(v1=cur['xyz'][0], v2=cur['xyz'][2]).replace(",", " "),
                     _L('the exact system will be chosen at departure (the most pristine near the point)')]
        elif i == 3:
            c["sub"].configure(text="")
            texts = [_L('“Pick on the map”, then click a point.'), "", ""]
        else:
            c["sub"].configure(text="")
            texts = [_L('Calculating…') if _w.get("busy") else _L('No suggestion.'), "", ""]
        for k, (lab, t, col) in enumerate(zip(c["lines"], texts, (TXT, DIM, DIM))):
            orange = k == 0 and t.startswith((_L('Arrival'), _L('Loop')))  # le systeme vise
            lab.configure(text=t, fg="#ffa04d" if orange else col)
            if t:
                lab.pack(fill=tk.X, padx=10, before=c["row"])
            else:
                lab.pack_forget()
        c["go"].configure(state=tk.NORMAL if cur else tk.DISABLED)
        on = i == _w.get("sel")
        c["frame"].configure(highlightbackground=COLORS[i] if on else SEP)
    if not _w.get("busy"):
        _w["status"].configure(text=_L('{v1} EDAstro sectors loaded.').format(v1=len(secteurs.sectors()))
                               if S.pos else _L('Position unknown: make a jump first.'))


def _points(i: int, cur: dict[str, Any]) -> list[tuple[str, Any]]:
    """1.2.63 : systemes a verifier avant le depart (arrivee, ou chaque etape du voyage)."""
    if i == 0 and cur.get("dest"):
        return [(cur["dest"]["name"], cur["dest"].get("xyz"))]
    if i in (0, 3):
        return [(cur.get("name") or "", cur.get("xyz"))]
    out = []
    for st in cur.get("steps") or []:
        names = secteurs.guessed_names(tuple(st["xyz"]), 1)
        out.append((names[0] if names else st["sector"]["name"], st["xyz"]))
    return out


def _go(i: int) -> None:
    """1.2.63 (demande de l'auteur) : les destinations sont verifiees (autorisation) avant de
    partir ; une proposition bloquee passe a la suivante."""
    cur = _current(i)
    if not cur or _w.get("checking"):
        return
    _w["checking"] = True
    _w["status"].configure(text=_L('Checking the destination (permit)…'))
    pts = _points(i, cur)

    def work() -> None:
        from . import permis
        from .net import _new_session
        try:
            why, hard = permis.check(_new_session(), pts)
        except Exception as ex:
            logger.debug("Verification des autorisations en erreur", exc_info=ex)
            why, hard = "", False
        _w["checked"] = (i, cur, why, hard)
    threading.Thread(target=work, name="FirstFinder-explorer-permis", daemon=True).start()


def _after_check() -> None:
    i, cur, why, hard = _w.pop("checked")
    _w["checking"] = False
    if cur is not _current(i):
        return  # proposition changee pendant la verification
    if why and not hard:
        # zone sous autorisation selon Spansh : l'auteur a peut-etre le permis (demande de
        # l'auteur : « si j'ai le permis, tu valides ») -> second « Y aller » = depart
        if _w.get("permit_ok") is cur:
            logger.info(f"Partir explorer : {why}, depart confirme (permis)")
            _start(i, cur)
            return
        _w["permit_ok"] = cur
        _w["status"].configure(text=_L('{v1}: if you have the permit, press “Go” again.').format(v1=why))
        return
    if why:
        logger.info(f"Partir explorer : proposition ecartee, {why}")
        if i < 3 and len(_w["lists"][i]) > 1:
            lst = _w["lists"][i]
            lst.remove(cur)  # plus proposee dans cette fenetre
            _w["idx"][i] %= len(lst)
            _select(i)
            _w["status"].configure(text=_L('{v1}: next suggestion shown, check it then “Go” again.').format(v1=why))
        else:
            _w["status"].configure(text=_L('{v1}: choose another destination.').format(v1=why))
        return
    _start(i, cur)


def _start(i: int, cur: dict[str, Any]) -> None:
    ok = False
    try:
        if i == 0 and cur.get("dest"):
            from .route import explore_to_system
            ok = explore_to_system(cur["dest"])
            what = _L('route to {v1}').format(v1=cur['dest']['name'])
        elif i in (0, 3):
            from .route import explore_to
            ok = explore_to(cur["xyz"])
            what = _L('looking for a pristine system near {v1}').format(v1=cur['name'])
        else:
            home = {"name": S.current, "xyz": list(S.pos)} if S.current and S.pos else None
            ok = voyage.start_voyage(cur, home)
            what = _L('voyage of {v1} sectors started').format(v1=len(cur['steps']))
    except Exception as ex:
        logger.error("Depart d'exploration impossible", exc_info=ex)
        what = _L('error: {ex}').format(ex=ex)
    _w["status"].configure(text=(_L('Here we go: {what}. Auto jump targets the first step (Ctrl+Shift+J to start).').format(what=what)) if ok else
                           _L('Cannot start ({what}).').format(what=what))


# ----------------------------------------------------------------- mode manuel
def _start_pick() -> None:
    _w["picking"] = not _w.get("picking")
    _w["canvas"].configure(cursor="crosshair" if _w["picking"] else "")
    _w["pick"].configure(text=_L('Click a point on the map…') if _w["picking"]
                         else _L('⌖ Pick on the map'))


def _set_manual(px: float, py: float) -> None:
    x, z = _world(px, py)
    p = (x, voyage.PLANE_Y, z)
    names = secteurs.guessed_names(p, 1)
    _w["manual"] = {"xyz": p, "name": names[0] if names else "?",
                    "dist": math.dist(S.pos, p) if S.pos else 0.0}
    _w["picking"] = True
    _start_pick()  # fin du mode manuel apres un point
    _w["sel"] = 3
    _update_cards()
    _draw()


# ----------------------------------------------------------------- souris
def _on_press(ev) -> None:
    _w["drag"] = (ev.x, ev.y, _w["view"], False)


def _on_drag(ev) -> None:
    d = _w.get("drag")
    if not d:
        return
    x0, y0, (cx, cz, span), _moved = d
    dx, dy = ev.x - x0, ev.y - y0
    if abs(dx) + abs(dy) < 4 and not _moved:
        return
    _w["drag"] = (x0, y0, (cx, cz, span), True)
    _w["view"] = (cx - dx / MAP * span, cz + dy / MAP * span, span)
    _draw()


def _on_release(ev) -> None:
    d, _w["drag"] = _w.get("drag"), None
    if d and not d[3] and _w.get("picking"):
        _set_manual(ev.x, ev.y)


def _zoom(ev, direction: int) -> None:
    cx, cz, span = _w["view"]
    wx, wz = _world(ev.x, ev.y)
    new = max(SPAN_MIN, min(SPAN_MAX, span * (0.8 if direction > 0 else 1.25)))
    k = new / span
    _w["view"] = (wx - (wx - cx) * k, wz - (wz - cz) * k, new)  # le point sous la souris reste
    _draw()


def _on_motion(ev) -> None:
    c = _w["canvas"]
    c.delete("tip")
    cols = _w.get("cols")
    if not cols:
        return
    x, z = _world(ev.x, ev.y)
    key = (math.floor((x - secteurs.ORIGIN[0]) / secteurs.SECTOR),
           math.floor((z - secteurs.ORIGIN[2]) / secteurs.SECTOR))
    sec = cols.get(key)
    if not sec:
        return
    text = _L('{v1} · {v2} known systems').format(v1=sec['name'], v2=sec['known'])
    tx = ev.x + 14 if ev.x < MAP - 230 else ev.x - 230
    ty = ev.y - 30 if ev.y > 40 else ev.y + 14
    item = c.create_text(tx + 8, ty + 12, text=text, fill=TXT, anchor=tk.W, font=(FONT, 9),
                         tags="tip")
    x1, y1, x2, y2 = c.bbox(item)
    c.create_rectangle(x1 - 8, y1 - 5, x2 + 8, y2 + 5, fill=CARD, outline=CYAN, tags="tip")
    c.tag_raise(item)


# ----------------------------------------------------------------- vue
def _fit(only: int | None = None) -> None:
    pts = [p for i in (range(4) if only is None else (only,)) for p in _route_pts(i)]
    if S.pos:
        pts.append(tuple(S.pos))
    if not pts:
        _w["view"] = GALAXY
        return
    xs, zs = [p[0] for p in pts], [p[2] for p in pts]
    span = max(15000.0, max(max(xs) - min(xs), max(zs) - min(zs)) * 1.25 + 4000)
    _w["view"] = ((min(xs) + max(xs)) / 2, (min(zs) + max(zs)) / 2,
                  max(SPAN_MIN, min(SPAN_MAX, span)))


def _fit_itin() -> bool:
    """1.2.73 (demande de l'auteur) : vue de depart cadree sur l'itineraire actuel (ta position et
    les etapes qui restent, jusqu'a la fin). Faux s'il n'y a pas d'itineraire."""
    it = S.itin or {}
    jumps = [j for j in (it.get("jumps") or []) if len(j.get("xyz") or ()) == 3]
    if len(jumps) < 2:
        return False
    idx = max(0, min(int(it.get("index", 0) or 0), len(jumps) - 1))
    pts = [tuple(j["xyz"]) for j in jumps[idx:]]
    if S.pos:
        pts.append(tuple(S.pos))
    xs, zs = [p[0] for p in pts], [p[2] for p in pts]
    span = max(max(xs) - min(xs), max(zs) - min(zs)) * 1.3 + 300
    _w["view"] = ((min(xs) + max(xs)) / 2, (min(zs) + max(zs)) / 2,
                  max(SPAN_MIN, min(SPAN_MAX, span)))
    return True


def _center_me() -> None:
    if S.pos:
        _w["view"] = (S.pos[0], S.pos[2], 20000.0)
        _draw()


def _whole() -> None:
    _w["view"] = GALAXY
    _draw()


def _columns() -> dict[tuple[int, int], dict[str, Any]]:
    """Colonne verticale de secteurs -> le moins parcouru (vue de dessus)."""
    if _w.get("cols") is None and secteurs.ready():
        cols: dict[tuple[int, int], dict[str, Any]] = {}
        for s in secteurs.sectors():
            key = (s["cell"][0], s["cell"][2])
            if key not in cols or s["note"] < cols[key]["note"]:
                cols[key] = s
        _w["cols"] = cols
    return _w.get("cols") or {}


def _draw() -> None:
    c = _w.get("canvas")
    if c is None:
        return
    c.delete("all")
    span = _w["view"][2]
    edge = SPACE if MAP * secteurs.SECTOR / span > 6 else ""  # grille seulement de pres
    for (gx, gz), sec in _columns().items():
        x0 = secteurs.ORIGIN[0] + gx * secteurs.SECTOR
        z0 = secteurs.ORIGIN[2] + gz * secteurs.SECTOR
        a, b = _px(x0, z0 + secteurs.SECTOR)
        d, e = _px(x0 + secteurs.SECTOR, z0)
        if d < 0 or a > MAP or e < 0 or b > MAP:
            continue
        c.create_rectangle(a, b, d, e, fill=_color(sec["note"]), outline=edge)
    sel = _w.get("sel", 0)
    order = [i for i in (3, 2, 1, 0) if i != sel] + [sel]  # la proposition choisie par-dessus
    for i in order:
        pts = [_px(p[0], p[2]) for p in _route_pts(i)]
        if len(pts) < 2:
            continue
        on = i == sel
        col = COLORS[i] if on else _dim(COLORS[i])
        flat = [v for p in pts for v in p]
        if on:
            c.create_line(*flat, fill=SPACE, width=7)  # liseré sombre : le trajet se detache
        c.create_line(*flat, fill=col, width=4 if on else 2, dash=(6, 4) if i == 3 else None)
        for x, y in pts[1:-1]:
            c.create_oval(x - 3, y - 3, x + 3, y + 3, fill=col, outline=SPACE)
        cur = _current(i)
        x, y = pts[-2] if (i in (1, 2) and cur.get("loop")) else pts[-1]
        if not on:
            c.create_text(x + 8, y - 8, text=str(i + 1), fill=col, anchor=tk.W,
                          font=(FONT, 9, "bold"))
            continue
        # arrivee de la proposition choisie : losange + etiquette avec le nom du systeme
        c.create_polygon(x, y - 9, x + 9, y, x, y + 9, x - 9, y, fill=ED_ORANGE_LIGHT,
                         outline=SPACE, width=2)
        _tag(c, x + 14, y, f"{i + 1}  {_arrival(i)}", ED_ORANGE_LIGHT)
    marks = [("Sol", (0.0, 0.0, 0.0), "#ffe14d"), ("Sgr A*", secteurs.SGR_A, "#ffffff")]
    _draw_route_end(c)
    for name, xyz, col in marks:
        x, y = _px(xyz[0], xyz[2])
        if 0 <= x <= MAP and 0 <= y <= MAP:
            c.create_oval(x - 4, y - 4, x + 4, y + 4, outline=col, width=2)
            if name:
                c.create_text(x + 7, y, text=name, fill=col, anchor=tk.W, font=(FONT, 9, "bold"))
    if S.pos:
        x, y = _px(S.pos[0], S.pos[2])
        for r in (18, 12):
            c.create_oval(x - r, y - r, x + r, y + r, outline=CYAN, width=1 if r == 18 else 2)
        c.create_oval(x - 6, y - 6, x + 6, y + 6, fill=CYAN, outline=SPACE, width=2)
        _tag(c, x + 22, y + 16, _L('You: {v1}').format(v1=S.current or '?'), CYAN)
    c.create_text(MAP - 8, MAP - 10, text=_L('width {v1}').format(v1=_al(span)), fill=DIM, anchor=tk.E,
                  font=(FONT, 8))


ROUTE_END = "#ff6fb0"  # 1.2.68 : fin de l'itineraire en cours (rose, distinct des propositions et de la carte)


def _route_end() -> tuple[str, tuple[float, float, float]] | None:
    """Destination finale de l'itineraire en cours (sinon destination simple)."""
    it = S.itin or {}
    dest = it.get("dest") or S.dest or {}
    xyz = dest.get("xyz")
    if not xyz or len(xyz) != 3:
        return None
    return str(dest.get("name") or ""), tuple(float(v) for v in xyz)


def _draw_route_end(c) -> None:
    """1.2.68 (demande de l'auteur) : point final de l'itineraire en cours sur la carte, avec
    son nom et sa distance. 1.2.70 (demande de l'auteur) : tout l'itineraire actuel est trace
    (etapes deja faites en sombre, reste en rose, prochaine etape cerclee) ; sans itineraire,
    trait pointille depuis « Toi » vers la destination simple."""
    end = _route_end()
    if not end:
        return
    name, xyz = end
    x, y = _px(xyz[0], xyz[2])
    it = S.itin or {}
    jumps = [j for j in (it.get("jumps") or []) if len(j.get("xyz") or ()) == 3]
    if len(jumps) >= 2:
        idx = max(0, min(int(it.get("index", 0) or 0), len(jumps) - 1))
        done = [_px(j["xyz"][0], j["xyz"][2]) for j in jumps[:idx + 1]]
        rest = [_px(j["xyz"][0], j["xyz"][2]) for j in jumps[idx + 1:]]
        if S.pos:
            rest.insert(0, _px(S.pos[0], S.pos[2]))
        elif done:
            rest.insert(0, done[-1])
        if len(done) >= 2:
            c.create_line(*[v for p in done for v in p], fill=_dim(ROUTE_END), width=2)
        if len(rest) >= 2:
            flat = [v for p in rest for v in p]
            c.create_line(*flat, fill=SPACE, width=6)
            c.create_line(*flat, fill=ROUTE_END, width=3)
            last = None
            for px, py in rest[1:-1]:  # points d'etape, pas plus serres que 6 px
                if last is None or math.dist(last, (px, py)) >= 6:
                    c.create_oval(px - 3, py - 3, px + 3, py + 3, fill=ROUTE_END, outline=SPACE)
                    last = (px, py)
            if len(rest) > 2:
                nx, ny = rest[1]
                c.create_oval(nx - 7, ny - 7, nx + 7, ny + 7, outline=ROUTE_END, width=2)
        left = sum(math.dist(a["xyz"], b["xyz"]) for a, b in zip(jumps[idx:], jumps[idx + 1:]))
        n = len(jumps) - 1 - idx
        _tag(c, 6, 14, fix(_L('Current route: {v1} step(s) left · {v2}').format(v1=n, v2=_al(left))), ROUTE_END)
    elif S.pos:
        x0, y0 = _px(S.pos[0], S.pos[2])
        c.create_line(x0, y0, x, y, fill=ROUTE_END, width=2, dash=(3, 5))
    if not (0 <= x <= MAP and 0 <= y <= MAP):
        return
    c.create_rectangle(x - 7, y - 7, x + 7, y + 7, fill=ROUTE_END, outline=SPACE, width=2)
    c.create_line(x - 3, y, x + 3, y, fill=SPACE, width=2)  # petit drapeau : carre barre
    dist = f" · {_al(math.dist(S.pos, xyz))}" if S.pos else ""
    _tag(c, x + 14, y + 14, _L('Route end: {v1}').format(v1=name) + dist, ROUTE_END)


def _tag(c, x: float, y: float, text: str, color: str) -> None:
    """Etiquette lisible sur la carte : texte sur un cartouche sombre bordé de sa couleur."""
    if x > MAP - 200:
        x -= 220
    item = c.create_text(x + 6, y, text=text, fill=color, anchor=tk.W, font=(FONT, 9, "bold"))
    x1, y1, x2, y2 = c.bbox(item)
    c.create_rectangle(x1 - 6, y1 - 3, x2 + 6, y2 + 3, fill=BG, outline=color)
    c.tag_raise(item)
