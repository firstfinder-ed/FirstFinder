"""Points d'entree EDMC : demarrage, arret, journal, tableau de bord."""
from __future__ import annotations

from .i18n import _L
from typing import Any
import math
import queue
import threading
import time
import tkinter as tk

from config import config
from theme import theme

from .constants import (
    FLAG2_IN_STATION,
    FLAG_DOCKED,
    AUTO_DELAY_MS,
    K_RL_EDSM,
    K_RL_EDSM_MIG,
    K_ALLEGE_MIG,
    K_RL_SPANSH,
    K_RL_EDASTRO,
    K_SCANMAX,
    EVENT,
    HOTKEY_EVENT,
    HOTKEY_POLL_MS,
    K_AUTO,
    K_DEST,
    K_LOOKUPS,
    K_OVL_GAL,
    K_OVL_MAPS,
    K_OVL_SYS,
    LINE_SPACING,
    MAX_RECENT_JUMPS,
    PLUGIN_NAME,
    RECHECK_AFTER,
    TICK_MS,
)
from .core import (
    _migrate_data_dir,
    S,
    _notify,
    _num,
    _radius,
    _route_on,
    _setting_int,
    _setting_str,
    logger,
)
from .net import (
    _new_session,
)
from .store import (
    _load_cands,
    _load_dead,
    _load_known,
    _load_layouts,
    _load_verdicts,
    _record_scan,
    _save_cands,
    _save_dead,
    _save_known,
    _save_verdicts,
)
from .sources import (
    _add_candidate,
    _apply_result,
    _enqueue,
    _lookup,
)
from .scan import (
    _auto_check,
)
from .verify import (
    _verify_worker,
)
from .route import (
    _clear_destination,
    _explore,
    _go_home,
    _request_route_scan,
    _set_destination,
)
from .actions import (
    _check_target_star,
)
from .hotkeys import (
    _bind_keys,
    _on_hotkey,
    _poll_hotkeys,
    _start_hotkeys,
    _stop_hotkeys,
)
from .honk import (
    _cancel_honk,
    _load_my_discoveries,
    _schedule_honk,
)
from .gamestate import (
    _apply_loadout,
    _fg_poll,
    _game_poll,
    _sync_state,
)
from .overlay import (
    _context_from_status,
    _draw,
    _overlay_lines,
    _queue_draw,
)
from .native import (
    BANNER,
    NATIVE,
    _native_poll,
)
from .radar import (
    RADAR,
    SURF,
    _radar_poll,
    radar_journal,
    radar_status,
)
from .display import (
    _on_update,
    _refresh_ui,
)
from .analysis import (
    _LogRing,
)


# ----------------------------------------------------------------- Worker
def _worker() -> None:
    session = _new_session()
    while not S.stop.is_set():
        try:
            item = S.queue.get(timeout=1)
        except queue.Empty:
            continue

        kind = item[0]
        if kind == "quit":
            break
        if kind == "draw":
            _draw(item[1], item[2], item[3], item[4], item[5], item[6], item[7])
            continue
        if kind == "lookup":
            name, with_bodies = item[1], item[2]
            if not _route_on() and name != S.current:
                with S.lock:
                    S.pending.discard(name)
                continue  # ancienne route : plus d'interrogation des bases
            with S.lock:
                address = S.addr.get(name)
            try:
                result = _lookup(session, name, address, with_bodies)
            except Exception as ex:
                logger.debug(f"Lookup failed for {name}", exc_info=ex)
                result = {"sources": {}, "time": time.time(), "has_error": True}
            with S.lock:
                S.cache[name] = result
                S.pending.discard(name)
            _apply_result(name, result)
            _save_cands()
            _notify()

    _draw([], 0, 0, True)


def _tick() -> None:
    if config.shutting_down or S.frame is None:
        return
    _queue_draw(_overlay_lines())
    S.frame.after(TICK_MS, _tick)


# ----------------------------------------------------------------- Hooks EDMC
def plugin_start3(plugin_dir: str) -> str:
    S.stop.clear()
    _migrate_data_dir()
    SURF.load()
    from .itineraire import load_active, load_ship
    load_ship()
    load_active()
    from . import chances
    chances.load()  # taux de vrais non decouverts, d'apres tous les journaux du jeu
    _load_cands()
    _load_verdicts()
    _load_dead()
    _load_known()
    _load_my_discoveries()
    _load_layouts()
    if not config.get_int(K_RL_EDSM_MIG, 0):
        # ancien defaut (40/min) trop rapide pour EDSM : ramene a 10 une seule fois
        if config.get_int(K_RL_EDSM, -1) == 40:
            config.set(K_RL_EDSM, 10)
        config.set(K_RL_EDSM_MIG, 1)
    if not config.get_int(K_ALLEGE_MIG, 0):
        # 1.1.33 (audit du 2026-12-15, choix de l'auteur) : menager Spansh et EDAstro. Une seule fois :
        # les valeurs plus hautes sont ramenees aux limites par defaut ; on peut les remonter ensuite.
        for key, cap in ((K_RL_SPANSH, 30), (K_RL_EDASTRO, 20), (K_SCANMAX, 60)):
            if config.get_int(key, -1) > cap:
                logger.info(f"Reglage {key} ramene de {config.get_int(key, -1)} a {cap} (1.1.33)")
                config.set(key, cap)
        config.set(K_ALLEGE_MIG, 1)
    if config.get_int("firstfinder_boxel_hunt", -1) == -1 and config.get_int("firstfinder_autotarget", 0) == 1:
        # 1.1.39 : la recherche de boxels en chaine devient une option experimentale. Qui avait deja
        # le saut auto active la garde (avant, elle marchait sans case a cocher).
        config.set("firstfinder_boxel_hunt", 1)
    if config.get_int(K_OVL_GAL, -1) == -1:  # reprend l'ancienne case unique « cartes »
        legacy = _setting_int(K_OVL_MAPS, 0)
        config.set(K_OVL_GAL, legacy)
        config.set(K_OVL_SYS, legacy)
    if not any(isinstance(h, _LogRing) for h in logger.handlers):
        logger.addHandler(_LogRing())
    from . import reglages
    reglages.seed_defaults()  # 1.1.32 : nouvelle installation = reglages de l'auteur par defaut
    reglages.export_current()  # 1.1.31 : copie des reglages actuels dans donnees/mes_reglages.json
    S.thread = threading.Thread(target=_worker, name=PLUGIN_NAME, daemon=True)
    S.thread.start()
    S.verify_thread = threading.Thread(
        target=_verify_worker, name=f"{PLUGIN_NAME}-verify", daemon=True
    )
    S.verify_thread.start()

    now = time.time()
    with S.lock:
        stale = [
            n for n, c in S.cands.items()
            if now - (c.get("checked") or 0) > RECHECK_AFTER
        ][:25] if _route_on() else []
    for name in stale:
        _enqueue(name, force=True)
    return PLUGIN_NAME


def plugin_stop() -> None:
    try:
        NATIVE.close()
        BANNER.close()
        RADAR.close()
        _draw([], 0, 0, False, "normal", LINE_SPACING, 1)  # efface l'overlay avant de quitter
    except Exception as ex:
        logger.debug("Overlay clear failed", exc_info=ex)
    S.stop.set()
    S.scan["cancel"].set()
    _stop_hotkeys()
    S.queue.put(("quit",))
    if S.thread:
        S.thread.join(timeout=3)
    if S.scan_thread:
        S.scan_thread.join(timeout=2)
    if S.verify_thread:
        S.verify_thread.join(timeout=2)
    S.honk_abort.set()
    _save_cands()
    _save_verdicts()
    _save_dead()
    _save_known()


def plugin_app(parent: tk.Frame) -> tk.Frame:
    frame = tk.Frame(parent)
    S.frame = frame
    from . import veille  # 1.1.35 : pile de tous les fils si la fenetre se fige
    veille.start(frame)
    S.body = tk.Frame(frame)
    S.body.grid(row=0, column=0, sticky=tk.W)

    saved = _setting_str(K_DEST)
    S.dest_var = tk.StringVar(value=saved)
    from .fenetre import build_dest_bar
    from .itineraire import routes_dialog
    dest_bar = build_dest_bar(
        frame, S.dest_var, _set_destination, _clear_destination, _explore, _go_home, routes_dialog,
    )
    dest_bar.grid(row=1, column=0, sticky=tk.W, pady=(4, 0))
    theme.update(dest_bar)
    S.dest_bar = dest_bar
    if not _route_on():
        dest_bar.grid_remove()
    frame.after(2000, _game_poll)
    frame.after(500, _fg_poll)
    frame.after(700, _native_poll)
    frame.after(900, _radar_poll)
    try:
        from . import maj
        frame.after(20000, maj.start)  # 1.2.25 : version plus recente sur GitHub ? (1 fois/jour)
    except Exception as ex:
        logger.debug("Verification des mises a jour non programmee", exc_info=ex)

    frame.bind_all(EVENT, _on_update)
    frame.bind_all(HOTKEY_EVENT, _on_hotkey)
    _bind_keys(frame)
    _start_hotkeys()
    _refresh_ui()
    frame.after(TICK_MS, _tick)
    frame.after(HOTKEY_POLL_MS, _poll_hotkeys)
    if saved.strip() and _route_on():
        if S.itin and S.itin["dest"]["name"].lower() == saved.strip().lower():
            S.dest = {"name": S.itin["dest"]["name"], "xyz": tuple(S.itin["dest"]["xyz"])}
        else:  # itineraire enregistre deja actif : pas de nouveau calcul au demarrage
            _set_destination()
    return frame


_POI_EVENTS = {
    "FSSSignalDiscovered", "SupercruiseDestinationDrop", "USSDrop", "ApproachBody", "Touchdown",
    "SupercruiseExit", "SAAScanComplete", "Scan", "FSSBodySignals", "SAASignalsFound",
    "LeaveBody",  # 1.2.20 : un site incontournable part quand on quitte sa planete
}


def _poi_reset(quiet: bool, address: Any = None) -> None:
    """Systeme actuel (re)defini : points d'interet repartis de zero, relus dans le journal.
    quiet : relance d'EDMC / chargement de partie, pas de son pour ce qui etait deja la."""
    try:
        from . import interet
        if not isinstance(address, int):
            address = S.addr.get(S.current) if S.current else None
        interet.reset(S.current, address, quiet)
        from . import trous_noirs
        trous_noirs.on_arrival(S.current)  # 1.2.24 : ce trou noir est atteint
    except Exception as ex:
        logger.debug("Points d'interet : remise a zero impossible", exc_info=ex)


def _set_current(name: str, address: int | None = None) -> None:
    if not name:
        return
    if name != S.current:
        S.current = name
        S.visited.add(name)
        if S.pos:
            S.visited_pos[name] = S.pos
        S.body_count = None
        S.arrival_class = ""
        if S.target == name:
            S.target = ""
        with S.lock:
            removed = S.cands.pop(name, None)
        if removed:
            _save_cands()
        if S.frame is not None and _setting_int(K_AUTO, 1):
            S.frame.after(AUTO_DELAY_MS, lambda n=name: _auto_check(n))
        _request_route_scan()
        from .filters import _start_here_bio
        _start_here_bio(name, address)
    _enqueue(name, address, force=True, bodies=True)


def dashboard_entry(cmdr: str, is_beta: bool, entry: dict[str, Any]) -> None:
    flags = entry.get("Flags")
    if isinstance(flags, int) and not isinstance(flags, bool):
        S.status_flags = flags
    ctx = _context_from_status(entry)
    f2 = entry.get("Flags2")
    if isinstance(flags, int):
        # cible du jeu (Status.json Destination, absente sans cible) : comparee au prochain systeme
        dest = entry.get("Destination")
        tgt = str(dest.get("Name") or "") if isinstance(dest, dict) else ""
        tgt = tgt or None
        if tgt != S.game_target:
            S.game_target = tgt
            S.native_dirty = True
        body = str(entry.get("BodyName") or "")
        if body != S.status_body:
            S.status_body = body
            S.native_dirty = True
    if isinstance(flags, int):
        st = bool(flags & FLAG_DOCKED) or (isinstance(f2, int) and bool(f2 & FLAG2_IN_STATION))
        if st != S.in_station:
            S.in_station = st
            S.native_dirty = True
    radar_status(entry)
    fg = entry.get("FireGroup")
    if isinstance(fg, int) and not isinstance(fg, bool):
        S.fire_group = fg  # 1.1.15 : groupe de tir du detecteur
    gf = entry.get("GuiFocus")
    changed = False
    if isinstance(gf, int) and not isinstance(gf, bool) and gf != S.gui_focus:
        S.gui_focus = gf
        changed = True
    if ctx is not None and ctx != S.ctx:
        S.ctx = ctx
        changed = True
    if changed:
        S.native_dirty = True
        _queue_draw(_overlay_lines())  # masque ou reaffiche tout de suite
        try:
            from . import spectre
            spectre.on_focus(S.gui_focus)  # FSS ouvert : lecture du spectre
        except Exception as ex:
            logger.debug("Spectre FSS impossible", exc_info=ex)
    fuel = entry.get("Fuel")
    if not isinstance(fuel, dict):
        return
    main = _num(fuel.get("FuelMain"))
    if main is None:
        return
    old = S.fuel_level
    now = time.time()
    S.fuel_level = main
    if old is None:
        # premier carburant connu (demarrage d'EDMC) : etape suivante a portee ?
        try:
            from . import itineraire
            itineraire.check_reach()
        except Exception as ex:
            logger.debug("Verification de portee au demarrage ratee", exc_info=ex)
    if old is None or abs(old - main) >= 0.5 or now - S.fuel_ts > 10:
        S.fuel_ts = now
        S.native_dirty = True  # alerte carburant de l'overlay
        _refresh_ui()


def _switch_on_known(name: str) -> None:
    """Etoile d'arrivee deja decouverte alors que le plugin proposait ce systeme comme non
    decouvert : on le dit et on copie tout de suite le candidat suivant (0.42.0)."""
    from .constants import K_SWITCH
    if not _setting_int(K_SWITCH, 1):
        return
    it = S.itin
    in_route = bool(it) and any(
        j["name"] == name and j.get("kind") in ("undisc", "undisc?") for j in it["jumps"]
    )
    if not in_route and name != S.last_copied and name not in S.proposed:
        return
    if in_route:
        nxt = ""
        idx = it.get("index", 0)
        if idx + 1 < len(it["jumps"]):
            nxt = it["jumps"][idx + 1]["name"]
        S.toast = (_L('{name} was already discovered. Next copied: {nxt}').format(name=name, nxt=nxt) if nxt
                   else _L('{name} was already discovered').format(name=name), time.time() + 10)
        return
    from .actions import _clip
    from .route import _visit_list
    for cand, _dist in _visit_list():
        if cand != name and cand not in S.visited and cand not in S.dead:
            if _clip(cand):
                S.toast = (_L('{name} was already discovered. Next copied: {cand}').format(name=name, cand=cand), time.time() + 10)
            return
    S.toast = (_L('{name} was already discovered (run the bubble again here)').format(name=name), time.time() + 10)


def journal_entry(
    cmdr: str, is_beta: bool, system: str, station: str,
    entry: dict[str, Any], state: dict[str, Any],
) -> str | None:
    pos = entry.get("StarPos") or state.get("StarPos")
    if pos and len(pos) == 3:
        S.pos = (float(pos[0]), float(pos[1]), float(pos[2]))

    _sync_state(state)
    from . import itineraire
    itineraire.apply_state(state)
    event = entry.get("event")
    if event not in ("FSDJump", "Location", "CarrierJump"):
        try:
            itineraire.catch_up()  # EDMC relance en cours de route : rattrape l'etape
            itineraire.replot_after_restart()  # puis recalcule l'itineraire (souhait de l'auteur)
        except Exception as ex:
            logger.debug("Rattrapage de l'itineraire rate", exc_info=ex)
    try:
        S.events.append((
            time.strftime("%H:%M:%S"), str(event),
            ", ".join(
                f"{k}={entry[k]}" for k in ("StarSystem", "Name", "StarClass", "MusicTrack", "Body")
                if k in entry
            )[:120],
        ))
    except Exception as ex:
        logger.debug("Event ring failed", exc_info=ex)

    if event == "Shutdown" or (
        event == "Music" and str(entry.get("MusicTrack")) == "MainMenu"
    ):
        S.ctx = "none"  # retour au menu / fermeture du jeu : overlay masque
        _queue_draw(_overlay_lines())

    if event in ("Scan", "FSSBodySignals"):
        try:
            from . import sons
            sons.on_event(entry)  # petits sons : bio au FSS, monde important (0.62.0)
        except Exception as ex:
            logger.debug("Son de decouverte rate", exc_info=ex)

    if event in _POI_EVENTS:
        try:
            from . import interet
            interet.on_event(entry)  # points d'interet du systeme actuel (0.69.0)
        except Exception as ex:
            logger.debug("Points d'interet (journal) impossibles", exc_info=ex)

    if event in ("Scan", "FSSBodySignals", "SAASignalsFound", "FSSDiscoveryScan"):
        try:
            from .filters import _here_live
            if _here_live(entry):  # estimation bio meme sans Spansh (systeme non decouvert)
                S.native_dirty = True
        except Exception as ex:
            logger.debug("Bio du systeme actuel (journal) impossible", exc_info=ex)

    # 1.1.40 (choix de l'auteur) : contact avec un autre joueur, pour refuser la fermeture d'urgence en
    # combat contre un joueur (« combat logging », sanctionne par Frontier). Oublie au saut suivant.
    if event in ("Interdicted", "EscapeInterdiction", "Interdiction") and entry.get("IsPlayer"):
        S.player_contact = time.time()
    elif event == "ShipTargeted" and str(entry.get("PilotName") or "").startswith("$cmdr_decorate"):
        S.player_contact = time.time()
    elif event == "PVPKill":
        S.player_contact = time.time()
    elif event in ("FSDJump", "LoadGame", "Died"):
        S.player_contact = 0.0
    if event in ("FSDJump", "CarrierJump", "Died"):
        # 1.2.75 (cas de l'auteur, 23/12 06:03 : retour dans Chraufue EC-D d12-38, surcharge de
        # 05:58) : le saut consomme la surcharge. Avant, S.boosted_in gardait ce systeme et, a
        # chaque retour, le saut auto visait sans attendre la nouvelle surcharge.
        S.boosted_in = ""
    if event == "Loadout":
        _apply_loadout(entry)
        itineraire.apply_loadout(entry)
    elif event == "Cargo" and entry.get("Vessel", "Ship") == "Ship":
        count = _num(entry.get("Count"))
        if count is not None:
            S.cargo = count
    elif event == "JetConeBoost":
        # 1.1.9 : FSD surcharge dans le cone d'une etoile a neutrons : le saut auto peut viser
        S.boosted_in = S.current
        S.boosted_at = time.time()  # 1.2.15 : pause avant le ciblage (demande de l'auteur)
        if S.boost_wait == S.current:
            logger.info(f"FSD surcharge dans {S.current} (x{entry.get('BoostValue')}) : saut auto libere")
        try:
            from . import spectre
            spectre.on_boost()  # 1.2.16 : FSS auto sur etoile a neutrons, ~3 s apres la surcharge
        except Exception as ex:
            logger.debug("FSS auto apres surcharge rate", exc_info=ex)
        try:
            itineraire.on_boost()  # 1.1.36 : trajet sans neutrons -> 1er saut x4 recalcule
        except Exception as ex:
            logger.debug("Nouveau calcul apres surcharge rate", exc_info=ex)
    elif event == "FuelScoop":
        total = _num(entry.get("Total"))
        if total is not None:
            S.fuel_level = total
            try:
                itineraire.check_reach()  # plein fait : le vaisseau est plus lourd
            except Exception as ex:
                logger.debug("Verification de portee ratee", exc_info=ex)
    elif event == "ReservoirReplenished":
        main = _num(entry.get("FuelMain"))
        if main is not None:
            S.fuel_level = main
    elif event in ("FSDJump", "Location", "CarrierJump"):
        from . import spectre
        if (entry.get("StarSystem") or system) != S.current:
            spectre.reset()  # systeme quitte : capture du spectre effacee
        if event == "FSDJump":
            level = _num(entry.get("FuelLevel"))
            used = _num(entry.get("FuelUsed"))
            dist = _num(entry.get("JumpDist"))
            if level is not None:
                S.fuel_level = level
            if used is not None and dist is not None:
                S.jumps.append((dist, used, int(entry.get("BoostUsed") or 0)))
                del S.jumps[:-MAX_RECENT_JUMPS]
        _set_current(entry.get("StarSystem") or system, entry.get("SystemAddress"))
        _poi_reset(event == "Location", entry.get("SystemAddress"))
        if event != "Location":
            from . import clip
            clip.clear_if(S.current)  # 0.68.3 : nom du systeme atteint retire du presse-papiers
        itineraire.on_system(S.current)
        if event != "FSDJump" and S.frame is not None and _setting_int(K_AUTO, 1):
            # 1.1.48 : apparition dans un systeme (connexion au jeu, porte-vaisseaux) : la bulle
            # se lance aussi, meme si EDMC connaissait deja ce systeme (delai anti-doublon garde)
            S.frame.after(AUTO_DELAY_MS, lambda n=S.current: _auto_check(n))
        if event == "FSDJump":
            _schedule_honk()
    elif event == "StartJump":
        _cancel_honk()
        from . import autotarget
        autotarget.cancel()
        if entry.get("JumpType") == "Hyperspace" and entry.get("StarSystem"):
            S.jump_star = (str(entry["StarSystem"]), str(entry.get("StarClass") or ""))  # 1.2.16
            from .scan import preload
            preload(str(entry["StarSystem"]))  # 1.1.4 : bulle de l'arrivee pendant le saut
    elif event == "Docked":
        try:
            from .vente import on_docked
            on_docked(entry)  # 1.2.0 : station en construction / sans vente retenue
        except Exception as ex:
            logger.debug("Station non retenue", exc_info=ex)
    elif event == "Fileheader":
        from . import noms
        noms.apprendre(entry)  # 1.1.14 : langue du jeu, pour les noms des bios
    elif event == "LoadGame":
        S.loaded_at = time.time()
    elif event == "StartUp":
        _set_current(system, state.get("SystemAddress"))
        _poi_reset(True, state.get("SystemAddress"))
        try:
            itineraire.catch_up()
            itineraire.replot_after_restart()
        except Exception as ex:
            logger.debug("Rattrapage de l'itineraire rate", exc_info=ex)
    elif event == "Scan":
        star = entry.get("StarType")
        arrival = _num(entry.get("DistanceFromArrivalLS"))
        if star and arrival == 0.0:
            S.arrival_class = str(star)
            if "WasDiscovered" in entry and S.current:
                # reponse du jeu pour l'etoile d'arrivee : statut du systeme et bandeau
                S.arrival_disc[S.current] = bool(entry.get("WasDiscovered"))
                if not entry.get("WasDiscovered") and S.current not in S.banner_done:
                    S.banner_done.add(S.current)
                    S.banner = (_L('★  UNDISCOVERED SYSTEM  ★'), S.current, time.time() + 4.0)
                S.native_dirty = True
            if "WasDiscovered" in entry and S.current and S.pos:
                # 3) apprentissage : la reponse du jeu pour ce systeme
                from . import chances
                known = bool(entry.get("WasDiscovered"))
                chances.record(S.current, S.pos, known)
                if known:
                    _switch_on_known(S.current)  # 4) bascule au candidat suivant
        if entry.get("PlanetClass"):
            from . import spectre
            spectre.on_scan(entry)  # confirme ou corrige les types lus sur le spectre
        if "WasDiscovered" in entry and (star or entry.get("PlanetClass")):
            # etoiles et planetes seulement : le total du FSS ne compte pas les ceintures
            _record_scan(
                entry.get("StarSystem") or system,
                entry.get("BodyID"),
                bool(entry.get("WasDiscovered")),
            )
        elif not star:
            return None
    elif event == "NavRoute":
        route = [s for s in entry.get("Route", []) if s.get("StarSystem")]
        limit = max(10, min(300, _setting_int(K_LOOKUPS, 80)))
        radius = _radius()
        for item in route[:limit]:
            star_pos = item.get("StarPos")
            if (
                S.pos and isinstance(star_pos, (list, tuple)) and len(star_pos) == 3
                and math.dist(S.pos, star_pos) > radius
            ):
                continue
            _add_candidate(item["StarSystem"], item.get("SystemAddress"), star_pos)
        if route:
            _check_target_star(route[-1]["StarSystem"], str(route[-1].get("StarClass") or ""))
        if route:
            from . import autotarget
            autotarget.confirm(str(route[-1]["StarSystem"]))  # verification du ciblage auto
        from .scan import note_route
        note_route(route)  # 1.1.4 : positions pour le prechargement de la bulle
        try:
            itineraire.check_game_route(route)  # 1.2.13 : carburant sur la route tracee par le jeu
        except Exception as ex:
            logger.debug("Controle carburant de la route du jeu impossible", exc_info=ex)
        itineraire.from_game_route(route)  # route de la carte galactique : trajet de base
        try:
            from . import trous_noirs
            trous_noirs.on_navroute(route)  # 1.2.24 : trous noirs sur la route du jeu
        except Exception as ex:
            logger.debug("Trous noirs de la route illisibles", exc_info=ex)
    elif event == "NavRouteClear":
        from . import autotarget
        autotarget.route_cleared()  # 1.2.14 : route effacee (validation d'une destination deja tracee)
    elif event == "FSDTarget":
        S.target = entry.get("Name", "")
        from . import autotarget
        autotarget.confirm(S.target)
        _add_candidate(S.target, entry.get("SystemAddress"))
        _check_target_star(S.target, str(entry.get("StarClass") or ""))
        try:
            from . import trous_noirs
            trous_noirs.on_target(entry)  # 1.2.24 : trou noir vise dans la carte galactique
        except Exception as ex:
            logger.debug("Trou noir vise illisible", exc_info=ex)
        if S.target:
            from .scan import preload
            preload(S.target)  # 1.1.4 : bulle de la prochaine etape prechargee
    elif event in ("SAAScanComplete", "SAASignalsFound", "ScanOrganic"):
        from . import noms
        noms.apprendre(entry)  # 1.1.14 : retient les noms des bios donnes par le jeu
        if event == "SAAScanComplete" and entry.get("BodyName"):
            S.my_mapped.add(str(entry["BodyName"]))
        radar_journal(entry)  # d'abord : le compteur de prelevements sert a la ligne bio
        from .filters import _here_journal_event
        _here_journal_event(entry)
    elif event in ("FSSSignalDiscovered", "ApproachBody", "Touchdown", "SupercruiseExit",
                   "SupercruiseDestinationDrop", "USSDrop"):
        pass  # points d'interet deja mis a jour plus haut : rafraichir l'affichage
    elif event == "FSSBodySignals":
        pass  # deja pris en compte plus haut (bio du systeme actuel) : rafraichir l'affichage
    elif event == "FSSDiscoveryScan":
        S.body_count = entry.get("BodyCount")
        S.honk_progress = entry.get("Progress")
        S.honk_system = S.current  # fait (par toi ou par le plugin) : une seule fois par systeme
        S.my_discovered.add(S.current)
        S.honk_done = S.current
        S.honk_abort.set()
        if S.gui_focus == 0:
            # 1.1.15 : detecteur lance depuis le cockpit (par toi ou par le plugin) : ce groupe
            # de tir est le bon pour ce vaisseau
            from .honk import remember_group
            remember_group()
        from . import spectre
        spectre.on_honk()  # klaxon depuis le FSS : les pics viennent d'apparaitre
    else:
        return None

    _refresh_ui()
    return None
