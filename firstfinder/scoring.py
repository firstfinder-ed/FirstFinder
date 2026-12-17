"""Pertinence des systemes, etoiles, portee de saut et carburant."""
from __future__ import annotations

from .i18n import _L
import re

from typing import Any
import math

from .constants import (
    K_ST_OFF,
    STAR_CLASSES,
    K_BOXRANGE,
    K_BOXRANGE_MAX,
    K_NEUTRON,
    K_SCOOP,
    K_SCOOP_UNK,
    NEUTRON_MULT,
    SCOOPABLE,
)
from .core import (
    S,
    _setting_int,
    _setting_str,
)


# ----------------------------------------------------------------- Pertinence
def visited_unscanned(r: dict[str, Any]) -> bool:
    """Aucun corps connu, mais EDSM a des coordonnees verrouillees : un joueur y a saute (son
    journal a donne la position exacte) sans envoyer ses scans ; l'etoile est donc tres
    probablement deja decouverte (cas Synuefai JL-P b51-1 vu par l'auteur, 2026-12-08)."""
    return not r.get("discovered") and bool(r.get("locked"))


def undisc_chance(r: dict[str, Any]) -> float | None:
    """Chance (0-1) d'un systeme sans corps connu d'etre vraiment non decouvert ; None s'il
    a des corps connus (decouvert, peut-etre partiel)."""
    if r.get("discovered"):
        return None
    from .chances import chance
    return chance(r.get("name", ""), r.get("xyz"), locked=visited_unscanned(r))


def _relevance(r: dict[str, Any]) -> int:
    # 0.42.0 : plus de bonus « EDAstro route » (+60) ; un systeme sans corps connu est classe
    # selon sa chance reelle d'etre non decouvert (distance a Sol, masse, arrivees du joueur)
    p = undisc_chance(r)
    if p is not None:
        score = int(10 + 85 * p) + 3 * min(int(r.get("nsrc", 1)), 3)
        return max(0, min(100, score - int(0.3 * r["distance"])))
    score = {"stars": 45}.get(r.get("edastro", ""), 35)
    score += 8 * min(int(r.get("nsrc", 1)), 3)
    score -= 25
    if r.get("outrider") == "partial":
        score -= 10
    score -= int(0.5 * r["distance"])
    return max(0, min(100, score))


def _score_label(score: int) -> str:
    if score >= 70:
        return _L('high')
    if score >= 45:
        return _L('medium')
    return _L('low')


def _route_score(dist: float, partial: bool) -> int:
    score = 95 - int(0.5 * dist) - (10 if partial else 0)
    return max(0, min(100, score))


# ----------------------------------------------------------------- Carburant
def _star_class_of(text: str) -> str:
    return text.split(" ", 1)[0].strip() if text else ""


def _star_note(text: str) -> str:
    cls = _star_class_of(text)
    if not cls:
        return ""
    state = "scoopable" if cls in SCOOPABLE else _L('not scoopable')
    return _L(' | {cls} star ({state})').format(cls=cls, state=state)


def _fuel_pct() -> float | None:
    if S.fuel_level is None or not S.fuel_cap:
        return None
    return 100.0 * S.fuel_level / S.fuel_cap


def _full_jump_fuel() -> float | None:
    rng = S.max_range
    if not rng or rng <= 0:
        return None
    values = []
    for dist, used, _boost in S.jumps:
        if dist >= 0.4 * rng and used > 0:
            values.append(used * (0.95 * rng / dist) ** 2)
    return sum(values) / len(values) if values else None


def _effective_range() -> float:
    """95 % de la portee du vaisseau (le boost neutron ne vaut que pour un saut)."""
    rng = S.max_range or 0.0
    return 0.95 * rng if rng > 0 else 0.0


def _leg_jumps(distance: float, boosted: bool = False) -> int:
    """Sauts pour une etape ; boosted = elle part d'une etoile a neutrons (1er saut x4)."""
    rng = _effective_range()
    if rng <= 0:
        return 1
    if boosted and _setting_int(K_NEUTRON, 0):
        rest = distance - NEUTRON_MULT * rng
        return 1 if rest <= 0 else 1 + math.ceil(rest / rng)
    return max(1, math.ceil(distance / rng))


def _plan_jumps(plan: dict[str, Any]) -> int:
    boost = plan.get("boost") or [False] * len(plan["legs"])
    return sum(_leg_jumps(leg, b) for leg, b in zip(plan["legs"], boost))


_WR = {"NC": "WNC", "N": "WN", "C": "WC", "O": "WO"}
_UNSET = "\x00"


def star_class(text: str) -> str:
    """Classe du filtre d'etoiles pour un type (journal « K », « M_RedGiant », « DA », « N » ;
    Spansh « K (Yellow-Orange) Star », « White Dwarf (DA) Star », « T Tauri Star »...).
    "" = type inconnu ; "?" = type connu mais hors de la liste (exotique, nebuleuse...)."""
    t = str(text or "").strip()
    if not t:
        return ""
    low = t.lower()
    if "supermassive" in low:
        return "SMBH"
    if "black hole" in low or t == "H":
        return "H"
    if "neutron" in low or t == "N":
        return "N"
    if "tauri" in low or t == "TTS":
        return "TTS"
    if "herbig" in low or t == "AeBe":
        return "AeBe"
    if low.startswith("wolf-rayet"):
        m = re.match(r"wolf-rayet\s+(NC|N|C|O)\b", t, re.I)
        return _WR[m.group(1).upper()] if m else "W"
    if "white dwarf" in low:
        m = re.search(r"\((D[A-Z]*)\)", t)
        return m.group(1) if m and m.group(1) in STAR_CLASSES else "D"
    first = re.split(r"[ _(\-]", t, 1)[0]
    return first if first in STAR_CLASSES else "?"


def star_refused() -> set[str]:
    """Classes decochees. Jamais reglees : reprise de l'ancienne option « seulement
    ravitaillables » (toutes les classes non ravitaillables refusees), sinon aucune."""
    raw = _setting_str(K_ST_OFF, _UNSET)
    if raw == _UNSET:
        return {c for c in STAR_CLASSES if c not in SCOOPABLE} if _setting_int(K_SCOOP, 0) else set()
    return set(raw.split()) & set(STAR_CLASSES)


def star_filter_on() -> bool:
    return bool(star_refused())


def star_class_ok(cls: str) -> bool:
    """Type d'etoile connu (texte libre) : accepte par le filtre ? (inconnu ou hors liste : oui)"""
    code = star_class(cls)
    return code in ("", "?") or code not in star_refused()


def _star_ok(entry: dict[str, Any]) -> bool:
    """Filtre par type d'etoile (0.68.0) : ecarte les etoiles connues des classes decochees."""
    refused = star_refused()
    if not refused or entry.get("neutron"):
        return True
    raw = str(entry.get("star", "")) or S.star_seen.get(str(entry.get("name", "")), "")
    if entry.get("nonscoop") and not raw:
        return not any(c not in SCOOPABLE for c in refused)
    code = star_class(raw)
    if not code:
        return bool(_setting_int(K_SCOOP_UNK, 1))
    return code == "?" or code not in refused


def _filter_stars(entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    kept = [e for e in entries if _star_ok(e)]
    S.scoop_hidden = len(entries) - len(kept)
    return kept


def _boxel_radius() -> float:
    """Portee de calcul des boxels : capacite du vaisseau ou valeur de consigne."""
    if _setting_int(K_BOXRANGE_MAX, 1):
        rng = _effective_range()
        if rng > 0:
            return rng  # une portee normale ; le boost neutron ne compte que pour la route
    return float(max(10, min(500, _setting_int(K_BOXRANGE, 50))))
