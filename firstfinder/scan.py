"""Analyse de la bulle autour du vaisseau et fermeture d'urgence du jeu."""
from __future__ import annotations

from .i18n import _L
from typing import Any
import json
import math
import re
import subprocess
import threading
import time

from config import config

from .constants import (
    CONFIRM_S,
    EDSM_BODIES_URL,
    EDSM_MAX_FAILS,
    GAME_EXE,
    K_AUTO,
    K_BOXEL,
    K_EDASTRO,
    K_KILL,
    K_OUT,
    K_SCANMAX,
    PLUGIN_NAME,
    REQUEST_DELAY,
    SCAN_COOLDOWN,
    AUTO_SCAN_GAP,
    EDSM_BODIES_MAX,
    EDSM_FAST_BLOCK,
    EDSM_SPHERE_WAIT,
    EDSM_SPHERE_WAIT_ALONE,
    PRELOAD_VERIFY,
    SCAN_DELAY,
    _NO_WINDOW,
)
from .core import (
    S,
    _data_dir,
    _new_scan,
    _notify,
    _radius,
    _set_message,
    _setting_int,
    _sources,
    logger,
)
from .net import (
    LIMITER,
    _get_json,
    _new_session,
)
from .store import (
    _is_discovered,
    _remember_suggested,
    _save_cands,
)
from .scoring import (
    _relevance,
    _score_label,
    _star_note,
)
from .filters import (
    _bio_detail_lines,
    _filters,
    _keep,
    _needs_detail,
    _remaining_text,
    _spansh_detail,
    _surface_left,
)
from .sources import (
    _enrich_edastro,
    _fetch_edsm_sphere,
    _fetch_outrider,
    _fetch_spansh_sphere,
)


# ----------------------------------------------------------------- Fermeture du jeu
def _close_game_worker() -> None:
    try:
        proc = subprocess.run(
            ["taskkill", "/F", "/IM", GAME_EXE],
            capture_output=True, text=True, timeout=15, creationflags=_NO_WINDOW,
        )
        if proc.returncode == 0:
            result = _L('Elite Dangerous closed (immediate stop)')
        elif proc.returncode == 128:
            result = _L('Elite Dangerous is not running')
        else:
            result = _L('Closing failed (code {returncode})').format(returncode=proc.returncode)
    except Exception as ex:
        logger.debug("Close game failed", exc_info=ex)
        result = _L('Cannot close: {v1}').format(v1=str(ex)[:80])
    S.copy_msg = result
    _notify()


def _request_close_game(from_key: bool = False) -> None:
    if S.frame is None:
        return
    if not _setting_int(K_KILL, 0):
        if not from_key:
            _set_message(_L('Game closing disabled (plugin options)'))
        return
    # 1.1.40 (choix de l'auteur) : refusee seulement face a un joueur : vaisseau en danger ou interdit
    # (Status.json) ET contact avec un joueur depuis le dernier saut, moins de 10 min (journal :
    # interdiction par un joueur, joueur cible, PVPKill). Fermer le jeu en combat contre un joueur
    # est du « combat logging », sanctionne par Frontier ; face a un PNJ, la touche reste permise.
    in_combat = S.status_flags & ((1 << 22) | (1 << 23))
    if in_combat and time.time() - getattr(S, "player_contact", 0.0) < 600:
        S.kill_confirm_until = 0.0
        _set_message(_L('Game closing refused: combat or interdiction with another player'))
        return
    now = time.time()
    if now > S.kill_confirm_until:
        S.kill_confirm_until = now + CONFIRM_S
        _set_message(
            _L('Press Ctrl+² again within {S} s to close Elite Dangerous immediately').format(S=CONFIRM_S)
        )
        return
    S.kill_confirm_until = 0.0
    _set_message(_L('Closing Elite Dangerous now...'))
    threading.Thread(
        target=_close_game_worker, name=f"{PLUGIN_NAME}-close", daemon=True
    ).start()


def _clear_cands() -> None:
    from .display import _refresh_ui
    with S.lock:
        S.cands.clear()
    _save_cands()
    _refresh_ui()


# ----------------------------------------------------------------- Bulle
def _aborted(scan: dict[str, Any]) -> bool:
    return S.stop.is_set() or scan["cancel"].is_set()


def _pause(scan: dict[str, Any], seconds: float) -> bool:
    end = time.time() + seconds
    while time.time() < end:
        if _aborted(scan):
            return True
        time.sleep(0.05)
    return _aborted(scan)


def _scan_cancelled(scan: dict[str, Any]) -> None:
    if not S.stop.is_set():
        scan["state"] = "cancelled"
        _notify()


def _write_probe(name: str, objs: Any) -> None:
    try:
        (_data_dir() / name).write_text(json.dumps(objs, indent=2), encoding="utf-8")
    except Exception as ex:
        logger.debug(f"Cannot write {name}", exc_info=ex)


def _best_sources(pairs: Any) -> str:
    """Sources qui donnent la plus grande valeur, ex. "EDSM+Spansh" ("" si aucune)."""
    vals = [(n, v) for n, v in pairs if isinstance(v, int) and not isinstance(v, bool) and v > 0]
    if not vals:
        return ""
    best = max(v for _n, v in vals)
    return "+".join(dict.fromkeys(n for n, v in vals if v == best))


def _result_label(r: dict[str, Any]) -> str:
    """Système découvert partiellement : ce qui reste à découvrir, en premier."""
    edastro = r.get("edastro", "")
    if edastro == "stars":
        edastro = ""  # deja dit par le texte des corps restants
    base = _remaining_text(r)
    base += f" | {r['where']}"
    suffix = {
        "route": _L(' | EDAstro: route only'),
        "absent": _L(' | not in EDAstro'),
        "unclear": _L(' | EDAstro: format to check'),
    }.get(edastro, "")
    return base + suffix


def _write_bubble_file(scan: dict[str, Any]) -> str:
    try:
        safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in scan["origin"])
        path = _data_dir() / f"firstfinder_bulle_{safe}.txt"
        lines = [
            f"# Bulle {scan['radius']} al autour de {scan['origin']} "
            f"(EDSM {scan['edsm_n']}, Spansh {scan['spansh_n']}, "
            f"Outrider {scan['out_n']})",
            "# SECTION 1 : candidats classes par pertinence",
        ]
        for r in scan["results"]:
            score = r.get("score", 0)
            lines.append(
                f"{r['name']} [{r['distance']:.1f} al] - pertinence "
                f"{_score_label(score)} ({score}) - {_result_label(r)}"
                f"{_star_note(r.get('star', ''))}"
            )
            left = _surface_left(r)
            if isinstance(left, list):
                lines += ["    " + x for x in _bio_detail_lines(left)]
        lines += [
            "",
            "# SECTION 2 : systemes deja scannes (a ignorer dans la carte galactique)",
        ]
        for name, dist in scan["scanned_list"]:
            lines.append(f"{name} [{dist:.1f} al]")
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return str(path)
    except Exception as ex:
        logger.debug("Cannot write bubble file", exc_info=ex)
        return ""


# ----------------------------------------------------------------- Scan
def _scan_worker(scan: dict[str, Any], limit: int) -> None:
    results: list[dict[str, Any]] = []
    scanned: list[tuple[str, float]] = []
    failure = ""
    try:
        session = _new_session()
        edsm: dict[str, dict[str, Any]] = {}
        spansh: dict[str, dict[str, Any]] = {}
        outrider: dict[str, dict[str, Any]] = {}
        edsm_dead = False

        # 1.1.4 (choix de l'auteur, A) : Spansh d'abord, EDSM en parallele et jamais attendu
        # longtemps. Avant, la sphere EDSM passait en premier et bloquait tout le scan
        # (jusqu'a 90 s) des qu'EDSM etait en pause : en voyage rapide, la bulle
        # n'avait jamais le temps d'arriver.
        edsm_session = _new_session(max_block=EDSM_FAST_BLOCK)
        edsm_box: dict[str, Any] = {}

        def _edsm_job() -> None:
            try:
                edsm_box["data"] = _fetch_edsm_sphere(edsm_session, scan)
            except Exception as ex:
                edsm_box["error"] = ex

        edsm_thread: threading.Thread | None = None
        if "edsm" in _sources():
            if LIMITER.paused_for("edsm") > 0:
                edsm_dead = True
                scan["edsm_msg"] = _L('EDSM paused: Spansh results only (EDSM skipped)')
            else:
                edsm_thread = threading.Thread(
                    target=_edsm_job, name="FirstFinder-edsm-sphere", daemon=True
                )
                edsm_thread.start()
        if "spansh" in _sources():
            try:
                spansh = _fetch_spansh_sphere(session, scan)
                if not spansh:
                    scan["spansh_msg"] = (
                        _L('Spansh: no recognised result (see firstfinder_probe_spansh.json)')
                    )
            except Exception as ex:
                logger.debug("Spansh sphere failed", exc_info=ex)
                scan["spansh_msg"] = _L('Spansh unavailable: {v1}').format(v1=str(ex)[:90])
        if edsm_thread is not None:
            # Spansh a deja repondu : EDSM n'a que quelques secondes de plus
            edsm_thread.join(EDSM_SPHERE_WAIT if spansh else EDSM_SPHERE_WAIT_ALONE)
            if _aborted(scan):
                _scan_cancelled(scan)
                return
            if "data" in edsm_box:
                edsm = edsm_box["data"]
            elif "error" in edsm_box:
                ex = edsm_box["error"]
                logger.debug("EDSM sphere failed", exc_info=ex)
                scan["edsm_msg"] = (
                    _L('EDSM unavailable: {v1} (try again later)').format(v1=str(ex)[:90])
                )
                edsm_dead = True
            else:
                logger.debug("EDSM sphere trop lente : resultats Spansh seuls")
                scan["edsm_msg"] = _L('EDSM too slow: Spansh results only')
                edsm_dead = True
        if False:  # ED Outrider retire des sources (choix de l'auteur, 2026-12-10)
            try:
                outrider = _fetch_outrider(session, scan)
                if not outrider:
                    scan["outrider_msg"] = _L('Outrider: no system in its Nearby list')
            except Exception as ex:
                logger.debug("Outrider failed", exc_info=ex)
                scan["outrider_msg"] = (
                    _L('Outrider unavailable: {v1} (is it running?)').format(v1=str(ex)[:90])
                )

        scan["edsm_n"] = len(edsm)
        scan["spansh_n"] = len(spansh)
        scan["out_n"] = len(outrider)
        filters = _filters()
        detail = _needs_detail(filters)
        # case "signaux" : statut partiel d'Outrider pris en compte
        partial_ok = filters["signals"]

        def _dist(name: str) -> float:
            values = [
                x["dist"]
                for x in (edsm.get(name), spansh.get(name), outrider.get(name))
                if x
            ]
            return min(values)

        union = sorted(set(edsm) | set(spansh) | set(outrider), key=_dist)
        scan["found"] = len(union)
        scan["total"] = len(union)
        members: dict[str, Any] = {scan["origin"]: scan["pos"]}
        for member in union:
            members[member] = (
                (edsm.get(member) or {}).get("xyz")
                or (spansh.get(member) or {}).get("xyz")
                or (outrider.get(member) or {}).get("xyz")
            )
        scan["members"] = members
        if not union and (
            scan["edsm_msg"] or scan["spansh_msg"] or scan["outrider_msg"]
        ):
            raise RuntimeError(_L('no source available'))

        checks = 0
        edsm_checks = 0
        fails = 0
        for index, name in enumerate(union, 1):
            if _aborted(scan):
                _scan_cancelled(scan)
                return
            e = edsm.get(name)
            s = spansh.get(name)
            o = outrider.get(name)
            dist = _dist(name)
            scan["reach_ly"] = dist  # 1.1.44 : distance deja couverte (systemes tries par distance)
            spansh_bodies = s["bodies"] if s else None
            out_bodies = o["bodies"] if o else 0
            labels = [
                label for label, present in
                (("EDSM", e), ("Spansh", s), ("Outrider", o)) if present
            ]
            where = _L('{v1} only').format(v1=labels[0]) if len(labels) == 1 else "+".join(labels)
            partial_flag = bool(o and partial_ok and o["status"] == "partial")

            if _is_discovered(name) and not detail:
                scanned.append((name, dist))
            elif o and o["visited"]:
                scanned.append((name, dist))
            elif spansh_bodies and spansh_bodies > 0 and not partial_flag and not detail:
                scanned.append((name, dist))
            elif o and out_bodies > 0 and not partial_flag and not detail:
                scanned.append((name, dist))
            else:
                discovered: int | None = None
                total: int | None = None
                # detail Spansh prevu : il donne deja total et corps, EDSM (lent) est saute
                if e and not (detail and s):
                    if checks >= limit or edsm_checks >= EDSM_BODIES_MAX or edsm_dead:
                        scan["unverified"] += 1
                        scan["done"] = index
                        continue
                    # 1.1.4 : EDSM en pause -> on saute EDSM au lieu d'attendre (jusqu'a 3 min)
                    if LIMITER.paused_for("edsm") > 0:
                        edsm_dead = True
                        scan["unverified"] += 1
                        scan["done"] = index
                        continue
                    params: dict[str, Any] = {"systemName": name}
                    if e.get("id"):
                        params["systemId"] = e["id"]
                    try:
                        payload = _get_json(edsm_session, EDSM_BODIES_URL, params, 20)
                        fails = 0
                    except Exception as ex:
                        logger.debug(f"EDSM bodies failed for {name}", exc_info=ex)
                        fails += 1
                        scan["unverified"] += 1
                        scan["done"] = index
                        if fails >= EDSM_MAX_FAILS:
                            edsm_dead = True
                            scan["edsm_msg"] = (
                                _L('EDSM unavailable: {v1} (checks interrupted)').format(v1=str(ex)[:90])
                            )
                        continue
                    checks += 1
                    edsm_checks += 1
                    bodies = payload.get("bodies") if isinstance(payload, dict) else None
                    discovered = len(bodies) if isinstance(bodies, list) else 0
                    raw_total = (
                        payload.get("bodyCount") if isinstance(payload, dict) else None
                    )
                    if isinstance(raw_total, int):
                        scan["any_total"] = True
                        total = raw_total
                    if _pause(scan, SCAN_DELAY):
                        _scan_cancelled(scan)
                        return

                id64 = (
                    (s or {}).get("id") or (e or {}).get("id64")
                    or (o or {}).get("id64")
                )
                info: dict[str, Any] = {}
                # 2026-12-13 : un systeme sans aucun corps chez Spansh n'a rien de plus dans son
                # detail ; on saute la requete (la plupart des systemes loin de la bulle), les
                # resultats arrivent bien plus vite (auteur : « Chargement » pendant des minutes)
                if detail and s and isinstance(id64, int) and checks < limit and (spansh_bodies or 0) > 0:
                    try:
                        info = _spansh_detail(session, id64) or {}
                        checks += 1
                    except Exception as ex:
                        logger.debug(f"Spansh detail failed for {name}", exc_info=ex)
                    if _pause(scan, SCAN_DELAY):
                        _scan_cancelled(scan)
                        return
                # toutes les sources : le plus grand total et le plus de corps connus
                totals = [t for t in (total, info.get("total")) if isinstance(t, int)]
                total_src = _best_sources(
                    (("EDSM", total), ("Spansh", info.get("total")))
                )
                total = max(totals) if totals else None
                known_src = _best_sources((
                    ("EDSM", discovered), ("Outrider", out_bodies),
                    ("Spansh", max(spansh_bodies or 0, info.get("known") or 0)),
                ))
                known_count = max(
                    discovered or 0, out_bodies or 0, spansh_bodies or 0, info.get("known") or 0
                )
                cand = {
                    "name": name, "surface_bodies": info.get("surface_bodies") or [],
                    "discovered": known_count, "total": total,
                    "surface": info.get("surface", 0), "rings": info.get("rings", 0),
                    "signals": info.get("signals") or [],
                    "outrider": "",
                }
                if not _keep(cand, filters):
                    scanned.append((name, dist))
                else:
                    xyz = (
                        (e or {}).get("xyz") or (s or {}).get("xyz")
                        or (o or {}).get("xyz")
                    )
                    results.append({
                        "name": name, "distance": dist, "where": where,
                        "nsrc": len(labels), "xyz": xyz,
                        "discovered": known_count, "total": total,
                        "total_src": total_src, "known_src": known_src,
                        "surface": cand["surface"], "rings": cand["rings"],
                        "surface_bodies": info.get("surface_bodies") or [],
                        "spansh": spansh_bodies, "id64": id64,
                        "outrider": "", "signals": cand["signals"],
                        "star": (e or {}).get("star", ""),
                        "nonscoop": bool((e or {}).get("nonscoop")),
                        "locked": bool((e or {}).get("locked")),
                    })
            scan["done"] = index
            if index % 5 == 0 or index <= 3:
                # resultats provisoires : affiches pendant l'analyse
                for r in results:
                    r["score"] = _relevance(r)
                found_names = {r["name"] for r in results}
                scan["results"] = sorted(results, key=lambda r: (-r["score"], r["distance"])) + [
                    r for r in scan.get("carried") or [] if r["name"] not in found_names]
                _notify()

        if _setting_int(K_EDASTRO, 1) and results:
            results.sort(key=lambda r: r["distance"])
            if not _enrich_edastro(session, scan, results, scanned):
                _scan_cancelled(scan)
                return
            # EDAstro complete les comptes ; on refiltre avec toutes les categories
            kept = []
            for r in results:
                if _keep(r, filters):
                    kept.append(r)
                else:
                    scanned.append((r["name"], r["distance"]))
            results = kept
    except Exception as ex:
        logger.debug("Bubble scan failed", exc_info=ex)
        failure = str(ex) or _L('network error')

    if _aborted(scan):
        _scan_cancelled(scan)
        return

    for r in results:
        r["score"] = _relevance(r)
    results.sort(key=lambda r: (-r["score"], r["distance"]))
    scan["results"] = results
    scan["scanned_list"] = scanned
    scan["file"] = _write_bubble_file(scan) if (results or scanned) else ""
    _remember_suggested(results)
    if failure:
        scan["state"] = "partial" if results else "error"
        scan["message"] = _L('Search interrupted: {failure}').format(failure=failure)
    else:
        scan["state"] = "done"
    _notify()


# ----------------------------------------------------------------- Purge des fichiers
_BIO_RE = re.compile(r"^(?:≤[\d,]+ M cr : )?(.+) \((\d+) bio(?: ≤[\d,]+ M)?\)$")


def _line_still_useful(line: str) -> bool:
    """Ligne candidate d'un fichier de bulle : a garder ? Un systeme deja vu par le
    joueur n'est garde que s'il lui reste une planete bio qu'il n'a pas cartographiee."""
    name = line.split(" [", 1)[0].strip()
    if not name:
        return False
    if not _is_discovered(name):
        return True  # non decouvert, partiel ou bio : jamais vu par le joueur
    parts = line.split(" - ", 2)
    detail = parts[2].split(" | ", 1)[0] if len(parts) > 2 else ""
    with S.lock:
        mapped = set(S.my_mapped)
    for part in detail.split(", "):
        m = _BIO_RE.match(part.strip())
        if m and f"{name} {m.group(1)}" not in mapped:
            return True
    return False


def _purge_data() -> None:
    """Purge au demarrage (apres lecture des journaux) : fichiers de bulle reduits aux
    systemes non decouverts, partiels et bio encore utiles (la liste des systemes deja
    scannes est retiree), fichier supprime s'il ne reste rien ; sondes de debogage
    supprimees (recreees a chaque analyse)."""
    folder = _data_dir()
    kept_lines = 0
    removed_files = 0
    for path in folder.glob("firstfinder_bulle_*.txt"):
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        head: list[str] = []
        keep: list[str] = []
        section = 0
        parent_kept = False
        for line in lines:
            if line.startswith("# SECTION 1"):
                section = 1
                head.append(line)
                continue
            if line.startswith("# SECTION 2"):
                section = 2
                continue
            if section == 0:
                head.append(line)
            elif section == 1 and line.startswith("    "):
                if parent_kept:
                    keep.append(line)  # detail du candidat precedent
            elif section == 1 and line.strip():
                parent_kept = _line_still_useful(line)
                if parent_kept:
                    keep.append(line)
        try:
            if not keep:
                path.unlink()
                removed_files += 1
            else:
                new = "\n".join(head + keep) + "\n"
                if new != "\n".join(lines) + "\n":
                    path.write_text(new, encoding="utf-8")
                kept_lines += sum(1 for x in keep if not x.startswith("    "))
        except OSError as ex:
            logger.debug(f"Purge impossible : {path.name}", exc_info=ex)
    for path in folder.glob("firstfinder_probe_*.json"):
        try:
            path.unlink()
            removed_files += 1
        except OSError as ex:
            logger.debug(f"Purge impossible : {path.name}", exc_info=ex)
    with S.lock:
        names = list(S.cands)
    # _is_discovered prend lui-meme le verrou : ne jamais l'appeler verrou tenu
    done = [n for n in names if _is_discovered(n)]
    with S.lock:
        before = len(S.cands)
        for name in done:
            S.cands.pop(name, None)
        changed = len(S.cands) != before
    if changed:
        _save_cands()
    logger.info(
        f"Purge : {kept_lines} systeme(s) utiles gardes, {removed_files} fichier(s) supprime(s)"
    )


def _start_scan(auto: bool = False) -> None:
    from .display import _refresh_ui
    if S.scan["state"] == "running":
        if auto:
            S.scan["cancel"].set()
            S.scan_dirty = True
        return
    if not S.pos:
        try:  # 1.1.48 : EDMC lance jeu deja ouvert : position relue dans les journaux
            from .carte_explorer import _ensure_pos
            _ensure_pos()
        except Exception as ex:
            logger.debug("Position non relue dans les journaux", exc_info=ex)
    if not S.pos or not S.current:
        if auto:
            logger.info("Bulle auto non lancee : position inconnue (%s)", S.current or "-")
        if not auto:
            S.scan = _new_scan()
            S.scan.update(
                state="error", message=_L('Position unknown: make a jump first')
            )
            _refresh_ui()
        return
    limit = max(20, min(800, _setting_int(K_SCANMAX, 60)))
    # 2026-12-12 (auteur) : les systemes trouves autour du systeme precedent restent proposes
    # (distance recalculee a l'affichage) jusqu'a ce que la nouvelle analyse les remplace
    carried = [r for r in (S.scan.get("results") or []) + (S.scan.get("carried") or [])
               if r.get("xyz") and math.dist(S.pos, tuple(float(v) for v in r["xyz"])) <= _radius()]
    seen_names: set[str] = set()
    carried = [r for r in carried if not (r["name"] in seen_names or seen_names.add(r["name"]))]
    scan = _new_scan()
    scan["carried"] = carried
    scan["results"] = list(carried)
    # idem pour les noms devines (★) : ils sont calcules a partir des systemes connus autour ;
    # on garde ceux de l'analyse precedente proches de la nouvelle position (+ 100 al de marge,
    # taille d'un gros boxel) jusqu'a la reponse de la nouvelle analyse (souhait de l'auteur)
    old_members = dict(S.scan.get("members") or {})
    scan["members"] = {
        n: xyz for n, xyz in old_members.items()
        if isinstance(xyz, (list, tuple)) and len(xyz) == 3
        and math.dist(S.pos, tuple(float(v) for v in xyz)) <= _radius() + 100
    }
    scan.update(state="running", origin=S.current, radius=_radius(), pos=S.pos)
    S.scan = scan
    S.scanned[S.current] = time.time()
    _reprioritize(S.pos)
    S.scan_thread = threading.Thread(
        target=_scan_worker, args=(scan, limit),
        name=f"{PLUGIN_NAME}-scan", daemon=True,
    )
    S.scan_thread.start()
    _refresh_ui()


# ----------------------------------------------------------------- Prechargement (1.1.4, C)
# Choix de l'auteur : en voyage rapide, la bulle de la prochaine etape est cherchee pendant
# qu'on est encore ici (des que le jeu donne la prochaine cible, FSDTarget/StartJump).
# A l'arrivee, l'analyse prechargee devient la bulle au lieu d'en lancer une nouvelle.
_PRELOAD: dict[str, Any] = {}          # {"name", "scan", "guessed"}
_ROUTE_XYZ: dict[str, tuple[float, float, float]] = {}
PRELOAD_MAX_GAP = 25.0                 # ecart max (al) entre position prechargee et reelle


def note_route(route: list[dict[str, Any]]) -> None:
    """Positions des systemes de la route du jeu (NavRoute) : servent au prechargement."""
    _ROUTE_XYZ.clear()
    for item in route:
        pos = item.get("StarPos")
        if item.get("StarSystem") and isinstance(pos, (list, tuple)) and len(pos) == 3:
            _ROUTE_XYZ[str(item["StarSystem"]).lower()] = tuple(float(v) for v in pos)


def _next_xyz(name: str) -> tuple[tuple[float, float, float] | None, bool]:
    """(position, devinee ?) d'un systeme vise, sans requete reseau."""
    xyz = _ROUTE_XYZ.get(name.lower())
    if xyz:
        return xyz, False
    try:
        from .route import _xyz_already_known
        xyz = _xyz_already_known(name)
        if xyz:
            return xyz, False
    except Exception as ex:
        logger.debug("Prechargement : position de l'itineraire illisible", exc_info=ex)
    with S.lock:
        cand = S.cands.get(name)
    cxyz = cand.get("pos") if isinstance(cand, dict) else None
    if isinstance(cxyz, (list, tuple)) and len(cxyz) == 3:
        return tuple(float(v) for v in cxyz), False
    try:
        from .secteurs import xyz_of_name
        guess = xyz_of_name(name)
        if guess:
            return tuple(float(v) for v in guess), True
    except Exception as ex:
        logger.debug("Prechargement : position devinee impossible", exc_info=ex)
    return None, False


def preload(name: str) -> None:
    """Lance la bulle de la prochaine etape `name` (cible du jeu) en arriere-plan."""
    try:
        if not name or name == S.current or config.shutting_down or S.stop.is_set():
            return
        if not _setting_int(K_AUTO, 1):
            return
        if S.itin and S.itin.get("source") == "autoroute":
            # 1.1.33 (choix de l'auteur) : route a neutrons (autoroute Spansh) : sauts rapides, la bulle
            # prechargee doublait les requetes Spansh. Un itinéraire normal qui croise une etoile
            # a neutrons garde le prechargement.
            return
        if time.time() - S.scanned.get(name, 0) < SCAN_COOLDOWN:
            return  # deja analyse recemment : rien a precharger
        if _PRELOAD.get("name") == name:
            return
        xyz, guessed = _next_xyz(name)
        if not xyz or (S.pos and math.dist(S.pos, xyz) > 600):
            return  # inconnue ou trop loin pour etre la prochaine etape
        drop_preload()
        limit = max(20, min(800, _setting_int(K_SCANMAX, 60)))
        scan = _new_scan()
        carried = [r for r in (S.scan.get("results") or []) + (S.scan.get("carried") or [])
                   if r.get("xyz") and math.dist(xyz, tuple(float(v) for v in r["xyz"])) <= _radius()]
        seen: set[str] = set()
        scan["carried"] = [r for r in carried if not (r["name"] in seen or seen.add(r["name"]))]
        scan["results"] = list(scan["carried"])
        scan.update(state="running", origin=name, radius=_radius(), pos=xyz, preloaded=True)
        _PRELOAD.update(name=name, scan=scan, guessed=guessed, at=time.time())
        threading.Thread(
            target=_preload_worker, args=(scan, limit),
            name=f"{PLUGIN_NAME}-prechargement", daemon=True,
        ).start()
        logger.debug(f"Bulle prechargee pour {name} ({'position devinee' if guessed else 'position connue'})")
    except Exception as ex:
        logger.debug("Prechargement de la bulle rate", exc_info=ex)


def _reprioritize(center: Any) -> None:
    try:
        from .scoring import _boxel_radius
        from .verify import reprioritize
        reprioritize(center, _boxel_radius())
    except Exception as ex:
        logger.debug("File de verification non reordonnee", exc_info=ex)


def _preload_worker(scan: dict[str, Any], limit: int) -> None:
    _scan_worker(scan, limit)
    if _aborted(scan) or scan.get("state") == "cancelled":
        return
    # noms devines autour de l'arrivee : leur verification part avant l'arrivee
    try:
        from .scoring import _boxel_radius
        from .verify import _guess_boxels
        if not _setting_int(K_BOXEL, 0):
            return
        members = dict(scan.get("members") or {})
        with S.lock:
            dead = set(S.dead)
        skip = S.visited | S.my_discovered | set(S.dead)
        entries = _guess_boxels(members, scan["pos"], _boxel_radius(), skip, dead,
                                per_limit=PRELOAD_VERIFY)  # 1.1.6 : les plus proches seulement
        logger.debug(f"Prechargement : {len(entries)} nom(s) devine(s) mis en verification")
    except Exception as ex:
        logger.debug("Prechargement des noms devines rate", exc_info=ex)


def drop_preload() -> None:
    scan = _PRELOAD.get("scan")
    if scan is not None and scan.get("state") == "running":
        scan["cancel"].set()
    _PRELOAD.clear()


def _adopt_preload(name: str) -> bool:
    """A l'arrivee : la bulle prechargee pour `name` devient la bulle affichee."""
    from .display import _refresh_ui
    if _PRELOAD.get("name") != name or not S.pos:
        if _PRELOAD:
            drop_preload()  # prechargee pour un autre systeme : perdue
        return False
    scan = _PRELOAD["scan"]
    _PRELOAD.clear()
    if scan.get("state") in ("cancelled", "error"):
        return False
    gap = math.dist(S.pos, scan["pos"])
    if gap > PRELOAD_MAX_GAP:
        scan["cancel"].set()
        return False
    if gap > 0.01:
        # position devinee d'apres le nom : distances recalculees depuis la vraie position
        for r in scan.get("results") or []:
            if r.get("xyz"):
                r["distance"] = math.dist(S.pos, tuple(float(v) for v in r["xyz"]))
        scan["pos"] = S.pos
    if S.scan["state"] == "running":
        S.scan["cancel"].set()  # analyse du systeme quitte : inutile
    scan["members"].setdefault(name, S.pos)
    S.scan = scan
    S.scanned[name] = time.time()
    S.last_auto_scan = time.time()
    _reprioritize(S.pos)
    S.scan_dirty = False
    logger.debug(f"Bulle prechargee adoptee pour {name} (etat {scan['state']}, ecart {gap:.1f} al)")
    _refresh_ui()
    return True


def _auto_check(name: str) -> None:
    if config.shutting_down or S.stop.is_set():
        return
    if name != S.current or not _setting_int(K_AUTO, 1):
        return
    if time.time() - S.scanned.get(name, 0) < SCAN_COOLDOWN:
        return
    if _adopt_preload(name):
        return  # 1.1.4 : bulle deja cherchee pendant le saut
    wait = AUTO_SCAN_GAP - (time.time() - S.last_auto_scan)
    if wait > 0:
        # sauts enchaines : une seule analyse, pour le dernier systeme, une fois le delai passe
        if S.frame is not None:
            S.frame.after(int(wait * 1000) + 500, lambda n=name: _auto_check(n))
        return
    if S.scan["state"] == "running":
        S.scan["cancel"].set()  # analyse d'un systeme quitte : arretee
        S.scan_dirty = True     # relance via _auto_check quand elle est finie
        return
    S.last_auto_scan = time.time()
    _start_scan(auto=True)
