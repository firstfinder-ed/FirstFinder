"""Bulles d'aide : une courte explication au survol de chaque bouton de la fenetre EDMC."""
from __future__ import annotations

import tkinter as tk

_DELAY_MS = 450


class Bulle:
    """Affiche `text` sous le widget apres un court survol ; disparait des que la souris sort."""

    def __init__(self, widget, text: str):
        self.widget = widget
        self.text = text
        self.tip = None
        self.job = None
        widget.bind("<Enter>", self._enter, add="+")
        widget.bind("<Leave>", self._leave, add="+")
        widget.bind("<ButtonPress>", self._leave, add="+")

    def _enter(self, _e=None) -> None:
        self._cancel()
        self.job = self.widget.after(_DELAY_MS, self._show)

    def _leave(self, _e=None) -> None:
        self._cancel()
        if self.tip is not None:
            try:
                self.tip.destroy()
            except tk.TclError:
                pass
            self.tip = None

    def _cancel(self) -> None:
        if self.job is not None:
            try:
                self.widget.after_cancel(self.job)
            except tk.TclError:
                pass
            self.job = None

    def _show(self) -> None:
        self.job = None
        try:
            x = self.widget.winfo_rootx() + 8
            y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4
            tip = tk.Toplevel(self.widget)
            tip.wm_overrideredirect(True)
            tip.attributes("-topmost", True)
            tk.Label(
                tip, text=self.text, justify=tk.LEFT, background="#11171a", foreground="#f0f7f8",
                relief=tk.SOLID, borderwidth=1, padx=6, pady=3, wraplength=420,
            ).pack()
            tip.wm_geometry(f"+{x}+{y}")
            self.tip = tip
        except tk.TclError:
            self.tip = None


def bulle(widget, text: str):
    """Ajoute une bulle d'aide et rend le widget (pour chainer avec .grid)."""
    Bulle(widget, text)
    return widget
