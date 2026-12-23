"""Raccourcis clavier globaux (Windows) et leurs touches."""
from __future__ import annotations

from .i18n import _L
import queue
import sys
import threading
import time
import tkinter as tk

from config import config

from .constants import (
    COPY_MSG_MS,
    DEAD_KEYSYMS,
    DIGIT_KEYSYMS,
    HOTKEY_BASE_ID,
    HOTKEY_POLL_MS,
    K_AUTOPASTE,
    K_BOXEL,
    K_CTRLPASTE,
    K_HK_TARGET,
    K_DEADKEY,
    K_HKSCOPE,
    K_HOTKEYS,
    K_KEY_ANALYSIS,
    K_KEY_EXPLORE,
    K_KEY_TARGET,
    K_KEY_HERE,
    K_KEY_DEST,
    K_KEY_OVL,
    K_KEY_SCAN,
    K_KILL,
    K_KILLKEY,
    K_MODBOXEL,
    K_MODCOPY,
    K_MODROUTE,
    K_NEXTKEY,
    K_NUMPAD,
    K_REPEATKEY,
    MAX_SHORTCUT,
    MOD_ALT,
    MOD_CONTROL,
    MOD_NOREPEAT,
    MOD_SHIFT,
    NAV_NAMES,
    NUMPAD_NAV,
    PLUGIN_NAME,
    PM_REMOVE,
    WM_HOTKEY,
)
from .core import (
    S,
    _clear_copy_msg,
    _notify,
    _route_on,
    _set_message,
    _setting_int,
    _setting_str,
    logger,
)
from .keys import (
    _combo_spec,
    _combo_text,
    _extra_text,
    _hotkeys_wanted,
    _kill_wanted,
    _mods_text,
    _parse_combo,
    _parse_mods,
)
from .scan import (
    _request_close_game,
    _start_scan,
)
from .inputsim import (
    _paste_clipboard,
)
from .actions import (
    _boxel_next,
    _boxel_pick,
    _boxel_repeat,
    _copy_index,
    _mark_last_dead,
    _route_pick,
    _toggle_overlay,
)


PICK_KINDS = ("copy", "boxel", "deadnext", "altdeadnext", "route", "next")


def _pick_target_on() -> bool:
    """Raccourcis de choix (Ctrl+n, Alt+n, Ctrl+Maj+n...) : saut auto vers le systeme choisi,
    au lieu de le coller dans la carte galactique (0.63.0, souhait de l'auteur)."""
    from . import autotarget
    return bool(_setting_int(K_HK_TARGET, 1)) and autotarget.enabled()


def _pick_pos(name: str):
    """Position du systeme choisi : bulle, boxels devines, sinon deduite du nom."""
    cand = S.cands.get(name) or {}
    pos = cand.get("pos") or (S.scan.get("members") or {}).get(name)
    if not pos:
        try:
            from .trous_noirs import alt_list
            pos = next((e.get("xyz") for e in alt_list() if e.get("name") == name), None)
        except Exception:
            pos = None
    if not pos:
        try:
            from .secteurs import xyz_of_name
            pos = xyz_of_name(name)
        except Exception:
            pos = None
    return tuple(pos) if pos else None


BOXEL_KINDS = ("boxel", "next", "deadnext", "altdeadnext")


def _target_pick(name: str, boxel: bool = False) -> None:
    from . import autotarget
    from .constants import K_BOXEL_HUNT
    # 1.1.39 : essais en chaine (jusqu'a 15 noms) seulement si l'option experimentale est cochee
    hunt = boxel and bool(_setting_int(K_BOXEL_HUNT, 0))
    nxt = _boxel_after if hunt else None
    try:
        from . import trous_noirs
        if trous_noirs.is_probable(name):
            # 1.2.31 (cas de l'auteur, 2026-12-20 18:21) : un probable inconnu du jeu partait
            # dans la chasse aux boxels ordinaires (15 noms, carte bloquee). Desormais : il est
            # ecarte (boxel vide) et seuls d'autres probables sont essayes, 3 au plus.
            _PROB_TRIES[0] = 0
            _PROB_BOXELS.clear()  # 1.2.66
            nxt = _probable_after
            if not _PROB_HUNT[0]:
                _PREV_TARGET[0] = _game_dest()  # 1.2.45 : cible a remettre en fin de chasse
                _LAST_PREV[0] = _PREV_TARGET[0]  # 1.2.56 : gardee pour une route tardive
            _PROB_HUNT[0] = True
            autotarget.request(name, _pick_pos(name), delay=0.3, force=True, next_alt=nxt,
                               on_fail=_hunt_over,
                               on_done=lambda _got: _PROB_HUNT.__setitem__(0, False))  # trouvee : on y va
            _set_message(_L('Auto jump to {name}').format(name=name))
            return
    except Exception as ex:
        logger.debug("Probables : verification impossible", exc_info=ex)
    autotarget.request(name, _pick_pos(name), delay=0.3, force=True, next_alt=nxt)
    _set_message(_L('Auto jump to {name}').format(name=name))


_PROB_TRIES = [0]
_PROB_HUNT = [False]  # 1.2.43 : chasse aux probables en cours
_PREV_TARGET: list = [None]  # 1.2.45 : (nom, xyz) de la destination du jeu avant la chasse


def _game_dest():
    """1.2.45 : destination du jeu (fin de la route tracee, sinon systeme vise), ou None."""
    try:
        from .itineraire import _read_navroute
        route = _read_navroute()
        if route:
            last = route[-1]
            pos = last.get("StarPos")
            return (str(last.get("StarSystem")), tuple(pos) if isinstance(pos, list) and len(pos) == 3 else None)
    except Exception as ex:
        logger.debug("Route du jeu illisible", exc_info=ex)
    if S.game_target and S.game_target != S.current:
        return (S.game_target, None)
    return None


_LAST_PREV: list = [None]  # 1.2.56 : cible du jeu d'avant la derniere chasse


def restore_after_late(late: str) -> None:
    """1.2.56 (cas de l'auteur, 2026-12-21 17:24-17:33) : route tardive vers un probable ordinaire
    alors que le saut auto est arrete : la cible d'avant la chasse est retracee (appui long), sinon
    un message dit de choisir une autre destination."""
    from . import autotarget
    prev = _LAST_PREV[0]
    if prev and prev[0] and prev[0] != S.current and prev[0].lower() != (late or "").lower():
        logger.info(f"Route tardive vers {late} : ancienne cible {prev[0]} retracee")
        autotarget.HOLD_FIRST[0] = True
        autotarget.request(prev[0], prev[1], delay=0.5, force=True)
        return
    S.toast = (_L('The game route now leads to {name} (ordinary star, plotted late): choose another destination').format(name=late),
               time.time() + 15)
    S.native_dirty = True


def _restore_target() -> None:
    """1.2.45 (demande de l'auteur) : chasse finie sans reprise de l'itineraire : la route du
    jeu menait encore a la derniere etoile ordinaire trouvee (etoile B). L'ancienne cible est
    remise."""
    prev = _PREV_TARGET[0]
    _PREV_TARGET[0] = None
    if not prev or not prev[0] or prev[0] == S.current:
        return
    cur = _game_dest()
    if cur and cur[0].lower() == prev[0].lower():
        return  # la route du jeu n'a pas change
    from . import autotarget
    logger.info(f"Chasse aux etoiles rares : ancienne cible {prev[0]} remise")
    autotarget.request(prev[0], prev[1], delay=0.3, force=True)


def _hunt_over(_name: str = "") -> None:
    """1.2.43 (demande de l'auteur) : chasse aux trous noirs / Wolf-Rayet finie sans etoile rare
    (plus de probables, nouvel appui, carte fermee) -> le saut auto de l'itineraire reprend."""
    if not _PROB_HUNT[0]:
        return
    _PROB_HUNT[0] = False
    if S.frame is None:
        return

    # 1.2.44 (demande de l'auteur) : panneau « aucun trou noir ni Wolf-Rayet » avant la reprise
    resume = bool(S.autojump_paused and not S.autojump_armed and S.itin)
    tries = max(1, _PROB_TRIES[0])
    back = not resume and bool(_PREV_TARGET[0]) and not S.autojump_armed
    sub = (_L('{n} probable(s) tried · route resumes') if resume
           else _L('{n} probable(s) tried · previous target restored') if back
           else _L('{n} probable(s) tried')).format(n=tries)
    from .i18n import fix
    sub = fix(sub)  # « 1 probable essayé », « 3 probables essayés »
    # 1.2.65 (demande de l'auteur) : au moins 3,5 s reellement affiche (5e champ)
    ban = (_L('NO BLACK HOLE OR WOLF-RAYET FOUND'), sub, time.time() + 3.5, "#c9b8ff", 3.5)
    S.banner = ban
    wait_until = time.time() + 12.0
    S.native_dirty = True
    logger.info(f"Chasse aux etoiles rares finie sans resultat ({tries} essai(s))")

    _RESUME[0] += 1
    token = _RESUME[0]

    def go() -> None:
        if token != _RESUME[0]:
            logger.info("Chasse aux etoiles rares : reprise annulee (etoile rare trouvee apres coup)")
            return
        if S.banner is ban and time.time() < wait_until and S.frame is not None:
            # 1.2.65 : la reprise rouvre la carte et masquerait le panneau : on attend sa fin
            S.frame.after(250, go)
            return
        if S.autojump_paused and not S.autojump_armed and S.itin:
            logger.info("Chasse aux etoiles rares : reprise du saut auto")
            _PREV_TARGET[0] = None
            from .itineraire import target_now
            target_now()
        else:
            logger.info(f"Chasse aux etoiles rares : pas de reprise (pause {S.autojump_paused}, "
                        f"saut auto {S.autojump_armed}, itineraire {bool(S.itin)})")
            if not S.autojump_armed:
                _restore_target()

    S.frame.after(3500, go)  # apres le panneau


_RESUME = [0]


def cancel_resume() -> None:
    """1.2.44 : etoile rare trouvee apres coup (route du jeu en retard) : pas de reprise."""
    _RESUME[0] += 1
    _PROB_HUNT[0] = False

# 1.2.38 (demande de l'auteur) : la chasse continue jusqu'a un nouvel appui sur la meme touche
# (ou une etoile rare trouvee, ou la carte fermee). 1.2.66 (choix de l'auteur « Seuil de chance
# + 15 noms max ») : 15 noms au plus (avant 40), 2 noms au plus par boxel
PROB_TRIES_MAX = 15
PROB_PER_BOXEL_HUNT = 2
_PROB_BOXELS: dict[str, int] = {}


def _boxel_of(name: str) -> str:
    import re
    return re.sub(r"\d+$", "", name or "")


def _probable_after(bad: str, unknown: bool = True):
    """Fil du ciblage : probable (trou noir / Wolf-Rayet) non trouve par le jeu -> ecarte
    (son boxel est vide), puis le probable suivant, PROB_TRIES_MAX essais au plus."""
    if S.frame is None:
        return None
    done = threading.Event()
    out: list = []

    def pick() -> None:
        try:
            from . import trous_noirs
            if unknown:
                # 1.2.36 : pas de confirmation = nom peut-etre mal tape (« @ ») : saute pour
                # cette session seulement, son boxel n'est plus ecarte pour de bon
                trous_noirs.skip(bad)
            else:
                trous_noirs.note_target(bad, "?")  # existe mais etoile refusee : pas rare
            _PROB_TRIES[0] += 1
            box = _boxel_of(bad)
            _PROB_BOXELS[box] = _PROB_BOXELS.get(box, 0) + 1
            if _PROB_TRIES[0] >= PROB_TRIES_MAX:
                return
            for e in trous_noirs.probable_entries():
                if _PROB_BOXELS.get(_boxel_of(e["name"]), 0) >= PROB_PER_BOXEL_HUNT:
                    continue  # 1.2.66 : deja 2 noms essayes dans ce boxel pendant cette chasse
                if e["name"] != bad and e.get("vstate") in ("unknown", "pending"):  # 1.2.41
                    S.last_copied = e["name"]
                    out.append((e["name"], tuple(e["xyz"]) if e.get("xyz") else None))
                    break
        finally:
            done.set()

    S.frame.after(0, pick)
    done.wait(5.0)
    return out[0] if out else None


_probable_after.max_tries = PROB_TRIES_MAX  # lu par autotarget (hunt_max)


def _boxel_after(bad: str, unknown: bool = True):
    """Fil du ciblage, carte ouverte : nom devine inconnu du jeu -> ecarte, boxel suivant
    (0.67.0 : sans refermer la carte). Le choix passe par le fil principal (Tk)."""
    if S.frame is None:
        return None
    done = threading.Event()
    out: list = []

    def pick() -> None:
        try:
            if unknown:
                S.last_copied = bad
                _mark_last_dead()  # inconnu du jeu : ecarte pour de bon
            else:
                S.proposed[bad] = time.time()  # existe, mais etoile refusee par le filtre
            if _boxel_next(paste=False) and S.last_copied:
                out.append((S.last_copied, _pick_pos(S.last_copied)))
        finally:
            done.set()

    S.frame.after(0, pick)
    done.wait(5.0)
    return out[0] if out else None


def _pause_autojump() -> None:
    """1.2.10 (demande de l'auteur) : un raccourci de choix (Alt+n, Ctrl+n, Maj+n...) = recherche
    manuelle ; le saut auto de l'itineraire se met en pause (itineraire garde) et un ciblage
    auto en cours est arrete. Le raccourci « viser maintenant » le relance d'ici."""
    if not S.autojump_armed:
        return
    from . import autotarget
    S.autojump_armed = False
    S.autojump_paused = True
    autotarget.cancel()
    logger.info("Saut auto en pause (raccourci de choix)")
    from .overlay import _paused_text
    S.toast = (_paused_text(), time.time() + 8)
    _notify()


def _handle_hotkey(action: str) -> None:
    from .analysis import _copy_analysis
    kind, _sep, arg = str(action).partition(":")
    if kind in BOXEL_KINDS:
        from . import autotarget
        if autotarget.hunting():
            # meme combinaison pendant la recherche de boxels : on arrete (souhait de l'auteur)
            autotarget.cancel()
            autotarget._toast(_L('Boxel search stopped'), 6)
            _hunt_over()  # 1.2.43 : chasse aux probables arretee -> reprise du saut auto
            return
    if kind in PICK_KINDS:
        _pause_autojump()
    target = kind in PICK_KINDS and _pick_target_on()
    if target:
        before, S.last_copied = S.last_copied, None
    try:
        if kind == "copy":
            if (_copy_index(int(arg)) and not target and _setting_int(K_CTRLPASTE, 1)
                    and _setting_int(K_AUTOPASTE, 1)):
                _paste_clipboard()
        elif kind == "boxel":
            _boxel_pick(int(arg), paste=not target)
        elif kind == "dead":
            _mark_last_dead()
        elif kind == "deadnext":
            _mark_last_dead()
            _boxel_next(paste=not target)
        elif kind == "altdeadnext":  # Alt+0 : comme Alt+n, sans filtre d'etoile
            _mark_last_dead()
            _boxel_next(paste=not target, filter_stars=False)
        elif kind == "route":
            _route_pick(int(arg), paste=not target)
        elif kind == "scan":
            _start_scan()
        elif kind == "overlay":
            _toggle_overlay()
        elif kind == "analysis":
            _copy_analysis()
        elif kind == "next":
            _boxel_next(paste=not target)
        elif kind == "repeat":
            _boxel_repeat()
        elif kind == "kill":
            _request_close_game()
        elif kind == "explore":
            from .route import _explore
            _explore()
        elif kind == "target":
            from .itineraire import target_now
            target_now()
        elif kind == "here":
            from .itineraire import copy_here
            copy_here()
        elif kind == "dest":
            from .itineraire import copy_dest
            copy_dest()
    except Exception as ex:
        logger.error(f"Hotkey {action} failed", exc_info=ex)
    if target:
        if S.last_copied:
            _target_pick(S.last_copied, boxel=kind in BOXEL_KINDS)
        else:
            S.last_copied = before  # rien de choisi : l'ancien choix reste (marquage « mort »)


def _on_hotkey(_event=None) -> None:
    while True:
        try:
            n = S.hotkey_queue.get_nowait()
        except queue.Empty:
            break
        _handle_hotkey(n)


def _poll_hotkeys() -> None:
    if config.shutting_down or S.frame is None:
        return
    _on_hotkey()
    S.frame.after(HOTKEY_POLL_MS, _poll_hotkeys)


def _bind_keys(frame: tk.Frame) -> None:
    for n, keys in enumerate(DIGIT_KEYSYMS, 1):
        for key in keys:
            try:
                frame.bind_all(
                    f"<Control-Key-{key}>", lambda _e, num=n: _copy_index(num, explicit=True)
                )
            except tk.TclError as ex:
                logger.debug(f"Cannot bind {key}", exc_info=ex)
    for key in DEAD_KEYSYMS:
        try:
            frame.bind_all(f"<Control-Key-{key}>", lambda _e: _mark_last_dead())
        except tk.TclError as ex:
            logger.debug(f"Cannot bind {key}", exc_info=ex)
    for n, keys in enumerate(DIGIT_KEYSYMS, 1):
        for key in keys:
            try:
                frame.bind_all(
                    f"<Alt-Key-{key}>",
                    lambda _e, num=n: _boxel_pick(num),
                )
            except tk.TclError as ex:
                logger.debug(f"Cannot bind Alt {key}", exc_info=ex)
    for key in DEAD_KEYSYMS:
        try:
            frame.bind_all(
                f"<Alt-Key-{key}>", lambda _e: (_mark_last_dead(), _boxel_next(filter_stars=False))
            )
        except tk.TclError as ex:
            logger.debug(f"Cannot bind Alt {key}", exc_info=ex)
    try:
        frame.bind_all(
            "<Control-Key-twosuperior>", lambda _e: _request_close_game(True)
        )
    except tk.TclError as ex:
        logger.debug("Cannot bind twosuperior", exc_info=ex)


def _is_admin() -> bool | None:
    if sys.platform != "win32":
        return None
    try:
        import ctypes

        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return None


def _hotkey_specs() -> list[tuple[int, int, int, str, str]]:
    """Liste (id, modificateurs, VK, action, libelle) des raccourcis a enregistrer."""
    specs: list[tuple[int, int, int, str, str]] = []

    def add(mods: int, vk: int, action: str, label: str) -> None:
        specs.append((
            HOTKEY_BASE_ID + len(specs) + 1, mods | MOD_NOREPEAT, vk, action, label,
        ))

    copy_text = _mods_text(K_MODCOPY, "Ctrl")
    copy_mods = _parse_mods(copy_text) or MOD_CONTROL
    boxel_text = _mods_text(K_MODBOXEL, "Alt")
    boxel_mods = _parse_mods(boxel_text) or MOD_ALT
    numpad = bool(_setting_int(K_NUMPAD, 0))

    def add_numpad(mods: int, n: int, action: str, text: str) -> None:
        add(mods, 0x60 + n, action, f"{text}+Num{n}")
        if mods & MOD_SHIFT:
            # Maj + pave numerique : Windows envoie alors la touche de navigation
            # (Fin, Bas, PgBas...) et non Num1..Num9 : on enregistre aussi celle-la
            add(mods, NUMPAD_NAV[n], action, _L('{text}+Num{n} ({v3})').format(text=text, n=n, v3=_L(NAV_NAMES[n])))

    if _setting_int(K_HOTKEYS, 1):
        for n in range(1, MAX_SHORTCUT + 1):
            add(copy_mods, 0x30 + n, f"copy:{n}", f"{copy_text}+{n}")
            if numpad:
                add_numpad(copy_mods, n, f"copy:{n}", copy_text)
    if _setting_int(K_BOXEL, 0):
        for n in range(1, MAX_SHORTCUT + 1):
            add(boxel_mods, 0x30 + n, f"boxel:{n}", f"{boxel_text}+{n}")
            if numpad:
                add_numpad(boxel_mods, n, f"boxel:{n}", boxel_text)
        for key, action in ((K_NEXTKEY, "next"), (K_DEADKEY, "deadnext"),
                            (K_REPEATKEY, "repeat")):
            spec = _combo_spec(key)
            if spec:
                add(spec[0], spec[1], action, spec[2])
            else:
                S.hk_failed.append(_L('{v1} (invalid combination)').format(v1=_combo_text(key)))
    if _route_on():
        route_text = _mods_text(K_MODROUTE, "Ctrl+Shift")
        route_mods = _parse_mods(route_text) or (MOD_CONTROL | MOD_SHIFT)
        if route_mods in (copy_mods, boxel_mods):
            S.hk_failed.append(_L('{text}+1..{SHORTCUT} (same modifier as another group)').format(text=route_text, SHORTCUT=MAX_SHORTCUT))
        else:
            for n in range(1, MAX_SHORTCUT + 1):
                add(route_mods, 0x30 + n, f"route:{n}", f"{route_text}+{n}")
                if numpad:
                    add_numpad(route_mods, n, f"route:{n}", route_text)
    for key, action in (
        (K_KEY_SCAN, "scan"), (K_KEY_OVL, "overlay"), (K_KEY_ANALYSIS, "analysis"),
        (K_KEY_EXPLORE, "explore"), (K_KEY_TARGET, "target"), (K_KEY_HERE, "here"), (K_KEY_DEST, "dest"),
    ):
        value = _extra_text(key)
        if not value:
            continue  # touche non attribuee
        parsed = _parse_combo(value)
        if parsed:
            add(parsed[0], parsed[1], action, value)
        else:
            S.hk_failed.append(_L('{value} (invalid combination)').format(value=value))
    if _setting_int(K_KILL, 0):
        kill_text = (_setting_str(K_KILLKEY, "") or "Ctrl+\u00b2").strip()
        parsed = _parse_combo(kill_text) or _parse_combo("Ctrl+\u00b2")
        if parsed:
            add(parsed[0], parsed[1], "kill", kill_text)
    return specs


def _foreground_title(user32) -> str:
    try:
        import ctypes
        from ctypes import wintypes

        user32.GetForegroundWindow.restype = wintypes.HWND
        user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        hwnd = user32.GetForegroundWindow()
        buf = ctypes.create_unicode_buffer(256)
        user32.GetWindowTextW(hwnd, buf, 256)
        return buf.value
    except Exception:
        return ""


class _HotkeyThread(threading.Thread):
    """Enregistre les raccourcis globaux ; en mode restreint, ils ne sont actifs
    que dans EDMC ou dans le cockpit du vaisseau (sinon la touche reste libre)."""

    def __init__(self, specs: list[tuple[int, int, int, str, str]], scoped: bool) -> None:
        super().__init__(name=f"{PLUGIN_NAME}-hotkeys", daemon=True)
        self.specs = specs
        self.scoped = scoped
        self.actions = {hid: (action, label) for hid, _m, _v, action, label in specs}
        self.ready = threading.Event()
        self.ok: list[str] = []
        self.failed: list[str] = []
        # deux groupes : "kill" (fermeture d'urgence, active partout dans le jeu)
        # et "main" (tous les autres, limites au cockpit en mode restreint)
        self.registered: dict[str, list[int]] = {"main": [], "kill": []}
        self.halt = False

    def _group_specs(self, group: str) -> list[tuple[int, int, int, str, str]]:
        return [sp for sp in self.specs if (sp[3] == "kill") == (group == "kill")]

    def _publish(self) -> None:
        S.hk_ok, S.hk_reg_failed = list(self.ok), list(self.failed)
        S.hk_active = bool(self.registered["main"])

    def _register(self, user32, group: str) -> None:
        specs = self._group_specs(group)
        labels = {sp[4] for sp in specs}
        self.ok = [x for x in self.ok if x not in labels]
        self.failed = [x for x in self.failed if x not in labels]
        self.registered[group] = []
        for hid, mods, vk, _action, label in specs:
            if user32.RegisterHotKey(None, hid, mods, vk):
                self.registered[group].append(hid)
                self.ok.append(label)
            else:
                self.failed.append(label)
        self._publish()

    def _unregister(self, user32, group: str) -> None:
        for hid in self.registered[group]:
            user32.UnregisterHotKey(None, hid)
        self.registered[group] = []
        self._publish()

    def _sync(self, user32) -> None:
        """Enregistre ou libere chaque groupe selon la fenetre active et le contexte."""
        title = _foreground_title(user32)
        wanted = {
            "main": _hotkeys_wanted(title, S.ctx, self.scoped),
            "kill": _kill_wanted(title, self.scoped),
        }
        for group, want in wanted.items():
            if not self._group_specs(group):
                continue
            if want and not self.registered[group]:
                self._register(user32, group)
            elif not want and self.registered[group]:
                self._unregister(user32, group)

    def run(self) -> None:
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        msg = wintypes.MSG()
        user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)  # cree la file de messages
        self._sync(user32)
        self.ready.set()
        last = 0.0
        while not self.halt:
            while user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, PM_REMOVE):
                if msg.message == WM_HOTKEY:
                    info = self.actions.get(int(msg.wParam))
                    if info:
                        S.hk_received += 1
                        S.hk_last = (info[1], time.time())
                        S.hotkey_queue.put(info[0])  # lue par _poll_hotkeys (thread Tk)
            now = time.time()
            if now - last >= 0.25:
                last = now
                self._sync(user32)
            time.sleep(0.03)
        for group in ("main", "kill"):
            self._unregister(user32, group)

    def stop(self) -> None:
        self.halt = True


def _stop_hotkeys() -> None:
    thread = S.hk_thread
    S.hk_thread = None
    if thread is not None:
        try:
            thread.stop()
            thread.join(timeout=2)
        except Exception as ex:
            logger.debug("Hotkey stop failed", exc_info=ex)


def _start_hotkeys() -> None:
    _stop_hotkeys()
    S.hk_ok = []
    S.hk_failed = []
    specs = _hotkey_specs()
    if not specs:
        return
    if sys.platform != "win32":
        S.copy_msg = _L('Global shortcuts: Windows only')
        return
    thread = _HotkeyThread(specs, bool(_setting_int(K_HKSCOPE, 1)))
    thread.start()
    thread.ready.wait(2)
    S.hk_thread = thread
    problems = S.hk_failed + thread.failed
    if problems:
        S.copy_msg = _L('Shortcuts not registered: ') + ", ".join(problems[:6])
        if S.frame is not None:
            S.frame.after(COPY_MSG_MS, _clear_copy_msg)


def _hotkey_status_text() -> str:
    admin = _is_admin()
    lines = [
        _L('EDMC running as administrator: ')
        + (_L("yes") if admin else _L("no") if admin is not None else _L("unknown")),
        _L('Shortcuts: ')
        + (_L('active now') if S.hk_active else _L('standing by (outside cockpit / EDMC)'))
        + _L(' | registered: {v1}').format(v1=len(S.hk_ok))
        + (f" ({', '.join(S.hk_ok[:12])}{'...' if len(S.hk_ok) > 12 else ''})" if S.hk_ok else ""),
    ]
    failed = S.hk_failed + S.hk_reg_failed
    if failed:
        lines.append(_L('Refused by Windows (already taken elsewhere): ') + ", ".join(failed))
    lines.append(_L('Shortcuts received since start: {received}').format(received=S.hk_received))
    if S.hk_last:
        ago = int(time.time() - S.hk_last[1])
        lines.append(_L('Last received: {v1} ({ago} s ago)').format(v1=S.hk_last[0], ago=ago))
    else:
        lines.append(_L('Press a shortcut: if it is caught, the counter goes up.'))
    return "\n".join(lines)
