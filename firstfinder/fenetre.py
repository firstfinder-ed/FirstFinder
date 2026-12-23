"""Barre de commandes de la fenetre EDMC (deux lignes, uniquement des boutons) :

    Destination [............] [Auto ▾] [Calculer] [✕] [Carte] [À voir]
    [Bulle 100 al] [Copier #1] [Explorer] [Retour bulle] [Saut auto : oui] [Plus ▾]

Pas de cases a cocher (illisibles avec le theme sombre d'EDMC) : des boutons qui changent de
texte et des menus. Chaque bouton a une bulle d'aide (bulles.py).
"""
from __future__ import annotations

from .i18n import _L
import tkinter as tk

from config import config
from theme import theme

from .bulles import bulle
from .constants import K_AUTOTARGET, K_HOME, K_KEY_TARGET, K_ROUTE_SUPER
from .core import S, _notify, _radius, _setting_int, _setting_str, logger

MODES = (
    ("auto", "Auto"),
    ("rapide", _L('Fast')),
    ("eco", _L('Economical')),
    ("neutrons", "Neutrons"),
)
_MODE_HELP = (
    _L('Route mode (then “Calculate”):\n• Auto: straight to the destination (no neutron detour). Looks for pristine systems on the way\n• Fast: like Auto, jumps close to max range, neutrons if the settings box is ticked. Looks for pristine systems (less room)\n• Economical: shorter jumps, less fuel. The best for discovering\n• Neutrons: neutron star highway (FSD x4 after the cone), the fastest, but looks for no pristine system\nAlso in this menu: “FSD supercharged at start”.')
)

_w: dict[str, tk.Widget] = {}
_vars: dict[str, tk.Variable] = {}


def _label_of(code: str) -> str:
    return dict(MODES).get(code, "Auto")


def _mode_text() -> str:
    from .itineraire import route_mode
    text = _label_of(route_mode())
    if _setting_int(K_ROUTE_SUPER, 0):
        text += _L(' · supercharged')
    return f"{text} ▾"


def _auto_text() -> str:
    return _L('Auto jump: on') if _setting_int(K_AUTOTARGET, 0) else _L('Auto jump: off')


def refresh() -> None:
    """Textes des boutons d'accord avec les reglages (appele a chaque rafraichissement)."""
    try:
        if "mode" in _w:
            _w["mode"].configure(text=_mode_text())
        if "auto" in _w:
            _w["auto"].configure(text=_auto_text())
        if "scan" in _w:
            running = S.scan["state"] == "running"
            _w["scan"].configure(text=_L('Bubble…') if running else _L('Bubble {v1} ly').format(v1=_radius()))
    except tk.TclError:
        pass


sync = refresh  # appele apres la fenetre Reglages


def _set_mode(code: str) -> None:
    from .itineraire import set_mode
    set_mode(code)
    refresh()


def _toggle_autotarget() -> None:
    """1.1.39 : le saut auto est experimental ; l'activer demande d'accepter l'avertissement."""
    if not _setting_int(K_AUTOTARGET, 0):
        from tkinter import messagebox
        from .prefs import EXP_WARNING
        if not messagebox.askyesno(_L('FirstFinder: experimental option'),
                                   EXP_WARNING + _L('\n\nEnable auto jump?'), icon="warning"):
            return
    _toggle(K_AUTOTARGET, 0)


def _toggle(key: str, default: int) -> None:
    try:
        config.set(key, 0 if _setting_int(key, default) else 1)
    except Exception as ex:
        logger.debug(f"Reglage {key} non enregistre", exc_info=ex)
    refresh()
    _notify()


def _popup(btn, menu) -> None:
    menu.tk_popup(btn.winfo_rootx(), btn.winfo_rooty() + btn.winfo_height())


def _mode_menu(btn) -> None:
    from .itineraire import route_mode
    menu = tk.Menu(btn, tearoff=0)
    # 1.2.6 : coche ecrite apres le libelle (la coche native de Tk recouvrait la premiere
    # lettre sous Windows avec une mise a l'echelle de l'ecran au-dessus de 100 %)
    current = route_mode()
    for code, text in MODES:
        menu.add_command(label=text + ("  ✔" if code == current else ""),
                         command=lambda c=code: _set_mode(c))
    menu.add_separator()
    sup = _setting_int(K_ROUTE_SUPER, 0)
    menu.add_command(label=_L('FSD supercharged at start') + ("  ✔" if sup else ""),
                     command=lambda: _toggle(K_ROUTE_SUPER, 0))
    _popup(btn, menu)


def _plus_menu(btn, on_history) -> None:
    from .analysis import _copy_analysis
    from .scan import _clear_cands
    menu = tk.Menu(btn, tearoff=0)
    from .itineraire import copy_here
    menu.add_command(label=_L('Copy the current system') + (f" ({S.current})" if S.current else ""),
                     command=copy_here)
    from .itineraire import copy_dest
    dest = (S.dest or {}).get("name", "")
    menu.add_command(label=_L('Copy the final destination') + (f" ({dest})" if dest else ""),
                     command=copy_dest)
    menu.add_command(label=_L('Route history…'), command=on_history)
    # « Vendre au plus près » : bouton « Carte » depuis la 1.1.26 (demande de l'auteur)
    # boxels devines : seulement par leurs raccourcis, en jeu (souhait de l'auteur)
    menu.add_separator()
    menu.add_command(label=_L('Clear the system list'), command=_clear_cands)
    menu.add_command(label=_L('Copy the full analysis'), command=_copy_analysis)
    # 1.2.25 (demande de l'auteur) : mises a jour depuis GitHub
    from . import maj
    menu.add_separator()
    info = getattr(S, "update_info", None)
    if info:
        menu.add_command(label=_L('Update to version {v1}').format(v1=info["version"]), command=maj.install)
        menu.add_command(label=_L('What is new (GitHub page)'), command=maj.open_page)
    else:
        menu.add_command(label=_L('Check for updates'), command=lambda: maj.start(force=True))
    _popup(btn, menu)


def _explore_menu(btn, on_explore) -> None:
    menu = tk.Menu(btn, tearoff=0)
    menu.add_command(label=_L('One probably pristine system (fast)'), command=on_explore)
    menu.add_command(label=_L('Long voyage into pristine space…'), command=lambda: _open_voyage(btn))
    _popup(btn, menu)


def _open_map(btn) -> None:
    """Carte « Partir explorer » (0.73.0)."""
    from .carte_explorer import open_window
    try:
        open_window(btn.winfo_toplevel())
    except Exception as ex:
        logger.error("Carte d'exploration", exc_info=ex)


def _open_sale(btn) -> None:
    """Carte « Vendre au plus près » (1.1.26)."""
    from . import vente
    try:
        vente.open_window(btn.winfo_toplevel())
    except Exception as ex:
        logger.error("Carte de vente", exc_info=ex)


def _open_poi(btn) -> None:
    """Liste complete « À voir » (1.2.21, demande de l'auteur)."""
    from .interet_fenetre import open_window
    try:
        open_window(btn.winfo_toplevel())
    except Exception as ex:
        logger.error("Fenetre A voir", exc_info=ex)


def _open_voyage(btn) -> None:
    from .voyage_fenetre import open_window
    try:
        open_window(btn.winfo_toplevel())
    except Exception as ex:
        logger.error("Fenetre du grand voyage", exc_info=ex)


def _key_text() -> str:
    from .keys import _extra_text, _keys_human
    try:
        return _keys_human(_extra_text(K_KEY_TARGET))
    except Exception:
        return ""


def build_dest_bar(frame, entry_var, on_calc, on_clear, on_explore, on_home, on_history):
    from .actions import _copy_first
    from .scan import _start_scan
    bar = tk.Frame(frame)

    row0 = tk.Frame(bar)
    row0.grid(row=0, column=0, sticky=tk.W)
    tk.Label(row0, text="Destination").grid(row=0, column=0)
    entry = tk.Entry(row0, textvariable=entry_var, width=26)
    entry.grid(row=0, column=1, padx=(4, 0))
    entry.bind("<Return>", lambda _e: on_calc())
    bulle(entry, _L('System to reach (Enter = Calculate). A route plotted in the galaxy map also shows here.'))
    mode = tk.Button(row0, text=_mode_text())
    mode.configure(command=lambda: _mode_menu(mode))
    mode.grid(row=0, column=2, padx=(6, 0))
    bulle(mode, _MODE_HELP)
    _w["mode"] = mode
    bulle(tk.Button(row0, text=_L('Calculate'), command=on_calc),
          _L('Plots the route to the destination with the chosen mode (based on your ship: range, tank, cargo).')).grid(row=0, column=3, padx=(6, 0))
    bulle(tk.Button(row0, text="✕", command=on_clear),
          _L('Stops the current route and clears the destination (it stays in the history).')).grid(
        row=0, column=4, padx=(4, 0))
    # 1.2.72 (auteur) : « Carte » (ex Partir explorer) a droite de la croix, a la place de la vente
    explore = tk.Button(row0, text=_L('Map'))
    explore.configure(command=lambda: _open_map(explore))
    bulle(explore, _L('Opens the galaxy map: 3 suggested voyages (near, medium, far), Previous / Next to see others, or a point picked by hand on the map.')).grid(row=0, column=5, padx=(4, 0))
    voir = tk.Button(row0, text=_L('Worth a look'))  # 1.2.21 (auteur) : liste complete
    voir.configure(command=lambda: _open_poi(voir))
    bulle(voir, _L('Everything worth a look in the current system, ranked by interest (the overlay shows the first {n} only).').format(n=10)).grid(row=0, column=6, padx=(4, 0))

    row1 = tk.Frame(bar)
    row1.grid(row=1, column=0, sticky=tk.W, pady=(4, 0))
    home = (_setting_str(K_HOME, "Sol") or "Sol").strip() or "Sol"
    key = _key_text()
    scan = tk.Button(row1, text=_L('Bubble {v1} ly').format(v1=_radius()), command=_start_scan)
    _w["scan"] = scan
    auto = tk.Button(row1, text=_auto_text(), command=_toggle_autotarget)
    _w["auto"] = auto
    # 1.1.26 (auteur) : « Vendre au plus près » sur une carte ; 1.2.72 : « Ravitaillement proche »,
    # a la place de l'ancien bouton « Carte » (positions inversees a la demande de l'auteur)
    carte = tk.Button(row1, text=_L('Refuel nearby'))
    carte.configure(command=lambda: _open_sale(carte))
    plus = tk.Button(row1, text=_L('More ▾'))
    plus.configure(command=lambda: _plus_menu(plus, on_history))
    items = (
        (scan, _L('Analyses the systems around you (EDSM, Spansh) and ranks those still to discover.')),
        (tk.Button(row1, text=_L('Copy #1'), command=_copy_first),
         _L('Copies the best suggested system: paste it into the galaxy map search.')),
        (carte,
         _L('Map to sell nearby: the nearest station and fleet carrier buying exploration and exobiology data, and Sol. “Go” plots the route.')),
        (tk.Button(row1, text=_L('Back to the bubble'), command=on_home),
         _L('Neutron highway to {home} (adjustable).').format(home=home)),
        (auto, _L('Auto jump (click = on / off): at each step, the plugin opens the galaxy map, searches for the next step, plots the route and closes the map.\n')
               + (_L('{key}: target the next step right now.').format(key=key) if key else
                  _L('“Target now” shortcut: Settings > Shortcuts.'))),
        (plus, _L('Route history, clear the list, copy the full analysis.')),
    )
    for col, (widget, tip) in enumerate(items):
        bulle(widget, tip).grid(row=0, column=col, padx=(0 if col == 0 else 4, 0))
    theme.update(bar)
    return bar
