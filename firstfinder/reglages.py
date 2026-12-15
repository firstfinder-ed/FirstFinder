"""Reglages de FirstFinder au demarrage.

1. seed_defaults (1.1.32, choix de l'auteur) : sur une nouvelle installation, chaque reglage jamais
   enregistre recoit sa valeur par defaut (_INT_DEFAULTS, STR_DEFAULTS). Sans cela, le code
   utiliserait les valeurs par defaut ecrites a chaque appel, differentes de celles des Reglages.
   Un reglage deja enregistre n'est jamais touche.
2. export_current (1.1.31) : copie des valeurs « firstfinder_* » dans donnees/mes_reglages.json.
   Les EDMC recents les rangent dans config.toml (dossier d'EDMC), les anciens dans le registre.
"""
from __future__ import annotations

import json
import time
from typing import Any

from .core import _data_dir, logger

REG_PATH = r"Software\Marginal\EDMarketConnector"
PREFIX = "firstfinder_"


def _from_registry() -> dict[str, Any] | None:
    try:
        import winreg
    except ImportError:
        return None
    out: dict[str, Any] = {}
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_PATH) as key:
            i = 0
            while True:
                try:
                    name, value, _kind = winreg.EnumValue(key, i)
                except OSError:
                    break
                i += 1
                if name.lower().startswith(PREFIX):
                    out[name] = list(value) if isinstance(value, (list, tuple)) else value
    except OSError:
        return None
    return out


def _from_config() -> dict[str, Any]:
    """Secours hors Windows : seulement les reglages entiers connus."""
    from config import config
    from .constants import _INT_SETTINGS
    return {key: config.get_int(key, -999999) for key, _n, _lo, _hi in _INT_SETTINGS}


_SENT = -987654321
STR_DEFAULTS = {"firstfinder_route_mode": "neutrons", "firstfinder_st_off": "L T Y"}


def seed_defaults() -> None:
    from config import config
    from .constants import _INT_DEFAULTS, _INT_SETTINGS
    added = 0
    try:
        for key, _n, _lo, _hi in _INT_SETTINGS:
            if config.get_int(key, default=_SENT) == _SENT:
                config.set(key, int(_INT_DEFAULTS.get(key, 0)))
                added += 1
        for key, value in STR_DEFAULTS.items():
            if config.get_str(key, default="\x00") == "\x00":
                config.set(key, value)
                added += 1
    except Exception as ex:
        logger.info(f"Réglages par défaut non posés : {ex}")
        return
    if added:
        logger.info(f"Réglages par défaut posés : {added} (nouvelle installation ou nouveaux réglages)")


def _from_toml() -> dict[str, Any] | None:
    """EDMC recents : config.toml, lignes « firstfinder_x = valeur » (sans module toml)."""
    import re
    from pathlib import Path
    try:
        from config import config
        path = Path(config.app_dir_path) / "config.toml"
        text = path.read_text(encoding="utf-8")
    except Exception:
        return None
    out: dict[str, Any] = {}
    for line in text.splitlines():
        m = re.match(r"\s*(firstfinder_\w+)\s*=\s*(.+?)\s*$", line)
        if not m:
            continue
        raw = m.group(2)
        try:
            out[m.group(1)] = json.loads(raw)
        except ValueError:
            out[m.group(1)] = raw
    return out or None


def export_current() -> None:
    try:
        values, source = _from_toml(), "config.toml"
        if values is None:
            values, source = _from_registry(), "registre"
        if values is None:
            values, source = _from_config(), "config"
        data = {"date": time.strftime("%Y-%m-%d %H:%M:%S"), "source": source,
                "reglages": dict(sorted(values.items()))}
        path = _data_dir() / "mes_reglages.json"
        path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        logger.info(f"Réglages actuels copiés ({len(values)} valeurs, {source}) dans {path.name}")
    except Exception as ex:
        logger.info(f"Réglages actuels non copiés : {ex}")
