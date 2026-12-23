"""Fenetre « À voir » (1.2.21, demande de l'auteur) : la liste complete des points d'interet
du systeme actuel. L'overlay n'en montre que POI_MAX (10) ; le bouton « À voir » de la
fenetre EDMC ouvre cette liste, rafraichie toutes les 2 s tant qu'elle est ouverte."""
from __future__ import annotations

from .i18n import _L
import tkinter as tk

from .core import S, logger

BG, CARD, CYAN, TXT, DIM, SEP = "#11171a", "#172126", "#3fd0e0", "#e6eef0", "#8aa0a8", "#2a3a40"
ORANGE, YELLOW = "#ffa04d", "#ffd54a"
FONT = "Segoe UI"
STAR_COLORS = {"★★★": YELLOW, "★★": ORANGE, "★": CYAN}

_w: dict[str, object] = {}


def open_window(parent) -> None:
    top = _w.get("top")
    try:
        if top is not None and top.winfo_exists():
            top.lift()
            return
    except tk.TclError:
        pass
    top = tk.Toplevel(parent, background=BG)
    top.title(_L('FirstFinder - Worth a look'))
    top.attributes("-topmost", True)
    _w.clear()
    _w["top"] = top
    hrow = tk.Frame(top, bg=BG)
    hrow.pack(fill="x", padx=12, pady=(10, 0))
    head = tk.Label(hrow, bg=BG, fg=TXT, font=(FONT, 14, "bold"), anchor="w")
    head.pack(side="left")
    # 1.2.24 (demande de l'auteur) : trous noirs a moins de 500 al, surtout non decouverts
    bh = tk.Button(hrow, text=_L('Black holes, Wolf-Rayet'))
    bh.configure(command=lambda: _open_bh(top))
    bh.pack(side="right")
    _w["head"] = head
    tk.Label(top, text=_L('Ranked by interest: ★★★ must see, ★★ rare, ★ worth seeing, no star: if you pass by.'),
             bg=BG, fg=DIM, font=(FONT, 9), anchor="w").pack(anchor="w", padx=12, pady=(2, 8))
    body = tk.Frame(top, bg=CARD, highlightthickness=1, highlightbackground=CYAN)
    body.pack(fill="both", expand=True, padx=12, pady=(0, 12))
    body.grid_columnconfigure(0, minsize=48)
    _w["body"] = body
    _w["sig"] = None
    _draw()


def _open_bh(top) -> None:
    try:
        from .trous_noirs import open_window as bh_window
        bh_window(top)
    except Exception as ex:
        logger.error("Fenetre trous noirs", exc_info=ex)


def _draw() -> None:
    top = _w.get("top")
    try:
        if top is None or not top.winfo_exists():
            return
    except tk.TclError:
        return
    try:
        from .interet import rows
        prow, count = rows()
        sig = (S.current, tuple(prow))
        if sig != _w.get("sig"):
            _w["sig"] = sig
            _w["head"].configure(text=_L('Worth a look in {system} ({count})').format(
                system=S.current or "?", count=count))
            body = _w["body"]
            for child in body.winfo_children():
                child.destroy()
            if not prow:
                tk.Label(body, text=_L('nothing notable here'), bg=CARD, fg=DIM,
                         font=(FONT, 10)).grid(row=0, column=0, padx=10, pady=8, sticky="w")
            for r, (stars, name, dist, detail, _badge) in enumerate(prow):
                pad = (8 if r == 0 else 2, 8 if r == len(prow) - 1 else 2)
                tk.Label(body, text=stars, bg=CARD, fg=STAR_COLORS.get(stars, DIM),
                         font=(FONT, 10), anchor="w").grid(row=r, column=0, padx=(10, 2), pady=pad, sticky="w")
                tk.Label(body, text=name, bg=CARD, fg=TXT, font=(FONT, 10, "bold"),
                         anchor="w").grid(row=r, column=1, padx=(0, 10), pady=pad, sticky="w")
                tk.Label(body, text=dist, bg=CARD, fg=ORANGE if dist == _L('here') else DIM,
                         font=(FONT, 10), anchor="e").grid(row=r, column=2, padx=(0, 10), pady=pad, sticky="e")
                tk.Label(body, text=detail, bg=CARD, fg=TXT, font=(FONT, 10), anchor="w",
                         justify="left", wraplength=520).grid(row=r, column=3, padx=(0, 10), pady=pad, sticky="w")
    except Exception as ex:
        logger.debug("Fenetre A voir", exc_info=ex)
    top.after(2000, _draw)
