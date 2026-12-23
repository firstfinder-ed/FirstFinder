"""Analyse et libelles des touches et combinaisons de touches."""
from __future__ import annotations

import re
import sys

from .i18n import _L
from .constants import (
    DEFAULT_EXTRA,
    DEFAULT_KEYS,
    DEFAULT_SCANCODES,
    K_HKMOD,
    K_MODBOXEL,
    K_MODCOPY,
    K_MODROUTE,
    MAPVK_VSC_TO_VK_EX,
    OLD_DEFAULT_KEYS,
    SC_SUPERSCRIPT2,
    VK_OEM_7,
    _COMBO_MODS,
    _IGNORED_KEYSYMS,
    _MOD_KEYSYMS,
    _NAMED_VK,
    _RESERVED,
    _VK_CAPTURE,
)
from .core import (
    _setting_int,
    _setting_str,
)


def _keys_human(text: str) -> str:
    """1.2.76 : « Shift » ou « Maj » selon la langue d'EDMC (affichage seulement)."""
    return re.sub(r"\b(?:Shift|Maj)\b", _L('Shift'), str(text or ""))


def _shortcut_text(group: str, n: int) -> str:
    """Libelle du raccourci pour la ligne n : 'Ctrl+1', 'Alt+2', 'Ctrl+Alt+3'."""
    if group == "sys":
        return _keys_human(f"{_mods_text(K_MODCOPY, 'Ctrl')}+{n}")
    if group == "around":
        return _keys_human(f"{_mods_text(K_MODBOXEL, 'Alt')}+{n}")
    return _keys_human(f"{_mods_text(K_MODROUTE, 'Ctrl+Shift')}+{n}")


def _vk_from_scancode(scan: int) -> int:
    """Code VK de la touche physique 'scan' dans la disposition de clavier active."""
    if sys.platform != "win32":
        return 0
    try:
        import ctypes

        return int(ctypes.windll.user32.MapVirtualKeyW(scan, MAPVK_VSC_TO_VK_EX))
    except Exception:
        return 0


def _combo_text(key: str) -> str:
    value = (_setting_str(key, DEFAULT_KEYS[key]) or "").strip()
    if (
        not value or value.lower() in OLD_DEFAULT_KEYS[key]
        or _parse_combo(value) is None  # invalide ou reservee (ex. Ctrl+C)
    ):
        return DEFAULT_KEYS[key]
    return value


def _combo_spec(key: str) -> tuple[int, int, str] | None:
    """(modificateurs, VK, libelle) d'une touche boxel.

    Par defaut : touches physiques de la rangee du bas, donc W X C en AZERTY et
    Z X C en QWERTY. Une combinaison personnalisee reste liee a la lettre saisie.
    """
    value = _combo_text(key)
    if value.lower() == DEFAULT_KEYS[key].lower():
        default = _parse_combo(DEFAULT_KEYS[key])
        vk = _vk_from_scancode(DEFAULT_SCANCODES[key])
        if default and 0x41 <= vk <= 0x5A:
            return default[0], vk, f"{DEFAULT_KEYS[key].rsplit('+', 1)[0]}+{chr(vk)}"
    parsed = _parse_combo(value)
    return (parsed[0], parsed[1], value) if parsed else None


def _extra_text(key: str) -> str:
    return (_setting_str(key, DEFAULT_EXTRA[key]) or "").strip()


def _key_label(key: str) -> str:
    spec = _combo_spec(key)
    return spec[2] if spec else _combo_text(key)


def _parse_mods(text: str) -> int | None:
    """'Ctrl+Maj' -> modificateurs seuls ; None si invalide ou vide."""
    parts = [p.strip().lower() for p in str(text).split("+") if p.strip()]
    mods = 0
    for part in parts:
        mod = _COMBO_MODS.get(part)
        if mod is None:
            return None
        mods |= mod
    return mods or None


def _mods_text(key: str, default: str) -> str:
    value = (_setting_str(key, "") or "").strip()
    if value and _parse_mods(value) is not None:
        return value
    if key == K_MODCOPY and _setting_int(K_HKMOD, 0):
        return "Ctrl+Maj"  # ancien reglage : Ctrl+Maj+chiffres
    return default


def _combo_from_event(
    state: int, keycode: int, keysym: str, mods_only: bool = False, allow_bare: bool = False,
) -> str | None:
    """Evenement clavier Tk -> 'Ctrl+Shift+W' (None si la touche n'est pas exploitable).

    Sous Windows, keycode est le code de touche virtuelle : les chiffres de la
    rangee du haut donnent '1'..'9' meme en AZERTY ('&' = touche 1).
    """
    if keysym in _IGNORED_KEYSYMS:
        return None
    mods = {
        "ctrl": bool(state & 0x4), "shift": bool(state & 0x1),
        "alt": bool(state & 0x20000), "win": False,
    }
    pressed = _MOD_KEYSYMS.get(keysym)
    if pressed:
        mods[pressed] = True
    parts = [
        label for label, key in (("Ctrl", "ctrl"), ("Alt", "alt"), ("Shift", "shift"), ("Win", "win"))
        if mods[key]
    ]
    if mods_only:
        return "+".join(parts) if pressed and parts else None
    if pressed:
        return None  # modificateur seul : on attend la touche
    if 0x30 <= keycode <= 0x39 or 0x41 <= keycode <= 0x5A:
        key = chr(keycode)
    elif 0x70 <= keycode <= 0x87:
        key = f"F{keycode - 0x6F}"
    elif 0x60 <= keycode <= 0x69:
        key = f"Num{keycode - 0x60}"
    elif keycode in _VK_CAPTURE:
        key = _VK_CAPTURE[keycode]
    elif keysym == "twosuperior":
        key = "\u00b2"
    else:
        return None
    if not parts and len(key) == 1 and not allow_bare:
        return None  # une lettre seule bloquerait la frappe partout
    return "+".join(parts + [key])


def _hotkeys_wanted(title: str, ctx: str, scoped: bool) -> bool:
    """Raccourcis actifs ? Toujours si non restreints ; sinon dans EDMC, ou dans le
    jeu uniquement quand on est dans le cockpit du vaisseau."""
    if not scoped:
        return True
    low = (title or "").lower()
    if "market connector" in low or "edmarketconnector" in low:
        return True
    if "elite - dangerous" in low or "elite dangerous" in low:
        return ctx == "ship"
    return False


def _kill_wanted(title: str, scoped: bool) -> bool:
    """Fermeture d'urgence : active dans EDMC et partout dans le jeu (vaisseau, SRV,
    a pied, cartes, menus), quel que soit le contexte."""
    if not scoped:
        return True
    low = (title or "").lower()
    return (
        "market connector" in low or "edmarketconnector" in low
        or "elite - dangerous" in low or "elite dangerous" in low
    )


def _parse_combo(text: str, allow_bare: bool = False) -> tuple[int, int] | None:
    """'Ctrl+Maj+N' -> (modificateurs, code VK) ; None si invalide."""
    parts = [p.strip().lower() for p in str(text).split("+")]
    parts = [p for p in parts if p]
    if not parts:
        return None
    key = parts[-1]
    mods = 0
    for part in parts[:-1]:
        mod = _COMBO_MODS.get(part)
        if mod is None:
            return None
        mods |= mod
    vk: int | None
    if len(key) == 1 and key.isascii() and key.isalnum():
        if not mods and not allow_bare:
            return None  # une lettre seule bloquerait la frappe partout
        vk = ord(key.upper())
    elif re.fullmatch(r"f([1-9]|1[0-9]|2[0-4])", key):
        vk = 0x70 + int(key[1:]) - 1
    elif re.fullmatch(r"num[0-9]", key):
        vk = 0x60 + int(key[3:])
    elif key in ("\u00b2", "sup2", "carre"):
        vk = _vk_from_scancode(SC_SUPERSCRIPT2) or VK_OEM_7
    elif re.fullmatch(r"sc[0-9a-f]{2}", key):
        vk = _vk_from_scancode(int(key[2:], 16)) or None  # touche physique
    else:
        vk = _NAMED_VK.get(key)
    if vk is None:
        return None
    if not allow_bare and (mods, vk) in _RESERVED:
        return None
    return mods, vk


_FOLD_MODS = {"ctrl": 0x11, "control": 0x11, "alt": 0x12, "maj": 0x10, "shift": 0x10, "win": 0x5B}


def _parse_fold_keys(text: str) -> list[int] | None:
    """Touches qui deplient l'overlay : 'Ctrl, Alt, Maj, F1' -> codes VK ; None si invalide."""
    vks = []
    for part in str(text).replace(";", ",").split(","):
        name = part.strip().lower()
        if not name:
            continue
        vk = _FOLD_MODS.get(name)
        if vk is None:
            combo = _parse_combo(name, allow_bare=True)
            if combo is None or combo[0]:
                return None  # une seule touche par entree, sans combinaison
            vk = combo[1]
        vks.append(vk)
    return vks or None
