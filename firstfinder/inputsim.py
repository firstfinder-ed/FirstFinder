"""Envoi de touches au jeu : collage et saisie du texte."""
from __future__ import annotations

import sys
import threading
import time

from .constants import (
    K_PASTEENTER,
    K_PASTEMODE,
    PASTE_DELAY,
    PLUGIN_NAME,
    SC_ALT,
    SC_CTRL,
    SC_ENTER,
    SC_SHIFT,
    SC_V,
    _VK_MODS,
)
from .core import (
    S,
    _setting_int,
    logger,
)


def _wait_modifiers_released(user32, timeout: float = 1.5) -> None:
    """Attend que Ctrl/Alt/Maj du raccourci soient relaches.

    Sans cela, le Ctrl+V envoye au jeu deviendrait Alt+Ctrl+V et l'Entree
    deviendrait Alt+Entree pendant que la touche du raccourci est encore tenue.
    """
    end = time.time() + timeout
    while time.time() < end:
        if not any(user32.GetAsyncKeyState(vk) & 0x8000 for vk in _VK_MODS):
            return
        time.sleep(0.02)
    for vk in _VK_MODS:
        if user32.GetAsyncKeyState(vk) & 0x8000:
            user32.keybd_event(vk, 0, 2, 0)  # relache virtuel


_VK_CTRL_ALT = (0x11, 0x12, 0xA2, 0xA3, 0xA4, 0xA5)  # Ctrl, Alt (gauche/droite)


def _drop_ctrl_alt(user32) -> None:
    """Relache (virtuellement) Ctrl et Alt s'ils sont tenus : la saisie qui suit reste propre."""
    for vk in _VK_CTRL_ALT:
        if user32.GetAsyncKeyState(vk) & 0x8000:
            user32.keybd_event(vk, 0, 2, 0)


def _scan_key(user32, scan: int, up: bool, delay: float = 0.03, ext: bool = False) -> None:
    # KEYEVENTF_SCANCODE (0x8) : les jeux lisent les codes materiels, pas les VK
    # ext : KEYEVENTF_EXTENDEDKEY (0x1) pour Inser, Suppr, Debut, Fin, PgUp/PgDn, fleches...
    # (sans lui, le jeu recoit la touche du pave numerique correspondante)
    user32.keybd_event(0, scan, 0x8 | (0x2 if up else 0) | (0x1 if ext else 0), 0)
    time.sleep(delay)


def _send_text(text: str) -> None:
    """Saisie Unicode (SendInput) : secours si Ctrl+V est ignore par le jeu."""
    import ctypes
    from ctypes import wintypes

    pul = ctypes.POINTER(ctypes.c_ulong)

    class KEYBDINPUT(ctypes.Structure):
        _fields_ = [
            ("wVk", wintypes.WORD), ("wScan", wintypes.WORD),
            ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD),
            ("dwExtraInfo", pul),
        ]

    class MOUSEINPUT(ctypes.Structure):
        _fields_ = [
            ("dx", wintypes.LONG), ("dy", wintypes.LONG),
            ("mouseData", wintypes.DWORD), ("dwFlags", wintypes.DWORD),
            ("time", wintypes.DWORD), ("dwExtraInfo", pul),
        ]

    class HARDWAREINPUT(ctypes.Structure):
        _fields_ = [
            ("uMsg", wintypes.DWORD), ("wParamL", wintypes.WORD),
            ("wParamH", wintypes.WORD),
        ]

    class _Union(ctypes.Union):
        _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT), ("hi", HARDWAREINPUT)]

    class INPUT(ctypes.Structure):
        _fields_ = [("type", wintypes.DWORD), ("u", _Union)]

    items = []
    for ch in text:
        code = ord(ch)
        if code > 0xFFFF:
            continue
        for flags in (0x4, 0x4 | 0x2):  # UNICODE, puis UNICODE | KEYUP
            items.append(INPUT(1, _Union(ki=KEYBDINPUT(0, code, flags, 0, None))))
    if not items:
        return
    array = (INPUT * len(items))(*items)
    ctypes.windll.user32.SendInput(len(items), array, ctypes.sizeof(INPUT))


def _char_keystroke(ch: str, vkscan, mapvk) -> tuple[int, list[int]] | None:
    """Caractere -> (code materiel, modificateurs a maintenir) selon la disposition active.

    vkscan(ch) -> valeur VkKeyScan (octet bas = VK, octet haut = Maj 1 / Ctrl 2 / Alt 4) ;
    mapvk(vk) -> code materiel. None si le caractere n'existe pas sur ce clavier.
    """
    res = vkscan(ch)
    if res in (-1, 0xFFFF):
        return None
    vk, state = res & 0xFF, (res >> 8) & 0xFF
    if vk == 0xFF:
        return None
    scan = mapvk(vk)
    if not scan:
        return None
    mods = []
    if state & 1:
        mods.append(SC_SHIFT)
    if state & 2:
        mods.append(SC_CTRL)
    if state & 4:
        mods.append(SC_ALT)
    return scan, mods


def _ctrl_alt_held(user32) -> bool:
    return any(user32.GetAsyncKeyState(vk) & 0x8000 for vk in _VK_CTRL_ALT)


def _type_text(user32, text: str, strict: bool = False, unicode: bool = False) -> bool:
    """Tape le texte touche par touche (codes materiels) : fonctionne la ou Ctrl+V est ignore.

    strict (1.2.15, ciblage auto) : si Ctrl ou Alt est tenu avant une touche, on attend qu'il
    soit relache (4 s au plus) au lieu de le relacher virtuellement : le jeu voyait encore la
    touche physique (repetition) et Ctrl+Alt = AltGr donnait des « @ » dans le nom. Rend False
    si la saisie a ete abandonnee."""
    import ctypes
    from ctypes import wintypes

    hkl = None
    try:
        user32.GetForegroundWindow.restype = wintypes.HWND
        tid = user32.GetWindowThreadProcessId(user32.GetForegroundWindow(), None)
        user32.GetKeyboardLayout.restype = ctypes.c_void_p
        hkl = user32.GetKeyboardLayout(tid)
    except Exception as ex:
        logger.debug("Keyboard layout unavailable", exc_info=ex)
    user32.VkKeyScanExW.restype = ctypes.c_short
    user32.MapVirtualKeyExW.restype = ctypes.c_uint
    try:
        # 1.2.17 : langue du clavier vue a chaque saisie (cas de l'auteur : Windows en anglais)
        logger.info(f"Saisie : clavier {int(hkl or 0) & 0xFFFF:04x} (layout {int(hkl or 0):x})"
                    + (", mode Unicode" if unicode else ""))
    except Exception:
        pass
    if unicode:
        # 1.2.17 : les caracteres eux-memes (independant de la langue du clavier)
        for ch in text:
            if strict and _ctrl_alt_held(user32):
                end = time.time() + 4.0
                while _ctrl_alt_held(user32) and time.time() < end:
                    time.sleep(0.02)
                if _ctrl_alt_held(user32):
                    return False
            _drop_ctrl_alt(user32)
            _send_text(ch)
            time.sleep(0.03)
        return True
    vkscan = lambda ch: user32.VkKeyScanExW(ch, hkl)  # noqa: E731
    mapvk = lambda vk: user32.MapVirtualKeyExW(vk, 0, hkl)  # MAPVK_VK_TO_VSC  # noqa: E731
    for ch in text:
        # 0.67.1 : Ctrl/Alt encore tenus (raccourci, ou touche qui deplie l'overlay) ->
        # Ctrl+Alt+0 = AltGr+0 = « @ » en AZERTY ; relache virtuel juste avant chaque touche
        if strict and _ctrl_alt_held(user32):
            end = time.time() + 4.0
            while _ctrl_alt_held(user32) and time.time() < end:
                time.sleep(0.02)
            if _ctrl_alt_held(user32):
                return False
        _drop_ctrl_alt(user32)
        stroke = _char_keystroke(ch, vkscan, mapvk)
        if stroke is None:
            _send_text(ch)  # secours : saisie Unicode
            continue
        scan, mods = stroke
        for m in mods:
            _scan_key(user32, m, False, 0.006)
        _scan_key(user32, scan, False, 0.012)
        _scan_key(user32, scan, True, 0.006)
        for m in reversed(mods):
            _scan_key(user32, m, True, 0.006)
    return True


def _paste_worker(mode: int, text: str, enter: bool) -> None:
    with S.paste_lock:
        try:
            import ctypes

            user32 = ctypes.windll.user32
            _wait_modifiers_released(user32)
            time.sleep(PASTE_DELAY)
            typed = mode == 1 and bool(text)
            if not typed and text:
                # 1.2.58 : le ciblage auto ne copie plus le nom ; s'il n'est pas dans le
                # presse-papiers, il est tape (Unicode) au lieu de coller autre chose
                try:
                    from .clip import _read_win
                    typed = _read_win().strip() != text.strip()
                except Exception:
                    typed = False
                if typed:
                    _type_text(user32, text, unicode=True)
            elif typed:
                _type_text(user32, text)
            if not typed:
                _scan_key(user32, SC_CTRL, False)
                _scan_key(user32, SC_V, False)
                _scan_key(user32, SC_V, True)
                _scan_key(user32, SC_CTRL, True)
            if enter:
                time.sleep(0.10)
                _scan_key(user32, SC_ENTER, False)
                _scan_key(user32, SC_ENTER, True)
        except Exception as ex:
            logger.debug("Paste failed", exc_info=ex)


def _paste_clipboard() -> None:
    """Colle le nom copie dans la fenetre active puis valide par Entree.

    Execute dans un thread court : l'interface d'EDMC ne se fige pas pendant
    l'attente du relachement des touches du raccourci.
    """
    if sys.platform != "win32":
        return
    threading.Thread(
        target=_paste_worker,
        args=(
            _setting_int(K_PASTEMODE, 0), S.last_copied,
            bool(_setting_int(K_PASTEENTER, 1)),
        ),
        name=f"{PLUGIN_NAME}-paste", daemon=True,
    ).start()
