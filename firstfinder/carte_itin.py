"""1.2.70 (demande de l'auteur) : petite carte de l'itineraire choisi dans l'historique.

Vue de dessus (x, z) cadree sur le trajet, fond des secteurs EDAstro comme « Partir
explorer ». Depart en cyan, etapes et fin en rose (comme la fin de l'itineraire en cours),
position actuelle « Toi » si elle est connue. Code ecrit pour FirstFinder.
"""
from __future__ import annotations

from .i18n import _L
import math
import tkinter as tk
from typing import Any

from . import secteurs
from .core import S
from . import carte_explorer as CE

SIZE = 380


def _view(pts: list[tuple[float, float, float]]) -> tuple[float, float, float]:
    xs, zs = [p[0] for p in pts], [p[2] for p in pts]
    span = max(200.0, max(max(xs) - min(xs), max(zs) - min(zs)) * 1.3)
    return ((min(xs) + max(xs)) / 2, (min(zs) + max(zs)) / 2, span)


def draw(c: tk.Canvas, jumps: list[dict[str, Any]], size: int = SIZE,
         view: tuple[float, float, float] | None = None) -> tuple[float, float, float] | None:
    """Dessine le trajet `jumps` (liste d'etapes {name, xyz}) dans le canevas c, cadre sur le
    trajet ou sur `view` (centre x, centre z, largeur). Renvoie la vue utilisee."""
    c.delete("all")
    c.create_rectangle(0, 0, size, size, fill=CE.SPACE, outline="")
    jumps = [j for j in jumps if len(j.get("xyz") or ()) == 3]
    if len(jumps) < 2:
        c.create_text(size / 2, size / 2, text=_L('No route to show.'), fill=CE.DIM,
                      font=(CE.FONT, 9))
        return None
    pts = [tuple(float(v) for v in j["xyz"]) for j in jumps]
    cx, cz, span = view or _view(pts)

    def px(x: float, z: float) -> tuple[float, float]:
        return ((x - (cx - span / 2)) / span * size, ((cz + span / 2) - z) / span * size)

    for (gx, gz), sec in CE._columns().items():  # fond : secteurs (1 280 al)
        x0 = secteurs.ORIGIN[0] + gx * secteurs.SECTOR
        z0 = secteurs.ORIGIN[2] + gz * secteurs.SECTOR
        a, b = px(x0, z0 + secteurs.SECTOR)
        d, e = px(x0 + secteurs.SECTOR, z0)
        if d < 0 or a > size or e < 0 or b > size:
            continue
        c.create_rectangle(a, b, d, e, fill=CE._color(sec["note"]), outline=CE.SPACE)
    flat = [v for p in pts for v in px(p[0], p[2])]
    c.create_line(*flat, fill=CE.SPACE, width=6)
    c.create_line(*flat, fill=CE.ROUTE_END, width=3)
    last = None
    for p in pts[1:-1]:
        x, y = px(p[0], p[2])
        if last is None or math.dist(last, (x, y)) >= 6:
            c.create_oval(x - 3, y - 3, x + 3, y + 3, fill=CE.ROUTE_END, outline=CE.SPACE)
            last = (x, y)
    x, y = px(pts[0][0], pts[0][2])
    c.create_oval(x - 6, y - 6, x + 6, y + 6, fill=CE.CYAN, outline=CE.SPACE, width=2)
    if 0 <= x <= size and 0 <= y <= size:  # pas d'etiquette collee au bord quand on a zoome
        _tag(c, x, y - 16, _L('Start: {v1}').format(v1=jumps[0].get("name", "?")), CE.CYAN, size)
    x, y = px(pts[-1][0], pts[-1][2])
    c.create_rectangle(x - 7, y - 7, x + 7, y + 7, fill=CE.ROUTE_END, outline=CE.SPACE, width=2)
    c.create_line(x - 3, y, x + 3, y, fill=CE.SPACE, width=2)
    if 0 <= x <= size and 0 <= y <= size:
        _tag(c, x, y + 16, _L('Route end: {v1}').format(v1=jumps[-1].get("name", "?")), CE.ROUTE_END, size)
    if S.pos:
        x, y = px(S.pos[0], S.pos[2])
        if 0 <= x <= size and 0 <= y <= size:
            c.create_oval(x - 9, y - 9, x + 9, y + 9, outline=CE.CYAN, width=2)
    total = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
    item = c.create_text(8, 8, anchor=tk.NW, font=(CE.FONT, 8), fill=CE.TXT, text=_L(
        '{v1} steps · {v2} · width {v3}').format(v1=len(pts) - 1, v2=CE._al(total), v3=CE._al(span)))
    x1, y1, x2, y2 = c.bbox(item)
    c.create_rectangle(x1 - 4, y1 - 2, x2 + 4, y2 + 2, fill=CE.BG, outline="")
    c.tag_raise(item)
    return (cx, cz, span)


class Interactive:
    """Carte de l'historique avec zoom (molette, autour de la souris), deplacement (glisser)
    et retour au trajet entier (double-clic). Demande de l'auteur, 1.2.70."""

    def __init__(self, c: tk.Canvas, size: int = SIZE) -> None:
        self.c, self.size = c, size
        self.jumps: list[dict[str, Any]] = []
        self.view: tuple[float, float, float] | None = None
        self.drag: tuple[int, int, tuple[float, float, float]] | None = None
        c.bind("<ButtonPress-1>", self._press)
        c.bind("<B1-Motion>", self._move)
        c.bind("<ButtonRelease-1>", lambda _e: setattr(self, "drag", None))
        c.bind("<Double-Button-1>", lambda _e: self.show(self.jumps))
        c.bind("<MouseWheel>", lambda e: self._zoom(e, 1 if e.delta > 0 else -1))
        c.bind("<Button-4>", lambda e: self._zoom(e, 1))   # molette sous Linux
        c.bind("<Button-5>", lambda e: self._zoom(e, -1))

    def show(self, jumps: list[dict[str, Any]]) -> None:
        """Nouveau trajet : cadre sur lui."""
        self.jumps, self.view = jumps, None
        self.redraw()

    def redraw(self) -> None:
        self.view = draw(self.c, self.jumps, self.size, self.view)

    def _press(self, ev) -> None:
        if self.view:
            self.drag = (ev.x, ev.y, self.view)

    def _move(self, ev) -> None:
        if not self.drag:
            return
        x0, y0, (cx, cz, span) = self.drag
        self.view = (cx - (ev.x - x0) / self.size * span, cz + (ev.y - y0) / self.size * span, span)
        self.redraw()

    def _zoom(self, ev, direction: int) -> None:
        if not self.view:
            return
        cx, cz, span = self.view
        wx = cx - span / 2 + ev.x / self.size * span
        wz = cz + span / 2 - ev.y / self.size * span
        new = max(20.0, min(CE.SPAN_MAX, span * (0.8 if direction > 0 else 1.25)))
        k = new / span
        self.view = (wx - (wx - cx) * k, wz - (wz - cz) * k, new)  # le point sous la souris reste
        self.redraw()


def _tag(c, x: float, y: float, text: str, color: str, size: int) -> None:
    """Etiquette centree sur x, gardee dans le cadre."""
    item = c.create_text(x, y, text=text, fill=color, font=(CE.FONT, 9, "bold"))
    x1, y1, x2, y2 = c.bbox(item)
    dx = max(8 - x1, 0) + min(size - 8 - x2, 0)
    dy = max(8 - y1, 0) + min(size - 8 - y2, 0)
    c.move(item, dx, dy)
    x1, y1, x2, y2 = c.bbox(item)
    c.create_rectangle(x1 - 6, y1 - 3, x2 + 6, y2 + 3, fill=CE.BG, outline=color)
    c.tag_raise(item)
