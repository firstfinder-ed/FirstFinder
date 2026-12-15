"""Interrogation d'EDSM, Spansh, EDAstro et Outrider."""
from __future__ import annotations

from .i18n import _L
from typing import Any
import math
import time

from .constants import (
    EDSM_SPHERE_MAX,
    EDASTRO_BATCH,
    EDASTRO_MAX_CALLS,
    EDASTRO_URL,
    EDASTRO_WINDOW,
    EDSM_BODIES_URL,
    EDSM_SPHERE_URL,
    EDSM_SYSTEM_URL,
    ERROR_TTL,
    LABELS,
    OK_TTL,
    REQUEST_DELAY,
    SPANSH_MAX_PAGES,
    SPANSH_PAGE,
    SPANSH_SEARCH_URL,
    SPANSH_SYSTEM_URL,
)
from .core import (
    S,
    _outrider_url,
    _radius,
    _route_on,
    _sources,
    logger,
)
from .net import (
    _get_json,
    _loads_lenient,
)
from .store import (
    _is_discovered,
)


# ----------------------------------------------------------------- Sources
def _query_edsm(session, name: str, with_bodies: bool) -> dict[str, Any]:
    data = _get_json(session, EDSM_SYSTEM_URL, {"systemName": name, "showId": 1})
    if isinstance(data, list):
        data = data[0] if data else None
    if not data:
        return {"status": "unknown", "bodies": 0}
    if not with_bodies:
        return {"status": "known", "bodies": None}

    time.sleep(REQUEST_DELAY)
    payload = _get_json(session, EDSM_BODIES_URL, {"systemName": name})
    count = len(payload.get("bodies") or []) if isinstance(payload, dict) else None
    return {"status": "known", "bodies": count}


def _spansh_bodies(payload: Any) -> int | None:
    if not isinstance(payload, dict):
        return None
    record = payload.get("record", payload)
    if not isinstance(record, dict):
        return None
    bodies = record.get("bodies")
    if isinstance(bodies, list):
        return len(bodies)
    for key in ("body_count", "bodyCount"):
        if isinstance(record.get(key), int):
            return record[key]
    return None


def _query_spansh(session, address: int) -> dict[str, Any]:
    response = session.get(f"{SPANSH_SYSTEM_URL}/{address}", timeout=15)
    if response.status_code == 404:
        return {"status": "unknown", "bodies": 0}
    response.raise_for_status()
    payload = response.json()
    if isinstance(payload, dict) and payload.get("error"):
        return {"status": "unknown", "bodies": 0}
    return {"status": "known", "bodies": _spansh_bodies(payload)}


def _lookup(session, name: str, address: int | None, with_bodies: bool) -> dict[str, Any]:
    results: dict[str, dict[str, Any]] = {}
    for source in _sources():
        try:
            if source == "edsm":
                results[source] = _query_edsm(session, name, with_bodies)
            elif source == "spansh" and address:
                results[source] = _query_spansh(session, address)
            else:
                continue
        except Exception as ex:
            logger.debug(f"{source} lookup failed for {name}", exc_info=ex)
            results[source] = {"status": "error", "bodies": None}
        time.sleep(REQUEST_DELAY)
    has_error = any(r["status"] == "error" for r in results.values())
    return {"sources": results, "time": time.time(), "has_error": has_error}


def _summary(info: dict[str, Any]) -> tuple[str, int | None, list[str], list[str]]:
    sources = info.get("sources", {})
    failed = [LABELS[k] for k, v in sources.items() if v["status"] == "error"]
    ok = {k: v for k, v in sources.items() if v["status"] != "error"}
    if not ok:
        return "error", None, [], failed
    known = {k: v for k, v in ok.items() if v["status"] == "known"}
    if known:
        counts = [v["bodies"] for v in known.values() if v["bodies"] is not None]
        best = max(counts) if counts else None
        return "known", best, [LABELS[k] for k in known], failed
    return "unknown", 0, [LABELS[k] for k in ok], failed


def _enqueue(
    name: str, address: int | None = None, force: bool = False, bodies: bool = False
) -> None:
    if not name:
        return
    with S.lock:
        if address:
            S.addr[name] = int(address)
        info = S.cache.get(name)
        if info and not force:
            ttl = ERROR_TTL if info.get("has_error") else OK_TTL
            if time.time() - info["time"] < ttl:
                return
        if name in S.pending:
            return
        S.pending.add(name)
    S.queue.put(("lookup", name, bodies))


def _apply_result(name: str, info: dict[str, Any]) -> None:
    status, _count, _names, failed = _summary(info)
    with S.lock:
        cand = S.cands.get(name)
        if cand is None:
            return
        if status == "unknown":
            cand["state"] = "unknown"
            cand["src"] = [
                k for k, v in info["sources"].items() if v["status"] == "unknown"
            ]
            cand["checked"] = info["time"]
            cand["partial"] = bool(failed)
        elif status == "known":
            S.cands.pop(name, None)


def _add_candidate(name: str, address: int | None = None, pos: Any = None) -> None:
    if not name or name == S.current or not _route_on():
        return  # itineraire desactive : aucun systeme de route n'est suivi ni interroge
    with S.lock:
        cand = S.cands.get(name)
        if cand is None:
            S.cands[name] = {
                "id": address,
                "pos": list(pos) if pos else None,
                "state": "pending",
                "src": [],
                "checked": 0,
                "partial": False,
                "added": time.time(),
            }
        else:
            if address and not cand.get("id"):
                cand["id"] = address
            if pos and not cand.get("pos"):
                cand["pos"] = list(pos)
    _enqueue(name, address)
    with S.lock:
        info = S.cache.get(name)
    if info:
        _apply_result(name, info)


def _cand_pos(name: str) -> tuple[float, float, float] | None:
    with S.lock:
        cand = S.cands.get(name)
        pos = cand.get("pos") if cand else None
    if isinstance(pos, (list, tuple)) and len(pos) == 3:
        return (float(pos[0]), float(pos[1]), float(pos[2]))
    return None


def _pos_from_name(name: str) -> tuple[float, float, float] | None:
    """Position deduite du nom (centre du boxel), seulement si la liste des secteurs est deja
    chargee : jamais de telechargement depuis le fil de l'interface."""
    try:
        from . import secteurs
        if not secteurs._SECTORS:
            return None
        return secteurs.xyz_of_name(name)
    except Exception:
        return None


def _visible_cands() -> tuple[list[tuple[str, float | None, bool]], int]:
    radius = _radius()
    with S.lock:
        items = [(n, dict(c)) for n, c in S.cands.items()]
    pos = S.pos
    # verification partielle (une base n'a pas repondu) : traite comme non verifie
    pending = sum(1 for _n, c in items if c.get("state") != "unknown" or c.get("partial"))
    rows: list[tuple[str, float | None, bool]] = []
    for name, cand in items:
        if cand.get("state") != "unknown" or cand.get("partial") or _is_discovered(name):
            continue
        dist = None
        cpos = cand.get("pos") or _pos_from_name(name)
        if pos and cpos:
            dist = math.dist(pos, cpos)
            if dist > radius:
                continue
        elif pos:
            # position inconnue : distance impossible, il restait affiche a « 0 al » pour
            # toujours, meme loin de la (vu par l'auteur le 2026-12-10)
            continue
        rows.append((name, dist, bool(cand.get("partial"))))
    rows.sort(key=lambda r: (r[1] is None, r[1] if r[1] is not None else 0.0))
    return rows, pending


def _fetch_edsm_sphere(session, scan: dict[str, Any]) -> dict[str, dict[str, Any]]:
    cx, cy, cz = scan["pos"]
    data = _get_json(
        session, EDSM_SPHERE_URL,
        {"x": cx, "y": cy, "z": cz, "radius": min(scan["radius"], EDSM_SPHERE_MAX),
         "showId": 1, "showCoordinates": 1, "showPrimaryStar": 1}, 30,
    )
    found: dict[str, dict[str, Any]] = {}
    if isinstance(data, list):
        for item in data:
            name = item.get("name")
            if not name or name == scan["origin"]:
                continue
            coords = item.get("coords")
            xyz = None
            if isinstance(coords, dict) and {"x", "y", "z"} <= set(coords):
                xyz = (coords["x"], coords["y"], coords["z"])
                dist = math.dist(scan["pos"], xyz)
            else:
                dist = float(item.get("distance", 0))
            primary = item.get("primaryStar")
            star = ""
            nonscoop = False
            if isinstance(primary, dict) and primary.get("type"):
                star = str(primary["type"])
                nonscoop = primary.get("isScoopable") is False  # prime sur la classe
            found[name] = {
                "id": item.get("id"),
                "id64": item.get("id64"),
                "dist": dist,
                "xyz": xyz,
                "star": star,
                "nonscoop": nonscoop,
                # coordonnees verrouillees = venues du journal d'un joueur qui y a saute
                "locked": item.get("coordsLocked") is True,
            }
    return found


def _spansh_xyz(item: dict[str, Any]) -> tuple[float, float, float] | None:
    def numbers(source: dict[str, Any]) -> bool:
        return all(isinstance(source.get(k), (int, float)) for k in ("x", "y", "z"))

    if numbers(item):
        return (item["x"], item["y"], item["z"])
    coords = item.get("coords")
    if isinstance(coords, dict) and numbers(coords):
        return (coords["x"], coords["y"], coords["z"])
    return None


def _fetch_spansh_sphere(session, scan: dict[str, Any]) -> dict[str, dict[str, Any]]:
    from .scan import _pause, _write_probe
    cx, cy, cz = scan["pos"]
    found: dict[str, dict[str, Any]] = {}
    probe: list[Any] = []
    for page in range(SPANSH_MAX_PAGES):
        payload = {
            "filters": {"distance": {"min": "0", "max": str(scan["radius"])}},
            "sort": [{"distance": {"direction": "asc"}}],
            "size": SPANSH_PAGE,
            "page": page,
            "reference_coords": {"x": cx, "y": cy, "z": cz},
        }
        response = session.post(SPANSH_SEARCH_URL, json=payload, timeout=30)
        response.raise_for_status()
        data = response.json()
        results = data.get("results") if isinstance(data, dict) else None
        if not isinstance(results, list) or not results:
            break
        if page == 0:
            probe = results[:3]
        for item in results:
            name = item.get("name")
            if not name or name == scan["origin"]:
                continue
            xyz = _spansh_xyz(item)
            dist = math.dist(scan["pos"], xyz) if xyz else float(item.get("distance") or 0)
            if dist > scan["radius"] + 0.5:
                continue
            bodies = item.get("body_count")
            found[name] = {
                "id": item.get("id64"),
                "dist": dist,
                "xyz": xyz,
                "bodies": bodies if isinstance(bodies, int) else None,
            }
        if len(results) < SPANSH_PAGE or _pause(scan, REQUEST_DELAY):
            break
    _write_probe("firstfinder_probe_spansh.json", probe)
    return found


def _to_int(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.isdigit():
        return int(value)
    return None


def _fetch_outrider(session, scan: dict[str, Any]) -> dict[str, dict[str, Any]]:
    from .scan import _write_probe
    response = session.get(_outrider_url(), timeout=10)
    response.raise_for_status()
    data = response.json()
    systems = data.get("systems") if isinstance(data, dict) else None
    if not isinstance(systems, list):
        raise RuntimeError(_L("'systems' list missing from the response"))
    scan["out_radius"] = data.get("radius")
    boxel = data.get("boxel")
    following = boxel.get("next") if isinstance(boxel, dict) else None
    if isinstance(following, dict) and isinstance(following.get("prefix"), str):
        scan["out_boxel"] = {
            "prefix": following["prefix"],
            "name": following.get("name"),
            "done": bool(following.get("done")),
            "complete": bool(following.get("complete")),
        }
    found: dict[str, dict[str, Any]] = {}
    sample: list[dict[str, Any]] = []
    for item in systems:
        if not isinstance(item, dict):
            continue
        name = item.get("name")
        if not name or name == scan["origin"]:
            continue
        raw_xyz = item.get("xyz")
        xyz = None
        if (
            isinstance(raw_xyz, list) and len(raw_xyz) == 3
            and all(isinstance(v, (int, float)) for v in raw_xyz)
        ):
            xyz = (raw_xyz[0], raw_xyz[1], raw_xyz[2])
            dist = math.dist(scan["pos"], xyz)
        else:
            raw = item.get("distance")
            dist = float(raw) if isinstance(raw, (int, float)) else 0.0
        if dist > scan["radius"] + 0.5:
            continue
        bodies = item.get("bodies_known")
        found[name] = {
            "id64": _to_int(item.get("id64")),
            "dist": dist,
            "xyz": xyz,
            "bodies": bodies if isinstance(bodies, int) else 0,
            "visited": bool(item.get("visited")),
            "status": str(item.get("status") or ""),
        }
        if len(sample) < 3:
            sample.append({
                k: item.get(k)
                for k in (
                    "name", "distance", "status", "visited", "bodies_known",
                    "stars", "planets", "in_spansh", "source", "own_scans",
                    "est_value",
                )
            })
    _write_probe("firstfinder_probe_outrider.json", {
        "radius": data.get("radius"),
        "statuses": sorted({v["status"] for v in found.values()}),
        "count": len(found),
        "boxel": scan.get("out_boxel"),
        "sample": sample,
    })
    return found


# ----------------------------------------------------------------- EDAstro
def _edastro_slots() -> int:
    now = time.time()
    if S.edastro_reset_at and now >= S.edastro_reset_at:
        S.edastro_remaining = None
        S.edastro_reset_at = 0.0
        S.edastro_calls.clear()
    if S.edastro_remaining is not None:
        return S.edastro_remaining - 2
    S.edastro_calls = [t for t in S.edastro_calls if now - t < EDASTRO_WINDOW]
    return EDASTRO_MAX_CALLS - len(S.edastro_calls)


def _edastro_state(obj: Any) -> str:
    if not isinstance(obj, dict):
        return "absent"
    stars = obj.get("stars")
    planets = obj.get("planets")
    n_stars = len(stars) if isinstance(stars, list) else None
    n_planets = len(planets) if isinstance(planets, list) else None
    if n_stars is None and n_planets is None:
        return "unclear"
    honk = obj.get("bodyCount") is not None or obj.get("FSSdate") is not None
    if (n_planets or 0) > 0 or obj.get("complete") is True or honk:
        return "known"
    if (n_stars or 0) > 0:
        return "stars"
    return "route"


def _edastro_fetch(
    session, items: list[tuple[str, str]]
) -> dict[str, tuple[str, Any]]:
    names = [n for n, _k in items]
    out: dict[str, tuple[str, Any]] = {n: ("absent", None) for n in names}
    by_key = {k: n for n, k in items}
    by_name = {n: n for n in names}

    response = session.get(
        EDASTRO_URL, params={"q": ",".join(k for _n, k in items)}, timeout=30
    )
    S.edastro_calls.append(time.time())
    S.edastro_headers = {
        k: v for k, v in response.headers.items()
        if any(w in k.lower() for w in ("limit", "rate", "retry"))
    }
    try:
        S.edastro_remaining = int(response.headers["RateLimit-Remaining"])
        S.edastro_reset_at = time.time() + int(response.headers["RateLimit-Reset"])
    except (KeyError, ValueError):
        pass
    if response.status_code == 429:
        raise RuntimeError(_L('EDAstro limit reached (429)'))
    if response.status_code == 404:
        return out
    response.raise_for_status()
    data = _loads_lenient(response)
    if isinstance(data, dict):
        data = [data]
    if not isinstance(data, list):
        return out
    dicts = [o for o in data if isinstance(o, dict)]
    matched = 0
    for obj in dicts:
        name = by_key.get(str(obj.get("id64"))) or by_name.get(
            obj.get("name") or obj.get("system")
        )
        if name:
            out[name] = (_edastro_state(obj), obj)
            matched += 1
    if dicts and matched == 0 and len(dicts) == len(names):
        for name, obj in zip(names, dicts):
            out[name] = (_edastro_state(obj), obj)
    return out


def _merge_src(src: str, current: Any, value: int) -> str:
    """Source du compte apres ajout d'EDAstro : remplace si plus grand, s'ajoute si egal."""
    cur = current if isinstance(current, int) and not isinstance(current, bool) else 0
    if value <= 0 or value < cur:
        return src
    if value > cur or not src:
        return "EDAstro"
    return src if "EDAstro" in src else f"{src}+EDAstro"


def _enrich_edastro(
    session, scan: dict[str, Any], results: list[dict[str, Any]],
    scanned: list[tuple[str, float]],
) -> bool:
    from .scan import _aborted, _pause, _write_probe
    probe: list[Any] = []
    batches: list[dict[str, Any]] = []
    index = 0
    while index < len(results):
        if _aborted(scan):
            return False
        if _edastro_slots() <= 0:
            wait = max(0, int(S.edastro_reset_at - time.time()))
            scan["edastro_msg"] = (
                _L('EDAstro: limit reached ({index}/{v2} checked), resuming in {wait} s').format(index=index, v2=len(results), wait=wait)
            )
            break
        batch = results[index:index + EDASTRO_BATCH]
        items: list[tuple[str, str]] = []
        for r in batch:
            id64 = r.get("id64")
            key = str(id64) if isinstance(id64, int) and id64 > 0 else r["name"]
            r["edastro_key"] = "id64" if key != r["name"] else "nom"
            items.append((r["name"], key))
        try:
            states = _edastro_fetch(session, items)
        except Exception as ex:
            logger.debug("EDAstro failed", exc_info=ex)
            scan["edastro_msg"] = _L('EDAstro unavailable: {v1}').format(v1=str(ex)[:90])
            break
        if len(batches) < 3:
            batches.append({
                "requested": [
                    {"name": n, "key": k, "by": r["edastro_key"]}
                    for (n, k), r in zip(items, batch)
                ],
                "returned": [n for n, _k in items if states[n][0] != "absent"],
            })
        for r in batch:
            state, obj = states[r["name"]]
            r["edastro"] = state
            if isinstance(obj, dict):
                star = str(obj.get("mainStarType") or "")
                if star:
                    r["star"] = star
                # comptes EDAstro ajoutes aux autres sources (le plus grand l'emporte)
                n_known = sum(
                    len(obj[k]) for k in ("stars", "planets") if isinstance(obj.get(k), list)
                )
                r["known_src"] = _merge_src(r.get("known_src", ""), r.get("discovered"), n_known)
                r["discovered"] = max(r.get("discovered") or 0, n_known)
                e_total = obj.get("bodyCount")
                if isinstance(e_total, int) and not isinstance(e_total, bool):
                    r["total_src"] = _merge_src(r.get("total_src", ""), r.get("total"), e_total)
                    r["total"] = max(r["total"] or 0, e_total) if r.get("total") else e_total
            if obj is not None and len(probe) < 3:
                probe.append(obj)
        index += len(batch)
        if _pause(scan, REQUEST_DELAY):
            return False
    _write_probe(
        "firstfinder_probe_edastro.json",
        [{"headers": S.edastro_headers}] + batches + probe,
    )
    return True
