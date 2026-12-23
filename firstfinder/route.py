"""Itineraire conseille, destination et listes de systemes a visiter."""
from __future__ import annotations

from .i18n import _L, fix
from typing import Any
import math
import threading
import time

from config import config

from .constants import (
    K_ROUTE_SPANSH,
    EDSM_SYSTEM_URL,
    K_BOXEL,
    K_BOXELROUTE,
    K_COMPACT,
    K_DEST,
    K_DETOUR,
    K_MINSCORE,
    K_NEUTRON,
    K_ROUTESCAN,
    K_STOPS,
    MAX_SHORTCUT,
    PLUGIN_NAME,
    ROUTE_CACHE_MAX,
    ROUTE_CACHE_TTL,
    ROUTE_LOOKAHEAD,
    ROUTE_RADIUS,
    SCOOPABLE,
)
from .constants import (
    EXPLORE_SEARCH,
    K_BOXEL,
    K_DEST,
    PLUGIN_NAME,
    SPANSH_SEARCH_URL,
)
from .core import (
    S,
    _notify,
    _pal,
    _route_on,
    _setting_int,
    logger,
)
from .keys import (
    _shortcut_text,
)
from .net import (
    _RateLimited,
    _get_json,
    _new_session,
)
from .store import (
    _is_discovered,
)
from .scoring import (
    _effective_range,
    _filter_stars,
    _leg_jumps,
    _relevance,
    _route_score,
    _score_label,
    _star_class_of,
    _star_note,
)
from .sources import (
    _cand_pos,
    _fetch_edsm_sphere,
    _visible_cands,
)
from .filters import (
    _filters,
    _keep,
    _result_kind,
)
from .scan import (
    _result_label,
)
from .verify import (
    _boxel_entries,
    _guess_boxels,
)


def _route_waypoints(
    pos: tuple[float, float, float], dest: tuple[float, float, float], base_range: float,
) -> list[tuple[float, float, float]]:
    """Points de recherche sur la droite vers la destination (un par portee de saut)."""
    total = math.dist(pos, dest)
    if total <= 1.0:
        return []
    step = max(40.0, min(100.0, base_range or 60.0))
    count = min(ROUTE_LOOKAHEAD, int(total // step))
    unit = tuple((dest[i] - pos[i]) / total for i in range(3))
    return [tuple(pos[i] + unit[i] * step * (k + 1) for i in range(3)) for k in range(count)]


def _route_scan_worker(pos, dest, dest_name: str) -> None:
    state = S.route_state
    try:
        session = _new_session()
        spheres: list[tuple[tuple[float, float, float], dict[str, Any]]] = []
        for wp in _route_waypoints(pos, dest, _effective_range()):
            if S.stop.is_set():
                return
            key = tuple(int(round(c / 25.0)) for c in wp)
            now = time.time()
            with S.lock:
                cached = S.route_cache.get(key)
            if cached and now - cached[0] < ROUTE_CACHE_TTL:
                found = cached[1]
            else:
                found = _fetch_edsm_sphere(
                    session, {"pos": wp, "radius": ROUTE_RADIUS, "origin": ""}
                )
                with S.lock:
                    S.route_cache[key] = (now, found)
                    for old in sorted(S.route_cache, key=lambda k: S.route_cache[k][0])[
                        :max(0, len(S.route_cache) - ROUTE_CACHE_MAX)
                    ]:
                        S.route_cache.pop(old, None)
            spheres.append((wp, found))
            with S.lock:
                S.route_spheres = list(spheres)
            _notify()
        state["count"] = len(spheres)
        state["msg"] = ""
    except _RateLimited as ex:
        state["msg"] = _L('search along the way paused: {ex}').format(ex=ex)
    except Exception as ex:
        logger.debug("Route scan failed", exc_info=ex)
        state["msg"] = _L('search along the way impossible: {v1}').format(v1=str(ex)[:60])
    finally:
        state["running"] = False
        _notify()


def _request_route_scan(force: bool = False) -> None:
    """Cherche (EDSM) les systemes autour de points places sur la route vers la destination."""
    if not (_route_on() and _setting_int(K_ROUTESCAN, 1) and S.dest and S.pos):
        return
    state = S.route_state
    if state["running"]:
        return
    sig = (S.dest["name"], tuple(int(c // 30) for c in S.pos))
    if not force and state.get("sig") == sig and time.time() - state["time"] < 300:
        return
    state.update(running=True, sig=sig, time=time.time(), msg="")
    threading.Thread(
        target=_route_scan_worker, args=(S.pos, S.dest["xyz"], S.dest["name"]),
        name=f"{PLUGIN_NAME}-route", daemon=True,
    ).start()


def _route_pool() -> list[dict[str, Any]]:
    """Candidats le long du chemin : boxels devines et, si l'option est cochee,
    etoiles a neutrons (priorite de rapidite)."""
    if not (_route_on() and _setting_int(K_ROUTESCAN, 1) and S.dest and S.pos):
        return []
    with S.lock:
        spheres = list(S.route_spheres)
        dead = set(S.dead)
    skip = S.visited | {S.current} | dead
    entries: list[dict[str, Any]] = []
    seen: set[str] = set()
    for wp, found in spheres:
        if _setting_int(K_BOXEL, 0):
            members = {n: v["xyz"] for n, v in found.items() if v.get("xyz")}
            for e in _guess_boxels(members, wp, ROUTE_RADIUS, skip, dead, None, per_limit=8):
                if e["name"] in seen:
                    continue
                seen.add(e["name"])
                # la qualite d'un boxel de route ne depend pas de sa distance : seul le
                # detour par rapport au chemin compte (voir _plan_route)
                e["score"] = 75 if e.get("kind") == "gap" else 65
                entries.append(e)
        if _setting_int(K_NEUTRON, 0):
            for name, v in found.items():
                if name in skip or name in seen or not v.get("xyz"):
                    continue
                if "neutron" not in str(v.get("star", "")).lower():
                    continue
                seen.add(name)
                entries.append({
                    "name": name, "dist": math.dist(S.pos, v["xyz"]), "score": 80,
                    "xyz": tuple(v["xyz"]), "label": _L('neutron star - x4 boost on the next jump'),
                    "star": v.get("star", ""), "undisc": False, "neutron": True,
                })
    return entries


# ----------------------------------------------------------------- Liste et itineraire
def _visit_entries(with_boxels: bool = False) -> list[dict[str, Any]]:
    """with_boxels=True : candidats de l'itineraire (boxels devines inclus)."""
    entries: list[dict[str, Any]] = []
    seen: set[str] = set()
    skip = S.visited | {S.current} | set(S.dead)

    if with_boxels and _setting_int(K_BOXELROUTE, 1):
        for e in _boxel_entries(seen | skip):
            if e["name"] in seen:
                continue
            seen.add(e["name"])
            e["score"] = min(100, e["score"] + 20)
            entries.append(e)

    if with_boxels:
        for e in _route_pool():
            if e["name"] in seen or e["name"] in skip:
                continue
            seen.add(e["name"])
            entries.append(e)

    for r in S.scan["results"]:
        name = r["name"]
        if name in seen or name in skip or (_is_discovered(name) and not _keep(r, _filters())):
            continue
        seen.add(name)
        score = int(r.get("score", _relevance(r)))
        entries.append({
            "name": name, "dist": r["distance"], "score": score,
            "xyz": r.get("xyz"), "label": _result_label(r), "kind": _result_kind(r),
            "star": r.get("star", ""), "nonscoop": bool(r.get("nonscoop")),
            "undisc": False,
        })

    rows, _pending = _visible_cands() if _route_on() else ([], 0)
    for name, dist, partial in rows:
        if name in seen or name in skip:
            continue
        seen.add(name)
        distance = dist if dist is not None else 0.0
        from .chances import chance, pct_text
        label = (_L('unknown to the databases, undiscovered {v1}').format(v1=pct_text(chance(name, S.pos, never_seen=True)))
                 + (_L(' (partial check)') if partial else ""))
        entries.append({
            "name": name, "dist": distance, "score": _route_score(distance, partial),
            "xyz": _cand_pos(name), "label": label, "star": "", "undisc": True,
        })
    return _filter_stars(entries)


def _plan_route(entries: list[dict[str, Any]]) -> dict[str, Any] | None:
    if _route_on() and S.itin:
        from .itineraire import plan as _itin_plan
        itin_plan = _itin_plan()
        if itin_plan:
            return itin_plan  # itineraire saut par saut (Spansh / carte galactique)
    dest = S.dest if _route_on() else None
    pos = S.pos
    if not dest or not pos:
        return None
    target = dest["xyz"]
    direct = math.dist(pos, target)
    axis = (target[0] - pos[0], target[1] - pos[1], target[2] - pos[2])
    length = max(1e-6, math.sqrt(axis[0] ** 2 + axis[1] ** 2 + axis[2] ** 2))
    min_score = _setting_int(K_MINSCORE, 45)
    max_detour = _setting_int(K_DETOUR, 40)
    max_stops = max(1, _setting_int(K_STOPS, 8))
    boxel_first = bool(_setting_int(K_BOXELROUTE, 1))

    ranked: list[dict[str, Any]] = []
    spare: list[dict[str, Any]] = []  # systemes partiellement decouverts, hors seuil
    for e in entries:
        xyz = e.get("xyz")
        if not xyz:
            continue
        vec = (xyz[0] - pos[0], xyz[1] - pos[1], xyz[2] - pos[2])
        proj = (vec[0] * axis[0] + vec[1] * axis[1] + vec[2] * axis[2]) / length
        if proj < -5.0 or proj > direct + 5.0:
            continue
        detour0 = math.dist(pos, xyz) + math.dist(xyz, target) - direct
        if detour0 > max_detour:
            continue
        bonus = 5 if _star_class_of(e.get("star", "")) in SCOOPABLE else 0
        if boxel_first and e.get("est"):
            bonus += 100
        if e.get("neutron"):
            bonus += 60  # priorite de rapidite : boost x4 du saut suivant
        item = dict(e, value=e["score"] + bonus - 0.5 * detour0)
        if e["score"] >= min_score:
            ranked.append(item)
        elif not e.get("undisc"):
            spare.append(item)
    ranked.sort(key=lambda e: -e["value"])
    spare.sort(key=lambda e: -e["value"])

    path: list[tuple[float, float, float]] = [pos, target]
    stops: list[dict[str, Any]] = []

    def insert_from(pool: list[dict[str, Any]], limit: int, fallback: bool = False) -> None:
        for e in pool:
            if len(stops) >= limit:
                break
            best_index = 0
            best_cost: float | None = None
            for i in range(len(path) - 1):
                a, b = path[i], path[i + 1]
                cost = math.dist(a, e["xyz"]) + math.dist(e["xyz"], b) - math.dist(a, b)
                if best_cost is None or cost < best_cost:
                    best_index, best_cost = i, cost
            if best_cost is None or best_cost > max_detour:
                continue
            path.insert(best_index + 1, e["xyz"])
            stops.insert(best_index, dict(e, fallback=True) if fallback else e)

    insert_from(ranked, max_stops)
    if stops and _setting_int(K_NEUTRON, 0) and _effective_range() > 0:
        # une etoile a neutrons n'est gardee que si elle fait gagner au moins un saut
        def total_jumps(seq: list[dict[str, Any]]) -> int:
            pts = [pos] + [st["xyz"] for st in seq] + [target]
            boost = [False] + [bool(st.get("neutron")) for st in seq]
            return sum(
                _leg_jumps(math.dist(pts[i], pts[i + 1]), boost[i]) for i in range(len(pts) - 1)
            )

        pruned = True
        while pruned:
            pruned = False
            for st in [x for x in stops if x.get("neutron")]:
                without = [x for x in stops if x is not st]
                if total_jumps(stops) >= total_jumps(without):
                    stops = without
                    pruned = True
                    break
        path = [pos] + [st["xyz"] for st in stops] + [target]
    if not any(st.get("undisc") for st in stops):
        # aucun systeme non decouvert sur le chemin : on poursuit jusqu'a la
        # destination, de preference via un systeme decouvert partiellement
        insert_from(
            [e for e in spare if not e.get("neutron")]
            + [e for e in ranked if not e.get("undisc") and not e.get("neutron") and e not in stops],
            min(max_stops, len(stops) + 2), fallback=True,
        )

    ordered: list[dict[str, Any]] = []
    legs: list[float] = []
    total = 0.0
    for i, e in enumerate(stops):
        leg = math.dist(path[i], path[i + 1])
        total += leg
        legs.append(leg)
        ordered.append(dict(e, leg=leg))
    last_leg = math.dist(path[-2], path[-1])
    total += last_leg
    legs.append(last_leg)
    return {
        "stops": ordered, "dest": dest, "direct": direct, "legs": legs,
        "boost": [False] + [bool(st.get("neutron")) for st in ordered],
        "total": total, "last_leg": last_leg,
        "undiscovered": sum(1 for st in ordered if st.get("undisc")),
    }


def _bubble_entries() -> list[dict[str, Any]]:
    entries = _visit_entries(False)
    entries.sort(key=lambda e: (-e["score"], e["dist"]))
    return entries


def _bubble_info(e: dict[str, Any]) -> str:
    if _setting_int(K_COMPACT, 1):
        return f"{_score_label(e['score'])} | {e['label'][:90]}"
    return (
        _L('relevance {v1} ({v2}) | {v3}{v4}').format(v1=_score_label(e['score']), v2=e['score'], v3=e['label'], v4=_star_note(e.get('star', '')))
    )


def _bubble_details() -> list[tuple[str, float, str]]:
    """Systemes autour de moi (bulle), par pertinence : raccourcis Ctrl+n."""
    return [(e["name"], e["dist"], _bubble_info(e)) for e in _bubble_entries()]


def _status_badge(kind: str) -> tuple[str, str] | None:
    """Etiquette coloree : systeme non decouvert / partiellement decouvert."""
    if kind == "undisc":
        return _L('UNDISCOVERED'), _pal("undisc")
    if kind == "undisc?":
        return _L('UNDISCOVERED?'), _pal("undisc")
    if kind == "partial":
        return _L('PARTIALLY DISCOVERED'), _pal("partial")
    if kind == "bio":
        return _L('UNMAPPED BIO'), _pal("partial")
    if kind == "rings":
        return _L('UNMAPPED RINGS'), _pal("partial")
    if kind == "neutron":
        return "NEUTRON", _pal("route")
    if kind == "dest":
        return "DESTINATION", _pal("route")
    if kind == "refuel":
        return _L('REFUEL HERE'), _pal("warn")
    return None


def _route_rows(plan: dict[str, Any]) -> list[tuple[str, float, str, str]]:
    """(nom, distance de l'etape, detail, statut) pour l'overlay ; destination en dernier."""
    out: list[tuple[str, float, str, str]] = []
    if plan.get("itin"):
        from .itineraire import row_kind, status_text
        for st in plan["stops"]:
            out.append((st["name"], st["leg"], st["label"][:60], row_kind(st)))
        out.append((plan["dest"]["name"], plan["last_leg"],
                    f"{plan['dest_label']} | {status_text()}"[:90], "dest"))
        return out
    for i, st in enumerate(plan["stops"], 1):
        jumps = _leg_jumps(st["leg"], plan["boost"][i - 1])
        if st.get("neutron"):
            kind = "neutron"
        elif st.get("est"):
            kind = "undisc" if st.get("vstate") == "unknown" else "undisc?"
        elif st.get("undisc"):
            kind = "undisc"
        else:
            kind = st.get("kind") or "partial"
        out.append((st["name"], st["leg"], f"{jumps}s | {st['label'][:40]}", kind))
    last = _leg_jumps(plan["last_leg"], plan["boost"][-1])
    out.append((plan["dest"]["name"], plan["last_leg"], _L('{last}j | {v2:.0f} ly in total').format(last=last, v2=plan['total']), "dest"))
    return out


def _route_details(plan: dict[str, Any] | None = None) -> list[tuple[str, float, str]]:
    """Etapes de l'itineraire conseille vers la destination (destination en dernier)."""
    plan = plan or _plan_route(_visit_entries(True))
    if plan is None:
        return []
    count = len(plan["stops"])
    out: list[tuple[str, float, str]] = []
    if plan.get("itin"):
        for i, st in enumerate(plan["stops"], 1):
            out.append((st["name"], st["leg"], _L('jump {i} | {v2}').format(i=i, v2=st['label'])))
        out.append((plan["dest"]["name"], plan["last_leg"], _L('destination | {v1}').format(v1=plan['dest_label'])))
        return out
    for i, st in enumerate(plan["stops"], 1):
        jumps = _leg_jumps(st["leg"], plan["boost"][i - 1])
        kind = (
            "NEUTRON" if st.get("neutron") else "BOXEL" if st.get("est")
            else _L('partially discovered') if st.get("fallback") else _L('to discover')
        )
        if _setting_int(K_COMPACT, 1):
            info = f"{kind} | {jumps}s | {st['label'][:40]}"
        else:
            info = (
                fix(_L('step {i}/{count} [{kind}] | {jumps} jump(s) | relevance {v5} ({v6}) | {v7}{v8}').format(i=i, count=count, kind=kind, jumps=jumps, v5=_score_label(st['score']), v6=st['score'], v7=st['label'], v8=_star_note(st.get('star', ''))))
            )
        out.append((st["name"], st["leg"], info))
    extra = plan["total"] - plan["direct"]
    if _setting_int(K_COMPACT, 1):
        dest_info = _L('dest | {v1}j | {v2:.0f}ly').format(v1=_leg_jumps(plan['last_leg'], plan['boost'][-1]), v2=plan['total'])
    else:
        dest_info = (
            fix(_L('destination | {v1} jump(s) | total {v2:.0f} ly ({extra:+.0f} ly compared with direct {v4:.0f} ly)').format(v1=_leg_jumps(plan['last_leg'], plan['boost'][-1]), v2=plan['total'], extra=extra, v4=plan['direct']))
        )
    out.append((plan["dest"]["name"], plan["last_leg"], dest_info))
    return out


def _visit_details() -> list[tuple[str, float, str]]:
    return _bubble_details()


def _visit_list() -> list[tuple[str, float]]:
    return [(name, dist) for name, dist, _info in _visit_details()]


def _rank_map() -> dict[str, int]:
    return {name: i for i, (name, _d) in enumerate(_visit_list(), 1)}


def _tag(name: str, ranks: dict[str, int]) -> str:
    rank = ranks.get(name)
    return f"{_shortcut_text('sys', rank)} " if rank is not None and rank <= MAX_SHORTCUT else ""


def _xyz_already_known(name: str) -> tuple[float, float, float] | None:
    """Position d'un systeme deja connue sans reseau : itineraire actif (route du jeu
    comprise) ou destination en cours (1.0.1 : EDSM n'est plus indispensable)."""
    low = name.lower()
    it = S.itin
    if it:
        for j in [it.get("dest") or {}] + list(it.get("jumps") or []):
            xyz = j.get("xyz")
            if str(j.get("name") or "").lower() == low and xyz and len(xyz) == 3:
                return tuple(float(v) for v in xyz)
    d = S.dest
    if d and str(d.get("name") or "").lower() == low and d.get("xyz"):
        return tuple(float(v) for v in d["xyz"])
    return None


def _resolve_destination(name: str) -> None:
    result: dict[str, Any] | None = None
    message = ""
    known = _xyz_already_known(name)
    try:
        if known:
            raise _KnownXyz()
        session = _new_session()
        data = _get_json(
            session, EDSM_SYSTEM_URL, {"systemName": name, "showCoordinates": 1}, 20
        )
        if isinstance(data, list):
            data = data[0] if data else None
        coords = data.get("coords") if isinstance(data, dict) else None
        if isinstance(coords, dict) and all(
            isinstance(coords.get(k), (int, float)) for k in "xyz"
        ):
            result = {
                "name": data.get("name") or name,
                "xyz": (coords["x"], coords["y"], coords["z"]),
            }
        else:
            # absente d'EDSM (systeme peu visite, ou jamais signale) : Spansh la connait
            # peut-etre ; sinon position deduite du nom (boxel) pour le trace
            from .secteurs import xyz_of_name
            guess = xyz_of_name(name)
            result = {"name": name, "xyz": guess} if guess else None
            if not guess:
                result = {"name": name, "xyz": None}
                message = _L('{name} missing from EDSM: Spansh will look it up').format(name=name)
    except _KnownXyz:
        result = {"name": name, "xyz": known}
    except Exception as ex:
        # EDSM sature ou injoignable (cas de l'auteur le 2026-12-13) : on ne s'arrete plus la,
        # Spansh connait le nom ; a defaut, position deduite du nom (boxel)
        logger.info(f"Destination {name} : EDSM indisponible ({str(ex)[:80]}), calcul via Spansh")
        from .secteurs import xyz_of_name
        result = {"name": name, "xyz": xyz_of_name(name)}
    S.dest = result
    S.dest_msg = message
    with S.lock:
        S.route_spheres = []
    if result and not result.get("xyz"):
        S.dest = None  # position inconnue : l'itineraire de Spansh la donnera
    if result:
        if result.get("xyz"):
            _request_route_scan(force=True)
        from .itineraire import plot
        plot(result["name"], result["xyz"])  # itineraire saut par saut (Spansh)
    _notify()


class _KnownXyz(Exception):
    """Position deja connue : pas de requete EDSM."""


def _set_destination() -> None:
    from .display import _refresh_ui
    name = S.dest_var.get().strip() if S.dest_var is not None else ""
    try:
        config.set(K_DEST, name)
    except Exception as ex:
        logger.debug("Cannot save destination", exc_info=ex)
    if not name:
        if S.itin:
            # champ vide mais itineraire actif (ex. route de la carte galactique) : on le garde ;
            # seul le bouton « Effacer » l'arrete (0.42.1 : un clic l'effacait par erreur)
            S.explore_name = S.itin["dest"]["name"]
            S.toast = (_L('Current route kept (“✕” button to stop it)'), time.time() + 6)
            _refresh_ui()
            return
        S.dest = None
        S.dest_msg = ""
        _refresh_ui()
        return
    # 1.2.61 (cas de l'auteur, 2026-12-22 02:06) : la 1.2.59 gardait le grand voyage quand on
    # cliquait « Calculer » avec sa destination ; plus aucun calcul n'etait possible. « Calculer »
    # calcule toujours (destination absente ou refusee : systeme voisin connu, voir _plot_worker).
    if S.current and name.lower() == S.current.lower():  # deja sur place : rien a tracer
        from .itineraire import finish
        finish(None, toast=False)
        S.toast = (_L('You are already at {name}').format(name=name), time.time() + 6)
        _refresh_ui()
        return
    S.dest_msg = _L('Looking for the destination...')
    _refresh_ui()
    threading.Thread(
        target=_resolve_destination, args=(name,),
        name=f"{PLUGIN_NAME}-dest", daemon=True,
    ).start()


def _go_home() -> None:
    """Bouton « Retour bulle » : autoroute a neutrons vers le systeme choisi (Sol par defaut)."""
    from .constants import K_HOME
    from .core import _set_message, _setting_str
    from . import itineraire
    home = (_setting_str(K_HOME, "Sol") or "Sol").strip() or "Sol"
    if not _route_on():
        _set_message(_L('Back to the bubble: enable the route first (settings)'))
        return
    if S.current and S.current.lower() == home.lower():
        _set_message(_L('You are already at {home}').format(home=home))
        return
    if S.dest_var is not None:
        S.dest_var.set(home)
    try:
        config.set(K_DEST, home)
    except Exception as ex:
        logger.debug("Cannot save destination", exc_info=ex)
    S.dest = {"name": home, "xyz": (0.0, 0.0, 0.0) if home.lower() == "sol" else tuple(S.pos or (0, 0, 0))}
    itineraire.plot(home, None, highway=True)
    _notify()


def _clear_destination() -> None:
    """Bouton « Effacer » : arrete l'itineraire actif (il reste enregistre) et vide le champ."""
    from .display import _refresh_ui
    from .itineraire import clear
    if S.dest_var is not None:
        S.dest_var.set("")
    try:
        config.set(K_DEST, "")
    except Exception as ex:
        logger.debug("Cannot save destination", exc_info=ex)
    clear()
    S.dest = None
    S.dest_msg = ""
    _refresh_ui()


def _apply_route_option() -> None:
    """Affiche ou masque la barre de destination selon l'option Itineraire."""
    bar = S.dest_bar
    if bar is None:
        return
    try:
        if _route_on():
            bar.grid()
            if S.dest is None and S.dest_var is not None and S.dest_var.get().strip():
                _set_destination()
        else:
            bar.grid_remove()
    except Exception as ex:
        logger.debug("Route option failed", exc_info=ex)


# ----------------------------------------------------------------- Partir explorer
def _explore_targets(pos: tuple[float, float, float]) -> list[tuple[float, float, float]]:
    """Points a viser (0.42.0) : a au moins K_EXPLORE_MIN al de Sol (6000 par defaut), dans la
    direction opposee a Sol, dans le plan galactique ; trois directions (0, +25, -25 degres)
    pour choisir ensuite la zone la moins frequentee. Deja loin : 1000 al plus loin.
    Mesure (journaux de l'auteur) : ~1 % de vrais non decouverts sous 5000 al, 35-80 % au-dela."""
    from .constants import K_EXPLORE_MIN
    far = max(1000, _setting_int(K_EXPLORE_MIN, 6000))
    flat = math.hypot(pos[0], pos[2])
    ux, uz = (pos[0] / flat, pos[2] / flat) if flat > 50 else (0.0, 1.0)  # sinon : vers le centre
    radius = max(far, flat + 1000)
    out = []
    for deg in (0, 25, -25):
        a = math.radians(deg)
        dx = ux * math.cos(a) - uz * math.sin(a)
        dz = ux * math.sin(a) + uz * math.cos(a)
        out.append((dx * radius, pos[1] * 0.5, dz * radius))  # se rapproche du plan (plus d'etoiles)
    return out


def _explore_worker(pos: tuple[float, float, float], target=None) -> None:
    """Destination = systeme sans corps connu avec la meilleure chance d'etre vraiment non
    decouvert (chances.py), dans la zone la moins frequentee parmi trois points lointains ;
    sinon partiel, sinon connu ; puis itineraire (autoroute a neutrons au-dela du seuil)."""
    message = ""
    result: dict[str, Any] | None = None
    try:
        result, message = explore_pick(_new_session(), pos, target)
    except Exception as ex:
        logger.debug("Explore destination failed", exc_info=ex)
        message = _L('Map: search impossible ({v1})').format(v1=str(ex)[:70])
    if result:
        explore_go(result)
    else:
        S.dest_msg = message
        _notify()


def explore_pick(session, pos, target=None) -> tuple[dict[str, Any] | None, str]:
    """1.1.3 : choix du systeme d'arrivee, separe du depart, pour que la carte « Partir
    explorer » affiche le VRAI systeme vise avant « Y aller » (avant : un nom devine pres du
    point, puis un autre systeme choisi au depart, a ~80 al : cas de l'auteur 2026-12-13)."""
    from . import chances, itineraire
    message = ""
    result: dict[str, Any] | None = None
    # target : point choisi sur la carte « Partir explorer » (0.73.0)
    points = [tuple(target)] if target else _explore_targets(pos)
    # 5) zone la moins frequentee : le moins de systemes connus de Spansh autour
    dens = [(chances.density(session, p, 50.0), p) for p in points]
    known = [(d, p) for d, p in dens if d]
    target = min(known)[1] if known else points[0]
    count = min(known)[0] if known else None
    found = itineraire._search(session, target, EXPLORE_SEARCH)
    seen = {n.lower() for n in (S.known | S.visited | S.my_discovered)}
    rank = {"undisc?": 0, "partial": 1, "known": 2}
    found = [c for c in found if c["name"].lower() not in seen]
    # 1.2.63 (demande de l'auteur) : pas de destination sous autorisation (Spansh, ou refusee par
    # le jeu et retenue dans donnees/permis.json)
    from . import permis
    found = [c for c in found if not c.get("permit") and not permis.is_refused(c["name"])
             and not permis.near_refused(c["xyz"])]
    found = itineraire.drop_visited(session, found, 40)  # deja visites (EDSM) : ecartes
    found.sort(key=lambda c: (rank.get(c["kind"], 3), -c.get("chance", 0),
                              math.dist(c["xyz"], target)))
    if found:
        best = found[0]
        result = {"name": best["name"], "xyz": tuple(best["xyz"]), "kind": best["kind"],
                  "chance": best.get("chance"), "count": count,
                  "gap": math.dist(best["xyz"], target)}
    else:
        message = _L('Map: no system found near the target point')
    return result, message


def explore_go(result: dict[str, Any]) -> None:
    """Depart vers un systeme choisi par explore_pick : destination + itineraire."""
    from . import chances, itineraire
    result = dict(result)
    kind, p, count = result.pop("kind"), result.pop("chance"), result.pop("count")
    result.pop("gap", None)
    S.dest = result
    if kind == "undisc?" and isinstance(p, (int, float)):
        label = _L('undiscovered {v1}').format(v1=chances.pct_text(p))
    else:
        label = {"partial": _L('partially discovered')}.get(kind, _L('already known'))
    sol = math.dist(result["xyz"], (0.0, 0.0, 0.0))
    zone = _L(', little-visited area ({count} known systems within 50 ly)').format(count=count) if count else ""
    S.dest_msg = _L('Exploration: {v1} ({label}, {sol:.0f} ly from Sol{zone})').format(v1=result['name'], label=label, sol=sol, zone=zone)
    S.explore_name = result["name"]  # repris par le thread Tk (champ + reglage)
    with S.lock:
        S.route_spheres = []
    _request_route_scan(force=True)
    if _setting_int(K_ROUTE_SPANSH, 1):  # itineraire Spansh / autoroute selon la distance
        itineraire.plot(result["name"], result["xyz"])
    _notify()


def explore_to_system(result: dict[str, Any]) -> bool:
    """Carte « Partir explorer » : « Y aller » vers le systeme deja affiche sur la carte."""
    from .core import _set_message
    if not _route_on():
        _set_message(_L('Map: enable the route first (settings)'))
        return False
    explore_go(result)
    return True


def _explore() -> None:
    """Fixe une destination hors de la bulle ; l'itineraire propose les boxels en route."""
    from .core import _set_message
    from .display import _refresh_ui
    if not _route_on():
        _set_message(_L('Map: enable the route first (settings)'))
        return
    if not S.pos:
        _set_message(_L('Map: position unknown, make a jump first'))
        return
    if not _setting_int(K_BOXEL, 0):
        _set_message(
            _L('Map: enable “Add guessed system names” to get undiscovered boxels on the route')
        )
    S.dest_msg = _L('Looking for an exploration destination...')
    _refresh_ui()
    threading.Thread(
        target=_explore_worker, args=(S.pos,), name=f"{PLUGIN_NAME}-explore", daemon=True,
    ).start()


def explore_to(point) -> bool:
    """Carte « Partir explorer » (0.73.0) : destination = le meilleur systeme probablement
    vierge pres du point choisi (proposition « Proche » ou point manuel), puis itineraire."""
    from .core import _set_message
    from .display import _refresh_ui
    if not _route_on():
        _set_message(_L('Map: enable the route first (settings)'))
        return False
    if not S.pos:
        _set_message(_L('Map: position unknown, make a jump first'))
        return False
    S.dest_msg = _L('Looking for a system to discover near the chosen point...')
    _refresh_ui()
    threading.Thread(
        target=_explore_worker, args=(S.pos, tuple(point)), name=f"{PLUGIN_NAME}-explore",
        daemon=True,
    ).start()
    return True


def _apply_explore_name() -> None:
    """Thread Tk : affiche la destination d'exploration et la memorise."""
    name, S.explore_name = S.explore_name, ""
    if not name:
        return
    if S.dest_var is not None:
        S.dest_var.set(name)
    try:
        config.set(K_DEST, name)
    except Exception as ex:
        logger.debug("Cannot save destination", exc_info=ex)
