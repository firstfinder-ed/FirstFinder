"""Fenetre « Grand voyage » : carte des secteurs (vue de dessus) et choix du voyage.

Couleur d'un carre = le secteur le moins parcouru de cette colonne (EDAstro) : vert vif =
presque personne n'y est passe, rouge = tres parcouru, noir = aucun systeme connu ou vide.
Un clic sur la carte donne la direction ; « Proposer » calcule la chaine de secteurs vierges,
« Partir » cree l'itineraire suivi avec le saut auto.
"""
from __future__ import annotations

from .i18n import _L
import math
import tkinter as tk
from typing import Any

from . import secteurs, voyage
from .core import S, logger

SIZE = 540
X0, X1 = -45000.0, 45000.0
Z0, Z1 = -22000.0, 68000.0
LENGTHS = (5000, 10000, 20000, 40000)

_win: dict[str, Any] = {}


def _px(x: float, z: float) -> tuple[float, float]:
    return ((x - X0) / (X1 - X0) * SIZE, (Z1 - z) / (Z1 - Z0) * SIZE)


def _world(px: float, py: float) -> tuple[float, float, float]:
    return (X0 + px / SIZE * (X1 - X0), voyage.PLANE_Y, Z1 - py / SIZE * (Z1 - Z0))


def _color(note: float) -> str:
    """-3 (vierge) -> vert vif ; +1,5 (tres parcouru) -> rouge."""
    t = max(0.0, min(1.0, (note + 3.0) / 4.5))
    if t < 0.5:
        r, g = int(510 * t), 230
    else:
        r, g = 230, int(230 * (1 - t) * 2)
    return f"#{min(r, 255):02x}{max(g, 0):02x}30"


def open_window(parent) -> None:
    if _win.get("top") is not None:
        try:
            _win["top"].lift()
            return
        except tk.TclError:
            pass
    top = tk.Toplevel(parent)
    top.title(_L('FirstFinder - Long voyage into pristine space'))
    top.protocol("WM_DELETE_WINDOW", _close)
    _win.update(top=top, toward=None, proposal=None)
    tk.Label(top, justify=tk.LEFT, text=(
        _L('Top view of the galaxy. Bright green = sectors almost nobody has visited (EDAstro data),\nred = heavily travelled. Click the map to choose the direction (otherwise the plugin picks the most pristine).'))).grid(
        row=0, column=0, columnspan=2, sticky=tk.W, padx=6, pady=(6, 2))
    canvas = tk.Canvas(top, width=SIZE, height=SIZE, background="#05080a", highlightthickness=0)
    canvas.grid(row=1, column=0, padx=6, pady=4)
    canvas.bind("<Button-1>", _on_click)
    _win["canvas"] = canvas
    side = tk.Frame(top)
    side.grid(row=1, column=1, sticky=tk.NW, padx=6, pady=4)
    tk.Label(side, text=_L('Voyage length')).grid(row=0, column=0, sticky=tk.W)
    _win["length"] = tk.IntVar(value=10000)
    for i, n in enumerate(LENGTHS, 1):
        tk.Radiobutton(side, text=f"{n:,} {_L('ly')}".replace(",", " "), value=n,
                       variable=_win["length"]).grid(row=i, column=0, sticky=tk.W)
    tk.Label(side, text="Type").grid(row=6, column=0, sticky=tk.W, pady=(8, 0))
    _win["loop"] = tk.IntVar(value=1)
    tk.Radiobutton(side, text=_L('Loop (back to start)'), value=1,
                   variable=_win["loop"]).grid(row=7, column=0, sticky=tk.W)
    tk.Radiobutton(side, text=_L('One way'), value=0,
                   variable=_win["loop"]).grid(row=8, column=0, sticky=tk.W)
    tk.Button(side, text=_L('Suggest'), width=16, command=_propose).grid(row=9, column=0, pady=(10, 2))
    _win["go"] = tk.Button(side, text=_L('Set off'), width=16, command=_go, state=tk.DISABLED)
    _win["go"].grid(row=10, column=0, pady=2)
    tk.Button(side, text=_L('Auto direction'), width=16, command=_auto_dir).grid(row=11, column=0, pady=2)
    _win["info"] = tk.Label(side, justify=tk.LEFT, anchor=tk.W, wraplength=260, text="")
    _win["info"].grid(row=12, column=0, sticky=tk.W, pady=(10, 0))
    _win["steps"] = tk.Label(top, justify=tk.LEFT, anchor=tk.W, font=("Consolas", 9), text="")
    _win["steps"].grid(row=2, column=0, columnspan=2, sticky=tk.W, padx=6, pady=(0, 6))
    secteurs.load()
    _wait_data()


def _close() -> None:
    top = _win.pop("top", None)
    if top is not None:
        try:
            top.destroy()
        except tk.TclError:
            pass


def _wait_data() -> None:
    top = _win.get("top")
    if top is None:
        return
    if secteurs.ready() and not secteurs._STATE["loading"]:
        _draw()
        return
    _win["info"].configure(text=_L('Downloading EDAstro sectors (1.5 MB)…')
                           if not secteurs.ready() else _L('Updating sectors…'))
    if secteurs.ready():
        _draw()
    top.after(700, _wait_data)


def _draw() -> None:
    c = _win["canvas"]
    c.delete("all")
    cols: dict[tuple[int, int], float] = {}
    for s in secteurs.sectors():
        key = (s["cell"][0], s["cell"][2])
        if key not in cols or s["note"] < cols[key]:
            cols[key] = s["note"]
    for (cx, cz), note in cols.items():
        x0 = secteurs.ORIGIN[0] + cx * secteurs.SECTOR
        z0 = secteurs.ORIGIN[2] + cz * secteurs.SECTOR
        a, b = _px(x0, z0 + secteurs.SECTOR)
        d, e = _px(x0 + secteurs.SECTOR, z0)
        c.create_rectangle(a, b, d, e, fill=_color(note), outline="")
    for name, xyz, col in (("Sol", (0, 0, 0), "#ffe14d"), ("Sgr A*", voyage.secteurs.SGR_A, "#ffffff")):
        x, y = _px(xyz[0], xyz[2])
        c.create_oval(x - 3, y - 3, x + 3, y + 3, outline=col)
        c.create_text(x + 6, y, text=name, fill=col, anchor=tk.W, font=("Segoe UI", 8))
    if S.pos:
        x, y = _px(S.pos[0], S.pos[2])
        c.create_oval(x - 4, y - 4, x + 4, y + 4, fill="#4fd8ff", outline="")
        c.create_text(x + 7, y + 8, text="toi", fill="#4fd8ff", anchor=tk.W, font=("Segoe UI", 8))
    t = _win.get("toward")
    if t:
        x, y = _px(t[0], t[2])
        c.create_line(x - 6, y - 6, x + 6, y + 6, fill="#ffffff", width=2)
        c.create_line(x - 6, y + 6, x + 6, y - 6, fill="#ffffff", width=2)
    p = _win.get("proposal")
    if p and p.get("steps") and S.pos:
        pts = [_px(S.pos[0], S.pos[2])] + [_px(st["xyz"][0], st["xyz"][2]) for st in p["steps"]]
        if p.get("loop"):
            pts.append(pts[0])
        c.create_line(*[v for pt in pts for v in pt], fill="#ff7a1a", width=2)
        for i, (x, y) in enumerate(pts[1:len(p["steps"]) + 1], 1):
            c.create_oval(x - 3, y - 3, x + 3, y + 3, fill="#ff7a1a", outline="")
            c.create_text(x + 5, y - 6, text=str(i), fill="#ff7a1a", font=("Segoe UI", 8))
    if not _win.get("proposal"):
        _win["info"].configure(text=_L('{v1} sectors loaded. {v2}').format(v1=len(secteurs.sectors()), v2=secteurs._STATE['msg']))


def _on_click(ev) -> None:
    _win["toward"] = _world(ev.x, ev.y)
    _propose()


def _auto_dir() -> None:
    _win["toward"] = None
    _propose()


def _propose() -> None:
    if not S.pos:
        _win["info"].configure(text=_L('Position unknown: make a jump first.'))
        return
    if not secteurs.ready():
        _win["info"].configure(text=_L('EDAstro sectors not loaded yet.'))
        return
    try:
        p = voyage.propose(S.pos, float(_win["length"].get()), bool(_win["loop"].get()),
                           _win.get("toward"))
    except Exception as ex:
        logger.debug("Proposition de voyage en erreur", exc_info=ex)
        _win["info"].configure(text=_L('Error: {ex}').format(ex=ex))
        return
    _win["proposal"] = p
    steps = p.get("steps") or []
    _win["go"].configure(state=tk.NORMAL if steps else tk.DISABLED)
    if not steps:
        _win["info"].configure(text=p.get("msg") or _L('No voyage found.'))
        _win["steps"].configure(text="")
    else:
        avg = sum(st["sector"]["known"] for st in steps) / len(steps)
        _win["info"].configure(text=(
            _L('{v1} pristine sectors, ≈{v2:.0f} ly in total').format(v1=len(steps), v2=p['dist'])
            + (_L(' (return included)') if p.get("loop") else "")
            + _L('.\nOn average {avg:.0f} known systems per sector (a sector holds millions of stars).').format(avg=avg)))
        lines = []
        prev = S.pos
        for i, st in enumerate(steps, 1):
            d = math.dist(prev, st["xyz"])
            prev = st["xyz"]
            names = secteurs.guessed_names(st["xyz"], 1)
            lines.append(_L('{i:>2}. {v2:<22} {v3:>6} known   +{d:>5.0f} ly   aim: {v5}').format(i=i, v2=st['sector']['name'], v3=st['sector']['known'], d=d, v5=names[0] if names else '?'))
        _win["steps"].configure(text="\n".join(lines[:16]) + ("\n…" if len(lines) > 16 else ""))
    _draw()


def _go() -> None:
    p = _win.get("proposal")
    if not p or not p.get("steps"):
        return
    home = {"name": S.current, "xyz": list(S.pos)} if S.current and S.pos else None
    if voyage.start_voyage(p, home):
        _win["info"].configure(text=_L('Voyage started! Auto jump targets the first step as soon as you are in the cockpit.'))
        _win["go"].configure(state=tk.DISABLED)
