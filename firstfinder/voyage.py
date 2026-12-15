"""Grand voyage : une chaine de secteurs vierges (donnees EDAstro), suivie avec la route du jeu.

Spansh ne connait que les systemes deja signales : il ne peut pas tracer de route dans une zone
vierge. Le voyage vise donc, a chaque etape, un nom de systeme devine dans le secteur choisi
(boxel calcule depuis les coordonnees) ; le saut auto le cherche dans la carte galactique et le
traceur du jeu fait passer par toutes les etoiles, signalees ou non. Si le nom n'existe pas,
les noms de secours sont essayes, puis toute cible du meme secteur est acceptee.

Le trajet : etapes de 1500 a 3500 al dans un cone de 50 degres autour du cap ; a chaque etape,
le secteur le plus vierge (note EDAstro, en zone assez peuplee d'etoiles). Boucle : a mi-
parcours, le cap tourne vers le point de depart, et la derniere etape est le systeme de depart.
Code ecrit pour FirstFinder.
"""
from __future__ import annotations

from .i18n import _L
import math
import time
from typing import Any

from . import secteurs
from .core import S, _notify, logger

STEP_MIN, STEP_MAX = 1500.0, 3500.0
FIRST_MAX = 12000.0  # premiere etape : on quitte d'abord les zones tres parcourues
CONE = math.radians(50)
MIN_DENSITY = 0.02
PLANE_Y = -20.9  # hauteur du plan galactique (Sgr A*)


def _rank(sec: dict[str, Any]) -> float:
    """Plus bas = meilleur : peu de passage, mais assez d'etoiles pour sauter facilement."""
    e = secteurs.expected(sec["center"])
    penalty = 0.8 * max(0.0, math.log10(0.1 / e)) if e > 0 else 9.0
    return sec["note"] + penalty


def _point(sec: dict[str, Any]) -> tuple[float, float, float]:
    """Point vise dans le secteur : son centre, ramene vers le plan galactique (plus
    d'etoiles) sans sortir du secteur."""
    x, y, z = sec["center"]
    half = secteurs.SECTOR / 2 - 60
    y = min(max(PLANE_Y, y - half), y + half)
    return (x, y, z)


def _angle(a, b) -> float:
    """Angle entre deux directions dans le plan (x, z)."""
    na, nb = math.hypot(a[0], a[1]), math.hypot(b[0], b[1])
    if not na or not nb:
        return 0.0
    c = (a[0] * b[0] + a[1] * b[1]) / (na * nb)
    return math.acos(max(-1.0, min(1.0, c)))


def _chain(start, length: float, loop: bool, heading) -> list[dict[str, Any]]:
    pool = [s for s in secteurs.sectors() if secteurs.expected(s["center"]) >= MIN_DENSITY]
    pos, used, out, total = tuple(start), set(), [], 0.0
    head = heading
    while True:
        far = FIRST_MAX if not out else STEP_MAX
        far = min(far, max(STEP_MAX, length * (0.4 if loop else 0.6)))
        left = length - total
        if loop:
            back = math.dist(pos, start)
            if total >= length / 2 or back >= left - STEP_MIN:
                head = (start[0] - pos[0], start[2] - pos[2])  # demi-tour vers le depart
            if back <= STEP_MAX and total >= length / 2:
                break
        elif left < STEP_MIN:
            break
        best, best_r = None, 1e9
        for s in pool:
            if s["cell"] in used:
                continue
            p = _point(s)
            d = math.dist(pos, p)
            if not STEP_MIN <= d <= far:
                continue
            if _angle(head, (p[0] - pos[0], p[2] - pos[2])) > CONE:
                continue
            if loop and math.dist(p, start) > left - d + STEP_MAX:
                continue  # sinon on ne rentrerait pas a temps
            r = _rank(s) + (d / 20000.0 if not out else 0.0)  # depart : le plus proche a note egale
            if r < best_r:
                best, best_r = s, r
        if best is None:
            break
        p = _point(best)
        total += math.dist(pos, p)
        used.add(best["cell"])
        out.append({"sector": best, "xyz": p})
        pos = p
        if len(out) > 40:
            break
    return out


def propose(start, length: float, loop: bool, toward=None) -> dict[str, Any]:
    """Meilleur voyage depuis `start`. toward : point vise (clic sur la carte) ; sinon les
    12 caps sont essayes et le plus vierge en moyenne est garde."""
    if not secteurs.ready():
        return {"steps": [], "msg": _L('EDAstro sectors not loaded yet')}
    if toward is not None:
        heads = [(toward[0] - start[0], toward[2] - start[2])]
    else:
        heads = [(math.cos(a), math.sin(a)) for a in (i * math.pi / 6 for i in range(12))]
    best, best_score = [], 1e9
    for h in heads:
        steps = _chain(start, length, loop, h)
        if not steps:
            continue
        score = sum(_rank(st["sector"]) for st in steps) / len(steps)
        score -= 0.05 * len(steps)  # a vierge egal, le voyage le plus long
        if score < best_score:
            best, best_score = steps, score
    dist = 0.0
    prev = start
    for st in best:
        dist += math.dist(prev, st["xyz"])
        prev = st["xyz"]
    if loop and best:
        dist += math.dist(prev, start)
    return {"steps": best, "dist": dist, "loop": loop,
            "msg": "" if best else _L('no pristine sector found in this direction')}


def propose_all(start, length: float, loop: bool, count: int = 12) -> list[dict[str, Any]]:
    """Carte « Partir explorer » (0.73.0) : un voyage par cap (12 caps, tous les 30 degres),
    du plus vierge au moins vierge, sans doublon. « Precedent / Suivant » parcourt la liste."""
    if not secteurs.ready():
        return []
    out, seen = [], set()
    for i in range(12):
        a = i * math.pi / 6
        steps = _chain(start, length, loop, (math.cos(a), math.sin(a)))
        if not steps:
            continue
        key = steps[-1]["sector"]["cell"] if not loop else tuple(st["sector"]["cell"] for st in steps)
        if key in seen:  # aller simple : une arrivee differente a chaque « Suivant »
            continue
        seen.add(key)
        score = sum(_rank(st["sector"]) for st in steps) / len(steps) - 0.05 * len(steps)
        dist, prev = 0.0, start
        for st in steps:
            dist += math.dist(prev, st["xyz"])
            prev = st["xyz"]
        if loop:
            dist += math.dist(prev, start)
        out.append({"steps": steps, "dist": dist, "loop": loop, "score": score, "msg": ""})
    out.sort(key=lambda p: p["score"])
    return out[:count]


def near_targets(start, count: int = 12, min_dist: float = 2500.0,
                 max_dist: float = 9000.0) -> list[dict[str, Any]]:
    """Carte « Partir explorer » : secteurs peu parcourus proches (un seul systeme vise), du
    plus vierge au moins vierge, deux secteurs voisins jamais a la suite."""
    if not secteurs.ready():
        return []
    out: list[dict[str, Any]] = []
    for sec in secteurs.most_virgin(start, min_dist, max_dist, count=count * 4):
        p = _point(sec)
        if any(math.dist(p, o["xyz"]) < 2 * secteurs.SECTOR for o in out):
            continue  # variete : une autre direction a chaque « Suivant »
        names = secteurs.guessed_names(p, 1)
        out.append({"sector": sec, "xyz": p, "name": names[0] if names else sec["name"],
                    "dist": math.dist(start, p)})
        if len(out) >= count:
            break
    return out


def start_voyage(proposal: dict[str, Any], home: dict[str, Any] | None) -> bool:
    """Cree l'itineraire « voyage » : une etape par secteur, chacune visee avec la route du
    jeu. home : {"name", "xyz"} du depart pour une boucle."""
    from . import itineraire
    steps = proposal.get("steps") or []
    if not steps or not S.current or not S.pos:
        return False
    m = S.fsd_model
    reach = itineraire.full_range(m, m["tank"], S.cargo or 0) if m else 0.0
    jumps = [{"name": S.current, "xyz": list(S.pos), "kind": "known"}]
    prev = S.pos
    for st in steps:
        sec, p = st["sector"], st["xyz"]
        names = secteurs.guessed_names(p, 6)
        leg = math.dist(prev, p)
        jumps.append({
            "name": names[0] if names else sec["name"], "alts": names[1:], "prefix": sec["name"] + " ",
            "xyz": list(p), "waypoint": True, "voyage": True, "sector": sec["name"],
            "known": sec["known"], "jumps": max(1, math.ceil(leg / reach)) if reach else 0,
            "kind": "undisc?",
        })
        prev = p
    if proposal.get("loop") and home:
        leg = math.dist(prev, tuple(home["xyz"]))
        jumps.append({"name": home["name"], "xyz": list(home["xyz"]), "waypoint": True,
                      "voyage": True, "sector": "", "known": 0, "kind": "known",
                      "jumps": max(1, math.ceil(leg / reach)) if reach else 0})
    dest = {"name": jumps[-1]["name"], "xyz": jumps[-1]["xyz"]}
    opts = itineraire._options()
    opts["voyage"] = True
    itineraire._new_itinerary("voyage", dest, jumps, opts, m)
    S.toast = (_L('Long voyage: {v1} pristine sectors, ≈{v2:.0f} ly').format(v1=len(steps), v2=proposal.get('dist', 0)),
               time.time() + 8)
    _notify()
    return True
