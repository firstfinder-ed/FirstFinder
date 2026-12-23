"""FirstFinder - systemes sous autorisation (permis).

1.2.63 (demande de l'auteur, 2026-12-22) : les destinations de « Partir explorer » sont verifiees
AVANT le depart. Pra Dryue KT-O d7-0 (destination d'un grand voyage) etait refuse par le jeu :
« itineraire impossible (autorisation manquante) ». Deux sources :
- Spansh (champ needs_permit, filtre de recherche) : seulement les systemes connus ;
- les systemes que le jeu a refuses (etape du voyage non tracee), retenus dans
  donnees/permis.json, et ceux deja vus par l'auteur (KNOWN).
Un systeme vierge sous autorisation reste invisible pour les bases : il n'est appris qu'au
premier refus du jeu.
"""
from __future__ import annotations

import json
import math
import threading
import time
from typing import Any

from .core import _data_dir, logger

FILE = "permis.json"
NEAR_LY = 30.0      # un refus ecarte aussi les noms devines tout pres (meme point vise)
ZONE_LY = 60.0      # systeme sous autorisation connu de Spansh a moins de 60 al : zone ecartee
# vu en jeu par l'auteur le 2026-12-22 (capture « autorisation manquante »)
KNOWN = {"pra dryue kt-o d7-0": [-17286.375, -31.71875, 866.375]}

_LOCK = threading.Lock()
_DATA: dict[str, Any] = {}
_ZONE_CACHE: dict[tuple[int, int, int], str] = {}


def _load() -> dict[str, Any]:
    if not _DATA:
        try:
            data = json.loads((_data_dir() / FILE).read_text(encoding="utf-8"))
        except Exception:
            data = {}
        refused = data.get("refused") if isinstance(data, dict) else None
        _DATA["refused"] = refused if isinstance(refused, dict) else {}
        for name, xyz in KNOWN.items():
            _DATA["refused"].setdefault(name, {"xyz": xyz, "t": 0, "why": "vu en jeu"})
    return _DATA


def note_refused(name: str, xyz=None, why: str = "") -> None:
    """Le jeu n'a pas trace ce systeme (autorisation, ou nom absent) : retenu."""
    if not name:
        return
    with _LOCK:
        data = _load()
        data["refused"][name.lower()] = {"xyz": list(xyz) if xyz else None, "t": time.time(),
                                         "why": why}
        try:
            (_data_dir() / FILE).write_text(json.dumps({"refused": data["refused"]}, indent=1),
                                            encoding="utf-8")
        except Exception as ex:
            logger.debug("permis.json non ecrit", exc_info=ex)
    logger.info(f"Autorisation : {name} retenu comme refuse par le jeu ({why})")


def is_refused(name: str) -> bool:
    with _LOCK:
        return (name or "").lower() in _load()["refused"]


def near_refused(xyz, radius: float = NEAR_LY) -> str:
    """Nom d'un systeme refuse a moins de radius al du point ("" sinon)."""
    if not xyz:
        return ""
    with _LOCK:
        for name, item in _load()["refused"].items():
            p = item.get("xyz") if isinstance(item, dict) else None
            if p and len(p) == 3 and math.dist(tuple(p), tuple(xyz)) <= radius:
                return name
    return ""


def zone_locked(session, xyz, radius: float = ZONE_LY) -> str:
    """Systeme sous autorisation connu de Spansh pres du point (nom, "" sinon). Spansh
    injoignable : "" (on ne bloque pas un depart sur une panne)."""
    key = tuple(int(round(v / 20.0)) for v in xyz)
    if key in _ZONE_CACHE:
        return _ZONE_CACHE[key]
    from .constants import SPANSH_SEARCH_URL
    payload = {
        "filters": {"needs_permit": {"value": True},
                    "distance": {"min": "0", "max": str(radius)}},
        "sort": [{"distance": {"direction": "asc"}}], "size": 1, "page": 0,
        "reference_coords": {"x": xyz[0], "y": xyz[1], "z": xyz[2]},
    }
    try:
        resp = session.post(SPANSH_SEARCH_URL, json=payload, timeout=30)
        resp.raise_for_status()
        rows = (resp.json() or {}).get("results") or []
    except Exception as ex:
        logger.info(f"Autorisation : verification Spansh impossible ({str(ex)[:80]})")
        return ""
    name = str(rows[0].get("name") or "") if rows else ""
    _ZONE_CACHE[key] = name
    return name


def check(session, points: list[tuple[str, Any]]) -> tuple[str, bool]:
    """points : (nom, position). Rend (raison, ferme) pour le premier point bloque, ("", False)
    si tout va bien. ferme = refuse par le jeu lui-meme (l'auteur n'a donc pas ce permis) ;
    sinon zone sous autorisation selon Spansh : l'auteur a peut-etre le permis (le journal ne
    liste pas les permis), il confirme par un second « Y aller »."""
    from .i18n import _L
    soft = ""
    for name, xyz in points:
        if name and is_refused(name):
            return _L('{v1} needs a permit (refused by the game)').format(v1=name), True
        hit = near_refused(xyz)
        if hit:
            return _L('{v1} is next to {v2}, refused by the game (permit)').format(v1=name, v2=hit), True
        if xyz and not soft:
            locked = zone_locked(session, xyz)
            if locked:
                soft = _L('{v1}: area under permit ({v2})').format(v1=name, v2=locked)
    return soft, False
