"""Touches du joueur dans Elite Dangerous (fichiers .binds), pour le ciblage automatique.

Les reglages de commandes sont dans
%LOCALAPPDATA%\\Frontier Developments\\Elite Dangerous\\Options\\Bindings :
StartPreset.4.start (ou StartPreset.start) donne le nom du preset actif (une ligne par
categorie : general, vaisseau, SRV, a pied) et <preset>.<version>.binds contient, pour
chaque action, <Primary>/<Secondary> Device="Keyboard" Key="Key_M" avec d'eventuels
<Modifier Device="Keyboard" Key="Key_LeftShift"/>. Code ecrit pour FirstFinder.
"""
from __future__ import annotations

from .i18n import _L
from pathlib import Path
from typing import Any
import os
import re
import xml.etree.ElementTree as ET

from .core import logger

# codes materiels (jeu 1) ; True = touche etendue (fleches, Inser, Suppr, pave de navigation...)
_SC: dict[str, tuple[int, bool]] = {
    "Key_Escape": (0x01, False), "Key_Backspace": (0x0E, False), "Key_Tab": (0x0F, False),
    "Key_Enter": (0x1C, False), "Key_Space": (0x39, False), "Key_CapsLock": (0x3A, False),
    "Key_LeftShift": (0x2A, False), "Key_RightShift": (0x36, False),
    "Key_LeftControl": (0x1D, False), "Key_RightControl": (0x1D, True),
    "Key_LeftAlt": (0x38, False), "Key_RightAlt": (0x38, True),
    "Key_Minus": (0x0C, False), "Key_Equals": (0x0D, False),
    "Key_LeftBracket": (0x1A, False), "Key_RightBracket": (0x1B, False),
    "Key_SemiColon": (0x27, False), "Key_Apostrophe": (0x28, False), "Key_Grave": (0x29, False),
    "Key_BackSlash": (0x2B, False), "Key_Comma": (0x33, False), "Key_Period": (0x34, False),
    "Key_Slash": (0x35, False),
    "Key_UpArrow": (0x48, True), "Key_DownArrow": (0x50, True),
    "Key_LeftArrow": (0x4B, True), "Key_RightArrow": (0x4D, True),
    "Key_Insert": (0x52, True), "Key_Delete": (0x53, True), "Key_Home": (0x47, True),
    "Key_End": (0x4F, True), "Key_PageUp": (0x49, True), "Key_PageDown": (0x51, True),
    "Key_Numpad_0": (0x52, False), "Key_Numpad_1": (0x4F, False), "Key_Numpad_2": (0x50, False),
    "Key_Numpad_3": (0x51, False), "Key_Numpad_4": (0x4B, False), "Key_Numpad_5": (0x4C, False),
    "Key_Numpad_6": (0x4D, False), "Key_Numpad_7": (0x47, False), "Key_Numpad_8": (0x48, False),
    "Key_Numpad_9": (0x49, False), "Key_Numpad_Decimal": (0x53, False),
    "Key_Numpad_Add": (0x4E, False), "Key_Numpad_Subtract": (0x4A, False),
    "Key_Numpad_Multiply": (0x37, False), "Key_Numpad_Divide": (0x35, True),
    "Key_Numpad_Enter": (0x1C, True),
}
for _i, _c in enumerate("1234567890"):
    _SC[f"Key_{_c}"] = (0x02 + _i, False)
for _row, _start in (("QWERTYUIOP", 0x10), ("ASDFGHJKL", 0x1E), ("ZXCVBNM", 0x2C)):
    for _i, _c in enumerate(_row):
        _SC[f"Key_{_c}"] = (_start + _i, False)
for _i in range(1, 11):
    _SC[f"Key_F{_i}"] = (0x3A + _i, False)
_SC["Key_F11"], _SC["Key_F12"] = (0x57, False), (0x58, False)


def scan_of(key: str) -> tuple[int, bool] | None:
    return _SC.get(key)


def _folder() -> Path | None:
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~/AppData/Local")
    path = Path(base) / "Frontier Developments" / "Elite Dangerous" / "Options" / "Bindings"
    return path if path.is_dir() else None


def _preset_names(folder: Path) -> list[str]:
    for name in ("StartPreset.4.start", "StartPreset.start"):
        p = folder / name
        if p.is_file():
            lines = [ln.strip() for ln in p.read_text(encoding="utf-8", errors="replace").splitlines()]
            return [ln for ln in lines if ln]
    return []


def _binds_file(folder: Path, preset: str) -> Path | None:
    """Le .binds le plus recent du preset (ex. Custom.4.2.binds)."""
    files = [p for p in folder.glob("*.binds") if p.name.split(".")[0] == preset]
    if not files:
        return None
    def version(p: Path) -> tuple[int, ...]:
        nums = re.findall(r"\d+", p.name[len(preset):])
        return tuple(int(n) for n in nums)
    return max(files, key=lambda p: (version(p), p.stat().st_mtime))


def _keyboard(node) -> dict[str, Any] | None:
    if node is None or node.get("Device") != "Keyboard" or not node.get("Key"):
        return None
    mods = [m.get("Key") for m in node.findall("Modifier") if m.get("Device") == "Keyboard"]
    return {"key": node.get("Key"), "mods": [m for m in mods if m]}


def load(actions: tuple[str, ...]) -> tuple[dict[str, dict[str, Any]], list[str], str]:
    """{action: {"key", "mods"}} pour les actions liees au clavier, actions manquantes, et le
    fichier lu (ou un message d'erreur)."""
    folder = _folder()
    if folder is None:
        return {}, list(actions), _L('Bindings folder not found')
    found: dict[str, dict[str, Any]] = {}
    used = ""
    for preset in _preset_names(folder) or ["Custom"]:
        path = _binds_file(folder, preset)
        if path is None:
            continue
        try:
            root = ET.parse(path).getroot()
        except Exception as ex:
            logger.debug(f"Binds illisible : {path.name}", exc_info=ex)
            continue
        used = used or path.name
        for action in actions:
            if action in found:
                continue
            el = root.find(action)
            if el is None:
                continue
            for slot in ("Primary", "Secondary"):
                kb = _keyboard(el.find(slot))
                if kb and scan_of(kb["key"]) and all(scan_of(m) for m in kb["mods"]):
                    found[action] = kb
                    break
    missing = [a for a in actions if a not in found]
    return found, missing, used or _L('no .binds file')
