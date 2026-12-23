"""Fenetre principale d'EDMC : lignes de texte et rafraichissement."""
from __future__ import annotations

from .i18n import _L, fix
from pathlib import Path
from typing import Any
import tkinter as tk

from theme import theme

from .constants import (
    FUEL_LOW,
    FUEL_MARGIN,
    FUEL_WARN,
    GREEN,
    GREY,
    K_BOXEL,
    K_DEADKEY,
    K_NEUTRON,
    K_NEXTKEY,
    K_OUT,
    K_RESULTS,
    MAX_SHORTCUT,
    ORANGE,
    RED,
    SCOOPABLE,
    WHITE,
)
from .core import (
    S,
    _pal,
    _radius,
    _route_on,
    _setting_int,
    logger,
)
from .keys import (
    _key_label,
    _shortcut_text,
)
from .filters import (
    _filters,
    _keep,
)
from .store import (
    _is_discovered,
    _reliability,
)
from .scoring import (
    _boxel_radius,
    _fuel_pct,
    _full_jump_fuel,
    _plan_jumps,
    _score_label,
    _star_note,
)
from .sources import (
    _summary,
    _visible_cands,
)
from .scan import (
    _clear_cands,
    _result_label,
    _start_scan,
)
from .verify import (
    _boxel_list,
)
from .route import (
    _plan_route,
    _rank_map,
    _route_details,
    _tag,
    _visit_entries,
)
from .actions import (
    _boxel_next,
    _copy_first,
    _mark_last_dead,
)
from .overlay import (
    _overlay_lines,
    _queue_draw,
)


WIN_ROWS = 3  # lignes de liste dans la fenetre allegee (l'overlay et l'analyse en montrent plus)


def _fuel_lines(full: bool = True) -> list[tuple[str, str]]:
    lines: list[tuple[str, str]] = []
    pct = _fuel_pct()
    if not full:
        # fenetre : carburant et etoile d'arrivee sur une seule ligne
        parts, color = [], WHITE
        if pct is not None and S.fuel_level is not None and S.fuel_cap:
            color = RED if pct < FUEL_LOW * 100 else ORANGE if pct < FUEL_WARN * 100 else WHITE
            parts.append(_L('Fuel {level:.1f} / {cap:.0f} t ({pct:.0f} %)').format(level=S.fuel_level, cap=S.fuel_cap, pct=pct))
            per = _full_jump_fuel()
            if per:
                parts.append(_L('~{v1} jumps').format(v1=int(S.fuel_level / per)))
        if S.arrival_class:
            ok = S.arrival_class in SCOOPABLE
            parts.append(_L('{class_} star ').format(class_=S.arrival_class) + (_L("scoopable") if ok else _L('NOT scoopable')))
            if not ok and color == WHITE:
                color = ORANGE
        return [(" · ".join(parts), color)] if parts else []
    if pct is not None and S.fuel_level is not None and S.fuel_cap:
        color = RED if pct < FUEL_LOW * 100 else ORANGE if pct < FUEL_WARN * 100 else WHITE
        text = _L('Fuel: {level:.1f}/{cap:.0f} t ({pct:.0f} %)').format(level=S.fuel_level, cap=S.fuel_cap, pct=pct)
        per = _full_jump_fuel()
        if per:
            text += _L(' - about {v1} jumps at maximum range').format(v1=int(S.fuel_level / per))
        lines.append((text, color))
    if S.arrival_class:
        ok = S.arrival_class in SCOOPABLE
        lines.append((
            _L('Arrival star: {class_} ({v2})').format(class_=S.arrival_class, v2=_L('scoopable') if ok else _L('NOT scoopable')),
            GREEN if ok else RED,
        ))
    return lines


# ----------------------------------------------------------------- Affichage
def _describe(name: str, cache: dict[str, dict[str, Any]]) -> tuple[str, str]:
    info = cache.get(name)
    if info is None:
        return _L('searching...'), GREY
    status, count, names, failed = _summary(info)
    if status == "error":
        return _L('sources unavailable'), RED
    note = _L(' ({v1} unavailable)').format(v1=', '.join(failed)) if failed else ""
    if status == "unknown":
        return _L('UNKNOWN to {v1}{note}').format(v1=_L(' and ').join(names), note=note), GREEN
    label = ", ".join(names)
    if count is None:
        return _L('known ({label}){note}').format(label=label, note=note), WHITE
    if count == 0:
        return _L('known ({label}), no body listed{note}').format(label=label, note=note), ORANGE
    return _L('known ({label}) - {count} bodies{note}').format(label=label, count=count, note=note), WHITE


def _current_extra(cache: dict[str, dict[str, Any]]) -> tuple[str, str] | None:
    if S.body_count is None:
        return None
    info = cache.get(S.current)
    if not info:
        return None
    status, count, _names, _failed = _summary(info)
    if status == "unknown":
        return _L('{count} bodies detected, none known').format(count=S.body_count), GREEN
    if status == "known" and count is not None:
        missing = S.body_count - count
        if missing > 0:
            return _L('about {missing} bodies missing out of {count}').format(missing=missing, count=S.body_count), GREEN
        return _L('all {count} detected bodies are already known').format(count=S.body_count), WHITE
    return None


def _scan_lines(ranks: dict[str, int], full: bool = True) -> list[tuple[str, str]]:
    scan = S.scan
    state = scan["state"]
    if state in ("idle", "cancelled"):
        return []
    if state == "running":
        if scan["total"] == 0:
            return [(_L('Bubble {v1} ly: querying the databases...').format(v1=scan['radius']), GREY)]
        return [(
            _L('Bubble {v1} ly: {v2}/{v3} compared').format(v1=scan['radius'], v2=scan['done'], v3=scan['total']),
            GREY,
        )]

    lines: list[tuple[str, str]] = []
    if state == "error":
        lines.append((scan["message"], RED))
        for key in ("edsm_msg", "spansh_msg", "outrider_msg"):
            if scan[key]:
                lines.append((f"  {scan[key]}", ORANGE))
        return lines

    flt = _filters()
    results = [
        r for r in scan["results"] if not _is_discovered(r["name"]) or _keep(r, flt)
    ]
    hidden = len(scan["results"]) - len(results)
    if not full:
        # fenetre : une ligne de bilan et les 3 meilleurs
        lines.append((fix(_L('Bubble {v1} ly: {v2} candidate(s)').format(v1=scan['radius'], v2=len(results))), WHITE))
        results = sorted(results, key=lambda r: ranks.get(r["name"], 999))
        for r in results[:WIN_ROWS]:
            lines.append((
                _L('  {v1}{v2} [{v3:.0f} ly] · {v4}').format(v1=_tag(r['name'], ranks), v2=r['name'], v3=r['distance'], v4=_result_label(r)), _pal("around"),
            ))
        return lines
    if scan["message"]:
        lines.append((scan["message"], ORANGE))
    out_part = _L(', Outrider {v1}').format(v1=scan['out_n']) if _setting_int(K_OUT, 0) else ""
    lines.append((
        _L('Bubble {v1} ly: {v2} systems (EDSM {v3}, Spansh {v4}{part}), {v6} candidates ranked by relevance').format(v1=scan['radius'], v2=scan['found'], v3=scan['edsm_n'], v4=scan['spansh_n'], part=out_part, v6=len(results)),
        WHITE,
    ))
    for key in ("edsm_msg", "spansh_msg", "outrider_msg", "edastro_msg"):
        if scan[key]:
            lines.append((f"  {scan[key]}", ORANGE))
    out_radius = scan.get("out_radius")
    if isinstance(out_radius, (int, float)) and out_radius < scan["radius"]:
        lines.append((
            _L('  Outrider only lists {radius:.0f} ly (radius set in Outrider)').format(radius=out_radius),
            GREY,
        ))
    route_only = sum(1 for r in results if r.get("edastro") == "route")
    stars_only = sum(1 for r in results if r.get("edastro") == "stars")
    absent = sum(1 for r in results if r.get("edastro") == "absent")
    if route_only or stars_only or absent:
        lines.append((
            _L('  EDAstro: {only} route only, {only2} stars without FSS, {absent} missing').format(only=route_only, only2=stars_only, absent=absent),
            WHITE,
        ))
    if hidden:
        lines.append((_L('  {hidden} hidden (already discovered according to the game)').format(hidden=hidden), GREY))
    shown = max(1, min(MAX_SHORTCUT, _setting_int(K_RESULTS, 8)))
    results = sorted(results, key=lambda r: ranks.get(r["name"], 999))
    for r in results[:shown]:
        tag = _tag(r["name"], ranks)
        score = int(r.get("score", 0))
        lines.append((
            _L('  {tag}{v2} [{v3:.0f} ly] - relevance {v4} ({score}) - {v6}{v7}').format(tag=tag, v2=r['name'], v3=r['distance'], v4=_score_label(score), score=score, v6=_result_label(r), v7=_star_note(r.get('star', ''))),
            _pal("around"),
        ))
    if len(results) > shown:
        lines.append((_L('  ... and {v1} more').format(v1=len(results) - shown), GREY))
    if scan["unverified"]:
        lines.append((_L('  {v1} not checked').format(v1=scan['unverified']), GREY))
    if scan["file"]:
        lines.append((_L('  Full list: {v1}').format(v1=Path(scan['file']).name), GREY))
    return lines


def _short_info(info: str) -> str:
    """Libelle d'etape raccourci pour la fenetre : « 6 sauts · neutron x4 » au lieu des
    consignes completes (elles restent dans l'overlay et l'analyse)."""
    out = []
    for seg in info.split(" | "):
        seg = seg.strip()
        if not seg or seg.startswith(_L("jump ")) and seg[len(_L("jump ")):].isdigit():
            continue
        if _L('scoop its cone') in seg:
            out.append(_L('neutron x4'))
            continue
        out.append(seg.split(" : ")[0].split(" (")[0])
    return " · ".join(out)


def _route_lines(full: bool = True) -> list[tuple[str, str]]:
    """Itineraire conseille vers la destination (couleur 'route', raccourcis Ctrl+Alt+n)."""
    lines: list[tuple[str, str]] = []
    if not _route_on():
        return lines
    route_color = _pal("route")
    if S.dest_msg:
        lines.append((S.dest_msg, _pal("accent")))
    plan = _plan_route(_visit_entries(True))
    if plan is None:
        return lines
    if plan.get("itin"):
        from .itineraire import status_text
        from .constants import K_AUTOTARGET
        extra = ""
        if plan["undiscovered"] or plan["partial"]:
            extra = fix(_L(' · {v1} undiscovered, {v2} partial').format(v1=plan['undiscovered'], v2=plan['partial']))
        auto = ""  # l'etat du saut auto est sur son bouton
        lines.append((
            _L('ROUTE → {v1}: {v2}{extra}{auto}').format(v1=plan['dest']['name'], v2=status_text(), extra=extra, auto=auto),
            route_color,
        ))
        shown = max(1, min(MAX_SHORTCUT, _setting_int(K_RESULTS, 8))) if full else WIN_ROWS
        for i, (name, leg, info) in enumerate(_route_details(plan)[:shown], 1):
            if full:
                lines.append((_L('  {v1} {name} [{leg:.0f} ly] - {info}').format(v1=_shortcut_text('route', i), name=name, leg=leg, info=info), route_color))
            else:
                lines.append((_L('  {v1} {name} [{leg:.0f} ly] · {v4}').format(v1=_shortcut_text('route', i), name=name, leg=leg, v4=_short_info(info)),
                              route_color))
        return lines
    extra = plan["total"] - plan["direct"]
    count = len(plan["stops"])
    boxel_count = sum(1 for st in plan["stops"] if st.get("est"))
    neutron = _L(' (neutron x4)') if _setting_int(K_NEUTRON, 0) else ""
    lines.append((
        fix(_L('Suggested ROUTE to {v1}: {count} step(s) ({count3} boxel(s), {v4} undiscovered){neutron}, {v6:.0f} ly ({extra:+.0f} ly)').format(v1=plan['dest']['name'], count=count, count3=boxel_count, v4=plan.get('undiscovered', 0), neutron=neutron, v6=plan['total'], extra=extra)),
        route_color,
    ))
    state = S.route_state
    if state["running"]:
        lines.append((_L('  Searching for boxels and neutron stars along the way...'), _pal("info")))
    elif state.get("msg"):
        lines.append((f"  {state['msg']}", _pal("warn")))
    if count == 0:
        lines.append((
            _L('  No system to discover on the way: direct route to the destination'),
            _pal("info"),
        ))
    elif not plan.get("undiscovered"):
        lines.append((
            _L('  No undiscovered system: heading on to the destination (partially discovered system suggested)'),
            _pal("info"),
        ))
    shown = max(1, min(MAX_SHORTCUT, _setting_int(K_RESULTS, 8))) if full else WIN_ROWS
    for i, (name, leg, info) in enumerate(_route_details()[:shown], 1):
        is_dest = i == count + 1
        lines.append((
            _L('  {v1} {name} [{leg:.0f} ly] - {v4}').format(v1=_shortcut_text('route', i), name=name, leg=leg, v4='destination' if is_dest else info),
            route_color,
        ))

    if not full:
        return lines
    jumps = _plan_jumps(plan)
    per = _full_jump_fuel()
    if S.max_range and per and S.fuel_level is not None:
        need = jumps * per
        if need > S.fuel_level * FUEL_MARGIN:
            lines.append((
                _L('  Fuel: ~{need:.0f} t for ~{jumps} jumps, {level:.0f} t on board: REFUEL needed (scoopable star). Cautious estimate: use the Exact plotter for details.').format(need=need, jumps=jumps, level=S.fuel_level),
                _pal("warn"),
            ))
        else:
            lines.append((
                _L('  Fuel: ~{need:.0f} t for ~{jumps} jumps, {level:.0f} t on board (estimate from your last jumps)').format(need=need, jumps=jumps, level=S.fuel_level),
                _pal("info"),
            ))
    else:
        lines.append((
            fix(_L('  ~{jumps} jump(s) in total. Fuel: estimate unavailable (make a long-range jump)').format(jumps=jumps)),
            _pal("info"),
        ))
    return lines


def _boxel_lines(ranks: dict[str, int], full: bool = True) -> list[tuple[str, str]]:
    """Boxels devines autour de moi (couleur 'around', raccourcis Alt+n)."""
    from .trous_noirs import alt_list
    entries = alt_list()  # meme liste que Alt+1..5 (1.2.27 : etoiles rares en tete)
    if not entries:
        return []
    shown = max(1, min(MAX_SHORTCUT, _setting_int(K_RESULTS, 8))) if full else WIN_ROWS
    lines: list[tuple[str, str]] = [(
        _L('BOXELS around me (range {v1:.0f} ly): {v2} - {v3} = next, {v4} = not found').format(v1=_boxel_radius(), v2=len(entries), v3=_key_label(K_NEXTKEY), v4=_key_label(K_DEADKEY)),
        _pal("around"),
    )]
    for i, e in enumerate(entries[:shown], 1):
        state = (
            _L('checking...') if e.get("vstate") == "pending"
            else _L('undiscovered (unknown to the databases)') if e.get("vstate") == "unknown"
            else _L('undiscovered? (guessed name, to be checked)')
        )
        lines.append((
            _L('  {v1} {v2} [~{v3:.0f} ly] - {state}').format(v1=_shortcut_text('around', i), v2=e['name'], v3=e['dist'], state=state),
            _pal("around"),
        ))
    return lines


def _build_lines(full: bool = False) -> list[tuple[str, str]]:
    """Lignes de la fenetre EDMC. full=False : version allegee (fenetre) ; full=True : tout
    le detail (analyse copiable)."""
    with S.lock:
        cache = dict(S.cache)
    ranks = _rank_map()
    from .constants import K_WIN_BIO_DETAIL

    lines: list[tuple[str, str]] = [("FirstFinder", ORANGE)]
    # 1.2.25 (demande de l'auteur) : mise a jour disponible sur GitHub / installee
    if getattr(S, "update_done", ""):
        lines.append((_L('FirstFinder {v1} installed: restart EDMC to use it.').format(v1=S.update_done), GREEN))
    elif getattr(S, "update_info", None):
        lines.append((_L('New version {v1} available: More ▾ > Update').format(v1=S.update_info["version"]), GREEN))
    if S.current:
        text, color = _describe(S.current, cache)
        if full:
            lines.append((_L('System: {current}').format(current=S.current), WHITE))
            lines.append((f"  {text}", color))
        else:
            lines.append((f"{S.current} · {text}", color))
        extra = _current_extra(cache)
        if extra:
            lines.append((f"  {extra[0]}", extra[1]))
        from .filters import _here_bio_text
        bio_here = _here_bio_text()
        if bio_here:
            from .filters import _here_bio_lines
            lines.append((_L('BIO to map: {here}').format(here=bio_here), GREEN))
            if full or _setting_int(K_WIN_BIO_DETAIL, 0):
                for line in _here_bio_lines():
                    lines.append((f"    {line}", WHITE))
    else:
        lines.append((_L('Waiting for a jump...'), GREY))

    lines.extend(_fuel_lines(full))
    if S.copy_msg:
        lines.append((S.copy_msg, _pal("accent")))
    lines.extend(_boxel_lines(ranks, full))

    rows, pending = _visible_cands() if _route_on() else ([], 0)
    shown = max(1, min(20, _setting_int(K_RESULTS, 8))) if full else WIN_ROWS
    if rows:
        lines.append((_L('To discover ({v1} unknown to the databases):').format(v1=len(rows)), WHITE))
        for name, dist, partial in rows[:shown]:
            where = _L(' [{dist:.0f} ly]').format(dist=dist) if dist is not None else ""
            mark = " *" if partial else ""
            lines.append((f"  {_tag(name, ranks)}{name}{where}{mark}", _pal("around")))
        if len(rows) > shown:
            lines.append((_L('  ... and {v1} more').format(v1=len(rows) - shown), GREY))
    elif pending == 0 and full:
        lines.append((_L('No unknown: select a star and plot the route'), GREY))
    if pending and full:
        lines.append((_L('  {pending} being checked...').format(pending=pending), GREY))

    hits, misses = _reliability()
    if hits + misses and full:
        lines.append((
            _L('Suggestions visited: {hits} with undiscovered bodies, {misses} already fully discovered').format(hits=hits, misses=misses),
            GREY,
        ))
    lines.extend(_scan_lines(ranks, full))
    lines.extend(_route_lines(full))
    return lines


def _status_text() -> str:
    try:
        return "\n".join(text for text, _color in _build_lines(full=True))
    except Exception as ex:
        logger.debug("Status text failed", exc_info=ex)
        return _L('(status unavailable: {v1}: {ex})').format(v1=type(ex).__name__, ex=ex)


_LAST_LINES: list = []
_STATS = [0, 0, 0.0, 0.0]  # 1.1.41 : demandes, rafraichissements, secondes, debut de la minute
_SLOWEST = [0.0, 0.0, 0.0, 0.0, 0.0]  # 1.2.25 : total, lignes, etiquettes, boutons, overlay


def _wrap_width() -> int:
    """1.2.25 (demande de l'auteur, 2026-12-19) : les phrases de la fenetre EDMC passent a la
    ligne a la largeur de la barre des boutons (ligne Destination, jusqu'au bouton « À voir »),
    pour ne plus elargir la fenetre. 0 = pas de coupure (barre pas encore mesuree)."""
    bar = getattr(S, "dest_bar", None)
    if bar is None:
        return 0
    try:
        w = int(bar.winfo_reqwidth())
    except Exception:
        return 0
    return w if w >= 200 else 0


def _refresh_ui() -> None:
    global _LAST_LINES
    from .analysis import _copy_analysis
    body = S.body
    if S.frame is None or body is None:
        return
    import time as _t
    t0 = _t.perf_counter()
    lines = _build_lines()
    t1 = _t.perf_counter()
    wrap = _wrap_width()
    key = [wrap] + list(lines)
    if key != _LAST_LINES or not body.winfo_children():
        # 1.1.41 : les etiquettes ne sont refaites que si le texte a change (avant : detruites
        # et recreees a chaque notification, puis theme.update, tres couteux)
        _LAST_LINES = key
        for child in body.winfo_children():
            child.destroy()
        for row, (text, color) in enumerate(lines):
            tk.Label(
                body, text=text, foreground=color, anchor=tk.W, justify=tk.LEFT,
                wraplength=wrap,
            ).grid(row=row, column=0, sticky=tk.W)
        theme.update(body)
    t2 = _t.perf_counter()

    from .fenetre import refresh
    refresh()  # boutons de la barre (mode, saut auto, bulle) d'accord avec l'etat
    t3 = _t.perf_counter()
    _queue_draw(_overlay_lines())
    t4 = _t.perf_counter()
    # 1.2.25 : diagnostic des mises a jour lentes (10 s par minute le 2026-12-19) : la plus
    # lente de la minute, partie par partie, ecrite avec le bilan de la minute
    parts = (t4 - t0, t1 - t0, t2 - t1, t3 - t2, t4 - t3)
    if parts[0] > _SLOWEST[0]:
        _SLOWEST[:] = list(parts)


_UPD_PENDING = [False]


def _on_update(_event=None) -> None:
    """1.1.41 (lenteur vue par l'auteur) : les fils de fond envoient une notification par nom verifie,
    par scan, par etape... Chaque notification refaisait toute la fenetre et l'overlay sur le fil
    principal, qui ne repondait plus. Les notifications sont maintenant regroupees : une mise a
    jour au plus toutes les 150 ms."""
    _STATS[0] += 1
    if _UPD_PENDING[0] or S.frame is None:
        return
    _UPD_PENDING[0] = True
    try:
        S.frame.after(150, _run_update)
    except Exception:
        _UPD_PENDING[0] = False
        _run_update()


def _run_update() -> None:
    import time as _t
    _UPD_PENDING[0] = False
    t0 = _t.perf_counter()
    try:
        _do_update()
    finally:
        now = _t.perf_counter()
        _STATS[1] += 1
        _STATS[2] += now - t0
        if not _STATS[3]:
            _STATS[3] = now
        elif now - _STATS[3] >= 60:
            logger.info(f"Fenetre : {_STATS[0]} notifications, {_STATS[1]} mises a jour, "
                        f"{_STATS[2]:.1f} s de calcul sur la derniere minute"
                        + (f" (la plus lente {_SLOWEST[0]:.2f} s : lignes {_SLOWEST[1]:.2f}, "
                           f"etiquettes {_SLOWEST[2]:.2f}, boutons {_SLOWEST[3]:.2f}, "
                           f"overlay {_SLOWEST[4]:.2f})" if _SLOWEST[0] >= 0.2 else ""))
            _SLOWEST[:] = [0.0] * 5
            _STATS[:] = [0, 0, 0.0, now]


def _do_update() -> None:
    if S.honk_msg:  # message du fil du detecteur (Tk n'est appele que d'ici)
        msg, S.honk_msg = S.honk_msg, ""
        from .core import _set_message
        _set_message(msg)
    if S.explore_name:
        from .route import _apply_explore_name
        _apply_explore_name()
    if S.scan_dirty and S.scan["state"] != "running":
        S.scan_dirty = False
        from .scan import _auto_check
        _auto_check(S.current)
        return
    _refresh_ui()
