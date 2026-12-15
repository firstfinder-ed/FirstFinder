"""Fichiers locaux : verdicts, systemes introuvables ou connus, dispositions par vaisseau."""
from __future__ import annotations

from pathlib import Path
from typing import Any
import json
import time

from .constants import (
    KNOWN_MAX,
    K_SHIPPROF,
    LABELS,
    LAYOUT_KEYS,
)
from .core import (
    S,
    _data_dir,
    _setting_int,
    logger,
)


# ----------------------------------------------------------------- Verdicts
def _verdicts_path() -> Path:
    return _data_dir() / "firstfinder_verdicts.json"


def _save_verdicts() -> None:
    with S.lock:
        data = {"verdicts": S.verdicts, "suggested": S.suggested}
        text = json.dumps(data)
    try:
        _verdicts_path().write_text(text, encoding="utf-8")
    except Exception as ex:
        logger.debug("Cannot save verdicts", exc_info=ex)


def _load_verdicts() -> None:
    try:
        data = json.loads(_verdicts_path().read_text(encoding="utf-8"))
    except Exception:
        return
    if not isinstance(data, dict):
        return
    verdicts = data.get("verdicts")
    suggested = data.get("suggested")
    with S.lock:
        if isinstance(verdicts, dict):
            for name, entry in verdicts.items():
                if (
                    isinstance(entry, dict)
                    and isinstance(entry.get("new"), list)
                    and isinstance(entry.get("known"), list)
                ):
                    S.verdicts[name] = {"new": entry["new"], "known": entry["known"]}
        if isinstance(suggested, dict):
            S.suggested = {n: float(t) for n, t in suggested.items()}


def _is_discovered(name: str) -> bool:
    """Systeme a ne plus proposer : detecteur deja lance par le joueur (journaux du jeu),
    ou corps scannes sur place tous deja decouverts par d'autres."""
    if name in S.my_discovered:
        return True
    with S.lock:
        entry = S.verdicts.get(name)
    return bool(entry) and not entry["new"] and bool(entry["known"])


def _record_scan(name: str, body_id: Any, was_discovered: bool) -> None:
    if not name or not isinstance(body_id, int):
        return
    with S.lock:
        entry = S.verdicts.setdefault(name, {"new": [], "known": []})
        if body_id in entry["new"] or body_id in entry["known"]:
            return
        entry["known" if was_discovered else "new"].append(body_id)
    _save_verdicts()


def _remember_suggested(results: list[dict[str, Any]]) -> None:
    now = time.time()
    with S.lock:
        for r in results:
            S.suggested.setdefault(r["name"], now)
    _save_verdicts()


def _reliability() -> tuple[int, int]:
    hits = 0
    misses = 0
    with S.lock:
        for name in S.suggested:
            entry = S.verdicts.get(name)
            if not entry:
                continue
            if entry["new"]:
                hits += 1
            elif entry["known"]:
                misses += 1
    return hits, misses


# ----------------------------------------------------------------- Noms introuvables
def _dead_path() -> Path:
    return _data_dir() / "firstfinder_dead.json"


def _save_dead() -> None:
    with S.lock:
        text = json.dumps(S.dead)
    try:
        _dead_path().write_text(text, encoding="utf-8")
    except Exception as ex:
        logger.debug("Cannot save dead names", exc_info=ex)


def _load_dead() -> None:
    try:
        data = json.loads(_dead_path().read_text(encoding="utf-8"))
    except Exception:
        return
    if isinstance(data, dict):
        with S.lock:
            S.dead = {str(n): float(t) for n, t in data.items()}


# ----------------------------------------------------------------- Candidats
def _cands_path() -> Path:
    return _data_dir() / "firstfinder_candidates.json"


def _save_cands() -> None:
    with S.lock:
        data = {n: c for n, c in S.cands.items() if c.get("state") == "unknown"}
    try:
        _cands_path().write_text(json.dumps(data), encoding="utf-8")
    except Exception as ex:
        logger.debug("Cannot save candidates", exc_info=ex)


def _load_cands() -> None:
    try:
        data = json.loads(_cands_path().read_text(encoding="utf-8"))
    except Exception:
        return
    if not isinstance(data, dict):
        return
    now = time.time()
    with S.lock:
        for name, cand in data.items():
            if not isinstance(cand, dict) or cand.get("state") != "unknown":
                continue
            S.cands[name] = cand
            if isinstance(cand.get("id"), int):
                S.addr[name] = cand["id"]
            keys = [k for k in cand.get("src", ["edsm"]) if k in LABELS]
            S.cache[name] = {
                "sources": {k: {"status": "unknown", "bodies": 0} for k in keys},
                "time": cand.get("checked") or now,
                "has_error": False,
            }


# version du fichier des noms connus : 2 depuis 0.59.1 (EDAstro faisait croire
# connus des noms inconnus ; l'ancienne liste est ignoree)
KNOWN_VERSION = 2


def _known_path() -> Path:
    return _data_dir() / "firstfinder_known.json"


def _save_known() -> None:
    with S.lock:
        names = sorted(S.known)[-KNOWN_MAX:]
        S.known_dirty = 0
    try:
        payload = {"version": KNOWN_VERSION, "names": names}
        _known_path().write_text(json.dumps(payload), encoding="utf-8")
    except Exception as ex:
        logger.debug("Cannot save known names", exc_info=ex)


def _load_known() -> None:
    try:
        data = json.loads(_known_path().read_text(encoding="utf-8"))
    except Exception:
        return
    # ancien format (simple liste, avant 0.59.1) : faux "connus" dus a EDAstro, ignore
    if not isinstance(data, dict) or data.get("version") != KNOWN_VERSION:
        logger.info("Liste des systemes connus d'avant 0.59.1 ignoree (verification a refaire)")
        return
    names = data.get("names")
    if isinstance(names, list):
        with S.lock:
            S.known.update(n for n in names if isinstance(n, str))


def _layouts_path() -> Path:
    return _data_dir() / "firstfinder_layouts.json"


def _load_layouts() -> None:
    try:
        data = json.loads(_layouts_path().read_text(encoding="utf-8"))
    except Exception:
        return
    if isinstance(data, dict):
        S.layouts = {
            str(ship): {k: int(v) for k, v in prof.items() if isinstance(v, (int, float))}
            for ship, prof in data.items() if isinstance(prof, dict)
        }


def _save_layouts() -> None:
    try:
        _layouts_path().write_text(json.dumps(S.layouts), encoding="utf-8")
    except Exception as ex:
        logger.debug("Cannot save layouts", exc_info=ex)


def _lay(key: str, default: int = 0) -> int:
    """Reglage d'affichage : celui du vaisseau actuel si les profils sont actives."""
    if _setting_int(K_SHIPPROF, 0) and S.ship_type:
        prof = S.layouts.get(S.ship_type)
        if prof and LAYOUT_KEYS.get(key) in prof:
            return int(prof[LAYOUT_KEYS[key]])
    return _setting_int(key, default)
