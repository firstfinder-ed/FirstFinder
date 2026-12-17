"""Chances qu'un systeme soit VRAIMENT non decouvert (0.42.0).

Le jeu dit « decouvert » des qu'un joueur a vendu les donnees de l'etoile, meme sans outil
qui envoie aux bases (EDDN). EDSM / Spansh / EDAstro ne voient donc qu'une partie des
decouvertes : « aucun corps connu » ne suffit pas. Mesure sur les journaux de l'auteur
(2026-12-08, 1 521 etoiles scannees a l'arrivee) : ~1 % de vrais non decouverts a moins de
5000 al de Sol, 35 a 80 % au-dela de 6000 al ; les petits systemes (masse a / b) sont bien
plus souvent vierges que les gros (d / e) et que les systemes nommes.

Estimation = taux observe par tranche de distance a Sol et par masse (journaux du joueur,
lus au demarrage puis completes a chaque arrivee), lisse par des valeurs de depart, puis
ajuste par la zone (cube de 500 al) quand le joueur y a deja assez d'arrivees.
Fichier : donnees/chances.json (observations + journaux deja lus).
"""
from __future__ import annotations

from .i18n import _L, fix
from typing import Any
import json
import math
import re
import threading
import time

from .core import S, _data_dir, logger

FILE = "chances.json"
EDGES = (0, 1000, 3000, 5000, 7000, 10000, 13000, 16000, 20000)
# valeurs de depart par tranche (mesures du 2026-12-08), lissage de K observations
PRIOR = (0.01, 0.01, 0.01, 0.1, 0.35, 0.3, 0.6, 0.7, 0.45)
MASS_PRIOR = {"a": 1.6, "b": 1.4, "c": 1.1, "d": 0.6, "e": 0.4, "nom": 0.1}
K_BIN, K_MASS, K_ZONE = 10.0, 6.0, 4.0
ZONE_LY = 500.0
LOCKED_CHANCE = 0.02     # coordonnees verrouillees sur EDSM : quelqu'un y a saute
NEVER_SEEN_BOOST = 1.2   # nom devine inconnu de toutes les bases (boxel)

_LOCK = threading.Lock()
_DATA: dict[str, Any] = {"files": {}, "obs": {}}
_STATS: dict[str, Any] = {}
_DIRTY = False
_RX = re.compile(r" [A-Z]{2}-[A-Z] ([a-h])\d")


# ----------------------------------------------------------------- Outils
def mass_of(name: str) -> str:
    m = _RX.search(name or "")
    if not m:
        return "nom"
    code = m.group(1)
    return code if code in "abcd" else "e"


def _bin(xyz) -> int:
    d = math.dist(tuple(xyz), (0.0, 0.0, 0.0))
    k = 0
    for i, edge in enumerate(EDGES):
        if d >= edge:
            k = i
    return k


def _zone(xyz) -> str:
    return ",".join(str(int(math.floor(v / ZONE_LY))) for v in xyz)


def _recompute() -> None:
    bins: dict[int, list[int]] = {}
    mass: dict[tuple[int, str], list[int]] = {}
    zones: dict[str, list[int]] = {}
    for name, (x, y, z, undisc) in _DATA["obs"].items():
        b = _bin((x, y, z))
        for key, table in ((b, bins), ((b, mass_of(name)), mass), (_zone((x, y, z)), zones)):
            cell = table.setdefault(key, [0, 0])
            cell[0] += 1
            cell[1] += 1 if undisc else 0
    _STATS.clear()
    _STATS.update(bins=bins, mass=mass, zones=zones)


# ----------------------------------------------------------------- Estimation
def chance(name: str, xyz, locked: bool = False, never_seen: bool = False) -> float:
    """Probabilite (0-1) que le systeme soit vraiment non decouvert, s'il n'a aucun corps
    connu des bases."""
    if not xyz:
        xyz = S.pos or (0.0, 0.0, 0.0)
    if locked:
        return LOCKED_CHANCE
    b = _bin(xyz)
    n, u = (_STATS.get("bins") or {}).get(b, [0, 0])
    p_bin = (u + K_BIN * PRIOR[b]) / (n + K_BIN)
    mc = mass_of(name)
    p_prior = min(0.9, p_bin * MASS_PRIOR.get(mc, 1.0))
    n, u = (_STATS.get("mass") or {}).get((b, mc), [0, 0])
    p = (u + K_MASS * p_prior) / (n + K_MASS)
    n, u = (_STATS.get("zones") or {}).get(_zone(xyz), [0, 0])
    if n:
        p = (u + K_ZONE * p) / (n + K_ZONE)
    if never_seen:
        p *= NEVER_SEEN_BOOST
    return max(0.0, min(0.9, p))


def pct_text(p: float) -> str:
    v = p * 100
    return f"≈{v:.0f} %" if v >= 1 else "<1 %"


def zone_text(xyz=None) -> str:
    """« zone : 2 vrais sur 9 » d'apres les arrivees du joueur dans le cube de 500 al."""
    xyz = xyz or S.pos
    if not xyz:
        return ""
    n, u = (_STATS.get("zones") or {}).get(_zone(xyz), [0, 0])
    return fix(_L('area: {u} truly undiscovered out of {n} arrival(s)').format(u=u, n=n)) if n else ""


# ----------------------------------------------------------------- Apprentissage
def record(system: str, xyz, was_discovered: bool) -> None:
    """Etoile principale scannee a l'arrivee : la reponse du jeu."""
    global _DIRTY
    if not system or not xyz:
        return
    with _LOCK:
        if system in _DATA["obs"]:
            return
        _DATA["obs"][system] = [float(xyz[0]), float(xyz[1]), float(xyz[2]), not was_discovered]
        _recompute()
        _DIRTY = True
    _save()


def _save() -> None:
    global _DIRTY
    try:
        with _LOCK:
            text = json.dumps(_DATA, ensure_ascii=False)
            _DIRTY = False
        (_data_dir() / FILE).write_text(text, encoding="utf-8")
    except Exception as ex:
        logger.debug("chances.json non enregistre", exc_info=ex)


def _read_journal(path, obs: dict[str, list]) -> None:
    current, pos = "", None
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if '"FSDJump"' not in line and '"Scan"' not in line:
                continue
            try:
                e = json.loads(line)
            except ValueError:
                continue
            ev = e.get("event")
            if ev == "FSDJump":
                current, pos = str(e.get("StarSystem") or ""), e.get("StarPos")
            elif (ev == "Scan" and e.get("DistanceFromArrivalLS") == 0 and e.get("StarType")
                  and "WasDiscovered" in e and current and isinstance(pos, list)
                  and current not in obs):
                obs[current] = [float(pos[0]), float(pos[1]), float(pos[2]),
                                not e.get("WasDiscovered")]


def _load_worker() -> None:
    from .honk import _journal_dir
    try:
        try:
            data = json.loads((_data_dir() / FILE).read_text(encoding="utf-8"))
            if isinstance(data.get("obs"), dict):
                _DATA.update(files=data.get("files") or {}, obs=data["obs"])
        except FileNotFoundError:
            pass
        folder = _journal_dir()
        if folder is not None:
            obs = dict(_DATA["obs"])
            files = dict(_DATA["files"])
            for path in sorted(folder.glob("Journal.*.log")):
                size = path.stat().st_size
                if files.get(path.name) == size:
                    continue
                try:
                    _read_journal(path, obs)
                    files[path.name] = size
                except OSError as ex:
                    logger.debug(f"Journal illisible : {path.name}", exc_info=ex)
            with _LOCK:
                _DATA["obs"], _DATA["files"] = obs, files
        with _LOCK:
            _recompute()
        _save()
        logger.info(f"Chances : {len(_DATA['obs'])} arrivées lues dans les journaux")
    except Exception as ex:
        logger.debug("Chances : lecture impossible", exc_info=ex)


def load() -> None:
    with _LOCK:
        _recompute()
    threading.Thread(target=_load_worker, name="FirstFinder-chances", daemon=True).start()


def summary() -> list[str]:
    """Lignes pour l'aide / l'analyse : taux par tranche de distance."""
    out = []
    bins = _STATS.get("bins") or {}
    for i, edge in enumerate(EDGES):
        n, u = bins.get(i, [0, 0])
        top = f"-{EDGES[i + 1]}" if i + 1 < len(EDGES) else "+"
        if n:
            out.append(_L('  {edge}{top} ly from Sol: {u}/{n} truly undiscovered ({v5:.0f} %)').format(edge=edge, top=top, u=u, n=n, v5=100 * u / n))
    return out


# ----------------------------------------------------------------- Densite (zones peu frequentees)
def density(session, xyz, radius: float = 50.0) -> int | None:
    """Nombre de systemes connus de Spansh autour d'un point : peu de systemes en base = peu
    de visiteurs, donc de meilleures chances."""
    from .constants import SPANSH_SEARCH_URL
    payload = {
        "filters": {"distance": {"min": "0", "max": str(radius)}},
        "sort": [{"distance": {"direction": "asc"}}], "size": 1, "page": 0,
        "reference_coords": {"x": xyz[0], "y": xyz[1], "z": xyz[2]},
    }
    try:
        resp = session.post(SPANSH_SEARCH_URL, json=payload, timeout=30)
        resp.raise_for_status()
        count = (resp.json() or {}).get("count")
        return int(count) if isinstance(count, int) else None
    except Exception as ex:
        logger.debug("Densite Spansh indisponible", exc_info=ex)
        return None
