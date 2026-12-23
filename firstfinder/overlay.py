"""Contenu de l'overlay, visibilite et affichage via EDMCOverlay."""
from __future__ import annotations

from .i18n import _L, fix, dsep
from typing import Any
import math
import re
import time
import tkinter as tk

from .constants import (
    K_O_BIO,
    K_O_PLANETS,
    K_O_SCANS,
    ED_ORANGE,
    STATE_GREY,
    ORANGE,
    SYS_DOT,
    WORLD_COLORS,
    PLANT_ROLES,
    FLAG2_IN_TAXI,
    FLAG2_ON_FOOT,
    FLAG_FIGHTER,
    FLAG_MAIN_SHIP,
    FLAG_SRV,
    FUEL_LOW,
    K_BIG,
    K_BOXEL,
    K_CHARW,
    K_COMPACT,
    K_DETAIL_BELOW,
    K_LINESP,
    K_OVERLAY,
    K_OVL_FOOT,
    K_OVL_GAL,
    K_OVL_MAPS,
    K_OVL_SHIP,
    K_OVL_SRV,
    K_OVL_SYS,
    K_BIO_FOOT,
    K_BIO_GAL,
    K_BIO_SAA,
    K_BIO_SHIP,
    K_BIO_SRV,
    K_BIO_SYS,
    K_O_AROUND,
    K_O_BUBBLE,
    K_O_FUEL,
    K_O_ROUTE,
    K_O_SHORT,
    K_O_STAR,
    K_O_STATE,
    K_O_TITLE,
    K_O_TOAST,
    K_RESULTS,
    K_SKIN,
    K_SKINBG,
    K_X,
    K_Y,
    LINE_SPACING,
    MAX_SHORTCUT,
    OVERLAY_TTL,
    PANEL_BG,
    PREVIEW_TTL,
    SCOOPABLE,
    VERSION,
)
from .core import (
    S,
    _dim,
    _pal,
    _radius,
    _route_on,
    _setting_int,
    _skin,
    logger,
)
from .keys import (
    _shortcut_text,
)
from .scoring import (
    _boxel_radius,
    _fuel_pct,
    _plan_jumps,
)
from .verify import (
    _boxel_list,
)
from .route import (
    _bubble_entries,
    _bubble_info,
    _plan_route,
    _route_rows,
    _status_badge,
    _visit_entries,
)


try:
    from EDMCOverlay import edmcoverlay
except ImportError:
    try:
        from edmcoverlay import edmcoverlay
    except ImportError:
        edmcoverlay = None


# ----------------------------------------------------------------- Overlay
def _overlay():
    if S.overlay is None and edmcoverlay:
        try:
            S.overlay = edmcoverlay.Overlay()
        except Exception as ex:
            logger.debug("Overlay unavailable", exc_info=ex)
    return S.overlay


def _system_status() -> tuple[str, str] | None:
    """Statut du systeme actuel, a cote de son nom : NON DECOUVERT n/total, DECOUVERT PAR TOI,
    PARTIEL · n a scanner ou CONNU. Mis a jour a chaque scan (FSS, corps scannes)."""
    name = S.current
    if not name:
        return None
    wd = S.arrival_disc.get(name)
    total = S.body_count if isinstance(S.body_count, int) and S.body_count > 0 else None
    with S.lock:
        v = S.verdicts.get(name) or {}
        mine = len(v.get("new", [])) + len(v.get("known", []))
        info = S.cache.get(name)
    if wd is False:
        if total and mine >= total:
            return _L('DISCOVERED BY YOU ✓'), _pal("undisc")
        # 1.1.20 (choix de l'auteur) : « NON DÉCOUVERT · 3/45 scannés » ; avant « DÉCOUVERTE
        # PARTIELLE 3/45 », qui se lisait comme un systeme deja decouvert par un autre
        return _L('UNDISCOVERED · ') + (f"{mine}/{total}" if total else f"{mine}") + _L(' scanned'), \
            _pal("undisc")
    if wd is None:
        return None  # le jeu n'a pas encore scanne l'etoile d'arrivee
    count = None
    if info:
        from .sources import _summary
        try:
            count = _summary(info)[1]
        except Exception:
            count = None
    if total:
        left = total - max(count or 0, mine)
        if left > 0:
            return _L('PARTIAL · {left} to scan').format(left=left), _pal("partial")
    return _L('KNOWN'), _skin("dim")


def _is_types_note(text: Any) -> bool:
    """Ligne « Étoile F · Planètes : … » (ou Spectre) du bordereau. 1.2.76 : en anglais elle
    commence par la classe (« F star »), elle n'etait pas reconnue et tombait tout en bas."""
    star = _L('{class_} star').format(class_=S.arrival_class) if S.arrival_class else ""
    heads = (_L('Spectrum:'), _L('Planets:')) + ((star,) if star else ())
    return str(text).startswith(heads)


def _overlay_sections(sample: bool = False) -> dict[str, Any]:
    """Contenu de l'overlay : notes (messages) et cartes (autour de moi, bulle, itineraire)."""
    limit = max(1, min(MAX_SHORTCUT, _setting_int(K_RESULTS, 8)))
    short = bool(_setting_int(K_O_SHORT, 1))
    detail_max = (
        90 if _setting_int(K_DETAIL_BELOW, 0) else 30 if _setting_int(K_COMPACT, 1) else 64
    )
    accent = _pal("accent")
    notes: list[tuple[str, str]] = []
    sections: list[dict[str, Any]] = []

    # Bio du systeme actuel : affichee selon les cases de l'onglet Overlay > Bio ;
    # bulle, boxels et itineraire : selon les cases de l'onglet General.
    where = _where()
    # where None (hors jeu, apercu force) : contenu complet, la visibilite est geree ailleurs
    show_bio = not sample and (where is None or _bio_allowed(where))
    show_main = sample or where is None or _main_allowed(where)
    # bio du systeme actuel : detail par planete dans le bordereau, toujours affiche (auteur,
    # 2026-12-10) ; voir _here_summary_segments plus bas
    toast = S.toast
    if show_main and _setting_int(K_O_TOAST, 1) and toast and time.time() < toast[1]:
        notes.append((f"> {toast[0]}", accent))
    pct = _fuel_pct()
    if (
        show_main and _setting_int(K_O_FUEL, 1) and not sample and S.itin
    ):
        from .itineraire import fuel_alert
        # 1.2.15 : avec la carte Itineraire affichee, l'alerte y est (en rouge), pas en note
        alert = "" if _setting_int(K_O_ROUTE, 1) else fuel_alert()
        if alert:
            notes.insert(0, (alert, _pal("warn")))
            pct = None  # pas de deuxieme alerte
    if (
        show_main and _setting_int(K_O_FUEL, 1) and not sample and pct is not None
        and (pct < FUEL_LOW * 100 or (
            # moins de deux sauts complets dans le reservoir (petits reservoirs)
            S.fsd_model and S.fuel_level < 2 * S.fsd_model["maxfuel"]
        ))
    ):
        extra = (
            "" if S.arrival_class in SCOOPABLE
            else _L(' · star not scoopable') if S.arrival_class else ""
        )
        tonnes = f"{S.fuel_level:.1f}".replace(".", dsep())
        notes.append((
            _L('LOW FUEL {tonnes} t ({pct:.0f} %): scoop{extra}').format(tonnes=tonnes, pct=pct, extra=extra),
            _pal("warn"),
        ))
    # ligne du systeme gardee partout, meme sur une planete (SRV, a pied) : elle donne
    # sa largeur au cadre des notes, sans elle le bordereau devient une colonne etroite
    if _setting_int(K_O_STATE, 1) and not sample and S.current:
        star = (
            _L(' | {class_} star').format(class_=S.arrival_class)
            if S.arrival_class and _setting_int(K_O_STAR, 1) else ""
        )
        head = _L('System: {current}').format(current=S.current)
        st = _system_status()
        # 0.72.1 (souhait de l'auteur) : nom du systeme en orange Elite Dangerous
        segs = [(_L('System:'), _pal("system")), (S.current, ED_ORANGE)]
        if st:
            segs.append((st[0], st[1]))
        # l'etoile passe au debut de la 2e ligne, avant « Spectre » (souhait de l'auteur, 2026-12-12) :
        # sur la 1re ligne, elle depassait du cadre
        notes.insert(0, (" ".join(t for t, _c in segs), _pal("system"), segs))  # toujours en premier
    star_segs = (
        [(_L('{class_} star').format(class_=S.arrival_class), _star_color(S.arrival_class))]
        if not sample and S.current and S.arrival_class and _setting_int(K_O_STAR, 1)
        and _setting_int(K_O_STATE, 1) else []
    )

    if not sample:
        # types de planetes lus sur le spectre du FSS : toujours affiches, juste sous la ligne
        # du systeme et au-dessus de l'alerte carburant (souhait de l'auteur)
        from .spectre import line as _spectre_line
        segs = _spectre_line(S.current) if _setting_int(K_O_PLANETS, 1) else None
        if segs:
            role = {"head": _pal("partial"), "precious": _pal("undisc"), "dim": _skin("dim"), "count": _pal("route"),
                    "sep": _skin("tsep"), "pos": _pal("system"), **WORLD_COLORS}
            colored = [(t, role.get(r, _pal("info"))) for t, r in segs]
            if star_segs:
                colored = star_segs + [("·", _skin("tsep"))] + colored
                star_segs = []
            at = 1 if notes and str(notes[0][0]).startswith(_L('System:')) else 0
            notes.insert(at, (" ".join(t for t, _c in colored), _pal("info"), colored))
        if star_segs:  # pas de ligne Spectre : l'etoile seule en 2e ligne
            at = 1 if notes and str(notes[0][0]).startswith(_L('System:')) else 0
            notes.insert(at, (star_segs[0][0], _pal("system"), star_segs))
        # valeurs des scans et de la bio du systeme : deux lignes permanentes (souhait de l'auteur)
        try:
            from .filters import _here_summary_segments
            at = 1 if notes and str(notes[0][0]).startswith(_L('System:')) else 0
            at += 1 if len(notes) > at and _is_types_note(notes[at][0]) else 0
            # 0.65.0 : ligne Scans plus lisible (titre orange, total vert, planetes en cyan)
            role_c = {"head": _pal("accent"), "total": _pal("around"), "value": _pal("route"),
                      "planet": _pal("partial"), "dim": _skin("dim"), "type": _skin("dim"), **WORLD_COLORS}
            role_bio = {
                "head": _pal("partial"), "planet": _pal("partial"), "value": _pal("route"),
                "name": _pal("system"), "dim": _pal("info"), "ok": _pal("around"),
                "prog": _pal("accent"), "total": _pal("warn"),  # somme a gagner en rouge (auteur)
                # 1.2.12 : nom du bio dans la couleur reelle de la plante (remplace la couleur
                # du genre, 0.70.0) ; « plain » = nom en blanc quand la couleur n'est pas sure
                "plain": _skin("main"), **PLANT_ROLES,
            }
            summary = _here_summary_segments()
            # 0.64.0 (souhait de l'auteur) : Bio et ses planetes d'abord, la ligne Scans tout en bas
            summary = [g for g in summary if not (g and g[0][0].startswith(_L("Planet scans")))] + \
                [g for g in summary if g and g[0][0].startswith(_L("Planet scans"))]
            # 1.1.12 : lignes Bio (et ses planetes) et Scans masquables (bloc « Bandeaux affichés »)
            show_b, show_s = _setting_int(K_O_BIO, 1), _setting_int(K_O_SCANS, 1)
            summary = [g for g in summary if g and (
                (show_s if g[0][0].startswith(_L("Planet scans")) else show_b if g[0][0].startswith(("Bio", "▸")) else True))]
            for segs2 in summary:
                roles = role_c if segs2 and segs2[0][0].startswith(_L("Planet scans")) else role_bio
                colored = [(t, roles.get(r, _pal("info"))) for t, r in segs2]
                notes.insert(at, (" ".join(t for t, _c in colored), _pal("info"), colored))
                at += 1
        except Exception as ex:
            logger.debug("Resume scans/bio impossible", exc_info=ex)

    def rows_of(group: str, rows: list[tuple]) -> list[tuple]:
        """(raccourci, nom, distance, detail, etiquette de statut ou None)."""
        # 1.2.17 (cas de l'auteur) : carte Itineraire, le detail passe a la ligne (native) au
        # lieu d'etre coupe a 64 lettres (« (FSD surcha »)
        dmax = 400 if group == "route" else detail_max
        return [
            (
                _shortcut_text(group, i) if short else "", name, f"{dist:.0f} {_L('ly')}",
                detail[:dmax], _status_badge(row[3]) if len(row) > 3 else None,
            )
            for i, row in enumerate(rows[:limit], 1)
            for name, dist, detail in [row[:3]]
        ]

    route_head = ""
    route_title, route_sub = "", ""
    if sample:
        around = [(_L('Guessed name A'), 12.0, _L('no database knows it | chance of being pristine ≈60 %'), "undisc"),
                  (_L('Guessed name B'), 18.0, _L('checking'), "undisc?")]
        bubble = [(_L('Partial system'), 21.0, _L('high | 4 bodies to discover (8/12 known)'), "partial"),
                  (_L('Undiscovered system'), 25.0, _L('high | known to databases, never claimed'), "undisc")]
        route = [(_L('Boxel step'), 33.0, _L('2s | guessed name'), "undisc"), (_L('Neutron star'), 51.0, _L('1s | boost x4'), "neutron"),
                 (_L('Partial system'), 60.0, _L('1s | 4 bodies to discover (8/12 known)'), "partial"), ("Destination", 80.0, _L('4s | 164 ly'), "dest")]
        route_head = fix(_L('ROUTE > Destination - 164 ly - 6 jump(s)'))
        route_title, route_sub = _L('Route > Destination'), _L('164 ly | 6 jumps')
        rng = 50.0
    else:
        around = [
            (e["name"], e["dist"],
             # 0.72.0 : mots simples, sans « boxel » (souhait de l'auteur)
             _L('checking') if e.get("vstate") == "pending"
             else _L('no database knows it | chance of being pristine {v1}').format(v1=_never_seen_pct(e['name']))
             if e.get("vstate") == "unknown"
             else _L('guessed name, not checked yet'),
             "undisc" if e.get("vstate") == "unknown" else "undisc?")
            for e in _boxel_list(filter_stars=False)
        ] if _setting_int(K_BOXEL, 0) else []
        # 1.2.27 (demande de l'auteur) : trous noirs et Wolf-Rayet vus par le jeu en tete,
        # avec Alt+1, Alt+2... (meme liste que trous_noirs.alt_list)
        from . import trous_noirs as _tn
        # 1.2.33 : une seule ligne (confirme d'abord, sinon probable le plus proche)
        _rare = [
            (e["name"], e["dist"],
             _L('already discovered') if e.get("src") == "bases" else  # 1.2.46 : liste Spansh
             (_L('jump {n}').format(n=e["jump"]) if e.get("jump") else _L('targeted')) + " · "
             + (_L('pristine?') if e["status"] == "unknown"
                else _L('already discovered') if e["status"] == "known" else _L('checking...')),
             "known" if e["status"] == "known" else "undisc")
            if e.get("vstate") == "game" else
            # 1.2.29 (demande de l'auteur) : probables (boxels f, g, h a 500 al), apres les confirmes
            (e["name"], e["dist"], _tn.prob_text(e), "prob")
            for e in _tn.rare_head()
        ]
        _rn = {r[0] for r in _rare}
        around = [r for r in around if r[0] not in _rn]
        around = around[:_tn.RARE_POS] + _rare + around[_tn.RARE_POS:]  # 1.2.33 : 2e position
        def _dist_now(e: dict) -> float:
            # resultats de l'analyse precedente : distance recalculee depuis la position
            # actuelle (elle etait mesuree depuis l'ancien systeme)
            xyz = e.get("xyz")
            if S.pos and isinstance(xyz, (list, tuple)) and len(xyz) == 3:
                return math.dist(S.pos, tuple(float(v) for v in xyz))
            return e["dist"]
        bubble = [
            (e["name"], d, _bubble_info(e),
             "undisc" if e.get("undisc") else e.get("kind") or "partial",
             str(e.get("star") or ""))  # 1.2.27 : type d'etoile (trous noirs, Wolf-Rayet)
            for e in _bubble_entries()
            for d in [_dist_now(e)]
            if d <= _radius() + 1  # anciens resultats trop loin de la nouvelle position
        ]
        route = []
        if _route_on() and S.dest:
            plan = _plan_route(_visit_entries(True))
            if plan:
                route = _route_rows(plan)
                jumps = _plan_jumps(plan)
                route_head = (
                    fix(_L('ROUTE > {v1} - {v2:.0f} ly - {jumps} jump(s)').format(v1=plan['dest']['name'], v2=plan['direct'], jumps=jumps))
                )
                route_title = _L('Route > {v1}').format(v1=plan['dest']['name'])
                route_sub = _L('{v1:.0f} ly | {jumps} jumps').format(v1=plan['direct'], jumps=jumps)
        rng = _boxel_radius()
    if not show_main:  # ici, seule la bio du systeme actuel est demandee
        around, bubble, route = [], [], []
    # 0.72.0 (apercu valide par l'auteur) : bulle et boxels fusionnes en un seul bordereau
    # « À découvrir près de toi », trie par chance d'etre vierge, un repere par ligne
    merged = _discover_rows(
        around if _setting_int(K_O_AROUND, 1) else [],
        bubble if _setting_int(K_O_BUBBLE, 1) else [],
        limit, short, detail_max,
    )
    # recherche en cours (aperçu validé par l'auteur, 2026-12-12) : la carte apparait des le saut
    # avec une phrase d'attente, puis « · recherche… » tant que la recherche continue
    searching = scanning = False
    if not sample and show_main and S.current and (
        _setting_int(K_O_AROUND, 1) or _setting_int(K_O_BUBBLE, 1)
    ):
        from .constants import K_AUTO
        scan_state = S.scan.get("state")
        # analyse du systeme actuel pas finie (attente, en cours) : phrase bien visible en
        # 1re ligne ; seules des verifications de noms devines : petit « · recherche… »
        scanning = scan_state == "running" or (
            _setting_int(K_AUTO, 1) and S.scan.get("origin") != S.current
            and S.current not in S.scanned
        )
        searching = scanning or bool(S.verifying)
    if merged or searching:
        reach = max(float(rng), float(_radius()))
        sub = f"{reach:.0f} {_L('ly')}"  # plus de « · chargement… » : il elargissait la carte (auteur)
        # 1.1.44 (demande de l'auteur) : distance deja analysee autour du systeme actuel, « 42/100 al »
        rad = float(_radius()) or 100.0
        prog = 0.0
        if str(S.scan.get("origin") or "").lower() == str(S.current or "").lower():
            if S.scan.get("state") in ("done", "partial"):
                prog = rad
            elif S.scan.get("state") == "running":
                prog = min(float(S.scan.get("reach_ly") or 0.0), rad - 1)
        sub = _L('{prog:.0f}/{rad:.0f} ly').format(prog=prog, rad=rad)
        # apercu valide par l'auteur (2026-12-12) : tant que les systemes inconnus (★, Alt+n) ne
        # sont pas arrives, la 1re ligne est « Alt+1 Chargement… » ; les systemes deja charges
        # (Ctrl+n) s'affichent normalement dessous ; la vraie ligne ★ la remplace ensuite
        guesses_on = bool(_setting_int(K_BOXEL, 0) and _setting_int(K_O_AROUND, 1))
        have_star = any(r[4] and (str(r[4][0]).startswith(_L('★ UNKNOWN')) or r[4][0] in (
            _L('● BLACK HOLE'), _L('✦ WOLF-RAYET'), _L('◇ PROBABLE'))) for r in merged)
        # 2026-12-13 (auteur) : plus de ligne « Chargement… » en plus des systemes (elle agrandissait
        # la carte) ; le « · chargement… » du titre suffit. Carte vide : « Chargement… » seul
        # 2026-12-13 (auteur) : « Chargement… » juste sous le titre tant qu'aucun nom devine (★)
        # n'est affiche et que la recherche tourne ; les autres systemes restent dessous
        rows = merged
        if not merged or (searching and guesses_on and not have_star):
            key = _shortcut_text("around", 1) if short and guesses_on and not have_star else ""
            rows = [(key, _L('Loading…'), "", "", None)] + merged
        from .constants import K_TD_ONLY, TD_DEFAULTS
        if not merged and not searching and _setting_int(K_TD_ONLY, TD_DEFAULTS[K_TD_ONLY]):
            # 1.2.27 : filtre « seulement trous noirs et Wolf-Rayet » et rien de repere
            rows = [("", _L('no black hole or Wolf-Rayet spotted yet'), "", "", None)]
        sections.append({
            "key": "around", "head": _L('TO DISCOVER NEAR YOU ({reach:.0f} ly)').format(reach=reach),
            "title": _L('To discover near you'), "sub": sub,
            "color": _pal("around"), "rows": rows,
            # 1.1.37 (choix de l'auteur) : vert = analyse finie, gris = elle tourne encore
            # 1.1.44 (demande de l'auteur) : gris sous la moitie, orange de la moitie a la fin,
            # vert quand l'analyse a tout couvert (100/100 al)
            "dot_color": SYS_DOT if prog >= rad else (ORANGE if prog >= rad / 2 else STATE_GREY),
        })
    busy = "" if sample else getattr(S, "plot_busy", "")
    if _setting_int(K_O_ROUTE, 1) and busy and show_main:
        # 1.1.28 (demande de l'auteur) : calcul d'itineraire en cours, visible aussi dans le jeu
        sections.append({
            "key": "route", "head": _L('ROUTE > {busy} - plotting').format(busy=busy),
            "title": _L('Route > {busy}').format(busy=busy), "sub": _L('plotting'), "dot_color": STATE_GREY,
            "color": _pal("route"), "rows": [("", _L('Plotting…'), "", "", None)],
            "foot": _jump_key_text(),
            "foot_dot": bool(getattr(S, "autojump_armed", False)),
        })
    elif _setting_int(K_O_ROUTE, 1) and route:
        exam = None
        if not sample:
            from .itineraire import exam_state
            exam = exam_state()
        fuel_red = ""
        if not sample:
            try:
                from .itineraire import card_fuel_alert
                fuel_red = card_fuel_alert()
            except Exception as ex:
                logger.debug("Alerte carburant de l'itineraire impossible", exc_info=ex)
        sections.append({
            # 1.2.15 (demande de l'auteur) : il faut ecoper avant le saut -> ligne rouge sous le
            # titre, gardee en overlay plie ; ne bloque pas le saut auto
            "alert": fuel_red,
            # 1.1.37 (choix de l'auteur) : voyant vert = prochaine etape examinee, gris = pas encore ;
            # « Examen du trajet » au depliage seulement (vide en replie, native._folded)
            "dot_color": (SYS_DOT if exam[0] else STATE_GREY) if exam else None,
            "foot2": (_L('Route check: {v1}/{v2} steps').format(v1=exam[1], v2=exam[2])
                      + (_L(' · in progress') if (S.itin or {}).get("busy") else "")) if exam else "",
            "key": "route", "head": route_head, "title": route_title, "sub": route_sub,
            "color": _pal("route"), "rows": rows_of("route", route),
            "foot": _jump_key_text(),  # raccourci du saut auto tout en bas (0.70.1, l'auteur)
            # 0.73.2 (auteur) : point vert devant quand le saut auto est enclenche
            "foot_dot": bool(getattr(S, "autojump_armed", False)),
        })
    # points d'interet du systeme actuel (0.69.0, demande de l'auteur) : carte « À voir », a droite
    # du bordereau ; repliee, elle ne garde que le meilleur point
    if not sample and _poi_allowed(where):
        try:
            from .interet import rows as _poi_rows
            prow, count = _poi_rows()
            # 1.2.21 (auteur) : 10 points au plus dans l'overlay ; la liste complete est
            # dans le bouton « À voir » de la fenetre EDMC
            POI_MAX = 10
            if len(prow) > POI_MAX:
                more = len(prow) - POI_MAX
                prow = prow[:POI_MAX] + [("", _L('+{n} more: “Worth a look” button in EDMC').format(n=more), "", "", None)]
            if not prow and S.current:
                # 0.72.1 : la carte reste visible meme vide, pour savoir qu'elle marche (auteur)
                prow = [("", _L('nothing notable here'), "", "", None)]
            if prow:
                sections.insert(0, {
                    "key": "poi", "head": _L('WORTH A LOOK ({count})').format(count=count), "title": _L('Worth a look'),
                    "sub": f"{count} point{'s' if count > 1 else ''}" if count else _L('ranked by interest'),
                    "color": _pal("accent"), "rows": prow,
                })
        except Exception as ex:
            logger.debug("Points d'interet impossibles", exc_info=ex)
    elif sample:
        sections.insert(0, {
            "key": "poi", "head": _L('WORTH A LOOK (2)'), "title": _L('Worth a look'), "sub": _L('2 points'),
            "color": _pal("accent"), "rows": [
                ("", "A 3", "1 240 ls", _L('terraformable earth-like · 2.1 M cr'), None),
                ("", _L('Notable stellar phenomenon'), "", "", None)],
        })
    # 1.2.18 (demande de l'auteur) : accords « (s) » et virgules sur tout ce qui s'affiche
    notes = [(fix(n[0]),) + tuple(n[1:2]) + ((
        [(fix(t), c) for t, c in n[2]],) if len(n) > 2 and isinstance(n[2], list) else tuple(n[2:]))
        for n in notes]
    for sec in sections:
        for k in ("head", "title", "sub", "alert", "foot", "foot2"):
            if isinstance(sec.get(k), str):
                sec[k] = fix(sec[k])
        sec["rows"] = [tuple(r[:3]) + (fix(r[3]) if len(r) > 3 else "",) + tuple(r[4:])
                       if len(r) > 3 else r for r in sec.get("rows", [])]
    result = {"notes": notes, "sections": sections}
    S.last_sections = result
    return result


def _star_color(raw: str) -> str:
    """Couleur reelle de l'etoile (« Étoile M » en rouge, G en jaune...), souhait de l'auteur."""
    from .constants import STAR_COLORS
    from .scoring import star_class
    code = star_class(raw)
    return (STAR_COLORS.get(code) or STAR_COLORS.get(code[:1]) or _pal("system")) if code else _pal("system")


def _discover_badge(source: str, kind: str) -> tuple[str, str] | None:
    """Repere d'une ligne de « À découvrir près de toi » (0.72.0, mots pour debutants).

    ★ INCONNU : aucune base ne le connait (nom devine) ; ○ NON DÉCOUVERT : connu des bases,
    personne ne l'a revendique ; ◐ PARTIEL : deja decouvert, il reste des planetes a scanner.
    """
    if source == "guess":
        return (_L('★ UNKNOWN'), _pal("route")) if kind == "undisc" else (_L('★ TO CHECK'), _pal("route"))
    if kind == "undisc":
        return _L('○ UNDISCOVERED'), _pal("undisc")
    if kind == "partial":
        return _L('◐ PARTIAL'), _pal("partial")
    badge = _status_badge(kind)
    if badge and kind in ("bio", "rings"):
        return f"◐ {badge[0]}", badge[1]
    return badge


def _discover_rows(
    around: list[tuple], bubble: list[tuple], limit: int, short: bool, detail_max: int,
) -> list[tuple]:
    """Lignes du bordereau unique : chaque ligne garde SON raccourci (Alt+n pour un nom
    devine, Ctrl+n pour un systeme de la bulle), les numeros restent ceux des listes
    d'origine pour que les raccourcis copient toujours le bon systeme."""
    from .route import _rank_map
    from .constants import K_TD_GUESS, K_TD_ONLY, K_TD_PARTIAL, K_TD_UNDISC, TD_DEFAULTS
    from . import trous_noirs as tn

    def opt(k: str) -> bool:
        return bool(_setting_int(k, TD_DEFAULTS[k]))

    # 1.2.27 (demande de l'auteur) : onglet « À découvrir » (filtres) ; trous noirs et
    # Wolf-Rayet en tete, avec leur propre repere
    only = opt(K_TD_ONLY)
    game = {v["name"]: v for v in tn.discover_rows(9999.0)}
    known_rare = {e["name"]: e["rare"] for e in tn.rare_head() if e.get("status") == "known"}

    def rare_of(name: str, star: str = "") -> str:
        k = game[name]["kind"] if name in game else known_rare.get(name) or tn.rare_kind(star)
        return k if k and tn.enabled(k) else ""

    def rare_badge(k: str, known: bool = False) -> tuple[str, str]:
        # 1.2.46 : une etoile rare deja decouverte garde son repere, en gris
        if known:
            return (_L('● BLACK HOLE'), tn.KNOWN_GREY) if k == "bh" else (_L('✦ WOLF-RAYET'), tn.KNOWN_GREY)
        return (_L('● BLACK HOLE'), "#b09cff") if k == "bh" else (_L('✦ WOLF-RAYET'), "#ffe14d")

    ranks = _rank_map() if bubble else {}
    items: list[tuple[int, int, tuple]] = []
    shown: set[str] = set()
    undisc_rare: set[str] = set()  # 1.2.34 : etoiles rares de la bulle listees non decouvertes
    for i, (name, dist, detail, kind) in enumerate(around[:limit], 1):
        rare = rare_of(name)
        key = _shortcut_text("around", i) if short else ""
        if kind == "prob" and not rare:
            # 1.2.29 : trou noir / Wolf-Rayet probable (lettre de masse), distance approchee
            items.append((-1, len(items), (key, name, f"≈{dist:.0f} {_L('ly')}", detail[:detail_max],
                                            (_L('◇ PROBABLE'), "#c9b8ff"))))
            shown.add(name)
            continue
        if not rare and (only or not opt(K_TD_GUESS)):
            continue
        # 1.2.46 : etoile rare non decouverte -3, deja decouverte -2, probable -1
        known = bool(rare) and kind == "known"
        rank = (-2 if known else -3) if rare else 0 if kind == "undisc" else 4  # verifie inconnu d'abord, a verifier a la fin
        items.append((rank, len(items), (key, name, f"{dist:.0f} {_L('ly')}", detail[:detail_max],
                                          rare_badge(rare, known) if rare else _discover_badge("guess", kind))))
        shown.add(name)
    for row in bubble[:limit]:
        name, dist, detail, kind = row[:4]
        rare = rare_of(name, row[4] if len(row) > 4 else "")
        if not rare and (only or not opt(K_TD_UNDISC if kind == "undisc" else K_TD_PARTIAL)):
            continue
        if rare and not tn.show_status("unknown" if kind == "undisc" else "known", rare):
            continue  # 1.2.46 : non decouvertes / deja decouvertes selon les cases
        # la pertinence (« haute | ... ») ne parle pas a un debutant : le tri la donne deja
        parts = str(detail).split(" | ", 1)
        detail = parts[1] if len(parts) > 1 else detail
        # 0.73.1 : « aucun corps connu » = connu des bases mais jamais revendique -> ○, pas ◐
        # (vu par l'auteur le 2026-12-12 : ces systemes sortaient en partiels)
        m = re.match(r"(?:aucun corps connu\s*:\s*non découvert|no known body\s*:\s*undiscovered)\s*(\S+\s*%)?", detail)
        if m:
            kind = "undisc"
            pct = (m.group(1) or "").strip()
            detail = _L('known to databases, never claimed') + (
                _L(' | chance of being pristine {pct}').format(pct=pct) if pct else "")
        rank = (-3 if kind == "undisc" else -2) if rare else 1 if kind == "undisc" else 3
        if rare and kind == "undisc" and name not in game:
            undisc_rare.add(name)
        n = ranks.get(name)
        key = _shortcut_text("sys", n) if short and n and n <= MAX_SHORTCUT else ""
        items.append((rank, len(items), (key, name, f"{dist:.0f} {_L('ly')}", detail[:detail_max],
                                          rare_badge(rare, kind != "undisc") if rare
                                          else _discover_badge("bubble", kind))))
        shown.add(name)
    for name, v in game.items():
        # vus par le jeu (route tracee, systeme vise) : sans doute vierges, sans raccourci
        if name in shown:
            continue
        known = v["status"] == "known"
        where = _L('jump {n}').format(n=v["jump"]) if v.get("jump") else _L('targeted')
        detail = where + " · " + (_L('probably undiscovered') if v["status"] == "unknown"
                                  else _L('already discovered') if known else _L('checking...'))
        dist = f"{v['dist']:.0f} {_L('ly')}" if v["dist"] is not None else ""
        items.append((-2 if known else -3, len(items),
                      ("", name, dist, detail[:detail_max], rare_badge(v["kind"], known))))
    # 1.2.34 (demande de l'auteur) : son seulement pour une etoile listee non decouverte ; celles
    # vues par le jeu sonnent via trous_noirs.check_sounds (des que les bases disent « inconnu »)
    for _r, _o, row in items:
        if _r == -3 and row[1] in undisc_rare:
            for k in ("bh", "wr"):
                if row[4] == rare_badge(k):
                    tn.announce(row[1], k)  # son une seule fois par etoile
    items.sort(key=lambda t: (t[0], t[1]))
    # 1.2.33 (cas de l'auteur, 3 trous noirs pour 3 resultats) : une seule ligne trou noir /
    # Wolf-Rayet / probable, le reste pour les systemes a decouvrir
    # (demande de l'auteur) une Wolf-Rayet confirmee passe devant un trou noir
    # 1.2.46 : non decouverte (-3), puis deja decouverte (-2), puis probable (-1)
    first_rare = None
    for r in (-3, -2, -1):
        first_rare = next((it for it in items if it[0] == r and it[2][4][0] == rare_badge("wr")[0]),
                          next((it for it in items if it[0] == r), None))
        if first_rare:
            break
    items = [it for it in items if it[0] >= 0 or it is first_rare]
    # 0.73.1 (vu par l'auteur, 3 resultats affiches) : les ★ prenaient toutes les places. On garde
    # d'abord le meilleur de chaque sorte (★, ○, ★ a verifier, ◐), puis on complete dans l'ordre
    picked: list[tuple[int, int, tuple]] = []
    seen_rank: set[int] = set()
    for it in items:
        if it[0] not in seen_rank:
            seen_rank.add(it[0])
            picked.append(it)
    for it in items:
        if len(picked) >= limit:
            break
        if it not in picked:
            picked.append(it)
    picked = sorted(picked[:limit], key=lambda t: (t[0], t[1]))
    # 1.2.33 (choix de l'auteur) : la ligne etoile rare passe en 2e position
    if picked and picked[0][0] < 0:
        head = picked.pop(0)
        picked.insert(min(tn.RARE_POS, len(picked)), head)
    return [row for _r, _o, row in picked]


def _jump_key() -> str:
    try:
        from .constants import K_KEY_TARGET
        from .keys import _extra_text, _keys_human
        return _keys_human(_extra_text(K_KEY_TARGET))
    except Exception:
        return ""


def _paused_text() -> str:
    """1.2.10 : « Saut auto en pause : Ctrl+Maj+J pour reprendre »."""
    key = _jump_key() or f"Ctrl+{_L('Shift')}+J"
    return _L('Auto jump paused: {v1} to resume').format(v1=key)


def _jump_key_text() -> str:
    """« Saut auto : Ctrl+Maj+J » (raccourci « viser la prochaine étape maintenant ») ;
    en pause (1.2.10) : « Saut auto en pause : Ctrl+Maj+J pour reprendre »."""
    key = _jump_key()
    if not key:
        return ""
    if getattr(S, "autojump_paused", False) and not getattr(S, "autojump_armed", False):
        return _paused_text()
    return _L('Auto jump: {v1}').format(v1=key)


def _overlay_lines(sample: bool = False) -> list[tuple]:
    """Lignes pour EDMCOverlay : (texte, couleur, ecart, raccourci, colonnes)."""
    data = _overlay_sections(sample)
    lines: list[tuple] = [(nt[0], nt[1], 3, "", None) for nt in data["notes"]]
    for sec in data["sections"]:
        lines.append((sec["head"], sec["color"], 2, "", "head"))
        for prefix, name, dist, detail, *rest in sec["rows"]:
            badge = rest[0] if rest else None
            text = f"{badge[0]} | {detail}" if badge else detail
            lines.append((name, sec["color"], 1, prefix, (dist, text)))
    return lines


def _shape(ov, sid: str, x: int, y: int, w: int, h: int, color: str, ttl: int, fill: str | None = None) -> None:
    ov.send_raw({
        "id": sid, "shape": "rect", "color": color, "fill": fill or color,
        "x": int(x), "y": int(y), "w": max(1, int(w)), "h": max(1, int(h)), "ttl": int(ttl),
    })


def _char_w(size: str) -> float:
    """Largeur d'un caractere en unites EDMCOverlay (reglable : depend de la police)."""
    base = max(2.0, min(10.0, _setting_int(K_CHARW, 46) / 10.0))
    return base * (1.4 if size == "large" else 1.0)


def _draw(
    lines: list[tuple], x: int, y: int, enabled: bool,
    size: str = "normal", spacing: int = LINE_SPACING, ttl: int = OVERLAY_TTL,
) -> None:
    """Panneau a colonnes : raccourci | nom | distance | detail, une ligne par systeme."""
    ov = _overlay()
    if ov is None:
        return
    if not enabled:
        lines = []
    accent, info = _pal("accent"), _pal("info")
    panel = bool(_setting_int(K_SKIN, 1)) and bool(lines)
    show_bg = panel and bool(_setting_int(K_SKINBG, 1))
    show_title = panel and bool(_setting_int(K_O_TITLE, 1))
    cw = _char_w(size)
    pad = 10 if panel else 0
    try:
        columns = [
            (len(l[3]) if len(l) > 3 else 0, len(l[0]),
             len(l[4][0]) if len(l) > 4 and isinstance(l[4], tuple) else 0)
            for l in lines
        ]
        has_cols = [bool(len(l) > 4 and isinstance(l[4], tuple)) for l in lines]
        any_prefix = any(c[0] for c in columns)
        pw = (max((c[0] for c in columns), default=0) * cw + 8) if any_prefix else 0
        nw = max((c[1] for c, h in zip(columns, has_cols) if h), default=0) * cw + 10
        dw = max((c[2] for c, h in zip(columns, has_cols) if h), default=0) * cw + 8
        left = x + pad
        title_h = (spacing + 8) if show_title else 0
        ypos = y + pad + title_h
        used_msgs: set[str] = set()
        used_shapes: set[str] = set()
        rules: list[tuple[str, int]] = []
        widest = 0.0

        pending: list[tuple[str, str, str, int, int]] = []

        def put(mid: str, text: str, color: str, px: float, py: int) -> None:
            pending.append((mid, text, color, int(px), int(py)))
            used_msgs.add(mid)

        for i, line in enumerate(lines):
            text, color, gap = line[0], line[1], line[2]
            prefix = line[3] if len(line) > 3 else ""
            extra = line[4] if len(line) > 4 else None
            if isinstance(extra, tuple):
                if prefix:
                    put(f"firstfinder_p{i}", prefix, accent, left, ypos)
                nx = left + pw
                put(f"firstfinder_{i}", text, color, nx, ypos)
                dx = nx + nw
                put(f"firstfinder_d{i}", extra[0], info, dx, ypos)
                put(f"firstfinder_i{i}", extra[1], info, dx + dw, ypos)
                widest = max(widest, dx + dw + len(extra[1]) * cw - left)
            else:
                tx = left
                if prefix:
                    put(f"firstfinder_p{i}", prefix, accent, left, ypos)
                    tx = left + len(prefix) * cw + 8
                put(f"firstfinder_{i}", text, color, tx, ypos)
                widest = max(widest, tx - left + len(text) * cw)
                if extra == "head":
                    rules.append((f"firstfinder_r{i}", ypos + spacing + 1))
            ypos += spacing + gap

        if panel:
            width = int(widest + 2 * pad)
            height = ypos - y + pad
            dim = _dim(accent)
            if show_bg:
                _shape(ov, "firstfinder_s0", x, y, width, height, PANEL_BG, ttl)
                used_shapes.add("firstfinder_s0")
            _shape(ov, "firstfinder_s1", x, y, width, 2, accent, ttl)
            _shape(ov, "firstfinder_s2", x, y, 3, height, accent, ttl)
            _shape(ov, "firstfinder_s4", x, y + height, width, 1, dim, ttl)
            used_shapes.update(("firstfinder_s1", "firstfinder_s2", "firstfinder_s4"))
            if show_title:
                put("firstfinder_title", f"FIRSTFINDER  v{VERSION}", accent, left, y + pad // 2)
                _shape(ov, "firstfinder_s3", left, y + pad + title_h - 3, width - 2 * pad, 1, dim, ttl)
                used_shapes.add("firstfinder_s3")
            for rid, ry in rules:
                _shape(ov, rid, left, ry, width - 2 * pad, 1, dim, ttl)
                used_shapes.add(rid)
        for mid, text, color, px, py in pending:  # texte apres les formes : reste visible
            ov.send_message(mid, text, color, px, py, ttl=ttl, size=size)
        for mid in S.msg_ids - used_msgs:  # ligne disparue : effacement immediat
            try:
                ov.send_message(mid, " ", "#000000", 0, 0, ttl=1, size=size)
            except Exception:
                pass
            ov.send_raw({"id": mid})
        for sid in S.shape_ids - used_shapes:
            _shape(ov, sid, 0, 0, 1, 1, "#000000", 1)
        S.msg_ids, S.shape_ids = used_msgs, used_shapes
    except Exception as ex:
        logger.debug("Overlay draw failed", exc_info=ex)


def _never_seen_pct(name: str) -> str:
    """6) nom devine inconnu de toutes les bases : chance de non decouverte (bonus)."""
    from .chances import chance, pct_text
    return pct_text(chance(name, S.pos, never_seen=True))


def _where() -> str | None:
    """Ecran actuel : "ship", "srv", "foot", "gal" (carte galactique), "sys" (carte du
    systeme) ou None (panneaux, services de station, menus, jeu en arriere-plan)."""
    if not S.game_up or S.ctx == "none" or not S.fg_game:
        return None
    # GuiFocus 0 = plein ecran de jeu ; 1-5 = panneaux et services (masque) ; 6/7 = cartes
    gf = S.gui_focus
    if gf == 6:
        return "gal"
    if gf == 7:
        return "sys"
    if gf == 9:
        return None  # FSS : tout l'overlay est masque (souhait de l'auteur, 0.63.1)
    if gf == 10:
        # 1.1.10 (souhait de l'auteur) : mode scan de planete (sondes DSS) : seulement le bordereau
        # du systeme avec la bio (pas de bulle, d'itineraire ni de messages)
        return "saa"
    if gf != 0:
        return None
    return S.ctx if S.ctx in ("foot", "srv") else "ship"


def _main_allowed(where: str | None) -> bool:
    """Bulle, boxels, itineraire et messages (onglet General)."""
    if where is None:
        return False
    legacy = _setting_int(K_OVL_MAPS, 0)
    if where == "gal":
        from .constants import K_GAL_HOLD
        if _setting_int(K_GAL_HOLD, 1):
            return True  # 1.2.7 : visibles seulement touche de depliage tenue (native.tick)
        return bool(_setting_int(K_OVL_GAL, legacy))
    if where == "sys":
        return bool(_setting_int(K_OVL_SYS, legacy))
    if where == "saa":
        return False
    if where == "foot":
        return bool(_setting_int(K_OVL_FOOT, 0))
    if where == "srv":
        return bool(_setting_int(K_OVL_SRV, 0))
    return bool(_setting_int(K_OVL_SHIP, 1))


_BIO_KEYS = {
    "ship": (K_BIO_SHIP, 0), "srv": (K_BIO_SRV, 1), "foot": (K_BIO_FOOT, 1),
    "sys": (K_BIO_SYS, 1), "gal": (K_BIO_GAL, 0), "saa": (K_BIO_SAA, 1),
}


def _bio_allowed(where: str | None) -> bool:
    """Bio du systeme actuel (onglet Bio), independante des cases de l'onglet General."""
    if where is None:
        return False
    if S.in_station and where in ("ship", "foot"):
        return False  # stations et ports : bio ici seulement sur les planetes (souhait de l'auteur)
    key, default = _BIO_KEYS[where]
    return bool(_setting_int(key, default))


def _poi_allowed(where: str | None) -> bool:
    """Carte « À voir » : cockpit du vaisseau et carte du systeme (onglet Points d'intérêt)."""
    from .constants import K_POI, K_POI_SHIP, K_POI_SYSMAP
    if not _setting_int(K_POI, 1):
        return False
    if where is None:
        return True  # hors jeu / apercu : la visibilite est geree ailleurs
    if where == "ship":
        return not S.in_station and bool(_setting_int(K_POI_SHIP, 1))
    if where == "sys":
        return bool(_setting_int(K_POI_SYSMAP, 1))
    return False


def _overlay_allowed() -> bool:
    where = _where()
    return _main_allowed(where) or _bio_allowed(where) or (where is not None and _poi_allowed(where))


def _context_from_status(entry: dict[str, Any]) -> str | None:
    flags, flags2 = entry.get("Flags"), entry.get("Flags2")
    if not isinstance(flags, int):
        return None
    if isinstance(flags2, int) and flags2 & FLAG2_ON_FOOT:
        return "foot"
    if flags & FLAG_SRV:
        return "srv"
    if isinstance(flags2, int) and flags2 & FLAG2_IN_TAXI:
        return "none"
    if flags & (FLAG_MAIN_SHIP | FLAG_FIGHTER):
        return "ship"
    return "none"  # menus, ecran titre, jeu ferme : aucun cockpit


def _queue_draw(
    lines: list[tuple[str, str, int]], x: int | None = None, y: int | None = None,
    size: str | None = None, spacing: int | None = None,
    ttl: int = OVERLAY_TTL, force: bool = False,
) -> None:
    from .native import _native_active
    if S.stop.is_set():
        return
    if _native_active():
        S.native_dirty = True
        if force:
            S.native_force_until = time.time() + ttl
            if S.frame is not None:
                S.frame.after(int(ttl * 1000) + 600, lambda: _queue_draw(_overlay_lines()))
        if S.msg_ids or S.shape_ids:  # nettoie EDMCOverlay une fois
            S.queue.put(("draw", [], 0, 0, False, "normal", LINE_SPACING, 1))
        return
    enabled = True if force else (
        bool(_setting_int(K_OVERLAY, 1)) and _overlay_allowed()
    )
    if size is None:
        size = "large" if _setting_int(K_BIG, 0) else "normal"
    if spacing is None:
        spacing = max(6, min(40, _setting_int(K_LINESP, LINE_SPACING)))
    S.queue.put((
        "draw", list(lines),
        _setting_int(K_X, 1050) if x is None else x,
        _setting_int(K_Y, 300) if y is None else y,
        enabled, size, spacing, ttl,
    ))


def _preview_overlay() -> None:
    from .prefs import _vars
    try:
        x = int(_vars["x"].get())
        y = int(_vars["y"].get())
        spacing = max(6, min(40, int(_vars["linesp"].get())))
        size = "large" if int(_vars["big"].get()) else "normal"
    except (tk.TclError, ValueError, KeyError):
        return
    lines = _overlay_lines(sample=True)
    _queue_draw(
        lines, x=x, y=y, size=size, spacing=spacing, ttl=PREVIEW_TTL, force=True
    )
