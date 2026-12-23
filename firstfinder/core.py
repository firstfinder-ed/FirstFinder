"""Etat partage, journalisation, acces aux reglages et notifications."""
from __future__ import annotations
from typing import TYPE_CHECKING

from pathlib import Path
from typing import Any
import collections
import logging
import os
import queue
import re
import threading
import time
import tkinter as tk

from config import appname, config

from .constants import (
    COPY_MSG_MS,
    DEFAULT_THEME,
    EVENT,
    HOTKEY_EVENT,
    K_COLOR,
    K_EDSM,
    K_OUTPORT,
    K_RADIUS,
    K_ROUTE,
    K_SPANSH,
    K_THEME,
    OUTRIDER_DEFAULT_PORT,
    PLUGIN_DIR,
    THEMES,
    THEME_SKINS,
    SKIN_DEFAULT,
)

if TYPE_CHECKING:
    from .hotkeys import _HotkeyThread


_folder = PLUGIN_DIR.name


logger = logging.getLogger(f"{appname}.{_folder}")


if not logger.hasHandlers():
    logger.setLevel(logging.INFO)
    _handler = logging.StreamHandler()
    _handler.setFormatter(
        logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
    )
    logger.addHandler(_handler)


def _new_scan() -> dict[str, Any]:
    return {
        "state": "idle", "origin": "", "radius": 0, "pos": None,
        "done": 0, "total": 0, "found": 0, "edsm_n": 0, "spansh_n": 0,
        "out_n": 0, "out_radius": None, "out_boxel": None, "members": {},
        "unverified": 0, "results": [], "scanned_list": [],
        "any_total": False, "file": "", "message": "", "spansh_msg": "",
        "edsm_msg": "", "outrider_msg": "", "edastro_msg": "",
        "cancel": threading.Event(),
    }


class _State:
    def __init__(self) -> None:
        self.frame: tk.Frame | None = None
        self.body: tk.Frame | None = None
        self.dest_var: tk.StringVar | None = None
        self.dest: dict[str, Any] | None = None
        self.dest_msg = ""
        self.plot_busy = ""  # 1.1.28 : destination d'un calcul d'itineraire en cours (overlay)
        self.visited: set[str] = set()
        self.visited_pos: dict[str, tuple[float, float, float]] = {}
        self.dead: dict[str, float] = {}
        self.last_copied = ""
        self.fuel_cap: float | None = None
        self.fuel_level: float | None = None
        self.fuel_ts = 0.0
        self.max_range: float | None = None
        self.jumps: list[tuple[float, float, int]] = []
        self.arrival_class = ""
        self.queue: queue.Queue = queue.Queue()
        self.hotkey_queue: queue.Queue = queue.Queue()
        self.verify_queue: queue.Queue = queue.Queue()
        self.verifying: set[str] = set()
        self.hk_thread: _HotkeyThread | None = None
        self.thread: threading.Thread | None = None
        self.scan_thread: threading.Thread | None = None
        self.stop = threading.Event()
        self.lock = threading.RLock()  # re-entrant : un appel imbrique ne peut plus figer EDMC
        self.cache: dict[str, dict[str, Any]] = {}
        self.addr: dict[str, int] = {}
        self.pending: set[str] = set()
        self.cands: dict[str, dict[str, Any]] = {}
        self.scanned: dict[str, float] = {}
        self.verdicts: dict[str, dict[str, list[int]]] = {}
        self.suggested: dict[str, float] = {}
        self.copy_msg = ""
        self.kill_confirm_until = 0.0
        self.edastro_calls: list[float] = []
        self.edastro_headers: dict[str, str] = {}
        self.edastro_remaining: int | None = None
        self.edastro_reset_at: float = 0.0
        self.scan_dirty = False
        self.my_discovered: set[str] = set()  # systemes deja decouverts par le joueur
        self.my_discovered_ready = False
        self.here_bio: dict[str, Any] = {}  # systeme actuel : planetes bio (Spansh)
        self.my_mapped: set[str] = set()  # corps cartographies a la sonde par le joueur (SAAScanComplete)
        self.explore_name = ""  # destination d'exploration a afficher (thread Tk)
        self.last_auto_scan = 0.0  # debut de la derniere analyse automatique
        self.current = ""
        self.target = ""
        self.pos: tuple[float, float, float] | None = None
        self.body_count: int | None = None
        self.honk_progress: float | None = None  # Progress du detecteur (1.0 = tout trouve)
        self.overlay = None
        self.drawn = 0
        self.scan: dict[str, Any] = _new_scan()
        self.boxel_cache: dict[str, tuple[str, float]] = {}
        self.known: set[str] = set()
        self.scoop_hidden = 0
        self.star_seen: dict[str, str] = {}
        self.star_checked: dict[str, float] = {}
        self.ctx = "ship"
        self.game_target: str | None = None  # Status.json Destination.Name (cible du jeu)
        self.in_station = False  # a quai ou a pied dans une station (bio ici et radar masques)
        self.gui_focus = 0
        self.fg_game = True
        self.route_cache: dict[tuple[int, int, int], tuple[float, dict[str, Any]]] = {}
        self.route_spheres: list[tuple[tuple[float, float, float], dict[str, Any]]] = []
        self.route_state: dict[str, Any] = {
            "running": False, "sig": None, "msg": "", "time": 0.0, "count": 0,
        }
        self.last_sections: dict[str, Any] = {"notes": [], "sections": []}
        self.native_dirty = True
        self.native_force_until = 0.0
        self.native_ok = True
        self.ship_type = ""
        self.verify_thread: threading.Thread | None = None
        self.status_flags = 0
        # 1.1.9 : saut auto en attente de la surcharge du FSD (cone d'une etoile a neutrons)
        self.status_body = ""     # 1.1.11 : Status.json BodyName (planete proche)
        self.boost_wait = ""      # systeme ou le ciblage attend la surcharge
        self.boosted_in = ""      # systeme ou le FSD a ete surcharge (JetConeBoost)
        self.boosted_at = 0.0     # 1.2.15 : heure du JetConeBoost (pause de 3 s avant le ciblage)
        self.fuel_warn: tuple[str, str] = ("", "")  # 1.2.15 : (systeme, alerte carburant rouge)
        self.honk_system = ""
        self.honk_gen = 0
        self.honk_abort = threading.Event()
        self.honk_running = False
        self.honk_pending = ""  # systeme ou le detecteur est prevu (delai d'arrivee en cours)
        self.spectre_busy = ""  # systeme ou le FSS est ouvert automatiquement (spectre)
        self.jump_star = ("", "")  # 1.2.16 : (systeme, StarClass) du dernier StartJump hyperespace
        self.autojump_armed = False  # saut auto demarre a la main (raccourci), jamais seul
        self.autojump_paused = False  # 1.2.10 : mis en pause par un raccourci de choix (Alt/Ctrl/Maj+n)
        self.loaded_at = 0.0  # LoadGame : le jeu vient de charger (ciblage auto retarde)
        self.honk_done = ""  # systeme ou le jeu a confirme le scan (FSSDiscoveryScan)
        self.fire_group = -1  # 1.1.15 : groupe de tir actuel (Status.json FireGroup, 0 = le 1er)
        self.ship_id: int | None = None  # 1.1.15 : vaisseau actuel (Loadout ShipID)
        self.honk_msg = ""  # message du fil du detecteur, affiche par le fil principal
        self.arrival_disc: dict[str, bool] = {}  # systeme -> etoile d'arrivee deja decouverte ?
        self.banner: tuple[str, str, float] | None = None  # (titre, systeme, fin) au centre
        self.banner_done: set[str] = set()
        self.layouts: dict[str, dict[str, int]] = {}
        self.game_up = True
        self.toast: tuple[str, float] | None = None
        self.hk_reg_failed: list[str] = []
        self.hk_active = False
        self.shape_ids: set[str] = set()
        self.fsd_model: dict[str, Any] | None = None  # caracteristiques de saut (itineraire)
        self.cargo = 0.0
        self.itin: dict[str, Any] | None = None  # itineraire saut par saut en cours
        self.msg_ids: set[str] = set()
        self.events: collections.deque = collections.deque(maxlen=60)
        self.dest_bar: Any = None
        self.update_info: dict[str, Any] | None = None  # 1.2.25 : version plus recente sur GitHub
        self.update_done = ""  # 1.2.25 : version installee par « Mettre a jour » (relancer EDMC)
        self.edastro_bad = 0
        self.verify_errors: dict[str, int] = {}
        self.verify_starts: list[float] = []
        self.known_dirty = 0
        self.verify_done: dict[str, set[str]] = {}
        self.proposed: dict[str, float] = {}
        self.paste_lock = threading.Lock()
        self.hk_ok: list[str] = []
        self.hk_failed: list[str] = []
        self.hk_received = 0
        self.hk_last: tuple[str, float] | None = None


S = _State()


def _setting_int(key: str, default: int) -> int:
    try:
        return int(config.get_int(key, default=default))
    except Exception:
        return default


def _setting_str(key: str, default: str = "") -> str:
    try:
        value = config.get_str(key, default=default)
    except Exception:
        return default
    return value if isinstance(value, str) else default


def _radius() -> int:
    return max(10, min(100, _setting_int(K_RADIUS, 50)))


def _sources() -> list[str]:
    chosen = []
    if _setting_int(K_EDSM, 1):
        chosen.append("edsm")
    if _setting_int(K_SPANSH, 1):
        chosen.append("spansh")
    return chosen or ["edsm"]


def _outrider_url() -> str:
    port = max(1024, min(65535, _setting_int(K_OUTPORT, OUTRIDER_DEFAULT_PORT)))
    return f"http://127.0.0.1:{port}/api/nearby"


DATA_SUBDIR = "donnees"  # fichiers du plugin, dans son propre dossier


def _data_dir() -> Path:
    path = PLUGIN_DIR / DATA_SUBDIR
    try:
        path.mkdir(exist_ok=True)
    except OSError as ex:
        logger.debug("Cannot create data folder", exc_info=ex)
    return path


def _migrate_data_dir() -> None:
    """Deplace une fois les anciens fichiers firstfinder_* du dossier d'EDMC vers
    le dossier du plugin (un fichier deja present a destination est garde tel quel)."""
    import shutil
    app_dir = getattr(config, "app_dir_path", None)
    if not app_dir:
        return
    old = Path(app_dir)
    if not old.is_dir():
        return
    dest = _data_dir()
    if old.resolve() == dest.resolve():
        return
    moved = 0
    for src in old.glob("firstfinder_*"):
        if not src.is_file() or (dest / src.name).exists():
            continue
        try:
            shutil.move(str(src), str(dest / src.name))
            moved += 1
        except OSError as ex:
            logger.debug(f"Cannot move {src.name}", exc_info=ex)
    if moved:
        logger.info(f"{moved} fichier(s) deplace(s) vers {dest}")


def _notify() -> None:
    if config.shutting_down or S.frame is None:
        return
    try:
        S.frame.event_generate(EVENT, when="tail")
    except Exception as ex:
        logger.debug("event_generate failed", exc_info=ex)


def _notify_hotkey() -> None:
    if config.shutting_down or S.frame is None:
        return
    try:
        S.frame.event_generate(HOTKEY_EVENT, when="tail")
    except Exception as ex:
        logger.debug("hotkey event_generate failed", exc_info=ex)


def _pal(key: str) -> str:
    """Couleur du theme actif ; une couleur personnalisee valide prime."""
    custom = (_setting_str(K_COLOR.get(key, ""), "") or "").strip()
    if re.fullmatch(r"#[0-9a-fA-F]{6}", custom):
        return custom
    theme = THEMES.get(_setting_str(K_THEME, DEFAULT_THEME), THEMES[DEFAULT_THEME])
    return theme[key]


def _skin(key: str):
    """Matière de carte du thème actif : bg, edge, sep, main, dim, tsep, radius (0.74.0)."""
    return THEME_SKINS.get(_setting_str(K_THEME, DEFAULT_THEME), SKIN_DEFAULT).get(key, SKIN_DEFAULT[key])


def _dim(color: str, factor: float = 0.45) -> str:
    try:
        r, g, b = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    except ValueError:
        return "#7a3600"
    return "#%02x%02x%02x" % (int(r * factor), int(g * factor), int(b * factor))


def _route_on() -> bool:
    return bool(_setting_int(K_ROUTE, 1))


def _clear_copy_msg() -> None:
    from .display import _refresh_ui
    if config.shutting_down or S.frame is None or not S.copy_msg:
        return
    S.copy_msg = ""
    _refresh_ui()


def _set_message(text: str) -> None:
    from .display import _refresh_ui
    from .overlay import _overlay_lines, _queue_draw
    S.copy_msg = text
    S.toast = (text, time.time() + 6)
    try:
        _queue_draw(_overlay_lines())
    except Exception as ex:
        logger.debug("Toast failed", exc_info=ex)
    _refresh_ui()
    if S.frame is not None:
        S.frame.after(COPY_MSG_MS, _clear_copy_msg)


def _num(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)
