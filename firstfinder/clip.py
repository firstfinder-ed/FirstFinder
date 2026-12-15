"""Presse-papiers sans historique (0.68.3, souhait de l'auteur).

Les noms de systemes copies par FirstFinder n'entrent plus dans l'historique du
presse-papiers de Windows (Win+V) ni dans la synchronisation cloud : en plus du texte, on
pose les formats « CanIncludeInClipboardHistory » et « CanUploadToCloudClipboard » a 0
(formats documentes par Microsoft pour les gestionnaires de mots de passe).
A l'arrivee dans le systeme copie, le presse-papiers est vide s'il contient encore ce nom.
Hors Windows (ou en cas d'echec), repli sur le presse-papiers de Tk.
"""
from __future__ import annotations

import sys
import time

from .core import S, logger

CF_UNICODETEXT = 13
GMEM_MOVEABLE = 0x0002
_NO_HISTORY = ("CanIncludeInClipboardHistory", "CanUploadToCloudClipboard")
# 2026-12-12 (l'auteur voit encore les noms dans Win+V) : en plus, le format documente qui exclut
# TOUT le contenu de l'historique et de la synchro (« n'importe quelle donnee »), et celui que
# les gestionnaires de presse-papiers tiers ignorent (comme KeePass)
_EXCLUDE = ("ExcludeClipboardContentFromMonitorProcessing", "Clipboard Viewer Ignore")
_api = None


def _win():
    """Fonctions Win32 avec leurs types (handles 64 bits), chargees une fois."""
    global _api
    if _api is None:
        import ctypes
        from ctypes import wintypes as w
        u, k = ctypes.windll.user32, ctypes.windll.kernel32
        u.OpenClipboard.argtypes = [w.HWND]
        u.OpenClipboard.restype = w.BOOL
        u.CloseClipboard.restype = w.BOOL
        u.EmptyClipboard.restype = w.BOOL
        u.SetClipboardData.argtypes = [w.UINT, w.HANDLE]
        u.SetClipboardData.restype = w.HANDLE
        u.GetClipboardData.argtypes = [w.UINT]
        u.GetClipboardData.restype = w.HANDLE
        u.RegisterClipboardFormatW.argtypes = [w.LPCWSTR]
        u.RegisterClipboardFormatW.restype = w.UINT
        k.GlobalAlloc.argtypes = [w.UINT, ctypes.c_size_t]
        k.GlobalAlloc.restype = w.HGLOBAL
        k.GlobalLock.argtypes = [w.HGLOBAL]
        k.GlobalLock.restype = w.LPVOID
        k.GlobalUnlock.argtypes = [w.HGLOBAL]
        k.GlobalFree.argtypes = [w.HGLOBAL]
        _api = (ctypes, u, k)
    return _api


def _open(u) -> bool:
    for _ in range(10):  # une autre appli peut tenir le presse-papiers un court instant
        if u.OpenClipboard(None):
            return True
        time.sleep(0.02)
    return False


def _put(ctypes, u, k, fmt: int, data: bytes) -> None:
    h = k.GlobalAlloc(GMEM_MOVEABLE, len(data))
    p = k.GlobalLock(h)
    ctypes.memmove(p, data, len(data))
    k.GlobalUnlock(h)
    if not u.SetClipboardData(fmt, h):
        k.GlobalFree(h)  # refuse : la memoire reste a nous


def _copy_win(text: str) -> bool:
    ctypes, u, k = _win()
    if not _open(u):
        return False
    try:
        u.EmptyClipboard()
        # formats d'exclusion poses AVANT le texte : l'historique les voit des la mise a jour
        for name in _EXCLUDE:
            fmt = u.RegisterClipboardFormatW(name)
            if fmt:
                _put(ctypes, u, k, fmt, (0).to_bytes(4, "little"))
        _put(ctypes, u, k, CF_UNICODETEXT, (text + "\0").encode("utf-16-le"))
        for name in _NO_HISTORY:
            fmt = u.RegisterClipboardFormatW(name)
            if fmt:
                _put(ctypes, u, k, fmt, (0).to_bytes(4, "little"))  # DWORD 0
        return True
    finally:
        u.CloseClipboard()


def copy(text: str) -> bool:
    """Copie un texte (nom de systeme) sans l'ajouter a l'historique de Windows."""
    if sys.platform == "win32":
        try:
            if _copy_win(text):
                return True
        except Exception as ex:
            logger.debug("Copie Win32 ratee, repli Tk", exc_info=ex)
    if S.frame is None:
        return False
    S.frame.clipboard_clear()
    S.frame.clipboard_append(text)
    S.frame.update()
    return True


def _read_win() -> str:
    ctypes, u, k = _win()
    if not _open(u):
        return ""
    try:
        h = u.GetClipboardData(CF_UNICODETEXT)
        if not h:
            return ""
        p = k.GlobalLock(h)
        try:
            return ctypes.wstring_at(p) if p else ""
        finally:
            k.GlobalUnlock(h)
    finally:
        u.CloseClipboard()


def clear_if(name: str) -> bool:
    """Vide le presse-papiers s'il contient encore ce nom (arrivee dans le systeme copie).
    Fonctionne depuis n'importe quel fil (Win32 seulement)."""
    if not name or sys.platform != "win32":
        return False
    try:
        if _read_win().strip().lower() != name.strip().lower():
            return False  # autre chose a ete copie depuis : on n'y touche pas
        _ctypes, u, _k = _win()
        if not _open(u):
            return False
        try:
            u.EmptyClipboard()
        finally:
            u.CloseClipboard()
        logger.info(f"Presse-papiers vide a l'arrivee dans {name}")
        return True
    except Exception as ex:
        logger.debug("Effacement du presse-papiers rate", exc_info=ex)
        return False
