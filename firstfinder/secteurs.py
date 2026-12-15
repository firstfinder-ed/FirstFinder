"""Secteurs de la galaxie et zones vierges (donnees EDAstro), pour le grand voyage.

Source : EDAstro (https://edastro.com/mapcharts/files.html), fichier sector-list.csv : pour
chaque secteur (cube de 1280 al) qui contient au moins un systeme connu, le nombre de systemes
connus et la position du secteur dans la grille id64. Telecharge une fois, garde dans
donnees/secteurs.csv et rafraichi au bout de 30 jours.

Note de virginite d'un secteur = systemes connus / etoiles attendues a cet endroit (modele
simple de la Voie lactee : disque exponentiel + bulbe). Plus la note est basse, moins le
secteur a ete parcouru par rapport a ce qu'il contient.

Noms de boxels : a partir de coordonnees, le nom procedural du boxel (verifie sur 820 des 829
systemes proceduraux des journaux de l'auteur ; les ecarts sont des secteurs nommes a la main).
Code ecrit pour FirstFinder.
"""
from __future__ import annotations

from .i18n import _L
import csv
import io
import math
import threading
import time
from pathlib import Path
from typing import Any

from .core import S, _data_dir, _notify, logger

SECTOR_LIST_URL = "https://edastro.com/mapcharts/files/sector-list.csv"
MAX_AGE = 30 * 86400
SECTOR = 1280.0
ORIGIN = (-49985.0, -40985.0, -24105.0)   # coin de la grille des secteurs (id64)
SGR_A = (25.21875, -20.90625, 25899.96875)  # centre de la galaxie
_LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
_MASS = "abcdefgh"

_LOCK = threading.Lock()
_SECTORS: list[dict[str, Any]] = []
_BY_CELL: dict[tuple[int, int, int], dict[str, Any]] = {}
_STATE = {"loading": False, "msg": ""}


# ----------------------------------------------------------------- Geometrie
def cell_of(xyz) -> tuple[int, int, int]:
    return tuple(int((xyz[i] - ORIGIN[i]) // SECTOR) for i in range(3))  # type: ignore[return-value]


def center_of(cell) -> tuple[float, float, float]:
    return tuple(ORIGIN[i] + cell[i] * SECTOR + SECTOR / 2 for i in range(3))  # type: ignore[return-value]


def boxel_prefix(xyz, mass: str) -> str:
    """Nom du boxel (sans le secteur ni le numero final) qui contient xyz pour une masse
    a..h : « AB-C d12- » ou « AB-C d » (le numero du systeme suit)."""
    m = _MASS.index(mass)
    size = 10 * (1 << m)
    idx = 0
    for i in range(3):
        rel = (xyz[i] - ORIGIN[i]) % SECTOR
        idx += int(rel // size) << (7 * i)
    l1, l2, l3 = _LETTERS[idx % 26], _LETTERS[idx // 26 % 26], _LETTERS[idx // 676 % 26]
    n1 = idx // 17576
    return f"{l1}{l2}-{l3} {mass}" + (f"{n1}-" if n1 else "")


def guessed_names(xyz, count: int = 4) -> list[str]:
    """Noms de systemes probables pres de xyz, dans le secteur qui le contient (s'il est
    connu d'EDAstro) : premier systeme des boxels d, c puis e. Le jeu les trouve s'ils
    existent ; sinon le ciblage passe au suivant."""
    sec = _BY_CELL.get(cell_of(xyz))
    if not sec:
        return []
    out = []
    for mass in ("d", "c", "e", "b"):
        out.append(f"{sec['name']} {boxel_prefix(xyz, mass)}0")
    return out[:count]


_NAME_RE = None


def xyz_of_name(name: str) -> tuple[float, float, float] | None:
    """Position approchee (centre du boxel) d'un systeme a nom procedural « Secteur AB-C d12-34 »,
    d'apres la liste des secteurs d'EDAstro (None si nom non procedural ou secteur inconnu).
    Inverse de boxel_prefix : idx = L1 + L2*26 + L3*676 + N1*17576, puis 7 bits par axe."""
    import re
    global _NAME_RE
    if _NAME_RE is None:
        _NAME_RE = re.compile(r"^(.+) ([A-Z])([A-Z])-([A-Z]) ([a-h])(?:(\d+)-)?(\d+)$", re.I)
    m = _NAME_RE.match((name or "").strip())
    if not m:
        return None
    if not _SECTORS:
        _load_worker(False)  # copie locale (ou telechargement) ; appele hors fil Tk
    low = m.group(1).lower()
    with _LOCK:
        sec = next((s for s in _SECTORS if s["name"].lower() == low), None)
    if not sec:
        return None
    l1, l2, l3 = (_LETTERS.index(m.group(i).upper()) for i in (2, 3, 4))
    idx = l1 + l2 * 26 + l3 * 676 + int(m.group(6) or 0) * 17576
    size = 10 * (1 << _MASS.index(m.group(5).lower()))
    b = (idx % 128, idx // 128 % 128, idx // 16384)
    return tuple(  # type: ignore[return-value]
        ORIGIN[i] + sec["cell"][i] * SECTOR + b[i] * size + size / 2 for i in range(3)
    )


# ----------------------------------------------------------------- Modele de densite
def expected(xyz) -> float:
    """Densite d'etoiles relative attendue (1 = voisinage du centre du disque)."""
    dx, dz = xyz[0] - SGR_A[0], xyz[2] - SGR_A[2]
    dy = xyz[1] - SGR_A[1]
    r_plane = math.hypot(dx, dz)
    disk = math.exp(-r_plane / 9800.0) * math.exp(-abs(dy) / 1000.0)
    r = math.sqrt(r_plane * r_plane + dy * dy)
    bulge = 4.0 * math.exp(-r / 1800.0)
    return disk + bulge


def virginity(sec: dict[str, Any]) -> float:
    """Note de passage : log10(connus / attendus). Plus bas = plus vierge."""
    return math.log10(sec["known"] + 1) - math.log10(max(1e-9, expected(sec["center"])) * 1e5)


# ----------------------------------------------------------------- Donnees
def _path() -> Path:
    return _data_dir() / "secteurs.csv"


def _parse(text: str) -> list[dict[str, Any]]:
    rows = csv.reader(io.StringIO(text))
    head = [h.strip() for h in next(rows)]
    col = {h: i for i, h in enumerate(head)}  # colonnes cherchees par nom (EDAstro previent
    need = ("Sector", "Systems", "id64 X", "id64 Y", "id64 Z")  # qu'elles peuvent bouger)
    if not all(n in col for n in need):
        raise ValueError(_L('unexpected columns: {v1}').format(v1=head[:6]))
    out = []
    for r in rows:
        try:
            cell = (int(r[col["id64 X"]]), int(r[col["id64 Y"]]), int(r[col["id64 Z"]]))
            sec = {"name": r[col["Sector"]].strip(), "known": int(r[col["Systems"]]),
                   "cell": cell, "center": center_of(cell),
                   "first": r[col["First Encountered"]] if "First Encountered" in col else ""}
        except (ValueError, IndexError):
            continue
        sec["note"] = virginity(sec)
        out.append(sec)
    return out


def _install(sectors: list[dict[str, Any]]) -> None:
    with _LOCK:
        _SECTORS[:] = sectors
        _BY_CELL.clear()
        for s in sectors:
            _BY_CELL[s["cell"]] = s


def load(force: bool = False) -> None:
    """Charge le fichier local, et le retelecharge s'il manque ou a plus de 30 jours."""
    if _STATE["loading"]:
        return
    _STATE["loading"] = True
    threading.Thread(target=_load_worker, args=(force,), name="FirstFinder-secteurs",
                     daemon=True).start()


def _load_worker(force: bool) -> None:
    path = _path()
    try:
        fresh = path.is_file() and time.time() - path.stat().st_mtime < MAX_AGE
        if path.is_file():
            _install(_parse(path.read_text(encoding="utf-8")))
        if force or not fresh:
            from .net import _new_session
            resp = _new_session().get(SECTOR_LIST_URL, timeout=60)
            resp.raise_for_status()
            sectors = _parse(resp.text)
            if len(sectors) > 1000:
                path.write_text(resp.text, encoding="utf-8")
                _install(sectors)
        _STATE["msg"] = _L('{v1} sectors (EDAstro)').format(v1=len(_SECTORS))
    except Exception as ex:
        logger.debug("Secteurs EDAstro indisponibles", exc_info=ex)
        _STATE["msg"] = _L('EDAstro sectors unavailable') + (_L(' (local copy used)') if _SECTORS else "")
    finally:
        _STATE["loading"] = False
        _notify()


def ready() -> bool:
    return bool(_SECTORS)


def sectors() -> list[dict[str, Any]]:
    with _LOCK:
        return list(_SECTORS)


def sector_at(xyz) -> dict[str, Any] | None:
    return _BY_CELL.get(cell_of(xyz))


def most_virgin(around, min_dist: float, max_dist: float, count: int = 10,
                min_density: float = 0.02) -> list[dict[str, Any]]:
    """Les secteurs les plus vierges entre min_dist et max_dist de `around`, dans des
    zones assez peuplees d'etoiles pour sauter facilement."""
    out = []
    for s in sectors():
        d = math.dist(around, s["center"])
        if min_dist <= d <= max_dist and expected(s["center"]) >= min_density:
            out.append(s)
    out.sort(key=lambda s: s["note"])
    return out[:count]
