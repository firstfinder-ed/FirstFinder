"""Detecteur de decouverte automatique (une fois par systeme)."""
from __future__ import annotations

from .i18n import _L
import json
import os
import sys
import threading
import time
from pathlib import Path

from config import config

from .constants import (
    FLAG_ANALYSIS,
    FLAG_SUPERCRUISE,
    K_HONK,
    K_HONKDELAY,
    K_HONKHOLD,
    K_HONKKEY,
    MOD_ALT,
    MOD_CONTROL,
    MOD_SHIFT,
    PLUGIN_NAME,
    SC_ALT,
    SC_CTRL,
    SC_SHIFT,
)
from .core import (
    S,
    _data_dir,
    _notify,
    _set_message,
    _setting_int,
    _setting_str,
    logger,
)
from .keys import (
    _parse_combo,
)
from .inputsim import (
    _scan_key,
    _wait_modifiers_released,
)


# Touches "etendues" : Inser, Suppr, Debut, Fin, PgUp, PgDn, fleches, / du pave, Ctrl/Alt droits
_EXTENDED_VK = frozenset({
    0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27, 0x28, 0x2D, 0x2E, 0x6F, 0xA3, 0xA5,
})


# ----------------------------------------------------------------- Systemes deja decouverts
# Avant la mise a jour 3.3 (11/12/2018), le detecteur ne laissait pas d'evenement
# FSSDiscoveryScan : on compte alors chaque visite (FSDJump) comme une decouverte.
_FSS_SINCE = "2018-12-11"


def _journal_dir() -> Path | None:
    folder = (config.get_str("journaldir") or "").strip() if hasattr(config, "get_str") else ""
    if not folder:
        folder = str(getattr(config, "default_journal_dir", "") or "")
    if not folder:
        folder = os.path.join(
            os.path.expanduser("~"), "Saved Games", "Frontier Developments", "Elite Dangerous"
        )
    path = Path(folder)
    return path if path.is_dir() else None


def _read_my_discoveries(folder: Path, mapped: set[str] | None = None) -> set[str]:
    """Systemes ou le joueur a deja lance le detecteur (ou fini le FSS), d'apres
    tous les journaux du jeu ; avant 3.3, chaque systeme visite."""
    found: set[str] = set()
    for path in sorted(folder.glob("Journal.*.log")):
        current = ""  # anciens journaux : SystemName absent de FSSDiscoveryScan
        try:
            with open(path, encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    if (
                        '"FSSDiscoveryScan"' not in line and '"FSSAllBodiesFound"' not in line
                        and '"FSDJump"' not in line and '"Location"' not in line
                        and '"CarrierJump"' not in line and '"SAAScanComplete"' not in line
                    ):
                        continue
                    try:
                        entry = json.loads(line)
                    except ValueError:
                        continue
                    event = entry.get("event")
                    if event in ("FSDJump", "Location", "CarrierJump"):
                        current = str(entry.get("StarSystem") or "")
                        if event != "FSDJump" or str(entry.get("timestamp", "")) >= _FSS_SINCE:
                            continue
                        name = current
                    elif event in ("FSSDiscoveryScan", "FSSAllBodiesFound"):
                        name = entry.get("SystemName") or current
                    elif event == "SAAScanComplete":
                        if mapped is not None and entry.get("BodyName"):
                            mapped.add(str(entry["BodyName"]))
                        continue
                    else:
                        continue
                    if name:
                        found.add(str(name))
        except OSError as ex:
            logger.debug(f"Journal illisible : {path.name}", exc_info=ex)
    return found


def _load_my_discoveries_worker() -> None:
    try:
        folder = _journal_dir()
        if folder is not None:
            mapped: set[str] = set()
            found = _read_my_discoveries(folder, mapped)
            S.my_discovered |= found
            S.my_mapped |= mapped
            logger.info(
                f"Detecteur : {len(found)} systemes deja decouverts par toi, "
                f"{len(mapped)} corps cartographies (journaux)"
            )
    except Exception as ex:
        logger.debug("Lecture des journaux impossible", exc_info=ex)
    finally:
        S.my_discovered_ready = True
    try:
        from .scan import _purge_data
        _purge_data()
    except Exception as ex:
        logger.debug("Purge des fichiers impossible", exc_info=ex)


def _load_my_discoveries() -> None:
    threading.Thread(
        target=_load_my_discoveries_worker, name=f"{PLUGIN_NAME}-journaux", daemon=True
    ).start()


# ----------------------------------------------------------------- Detecteur de decouverte
def _honk_key() -> tuple[int, int] | None:
    """(modificateurs, VK) de la touche configuree, ou None."""
    value = (_setting_str(K_HONKKEY, "") or "").strip()
    return _parse_combo(value, allow_bare=True) if value else None


def _honk_context_ok() -> tuple[bool, str]:
    """Conditions qui doivent rester vraies pendant toute l'action."""
    if not S.game_up:
        return False, _L('game inactive')
    if not S.fg_game:
        return False, _L('game not in the foreground')
    if S.ctx != "ship":
        return False, _L("not in the ship's cockpit")
    if S.gui_focus != 0:
        return False, _L('a panel or map is open')
    flags = S.status_flags
    if not flags:
        return False, _L('ship state unknown')
    if not flags & FLAG_SUPERCRUISE:
        return False, _L('not in supercruise')
    # Armes non controlees : en supercroisiere elles ne tirent pas, et maintenir la
    # touche du detecteur peut elle-meme lever l'indicateur "armes deployees".
    return True, ""


def _honk_ready(system: str) -> tuple[bool, str]:
    """Faut-il lancer le detecteur dans ce systeme ? (une seule fois par systeme)"""
    if not _setting_int(K_HONK, 0):
        return False, _L('option disabled')
    if _honk_key() is None:
        return False, _L('no key configured')
    if not system or system != S.current:
        return False, _L('system changed')
    if S.honk_system == system:
        return False, _L('already used in this system')
    if system in S.my_discovered:
        return False, _L('system already discovered by you')
    if S.honk_running:
        return False, _L('already running')
    return _honk_context_ok()


def _cancel_honk() -> None:
    """Annule l'action prevue ou en cours (saut lance, arret)."""
    S.honk_gen += 1
    S.honk_pending = ""
    S.honk_abort.set()


def _schedule_honk() -> None:
    """A l'arrivee dans un systeme : prevoit le detecteur apres un court delai."""
    if not _setting_int(K_HONK, 0) or S.frame is None:
        return
    S.honk_gen += 1
    gen, system = S.honk_gen, S.current
    S.honk_pending = system
    delay = max(0, min(30, _setting_int(K_HONKDELAY, 4)))
    S.frame.after(int(delay * 1000), lambda: _honk_attempt(system, gen))


FG_WAIT = 90  # 1.1.17 : secondes ou l'on attend le retour au jeu (autre fenetre active)


def _honk_attempt(system: str, gen: int, waited: float = 0) -> None:
    if gen != S.honk_gen or config.shutting_down:
        return  # annule : nouveau saut ou autre arrivee entre-temps
    ok, reason = _honk_ready(system)
    if not ok and reason in (_L('game not in the foreground'), _L('game inactive')) and waited < FG_WAIT \
            and S.frame is not None:
        # 1.1.17 (retour de l'auteur) : une autre fenetre etait active a l'arrivee ; avant, le
        # detecteur etait abandonne pour ce systeme. On attend le retour au jeu.
        if not waited:
            logger.info(f"Detecteur en attente dans {system} : {reason}")
        S.frame.after(1000, lambda: _honk_attempt(system, gen, waited + 1))
        return
    S.honk_pending = ""  # lance ou non, le ciblage auto n'a plus a l'attendre
    if not ok:
        logger.debug(f"Detecteur non lance : {reason}")
        if reason not in (
            _L('option disabled'), _L('already used in this system'), _L('system changed'),
            _L('system already discovered by you'),
        ):
            _set_message(_L('Discovery scanner not started: {reason}').format(reason=reason))
        return
    S.honk_system = system
    S.honk_running = True
    S.honk_abort.clear()
    hold = max(1, min(10, _setting_int(K_HONKHOLD, 5)))
    _set_message(_L('Discovery scanner: started ({hold} s) in {system}').format(hold=hold, system=system))
    threading.Thread(
        target=_honk_worker, args=(system, gen, hold), name=f"{PLUGIN_NAME}-honk", daemon=True
    ).start()


def _ensure_analysis(user32) -> tuple[bool, str]:
    """1.1.8 (demande de l'auteur) : le HUD doit etre en mode Analyse avant le detecteur, sinon la
    touche tire dans le vide. Si besoin, appuie une fois sur « Mode du HUD »
    (PlayerHUDModeToggle, touche CLAVIER lue dans les .binds) et attend que Status.json le
    confirme. Renvoie (pret, explication)."""
    if S.status_flags & FLAG_ANALYSIS:
        return True, _L('already in Analysis mode')
    from . import binds
    from .inputsim import _scan_key
    found, missing, _used = binds.load(("PlayerHUDModeToggle",))
    if missing:
        return False, _L('no KEYBOARD key for « HUD mode » (combat/analysis) in the game')
    kb = found["PlayerHUDModeToggle"]
    combo = [binds.scan_of(m) for m in kb["mods"]] + [binds.scan_of(kb["key"])]
    for attempt in range(2):
        for sc in combo:
            _scan_key(user32, sc[0], False, 0.03, sc[1])
        for sc in reversed(combo):
            _scan_key(user32, sc[0], True, 0.03, sc[1])
        end = time.time() + 1.5
        while time.time() < end:
            if S.status_flags & FLAG_ANALYSIS:
                logger.info(f"Detecteur : HUD passe en mode Analyse (appui {attempt + 1})")
                return True, _L('switched to Analysis mode')
            if S.honk_abort.is_set() or S.stop.is_set():
                return False, "annule"
            time.sleep(0.05)
    return False, _L('the HUD did not switch to Analysis mode')


# ----------------------------------------------------------------- Groupe de tir (1.1.15)
# Retour de l'auteur (2026-12-14) : apres avoir sonde une planete, le vaisseau etait reste sur le
# groupe de tir du scanner de surface ; la touche du detecteur a ouvert ce scanner. Le plugin
# retient le groupe de tir ou le detecteur a marche (vaisseau par vaisseau) et y revient avant
# d'appuyer, avec les touches « groupe de tir suivant / precedent » du jeu.
_GROUPS_FILE = "detecteur_groupes.json"
_groups: dict[str, int] | None = None


def _ship_key() -> str:
    return str(S.ship_id) if S.ship_id is not None else (S.ship_type or "")


def _load_groups() -> dict[str, int]:
    global _groups
    if _groups is None:
        try:
            raw = json.loads((_data_dir() / _GROUPS_FILE).read_text(encoding="utf-8"))
            _groups = {str(k): int(v) for k, v in raw.items()} if isinstance(raw, dict) else {}
        except (OSError, ValueError, TypeError):
            _groups = {}
    return _groups


def remember_group(bad: bool = False) -> None:
    """Le jeu confirme le detecteur lance depuis le cockpit : retient le groupe de tir.
    bad=True : ce groupe a ouvert le scanner de surface, a eviter tant que le bon est inconnu."""
    key, fg = _ship_key(), S.fire_group
    if not key or fg < 0:
        return
    if bad:
        key += "!mauvais"
    groups = _load_groups()
    if groups.get(key) == fg:
        return
    groups[key] = fg
    if bad:
        logger.info(f"Detecteur : groupe de tir {fg + 1} a eviter pour ce vaisseau")
    else:
        logger.info(f"Detecteur : groupe de tir {fg + 1} retenu pour ce vaisseau ({key})")
    try:
        (_data_dir() / _GROUPS_FILE).write_text(json.dumps(groups, indent=1), encoding="utf-8")
    except OSError as ex:
        logger.debug("Groupe de tir du detecteur non enregistre", exc_info=ex)


def _ensure_group(user32) -> tuple[bool, str]:
    """Remet le groupe de tir du detecteur s'il est connu. Renvoie (pret, explication)."""
    groups = _load_groups()
    want = groups.get(_ship_key())
    if S.fire_group < 0 or S.fire_group == want:
        return True, ""
    if want is None:
        # bon groupe encore inconnu : on quitte seulement celui qui a deja ouvert le scanner
        # de surface (le detecteur est le plus souvent dans le groupe voisin)
        if groups.get(_ship_key() + "!mauvais") != S.fire_group:
            return True, ""
        want = S.fire_group + 1 if S.fire_group == 0 else S.fire_group - 1
    from . import binds
    from .inputsim import _scan_key
    action = "CycleFireGroupNext" if want > S.fire_group else "CycleFireGroupPrevious"
    found, missing, _used = binds.load((action,))
    if missing:
        name = "suivant" if action.endswith("Next") else _L('previous')
        return False, (_L('fire group {v1} active instead of {v2}, and no KEYBOARD key for « Fire group {name} » in the game').format(v1=S.fire_group + 1, v2=want + 1, name=name))
    kb = found[action]
    combo = [binds.scan_of(m) for m in kb["mods"]] + [binds.scan_of(kb["key"])]
    start = S.fire_group
    for _ in range(abs(want - start) + 2):
        before = S.fire_group
        for sc in combo:
            _scan_key(user32, sc[0], False, 0.03, sc[1])
        for sc in reversed(combo):
            _scan_key(user32, sc[0], True, 0.03, sc[1])
        end = time.time() + 1.5
        while time.time() < end and S.fire_group == before:
            if S.honk_abort.is_set() or S.stop.is_set():
                return False, "annule"
            time.sleep(0.05)
        if S.fire_group == want:
            logger.info(f"Detecteur : groupe de tir {start + 1} -> {want + 1}")
            time.sleep(0.2)
            return True, ""
    return False, _L('cannot return to fire group {v1} (still on {v2})').format(v1=want + 1, v2=S.fire_group + 1)


def _honk_worker(system: str, gen: int, hold: float) -> None:
    """Maintient la touche enfoncee ; relache toujours la touche, quoi qu'il arrive."""
    key = _honk_key()
    if key is None or sys.platform != "win32":
        S.honk_running = False
        return
    mods, vk = key
    ext = vk in _EXTENDED_VK
    held: list[int] = []
    user32 = None
    start = time.time()
    reason = _L('maximum duration reached ({hold:.0f} s)').format(hold=hold)
    try:
        import ctypes

        user32 = ctypes.windll.user32
        scan = user32.MapVirtualKeyW(vk, 0)  # MAPVK_VK_TO_VSC
        if not scan:
            return
        mod_scans = [
            sc for flag, sc in ((MOD_CONTROL, SC_CTRL), (MOD_ALT, SC_ALT), (MOD_SHIFT, SC_SHIFT))
            if mods & flag
        ]
        _wait_modifiers_released(user32)
        ready, why = _ensure_analysis(user32)
        if not ready:
            reason = _L('not started: {why}').format(why=why)
            logger.info(f"Detecteur non lance dans {system} : {why}")
            S.honk_msg = _L('Scanner not started: {why}').format(why=why)
            S.honk_system = ""  # pourra etre relance (raccourci) une fois le HUD en Analyse
            _notify()
            return
        ready, why = _ensure_group(user32)
        if not ready:
            reason = _L('not started: {why}').format(why=why)
            logger.info(f"Detecteur non lance dans {system} : {why}")
            S.honk_msg = _L('Scanner not started: {why}').format(why=why)
            S.honk_system = ""
            _notify()
            return
        for sc in mod_scans:
            _scan_key(user32, sc, False, 0.01)
            held.append(sc)
        _scan_key(user32, scan, False, 0.01, ext)
        held.append(scan)
        end = start + hold
        while time.time() < end:
            if S.honk_done == system:
                reason = _L('scan finished, confirmed by the game')
                break
            if (
                S.honk_abort.is_set() or gen != S.honk_gen or S.stop.is_set()
                or config.shutting_down
            ):
                reason = _L('cancelled (new jump or stop)')
                break
            ok, why = _honk_context_ok()
            if not ok:
                reason = _L('interrupted: {why}').format(why=why)
                if S.gui_focus == 10:
                    # 1.1.15 : la touche a ouvert le scanner de surface : mauvais groupe de tir
                    reason = (_L("interrupted: the key opened the surface scanner (fire group {v1}, not the scanner's one)").format(v1=S.fire_group + 1))
                    remember_group(bad=True)
                break
            time.sleep(0.05)
        if S.honk_done != system:
            time.sleep(0.3)  # le journal du jeu arrive parfois juste apres
            if S.honk_done == system:
                reason = _L('scan finished, confirmed by the game')
    except Exception as ex:
        logger.debug("Honk worker failed", exc_info=ex)
        reason = _L('error: {v1}').format(v1=str(ex)[:60])
    finally:
        if user32 is not None:
            for sc in reversed(held):
                try:
                    _scan_key(user32, sc, True, 0.01, ext and sc == held[-1])
                except Exception as ex:
                    logger.debug("Honk key release failed", exc_info=ex)
        S.honk_running = False
    if held:
        if S.honk_done != system and _L('confirmed') not in reason:
            reason += _L(' - no scan confirmed by the game (check the key and the fire group)')
        text = _L('Scanner released after {v1:.1f} s: {reason}').format(v1=time.time() - start, reason=reason)
        logger.info(text)
        if S.honk_done != system:
            # resultat affiche seulement en cas de probleme (souhait de l'auteur : pas de phrase
            # « scan termine » a chaque systeme)
            S.honk_msg = text
            _notify()
