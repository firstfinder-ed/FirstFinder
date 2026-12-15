"""Etat du jeu : processus, fenetre au premier plan, vaisseau, chargement."""
from __future__ import annotations

from typing import Any
import sys

from config import config

from .core import (
    S,
    _num,
)
from .hotkeys import (
    _foreground_title,
)


def _game_running() -> bool:
    try:
        from monitor import monitor

        return bool(monitor.game_running())
    except Exception:
        return True  # EDMC ancien ou test : on ne masque pas par erreur


def _apply_loadout(entry: dict[str, Any]) -> None:
    ship = str(entry.get("Ship") or "")
    if isinstance(entry.get("ShipID"), int):
        S.ship_id = entry["ShipID"]  # 1.1.15 : groupe de tir du detecteur par vaisseau
    if ship and ship != S.ship_type:
        S.ship_type = ship
        S.native_dirty = True
    cap = entry.get("FuelCapacity")
    if isinstance(cap, dict):
        S.fuel_cap = _num(cap.get("Main")) or S.fuel_cap
    S.max_range = _num(entry.get("MaxJumpRange")) or S.max_range


def _sync_state(state: dict[str, Any] | None) -> None:
    """Etat cumule fourni par EDMC a chaque evenement (y compris le 'StartUp' envoye quand
    EDMC demarre en cours de session) : vaisseau, portee de saut, reservoir."""
    if not isinstance(state, dict):
        return
    ship = str(state.get("ShipType") or "")
    if isinstance(state.get("ShipID"), int):
        S.ship_id = state["ShipID"]
    changed = bool(ship and ship != S.ship_type)
    if changed:
        S.ship_type = ship
        S.native_dirty = True
    rng = _num(state.get("MaxJumpRange"))
    if rng and (changed or not S.max_range):
        S.max_range = rng
    cap = state.get("FuelCapacity")
    if isinstance(cap, dict) and not S.fuel_cap:
        S.fuel_cap = _num(cap.get("Main")) or S.fuel_cap


def _game_is_foreground(title: str) -> bool:
    low = (title or "").lower()
    if "market connector" in low or "edmarketconnector" in low:
        return False
    return "elite - dangerous" in low or "elite dangerous" in low


def _fg_poll() -> None:
    """Comme ED Outrider : l'overlay disparait quand une autre fenetre est active."""
    from .overlay import _overlay_lines, _queue_draw
    if config.shutting_down or S.frame is None:
        return
    fg = True
    if sys.platform == "win32":
        try:
            import ctypes

            fg = _game_is_foreground(_foreground_title(ctypes.windll.user32))
        except Exception:
            fg = True
    if fg != S.fg_game:
        S.fg_game = fg
        S.native_dirty = True
        _queue_draw(_overlay_lines())
    S.frame.after(300, _fg_poll)


def _game_poll() -> None:
    """Surveille le processus du jeu : overlay masque des que le jeu est ferme."""
    from .overlay import _overlay_lines, _queue_draw
    if config.shutting_down or S.frame is None:
        return
    up = _game_running()
    if up != S.game_up:
        S.game_up = up
        if not up:
            S.ctx = "none"
        _queue_draw(_overlay_lines())
    S.frame.after(2000, _game_poll)
