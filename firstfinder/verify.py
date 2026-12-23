"""Boxels devines : verification dans les bases et generation des noms."""
from __future__ import annotations

from .i18n import _L, fix
from typing import Any
import math
import queue
import time

from .constants import (
    BOXEL_RE,
    EDASTRO_URL,
    EDSM_SYSTEM_URL,
    ERROR_TTL_VERIFY,
    K_BOXEL,
    K_CHAIN,
    K_EDASTRO,
    K_MAXGAPS,
    K_SPANSH,
    K_VERIFY,
    K_VERIFYHOUR,
    K_VERIFYMAX,
    OK_TTL,
    RETRY_STATUS,
    SPANSH_SEARCH_URL,
    PENDING_SHOWN,
    VERIFY_MAX_BLOCK,
    VERIFY_SAVE_EVERY,
)
from .core import (
    S,
    _notify,
    _route_on,
    _setting_int,
    logger,
)
from .net import (
    _RateLimited,
    _busy,
    _get_json,
    _loads_lenient,
    _new_session,
)
from .store import (
    _save_known,
)
from .scoring import (
    _boxel_radius,
    _effective_range,
    _star_ok,
)


# ----------------------------------------------------------------- Boxel
def _boxel_entries(skip: set[str], filter_stars: bool = True) -> list[dict[str, Any]]:
    """Boxels devines autour de moi."""
    if not _setting_int(K_BOXEL, 0):
        return []
    pos = S.pos
    if not pos:
        return []
    members: dict[str, Any] = dict(S.scan.get("members") or {})
    for name, xyz in S.visited_pos.items():
        members.setdefault(name, xyz)
    with S.lock:
        for name, cand in S.cands.items():
            members.setdefault(name, cand.get("pos"))
        dead = set(S.dead)
    entries = _guess_boxels(
        members, pos, _boxel_radius(), skip, dead, S.scan.get("out_boxel"),
    )
    return [e for e in entries if _star_ok(e)] if filter_stars else entries


def _guess_boxels(
    members: dict[str, Any], center: tuple[float, float, float], radius: float,
    skip: set[str], dead: set[str], outrider: Any = None, per_limit: int = 0,
) -> list[dict[str, Any]]:
    """Noms de boxels devines a partir des systemes connus 'members' autour de 'center'."""
    groups: dict[str, dict[str, Any]] = {}
    for name, xyz in members.items():
        m = BOXEL_RE.match(name)
        if not m:
            continue
        # 1.2.37 : sans tiret (« … b0 », « … d4 »), N1 est omis (0) et le nombre est le numero
        # du systeme : suivant = « b1 », et non « b0-1 » (nom inexistant)
        has_n2 = m.group(5) is not None
        if not has_n2 and not m.group(4):
            continue
        prefix = name[:m.start(5)] if has_n2 else name[:m.start(4)]
        n2 = int(m.group(5)) if has_n2 else int(m.group(4))
        group = groups.setdefault(prefix, {"mc": m.group(3), "ns": set(), "xyz": []})
        group["ns"].add(n2)
        if isinstance(xyz, (list, tuple)) and len(xyz) == 3:
            group["xyz"].append((float(xyz[0]), float(xyz[1]), float(xyz[2])))

    max_gaps = max(0, _setting_int(K_MAXGAPS, 6))
    chain_max = max(1, min(10, _setting_int(K_CHAIN, 4)))
    verify_on = bool(_setting_int(K_VERIFY, 1))

    # groupes tries du plus proche au plus lointain : les verifications reseau
    # (limitees en nombre) servent d'abord les boxels les plus utiles
    ranked: list[tuple[float, str, dict[str, Any], tuple[float, float, float], float]] = []
    for prefix, group in groups.items():
        points = group["xyz"]
        if not points:
            continue
        if (
            isinstance(outrider, dict) and outrider.get("prefix") == prefix
            and (outrider.get("done") or outrider.get("complete"))
        ):
            continue
        count = len(points)
        centre = (
            sum(p[0] for p in points) / count,
            sum(p[1] for p in points) / count,
            sum(p[2] for p in points) / count,
        )
        edge = 10.0 * 2 ** (ord(group["mc"]) - ord("a"))
        dist = math.dist(center, centre)
        if dist > radius + edge:
            continue
        ranked.append((dist, prefix, group, centre, edge))
    ranked.sort(key=lambda g: g[0])

    entries: list[dict[str, Any]] = []
    shown_pending = 0
    for dist, prefix, group, centre, edge in ranked:
        known = group["ns"]
        top = max(known)
        wanted: list[tuple[int, str]] = [
            (k, "gap") for k in range(0, top) if k not in known
        ][:max_gaps]
        wanted += [(top + off, "next") for off in range(1, chain_max + 1)]
        crossed = 0
        chain_done = False
        for number, kind in wanted:
            if per_limit and len(entries) >= per_limit:
                return entries
            if kind == "next" and chain_done:
                break
            name = f"{prefix}{number}"
            if kind == "next" and name in dead:
                # 0.66.2 : le jeu ne connait pas ce numero -> le boxel n'a pas autant de
                # systemes ; les numeros suivants n'existent pas non plus (numerotation continue)
                break
            if name in skip or name in members or name in dead:
                if kind == "next":
                    crossed += 1
                continue
            verify_state = "off"
            if verify_on:
                verify_state = _verify_boxel(name)
                if verify_state == "known":
                    # systeme deja connu : on poursuit vers le numero suivant
                    if kind == "next":
                        crossed += 1
                    continue
                # 1.1.4 (choix de l'auteur, B) : un nom pas encore verifie est montre tout de
                # suite, marque « À VÉRIFIER ». 1.1.6 : seulement s'il est vraiment en cours
                # de verification (en file), et PENDING_SHOWN au plus ; les autres (file
                # pleine, erreur, budget) restent caches comme avant la 1.1.4 (auteur voyait
                # des dizaines de « À VÉRIFIER » qui ne seraient jamais verifies).
                if verify_state != "unknown":
                    with S.lock:
                        queued = name in S.verifying
                    if verify_state != "pending" or not queued or shown_pending >= PENDING_SHOWN:
                        if kind == "next":
                            chain_done = True
                        continue
                    shown_pending += 1
            note = ""
            if verify_state == "unknown":
                note = _L(' | checked, unknown to the databases')
            elif verify_state == "pending":
                note = _L(' | checking...')
            elif verify_state == "error":
                note = _L(' | check impossible')
            elif verify_state == "skipped":
                note = _L(' | not checked (hourly budget reached)')
            if crossed:
                note += fix(_L(' | {crossed} number(s) already known skipped').format(crossed=crossed))
            base = 70 if kind == "gap" else 50
            score = max(0, min(100, base - int(0.5 * dist)))
            text = (
                _L('intermediate number, almost certainly exists') if kind == "gap"
                else _L('next number, existence to be checked')
            )
            entries.append({
                "name": name, "dist": dist, "score": score, "xyz": centre,
                "label": (
                    _L('guessed name ({text}) | position estimated to +-{v2:.0f} ly{note}').format(text=text, v2=edge / 2, note=note)
                ),
                "star": "", "est": True, "undisc": True, "kind": kind,
                "vstate": verify_state, "crossed": crossed, "edge": edge,
            })
            if kind == "next":
                chain_done = True
    return entries


def _boxel_list(filter_stars: bool = True) -> list[dict[str, Any]]:
    # 0.69.3 : aussi les systemes ou tu as deja lance le detecteur (journaux du jeu) ; avant,
    # seuls ceux visites depuis le lancement d'EDMC etaient ecartes (saut auto vers un deja vu)
    skip = S.visited | S.my_discovered | {S.current} | set(S.dead)
    entries = _boxel_entries(skip, filter_stars)
    order = {"unknown": 0, "off": 0, "skipped": 1, "error": 1, "pending": 2}
    entries.sort(key=lambda e: (order.get(e.get("vstate"), 1), -e["score"], e["dist"]))
    return entries


def _boxel_pool(filter_stars: bool = True) -> list[dict[str, Any]]:
    """Boxels estimes dans l'ordre de parcours : vers la destination si elle existe."""
    entries = _boxel_list(filter_stars)
    dest, pos = (S.dest if _route_on() else None), S.pos
    if not entries or not dest or not pos:
        return entries
    target = dest["xyz"]
    direct = math.dist(pos, target)
    axis = (target[0] - pos[0], target[1] - pos[1], target[2] - pos[2])
    length = max(1e-6, math.sqrt(sum(a * a for a in axis)))
    reach = _effective_range()
    scored: list[tuple[float, dict[str, Any]]] = []
    for e in entries:
        xyz = e.get("xyz")
        if not xyz:
            continue
        step = math.dist(pos, xyz)
        proj = sum((x - p) * a for x, p, a in zip(xyz, pos, axis)) / length
        if proj <= 0:
            continue  # on ne s'eloigne pas de la destination
        detour = step + math.dist(xyz, target) - direct
        value = proj - 2.0 * detour
        if reach > 0 and step > reach * 1.2:
            value -= 30.0
        if e.get("vstate") == "pending":
            value -= 1000.0
        scored.append((value, e))
    if not scored:
        return entries
    scored.sort(key=lambda t: -t[0])
    return [e for _v, e in scored]


def _verify_boxel(name: str) -> str:
    """Verif non bloquante : lit le cache, sinon met en file d'attente.

    Un systeme reconnu une fois est connu pour toujours (fichier local) : il
    n'est plus jamais redemande aux serveurs.
    """
    now = time.time()
    with S.lock:
        if name in S.known:
            return "known"
        cached = S.boxel_cache.get(name)
        if cached:
            errs = S.verify_errors.get(name, 0)
            ttl = min(3600, ERROR_TTL_VERIFY * 2 ** min(errs, 5)) if cached[0] == "error" else OK_TTL
            if now - cached[1] < ttl:
                return cached[0]
        if name in S.verifying:
            return "pending"
        limit = max(4, min(60, _setting_int(K_VERIFYMAX, 12)))
        # 1.2.40 (cas de l'auteur, 2026-12-21 08:00 : « Schafaae EG-Y g0 … vérification… » sans
        # fin) : un probable (trou noir / Wolf-Rayet) passe meme si la file est pleine
        if len(S.verifying) >= limit and not (len(S.verifying) < limit + 8 and _is_probable(name)):
            return "pending"
        # 1.1.6 : le budget horaire ne compte plus que les requetes EDSM (voir
        # _check_boxel_known) ; Spansh et EDAstro supportent bien plus que 240 noms/h
        S.verifying.add(name)
    if _is_probable(name):
        # 1.2.42 (auteur : « comment augmenter la rapidite ? ») : un probable passe devant
        # les boxels ordinaires de la file
        q = S.verify_queue
        with q.mutex:
            q.queue.appendleft(name)
            q.unfinished_tasks += 1
            q.not_empty.notify()
    else:
        S.verify_queue.put(name)
    return "pending"


def _names_match(results: Any, name: str) -> bool:
    if not isinstance(results, list) or not results:
        return False
    names = [
        str(r.get("name")) for r in results if isinstance(r, dict) and r.get("name")
    ]
    if not names:
        return True
    return any(n.lower() == name.lower() for n in names)


def _check_boxel_known(session, name: str) -> str:
    """Spansh, EDSM puis EDAstro, en s'arretant des qu'un serveur connait le nom.

    Un serveur en pause (429/503, souvent EDSM) est saute au lieu de bloquer toute la
    file : le nom est juge inconnu des qu'au moins Spansh ou EDSM a repondu sans le
    connaitre. S'ils sont tous les deux en pause, la pause est remontee (nouvel essai).
    """
    done = S.verify_done.setdefault(name, set())

    def spansh() -> bool:
        payload = {"filters": {"name": {"value": name}}, "size": 5}
        response = session.post(SPANSH_SEARCH_URL, json=payload, timeout=15)
        if response.status_code == 429 or response.status_code in RETRY_STATUS:
            raise _busy(SPANSH_SEARCH_URL, response.status_code)
        response.raise_for_status()
        body = response.json()
        results = body.get("results") if isinstance(body, dict) else None
        return _names_match(results, name)

    def edsm() -> bool:
        with S.lock:
            S.verify_starts.append(time.time())
        data = _get_json(session, EDSM_SYSTEM_URL, {"systemName": name}, 15)
        if isinstance(data, list):
            data = data[0] if data else None
        return bool(data)

    def edastro() -> bool:
        response = session.get(EDASTRO_URL, params={"q": name}, timeout=15)
        if response.status_code == 200:
            try:
                data = _loads_lenient(response)
            except ValueError:
                data = None
                S.edastro_bad += 1  # reponse illisible : EDAstro n'est plus interroge pour verifier
            if isinstance(data, dict):
                data = [data]
            if not isinstance(data, list):
                return False
            # EDAstro repond "{}" (objet vide) pour un nom inconnu : seul un systeme
            # portant exactement ce nom compte comme connu
            wanted = name.lower()
            return any(
                isinstance(d, dict) and str(d.get("name") or "").lower() == wanted
                for d in data
            )
        if response.status_code == 429 or response.status_code in RETRY_STATUS:
            raise _busy(EDASTRO_URL, response.status_code)
        return False

    now = time.time()
    with S.lock:
        S.verify_starts = [t for t in S.verify_starts if now - t < 3600]
        edsm_ok = len(S.verify_starts) < max(20, _setting_int(K_VERIFYHOUR, 240))
    # 1.2.42 : pour un probable, la reponse de Spansh suffit (EDSM, limite a 20 requetes par
    # minute et partage avec les bulles, etait le goulot) ; c'est le jeu qui tranche ensuite
    quick = _is_probable(name) and bool(_setting_int(K_SPANSH, 1))
    sources = (
        ("spansh", bool(_setting_int(K_SPANSH, 1)), spansh),
        ("edsm", edsm_ok and not quick, edsm),  # budget horaire EDSM atteint : Spansh/EDAstro seuls
        ("edastro", bool(_setting_int(K_EDASTRO, 1)) and S.edastro_bad < 3 and not quick, edastro),
    )
    paused: _RateLimited | None = None
    for key, enabled, check in sources:
        if not enabled or key in done:
            continue
        try:
            if check():
                return "known"
        except _RateLimited as ex:
            paused = ex  # serveur en pause : on passe au suivant
            continue
        done.add(key)
    if paused is not None and not done & {"spansh", "edsm"}:
        raise paused  # aucune base principale n'a pu repondre
    return "unknown"


def _is_probable(name: str) -> bool:
    try:
        from .trous_noirs import is_probable
        return is_probable(name)
    except Exception:
        return False


def reprioritize(center: Any, radius: float) -> None:
    """1.1.4 (B) : nouvelle bulle -> les noms encore en file d'attente qui sont loin de
    `center` (bulle d'un systeme quitte) sont retires, pour que les noms proches du
    nouveau systeme soient verifies d'abord. Ils seront redemandes s'ils reviennent."""
    if not center:
        return
    try:
        from .secteurs import xyz_of_name
    except Exception:
        return
    kept: list[str] = []
    dropped = 0
    while True:
        try:
            name = S.verify_queue.get_nowait()
        except queue.Empty:
            break
        xyz = None
        try:
            xyz = xyz_of_name(name)
        except Exception:
            xyz = None
        # 1.2.40 : les probables (jusqu'a ~650 al) restent dans la file : avant, ils en etaient
        # retires a chaque saut et restaient « verification… » pour toujours
        if xyz is None or math.dist(center, xyz) <= radius + 100 or _is_probable(name):
            kept.append(name)
        else:
            dropped += 1
            with S.lock:
                S.verifying.discard(name)
    # les plus proches d'abord
    def _d(n: str) -> float:
        try:
            xyz = xyz_of_name(n)
        except Exception:
            xyz = None
        return math.dist(center, xyz) if xyz else 1e9
    for name in sorted(kept, key=lambda n: (not _is_probable(n), _d(n))):  # probables d'abord
        S.verify_queue.put(name)
    if dropped:
        logger.debug(f"Verification des noms devines : {dropped} nom(s) lointain(s) retire(s) de la file")


def _verify_worker() -> None:
    # 1.1.4 : attente courte d'un jeton ; en cas de file pleine, le nom repasse en fin de file
    session = _new_session(max_block=VERIFY_MAX_BLOCK)
    while not S.stop.is_set():
        try:
            name = S.verify_queue.get(timeout=1)
        except queue.Empty:
            continue
        try:
            status = _check_boxel_known(session, name)
        except _RateLimited as ex:
            # serveur en pause : on garde le nom en file et on patiente
            S.verify_queue.put(name)
            S.stop.wait(min(max(ex.wait, 2.0), 15.0))
            continue
        except Exception as ex:
            logger.debug(f"Boxel verify failed for {name}", exc_info=ex)
            status = "error"
        save = False
        with S.lock:
            if status == "error":
                S.verify_errors[name] = S.verify_errors.get(name, 0) + 1
            else:
                S.verify_errors.pop(name, None)
            S.boxel_cache[name] = (status, time.time())
            S.verifying.discard(name)
            if status != "error":
                S.verify_done.pop(name, None)
            if status == "known":
                S.known.add(name)
                S.known_dirty += 1
                save = S.known_dirty >= VERIFY_SAVE_EVERY
        if save:
            _save_known()
        _notify()
