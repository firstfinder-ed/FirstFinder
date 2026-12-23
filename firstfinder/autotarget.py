"""Ciblage automatique : trace dans la carte galactique la route vers la prochaine etape.

A chaque etape de l'itineraire (prochain systeme en mode Spansh, prochaine etoile a neutrons
en autoroute), le plugin ouvre la carte galactique avec TES touches (fichier .binds), cherche
le systeme, trace la route puis referme la carte. Le resultat est verifie par le jeu lui-meme
(NavRoute / FSDTarget / Status.json Destination).

Garde-fous, verifies avant chaque touche : jeu au premier plan, cockpit du vaisseau, aucun
panneau ouvert au depart, pas a quai ni pose, pas en danger ni interdit, FSD au repos, pas de
detecteur de decouverte en cours. Si tu reprends la main (carte fermee, autre fenetre, saut
lance), la sequence s'arrete aussitot. Windows uniquement. Code ecrit pour FirstFinder.
"""
from __future__ import annotations

from .i18n import _L
import math
import sys
import threading
import time
from typing import Any

from config import config

from .constants import (
    FLAG_DOCKED,
    K_AUTOTARGET,
    K_AUTOTARGET_DELAY,
    K_AUTOTARGET_SPEED,
    K_AUTOTARGET_SPEED_VAL,
    K_HONK,
    PLUGIN_NAME,
)
from .core import S, _notify, _setting_int, logger

ACTIONS = ("GalaxyMapOpen", "UI_Up", "UI_Select", "CamYawRight", "CamZoomOut")
_ACTION_FR = {
    "GalaxyMapOpen": _L('Open galaxy map'), "UI_Up": _L('UI: up'),
    "UI_Select": _L('UI: select'), "CamYawRight": _L('Map: rotate right'),
    "CamZoomOut": _L('Map: zoom out'), "UI_Right": _L('UI: right'),
    "UI_Down": _L('UI: down'), "UI_Back": _L('UI: back'),
}
GUI_GALAXY = 6

_FLAG_LANDED = 1 << 1
_FLAG_FSD_CHARGING = 1 << 17
_FLAG_IN_DANGER = 1 << 22
_FLAG_INTERDICTED = 1 << 23
_FLAG_FSD_JUMP = 1 << 30
_BLOCKING = (
    (FLAG_DOCKED, _L('docked')), (_FLAG_LANDED, _L('landed')), (_FLAG_FSD_CHARGING, _L('FSD charging')),
    (_FLAG_FSD_JUMP, _L('jump in progress')), (_FLAG_IN_DANGER, _L('in danger')),
    (_FLAG_INTERDICTED, "interdiction"),
)

_LOCK = threading.Lock()   # une seule sequence a la fois
_GEN = 0                   # incremente a chaque demande ou annulation
_SEEN: dict[str, float] = {}  # systemes confirmes par le jeu (NavRoute, FSDTarget)
_CASE: dict[str, str] = {}  # nom tel que le jeu l'ecrit
_HUNT = -1                 # generation de la recherche de boxels en cours (-1 : aucune)
_LAST_END = 0.0            # 1.1.1 : fin de la derniere sequence (routes du jeu ecrites juste apres)
_REJECTED: dict[str, str] = {}  # recherche de boxels : nom trouve mais etoile refusee -> type
# 1.2.25 : noms tapes par la sequence en cours (et ancienne route du jeu, que le jeu retrace a
# l'ouverture de la carte) ; une autre destination pendant le ciblage = choix du joueur
_OURS: set[str] = set()
_OURS_PREFIX = [""]
# 1.2.25 (demande de l'auteur, 2026-12-19 : « 2-3 s entre le nom et la validation, beaucoup trop
# long ») : attente apprise apres la saisie du nom, au lieu de 3,5 s fixes (1.2.17)
K_SEARCH_WAIT = "firstfinder_autotarget_wait_ms"
SEARCH_WAIT_MIN, SEARCH_WAIT_MAX, SEARCH_WAIT_START = 1000, 3500, 1500


def hunting() -> bool:
    """Recherche de boxels en cours (carte gardee ouverte, noms essayes l'un apres l'autre)."""
    return _HUNT >= 0 and _HUNT == _GEN


class _Abort(Exception):
    pass


# ----------------------------------------------------------------- API
def busy(grace: float = 8.0) -> bool:
    """1.1.1 : une sequence de ciblage tourne (ou vient de finir). Les routes que le jeu ecrit
    alors (NavRoute) viennent du plugin, ou de l'ancienne destination que le jeu retrace a
    l'ouverture de la carte : elles ne doivent pas remplacer l'itineraire en cours."""
    return _LOCK.locked() or time.time() - _LAST_END < grace


def enabled() -> bool:
    return sys.platform == "win32" and bool(_setting_int(K_AUTOTARGET, 0))


def is_ours(dest: str) -> bool:
    """1.2.25 (cas de l'auteur, 2026-12-19 11:22) : route du jeu ecrite pendant un ciblage auto :
    vient-elle du plugin (nom tape, meme secteur, ancienne route retracee) ou du joueur ?"""
    low = (dest or "").lower()
    if not low or low in _OURS:
        return True
    return bool(_OURS_PREFIX[0]) and low.startswith(_OURS_PREFIX[0])


def _search_wait() -> float:
    """1.2.25 : attente (s) entre la saisie du nom et le choix du resultat, apprise."""
    try:
        ms = int(config.get_int(K_SEARCH_WAIT) or SEARCH_WAIT_START)
    except Exception:
        ms = SEARCH_WAIT_START
    return max(SEARCH_WAIT_MIN, min(SEARCH_WAIT_MAX, ms)) / 1000.0


def _learn_wait(ok: bool, used: float) -> None:
    """1.2.25 : cible confirmee -> l'attente baisse de 0,1 s ; rien de confirme au 1er essai ->
    elle monte de 0,7 s (le jeu montrait encore le resultat grise, cas du 2026-12-16)."""
    ms = int(round(used * 1000)) + (-100 if ok else 700)
    ms = max(SEARCH_WAIT_MIN, min(SEARCH_WAIT_MAX, ms))
    try:
        config.set(K_SEARCH_WAIT, ms)
    except Exception as ex:
        logger.debug("Attente de recherche non enregistree", exc_info=ex)
    if not ok:
        logger.info(f"Ciblage auto : attente apres la saisie portee a {ms / 1000:.1f} s")


def cancel() -> None:
    """Saut lance, arret du plugin : la sequence prevue ou en cours s'arrete."""
    global _GEN
    _GEN += 1


BOOST_SETTLE = 3.0  # 1.2.15 : secondes apres JetConeBoost avant d'ouvrir la carte
# 1.2.36 (cas de l'auteur, 2026-12-20 19:13-19:16 : « @ » au milieu des noms tapes) : le nom
# est d'abord COLLE (Ctrl+V, comme Maj+1) ; None = pas encore su, True = le collage marche dans
# la carte, False = le jeu l'ignore (on retape alors lettre par lettre). Appris pendant la session.
_PASTE: list = [None]
# 1.2.49 (cas de l'auteur, 2026-12-21 14:30 : apres chaque relance d'EDMC, chaque probable etait
# colle puis retape, ~21 s par nom) : ce qui est appris sur le collage est garde entre deux relances
PASTE_FILE = "collage.json"
_PASTE_LOADED = [False]
_BOTH_FAILED = [0]  # noms ni colles ni tapes : ils n'existent pas, le collage n'y est pour rien


def _paste_load() -> None:
    if _PASTE_LOADED[0]:
        return
    _PASTE_LOADED[0] = True
    try:
        import json
        from .core import _data_dir
        path = _data_dir() / PASTE_FILE
        if path.exists():
            v = json.loads(path.read_text(encoding="utf-8")).get("paste")
            if v in (True, False) and _PASTE[0] is None:
                _PASTE[0] = v
    except Exception as ex:
        logger.debug("Collage : etat illisible", exc_info=ex)


def _paste_set(value: bool) -> None:
    _PASTE[0] = value
    try:
        import json
        from .core import _data_dir
        (_data_dir() / PASTE_FILE).write_text(json.dumps({"paste": value}), encoding="utf-8")
    except Exception as ex:
        logger.debug("Collage : ecriture impossible", exc_info=ex)
_CLEARED = 0.0  # 1.2.14 : heure du dernier NavRouteClear (route effacee dans le jeu)


def route_cleared() -> None:
    """1.2.14 : le jeu a efface sa route (journal NavRouteClear)."""
    global _CLEARED
    _CLEARED = time.time()


def confirm(name: str) -> None:
    """Le jeu annonce une cible ou une route (journal) : sert de verification."""
    if name:
        _SEEN[name.lower()] = time.time()
        _CASE[name.lower()] = name


def request(
    name: str, xyz=None, delay: float | None = None, patience: float = 60, force: bool = False,
    alts: list[str] | None = None, prefix: str = "", on_done=None, on_fail=None,
    next_alt=None,
) -> None:
    """Prevoit le ciblage de `name` apres un delai (arrivee : le temps de sortir du tunnel).
    force : raccourci « viser maintenant » (meme si le saut auto est decoche ou deja cible).
    alts : noms de secours essayes si le jeu ne trouve pas `name` (grand voyage : noms
    devines) ; prefix : toute cible du jeu qui commence ainsi est acceptee (meme secteur) ;
    on_done(nom) : appele avec le nom vraiment cible ; on_fail(nom) : le jeu n'a trouve
    aucun des noms (pas appele si le ciblage est interrompu ou bloque) ; next_alt(nom) :
    nom inconnu du jeu -> (nouveau nom, position) a essayer SANS refermer la carte, ou None
    (recherche de boxels, 0.67.0)."""
    global _GEN
    if not name or sys.platform != "win32" or not (force or enabled()):
        return
    if force:
        S.boost_wait = ""  # 1.1.9 : « viser maintenant » n'attend pas la surcharge
        try:
            from . import spectre
            spectre.cancel_neutron()  # 1.2.16 : ni le FSS en attente de la surcharge
        except Exception as ex:
            logger.debug("Annulation du FSS en attente ratee", exc_info=ex)
    if not force and S.game_target and S.game_target.lower() == name.lower():
        return  # deja la cible du jeu
    _GEN += 1
    gen = _GEN
    if delay is None:
        delay = max(1, min(30, _setting_int(K_AUTOTARGET_DELAY, 5)))
    threading.Thread(
        target=_worker, args=(name, xyz, gen, float(delay), float(patience), force,
                              list(alts or []), prefix, on_done, on_fail, next_alt),
        name=f"{PLUGIN_NAME}-ciblage",
        daemon=True,
    ).start()


def binds_report() -> str:
    """Texte pour les reglages : touches trouvees ou manquantes."""
    if sys.platform != "win32":
        return _L('Auto-targeting: Windows only.')
    from . import binds
    found, missing, used = binds.load(ACTIONS)
    if not missing:
        extra, _m2, _u2 = binds.load(("UI_Right", "UI_Down"))
        if len(extra) < 2:
            return (_L('Game keys found ({used}): auto-targeting possible. Also bind “UI: right” and “UI: down” on the KEYBOARD to target with the “Target system” icon (more reliable).').format(used=used))
        return _L('Game keys found ({used}): auto-targeting possible.').format(used=used)
    names = ", ".join(_ACTION_FR.get(a, a) for a in missing)
    return (_L('Keys to bind on the KEYBOARD in the game ({used}): {names}.\nWithout them, the next system is only copied (Shift+1 pastes it).').format(used=used, names=names))


# ----------------------------------------------------------------- Etat du jeu
def _blocked(at_start: bool, map_ok: bool = False) -> str:
    """Raison d'attendre ou d'arreter ("" si tout va bien).
    map_ok (1.2.9) : demande du joueur (raccourci) ; la carte galactique qu'il a deja ouverte
    n'empeche pas de commencer (on y cherche directement)."""
    if config.shutting_down or S.stop.is_set():
        return _L('stop')
    if not S.game_up or not S.fg_game:
        return _L('game not in the foreground')
    if S.ctx != "ship":
        return _L("not in the ship's cockpit")
    flags = S.status_flags or 0
    if not flags:
        return _L('ship state unknown')
    for bit, why in _BLOCKING:
        if flags & bit:
            return why
    if at_start:
        if time.time() - (getattr(S, "loaded_at", 0.0) or 0.0) < 20:
            return _L('game loading')
        if S.gui_focus != 0 and not (map_ok and S.gui_focus == GUI_GALAXY):
            return _L('a panel or map is open')
        if S.honk_running:
            return _L('discovery scanner in progress')
        if S.boost_wait and S.boost_wait == S.current and S.boosted_in != S.current:
            return _L('FSD not supercharged yet (scoop the neutron cone)')
        # 1.2.15 (demande de l'auteur) : environ 3 s apres la surcharge du FSD avant d'ouvrir la
        # carte (le vaisseau sort du cone, le jeu a fini d'appliquer le boost)
        if S.boost_wait and S.boost_wait == S.current and S.boosted_in == S.current \
                and time.time() - (getattr(S, "boosted_at", 0.0) or 0.0) < BOOST_SETTLE:
            return _L('FSD supercharged: short pause')
        if getattr(S, "spectre_busy", "") and S.spectre_busy == S.current:
            return _L('reading the FSS spectrum')
        # seulement si le detecteur est vraiment prevu (avant : attendait un detecteur qui ne
        # partirait jamais, jeu pas au premier plan a l'arrivee -> ciblage abandonne)
        if _setting_int(K_HONK, 0) and S.current and S.honk_pending == S.current:
            return _L('discovery scanner planned')
    return ""


def _check(gen: int, focus: int | None = None) -> None:
    if gen != _GEN:
        raise _Abort(_L('cancelled (new jump or new step)'))
    why = _blocked(False)
    if why and S.game_up and not S.fg_game and not config.shutting_down and not S.stop.is_set():
        # 1.2.17 (cas de l'auteur) : une capture d'ecran prend le premier plan un instant ;
        # on attend jusqu'a 2,5 s qu'il revienne (aucune touche n'est envoyee pendant ce temps)
        end = time.time() + 2.5
        while not S.fg_game and time.time() < end:
            if gen != _GEN:
                raise _Abort(_L('cancelled (new jump or new step)'))
            time.sleep(0.05)
        if S.fg_game:
            logger.info("Ciblage auto : jeu revenu au premier plan, on continue")
            time.sleep(0.3)
        why = _blocked(False)
    if why:
        raise _Abort(why)
    if focus is not None and S.gui_focus != focus:
        raise _Abort(_L('galaxy map closed'))


def _wait_focus(gen: int, focus: int, timeout: float) -> None:
    end = time.time() + timeout
    while time.time() < end:
        if gen != _GEN:
            raise _Abort(_L('cancelled'))
        if S.gui_focus == focus:
            return
        time.sleep(0.05)
    raise _Abort(_L('the galaxy map did not open') if focus == GUI_GALAXY
                 else _L('the galaxy map did not close'))


def _sleep(gen: int, seconds: float, focus: int | None = None) -> None:
    end = time.time() + seconds
    while time.time() < end:
        _check(gen, focus)
        time.sleep(0.05)


# ----------------------------------------------------------------- Touches
class _Keys:
    def __init__(self, user32, found: dict[str, dict[str, Any]]):
        from . import binds
        self.user32 = user32
        self.found = found
        self.scan_of = binds.scan_of
        self.down: list[tuple[int, bool]] = []

    def _press(self, sc: tuple[int, bool]) -> None:
        from .inputsim import _scan_key
        _scan_key(self.user32, sc[0], False, 0.01, sc[1])
        self.down.append(sc)

    def _release(self, sc: tuple[int, bool]) -> None:
        from .inputsim import _scan_key
        _scan_key(self.user32, sc[0], True, 0.01, sc[1])
        if sc in self.down:
            self.down.remove(sc)

    def tap(self, action: str, hold: float = 0.08) -> None:
        kb = self.found[action]
        mods = [self.scan_of(m) for m in kb["mods"]]
        key = self.scan_of(kb["key"])
        try:
            for m in mods:
                self._press(m)
            self._press(key)
            time.sleep(hold)
        finally:
            self.release_all()

    def raw(self, keyname: str, hold: float = 0.08) -> None:
        sc = self.scan_of(keyname)
        try:
            self._press(sc)
            time.sleep(hold)
        finally:
            self.release_all()

    def release_all(self) -> None:
        for sc in reversed(list(self.down)):
            try:
                self._release(sc)
            except Exception as ex:
                logger.debug("Relache de touche impossible", exc_info=ex)
        self.down.clear()


# ----------------------------------------------------------------- Sequence
def _toast(text: str, secs: float = 8) -> None:
    S.toast = (text, time.time() + secs)
    _notify()


def _flight_time(xyz) -> float:
    """Le temps que la camera de la carte vole jusqu'au systeme trouve."""
    if not xyz or not S.pos:
        return 4.0
    d = math.dist(S.pos, tuple(xyz))
    return max(3.0, min(8.0, 3.0 + d / 1000.0))


def _confirmed(name: str, prefix: str, started: float) -> str:
    """Nom que le jeu a vraiment cible depuis `started` ("" si rien de valable)."""
    low = name.lower()
    tgt = S.game_target or ""
    if _SEEN.get(low, 0) >= started or tgt.lower() == low:
        return name
    if prefix:
        p = prefix.lower()
        if tgt.lower().startswith(p):
            return tgt
        recent = [(t, n) for n, t in _SEEN.items() if t >= started and n.startswith(p)]
        if recent:
            return _CASE.get(max(recent)[1], max(recent)[1])
    return ""


# 1.2.55 (cas de l'auteur, 2026-12-21 17:18) : une route tardive vers un probable ordinaire (12
# sauts vers Phrae Hypooe DL-Y g0) restait dans le jeu ; viser l'etape suivante par les icones ne
# la remplace pas, et le jeu la retracait a la reouverture de la carte. Tant que ce drapeau est
# leve, l'etape est tracee par l'appui long (nouvelle route), qui remplace la route tardive.
HOLD_FIRST = [False]


def _one_jump(xyz) -> bool:
    """La cible est-elle a portee d'un seul saut (alors on la VISE au lieu de tracer une route) ?"""
    if not xyz or not S.pos or not S.fsd_model:
        return False
    try:
        from .itineraire import full_range
        m = S.fsd_model
        fuel = S.fuel_level if S.fuel_level is not None else m["tank"]
        # 1.2.30 (cas de l'auteur, 2026-12-20 17:16) : la marge de +2 % faisait viser seul un systeme
        # a 82,97 al pour une portee de 82,77 al (8 t de cargaison) : cible prise sans route, et le
        # jeu refusait le saut (« carburant insuffisant »). Marge de securite vers le bas.
        return math.dist(S.pos, tuple(xyz)) <= full_range(m, fuel, S.cargo or 0) * 0.995
    except Exception:
        return False


def _t(seconds: float, floor: float = 0.05, key: str = K_AUTOTARGET_SPEED) -> float:
    """Duree ajustee au reglage de vitesse (100 % = normal, 200 % = deux fois plus vite).
    Deux reglages (souhait de l'auteur, 2026-12-09) : selection du systeme = ouverture, recherche,
    saisie, attente des resultats (K_AUTOTARGET_SPEED : trop vite -> « systeme inconnu »,
    ~400 % au plus) ; touches suivantes = vol de la camera, zoom, icones de validation
    (K_AUTOTARGET_SPEED_VAL, peut aller plus vite)."""
    speed = max(50, min(800, _setting_int(key, 100))) / 100.0
    if speed > 4:
        floor *= 4 / speed  # au-dela de 400 % les minima baissent aussi (800 % : moitie)
    return max(0.03, floor, seconds / speed)


def _wait_confirm(gen: int, name: str, prefix: str, started: float, secs: float,
                  cleared_after: float = 0.0) -> str:
    """Attend que le jeu confirme la cible (FSDTarget / NavRoute / Status), carte ouverte ou non.
    cleared_after (1.2.40) : route du jeu effacee apres ce moment -> l'appui long a touche
    l'ancienne destination, le nom cherche n'a pas ete trouve : inutile d'attendre plus."""
    end = time.time() + secs
    while time.time() < end:
        got = _confirmed(name, prefix, started)
        if got:
            return got
        if cleared_after and _CLEARED >= cleared_after - 0.2:
            return ""
        if gen != _GEN:
            raise _Abort(_L('cancelled'))
        time.sleep(0.1)
    return ""


def _sequence(keys, user32, found, gen: int, name: str, xyz, prefix: str = "",
              stay_open: bool = False, cont: bool = False, back: bool = True,
              player_map: bool = False, slow: int = 0, paste: bool = False) -> str:
    """Une recherche dans la carte galactique : ouvrir, chercher, viser ou tracer, fermer.
    Rend le nom confirme par le jeu ("" sinon).

    Validation (2026-12-09, l'auteur : « selectionne le systeme mais ne valide pas la cible ») :
    - systeme a portee d'un saut : icone « Cibler le systeme » du panneau du systeme
      (UI_Right x2, UI_Down x8, UI_Select, une pause entre les touches), puis appui long ;
    - sinon : appui long sur UI_Select (trace la route), puis les icones en secours.
    Chaque essai attend la confirmation du jeu AVANT de fermer la carte (fermer pendant le
    calcul de la route l'annulait).
    player_map (1.2.9) : le joueur avait deja ouvert la carte lui-meme ; on n'appuie ni sur
    « ouvrir la carte » ni sur Retour au debut, et on la laisse ouverte a la fin.
    slow (1.2.15) : second essai sur un nom non confirme, attentes longues (liste des resultats,
    vol de la camera) sans tenir compte du reglage de vitesse.
    1.2.17 : slow = 0 (1er essai), 1 (essai lent), 2 (essai lent avec saisie Unicode : les
    caracteres eux-memes, quelle que soit la langue du clavier ; cas de l'auteur, Windows passe
    en anglais par Ctrl+Maj -> Maj+2 donnait « @ »)."""
    from .inputsim import _type_text
    started = time.time()

    def step(action: str, hold: float = 0.08, pause: float = 0.25,
             key: str = K_AUTOTARGET_SPEED) -> None:
        keys.tap(action, max(0.05, hold if hold >= 0.15 else _t(hold, key=key)))
        _sleep(gen, _t(pause, 0.06, key), GUI_GALAXY)

    def by_icons() -> str:
        if "UI_Right" not in found or "UI_Down" not in found:
            return ""
        v = K_AUTOTARGET_SPEED_VAL
        step("CamZoomOut", _t(0.2, 0.12, v), 0.3, v)
        step("UI_Right", key=v)
        step("UI_Right", key=v)
        for _ in range(8):
            step("UI_Down", key=v)
        keys.tap("UI_Select")
        return _wait_confirm(gen, name, prefix, started, 3.0)

    def by_hold() -> str:
        v = K_AUTOTARGET_SPEED_VAL
        step("CamZoomOut", _t(0.2, 0.12, v), 0.4, v)
        pressed_at = time.time()
        keys.tap("UI_Select", 1.2)  # appui long : duree fixe (le jeu l'exige)
        # 1.2.40 : en recherche, une route effacee = nom absent (reponse immediate)
        return _wait_confirm(gen, name, prefix, started, hold_wait,
                             cleared_after=pressed_at if stay_open else 0.0)

    # ouvrir la carte galactique ; deja ouverte (recherche de boxels, 0.67.0) : un « retour »
    # pour quitter le panneau du systeme precedent, puis le champ de recherche comme d'habitude
    # 1.2.7 : Retour seulement si le nom precedent a ouvert le panneau d'un systeme (cible prise
    # puis refusee par le filtre) ; apres un nom sans confirmation aucun panneau n'est ouvert et
    # Retour fermait la carte (cas de l'auteur, 2026-12-15 19:08)
    if player_map and not back:
        logger.info("Ciblage auto : carte galactique deja ouverte par le joueur, recherche directe")
    elif S.gui_focus == GUI_GALAXY and "UI_Back" in found and back:
        keys.tap("UI_Back")
        _sleep(gen, _t(0.6, 0.3))
        logger.info(f"Recherche de boxels : carte gardee ouverte, focus apres retour = {S.gui_focus}")
    if cont and S.gui_focus != GUI_GALAXY:
        raise _Abort(_L('galaxy map closed'))  # 1.2.7 : recherche de boxels, pas de reouverture
    if S.gui_focus != GUI_GALAXY:
        keys.tap("GalaxyMapOpen")
        _wait_focus(gen, GUI_GALAXY, 8.0)
        _sleep(gen, _t(1.5, 0.4), GUI_GALAXY)  # chargement de l'interface de la carte
    # champ de recherche : volet de gauche, ligne du haut, saisie
    step("CamYawRight", _t(0.3, 0.15))
    step("UI_Up")
    step("UI_Select", pause=0.4)
    # Ctrl/Alt tenus (touches qui deplient l'overlay) : Ctrl+Alt+0 = AltGr+0 = « @ » en AZERTY
    # (noms avec des arobases vus par l'auteur le 2026-12-10) : on attend qu'ils soient relaches
    from .inputsim import _wait_modifiers_released
    if any(user32.GetAsyncKeyState(vk) & 0x8000 for vk in (0x11, 0x12)):
        _toast(_L('Release Ctrl / Alt: name entry waiting'), 4)
    _wait_modifiers_released(user32, 6.0)
    typed_ok = True
    if paste and _paste_name(user32, name):
        logger.info(f"Ciblage auto : collage de « {name} »")
    else:
        logger.info(f"Ciblage auto : saisie de « {name} »")
        # 1.2.58 : 1er essai et essai Unicode = caracteres Unicode ; essai lent 1 = touches du clavier
        typed_ok = _type_text(user32, name, strict=True, unicode=slow != 1)
    if not typed_ok:
        # 1.2.15 : Ctrl / Alt tenus pendant la saisie (« @ » dans le nom) : arret propre
        logger.info(f"Ciblage auto : saisie de « {name} » arretee, Ctrl ou Alt tenu")
        raise _Abort(_L('Ctrl / Alt held during name entry'))
    # 1.2.15 (cas de l'auteur, Praea Euq, 2026-12-16 07:24-07:36) : le jeu affichait le resultat
    # grise (recherche pas finie) ; selectionne trop tot, rien n'etait vise. Essai lent : 3,5 s
    # 1.2.17 (cas de l'auteur, 2026-12-16 14:35-14:48) : le 1er essai validait encore trop tot
    # (le 2e essai lent reussissait) : le 1er attend aussi la fin de la recherche
    # 1.2.25 : 1er essai = attente apprise (1 a 3,5 s), essais lents = 5 s comme avant
    waited = 5.0 if slow else _search_wait()
    # 1.2.39 (auteur : « tu peux pas reduire le temps ? ») : chasse aux probables plus rapide.
    # Le nom est colle d'un coup (resultat plus vite qu'en tape) et un faux « absent » ne fait
    # sauter le boxel que pour la session : attente des resultats 1,2 s au plus, camera 1,5 s.
    quick = stay_open and not slow and _probable(name)
    if quick:
        waited = min(waited, 1.2)
    _sleep(gen, waited, GUI_GALAXY)  # la liste des resultats arrive
    if "UI_Down" in found:
        keys.tap("UI_Down")
    else:
        keys.raw("Key_DownArrow")
    _sleep(gen, _t(0.3, 0.1), GUI_GALAXY)
    keys.tap("UI_Select")
    # la camera vole jusqu'au systeme
    flight = _t(_flight_time(xyz), 1.0, K_AUTOTARGET_SPEED_VAL)
    _sleep(gen, max(flight, 4.0 if slow else 1.5 if quick else 3.0), GUI_GALAXY)
    tries = (by_icons, by_hold) if _one_jump(xyz) and not HOLD_FIRST[0] else (by_hold, by_icons)
    # 1.2.32 (cas de l'auteur, 2026-12-20 17:20:56) : le calcul d'une longue route (FSD surcharge)
    # a confirme 0,3 s apres les 4 s d'attente : jugee ratee. 6 s pour tracer une route ; la
    # recherche de boxels (noms souvent inexistants) garde 4 s.
    hold_wait = 4.0 if stay_open else 6.0
    if stay_open and _probable(name):
        # 1.2.38 (auteur : « la recherche est tres lente ») : un probable proche (< 500 al) est
        # confirme ~1 s apres l'appui long ; 2,5 s suffisent, gagnees sur chaque nom absent
        hold_wait = 2.5
    if not stay_open and xyz and S.pos:
        # 1.2.59 (cas de l'auteur, 2026-12-21 17:55, Pra Eohm KT-O d7-0 a ~4 800 al) : la route de
        # 50 sauts est arrivee 12 s apres l'appui long ; jugee ratee, l'essai lent a refait un
        # appui long qui l'a EFFACEE. Attente allongee selon la distance (20 s au plus).
        try:
            hold_wait = max(hold_wait, min(20.0, 6.0 + math.dist(S.pos, tuple(xyz)) / 500.0))
        except Exception:
            pass
    if xyz and S.pos and S.fsd_model and not _one_jump(xyz):
        # 1.2.30 : hors de portee d'un saut, les icones VISENT le systeme sans tracer de route :
        # le jeu ne peut pas sauter. Seul l'appui long (route) sert.
        tries = (by_hold,)
    if stay_open:
        # 1.2.7 (cas de l'auteur, Alt+1, 2026-12-15) : recherche de boxels = seulement l'appui long.
        # Avec un nom inconnu du jeu, aucun systeme n'est selectionne : les icones (Droite x2,
        # Bas x8, Valider) partaient dans les panneaux de droite (dont celui du vaisseau) et y
        # cliquaient, puis le nom suivant etait tape dans une carte derangee. L'appui long sans
        # systeme selectionne ne declenche rien.
        tries = (by_hold,)
    got = ""
    retraced = False
    for how in tries:
        if S.gui_focus != GUI_GALAXY:
            break  # la carte s'est fermee d'elle-meme (cible prise)
        pressed = time.time()
        got = how()
        logger.info(f"Ciblage auto : {name}{(' (essai lent, Unicode)' if slow >= 2 else ' (essai lent)') if slow else ''} par {'icones' if how is by_icons else 'appui long'} "
                    f"-> {'confirme' if got else 'pas de confirmation'}")
        erased = bool(got) and how is by_hold and not stay_open and _CLEARED >= pressed - 0.2
        if erased:
            # 1.2.59 : confirmation venue d'une route arrivee juste AVANT cet appui, que l'appui a
            # effacee (NavRouteClear) : ce n'est pas une reussite, la route est retracee
            logger.info(f"Ciblage auto : {name} confirme puis route effacee par l'appui long")
            got = ""
        if not got and not retraced and _CLEARED >= pressed - 0.2 and S.gui_focus == GUI_GALAXY:
            # 1.2.14 (cas de l'auteur, 07:08 UTC) : le systeme etait deja la destination de la
            # route du jeu, la validation l'a effacee (NavRouteClear) : un seul appui long de plus
            # la retrace
            retraced = True
            logger.info(f"Ciblage auto : route vers {name} effacee par la validation, nouvel appui long")
            re_at = time.time()
            keys.tap("UI_Select", 1.2)
            # 1.2.40 : en recherche, ce 2e appui sert seulement a remettre la route du joueur
            # 1.2.59 : confirmation comptee apres ce nouvel appui seulement
            got = _wait_confirm(gen, name, prefix, re_at if erased else started,
                                1.0 if stay_open else hold_wait)
            logger.info(f"Ciblage auto : {name} retracee -> {'confirme' if got else 'pas de confirmation'}")
        if got:
            if how is by_hold and not stay_open and HOLD_FIRST[0]:
                HOLD_FIRST[0] = False
                logger.info(f"Ciblage auto : route tardive remplacee par la route vers {name}")
            break
    if not got:
        got = _confirmed(name, prefix, started)
    if not slow and not stay_open:
        _learn_wait(bool(got), waited)
    if stay_open and got:
        # 0.68.0 : le jeu donne l'etoile du systeme vise (FSDTarget) ; refusee par le filtre ->
        # carte gardee ouverte et boxel suivant
        from .scoring import star_class_ok
        def seen() -> str:
            low = got.lower()
            return S.star_seen.get(got) or next(
                (v for k, v in list(S.star_seen.items()) if k.lower() == low), "")

        end = time.time() + 1.5
        cls = seen()
        while not cls and time.time() < end:
            time.sleep(0.1)
            cls = seen()
        if cls and _probable(got) and not _rare(cls):
            # 1.2.38 : chasse aux trous noirs / Wolf-Rayet : une etoile ordinaire est refusee et
            # la chasse continue (avant : la route restait tracee vers une etoile B ou K)
            logger.info(f"Chasse aux etoiles rares : {got} etoile {cls}, pas rare")
            _REJECTED[got] = cls
            got = ""
        elif cls and not star_class_ok(cls):
            logger.info(f"Recherche de boxels : {got} etoile {cls} refusee par le filtre")
            _REJECTED[got] = cls
            got = ""
    if stay_open and not got:
        return ""  # carte laissee ouverte : le nom suivant y sera cherche
    # refermer la carte si elle est encore ouverte (pas celle que le joueur a ouverte, 1.2.9)
    if S.gui_focus == GUI_GALAXY and not player_map:
        keys.tap("GalaxyMapOpen")
        _wait_focus(gen, 0, 6.0)
    return got or _wait_confirm(gen, name, prefix, started, 2.0)


def _paste_name(user32, name: str) -> bool:
    """1.2.36 : nom copie (hors historique Win+V) puis Ctrl+V dans le champ de recherche : une
    seule combinaison de touches au lieu d'une par lettre. False si la copie a echoue."""
    from .inputsim import SC_CTRL, SC_V, _scan_key
    try:
        from . import clip
        if not clip._copy_win(name):
            return False
    except Exception as ex:
        logger.debug("Copie du nom a coller ratee", exc_info=ex)
        return False
    time.sleep(0.05)
    _scan_key(user32, SC_CTRL, False, 0.03)
    _scan_key(user32, SC_V, False, 0.05)
    _scan_key(user32, SC_V, True, 0.03)
    _scan_key(user32, SC_CTRL, True, 0.03)
    return True


def _probable(name: str) -> bool:
    try:
        from .trous_noirs import is_probable
        return bool(name) and is_probable(name)
    except Exception:
        return False


def _rare(cls: str) -> bool:
    from .trous_noirs import rare_kind
    return bool(rare_kind(cls))


def _copy_name(name: str) -> None:
    """1.2.4 : ciblage rate -> le nom est copie (hors historique Win+V) pour etre colle a la
    main. Appele depuis le fil du ciblage : seulement la copie Win32 (pas de Tk ici)."""
    # 1.2.58 (demande de l'auteur) : plus de copie dans le presse-papiers ; Maj+1 tape le nom
    S.last_copied = name
    logger.info(f"Ciblage auto : {name} garde pour Maj+1 (presse-papiers non touche)")


def _worker(name: str, xyz, gen: int, delay: float, patience: float, force: bool = False,
            alts: list[str] | None = None, prefix: str = "", on_done=None, on_fail=None,
            next_alt=None) -> None:
    # 1) attendre le bon moment (sortie du tunnel, detecteur termine, retour dans le jeu...)
    time.sleep(delay)
    end = time.time() + patience
    # 1.2.9 (cas de l'auteur, 2026-12-16 06:06) : Alt+1 / Ctrl+1 dans la carte galactique ouverte
    # a la main attendait sa fermeture (« un panneau ou une carte est ouvert »), puis la rouvrait
    why = _blocked(True, map_ok=force)
    while why and time.time() < end:
        if gen != _GEN or why == _L('stop'):
            logger.info(f"Ciblage auto de {name} annule avant de commencer ({why})")  # 1.2.54
            return
        time.sleep(0.5)
        why = _blocked(True, map_ok=force)
    if gen != _GEN:
        logger.info(f"Ciblage auto de {name} remplace ou annule avant de commencer")  # 1.2.54
        return
    if why:
        logger.info(f"Ciblage auto de {name} abandonne : {why}")
        _toast(_L('Auto-targeting of {name} abandoned ({why}): Shift+1 pastes the name').format(name=name, why=why), 20)
        return
    if not force and S.game_target and S.game_target.lower() == name.lower():
        return
    from . import binds
    found, missing, _used = binds.load(ACTIONS + ("UI_Down", "UI_Right", "UI_Back"))
    missing = [a for a in missing if a not in ("UI_Down", "UI_Right", "UI_Back")]  # facultatives
    if missing:
        _toast(_L('Auto-targeting impossible: missing keyboard keys (')
               + ", ".join(_ACTION_FR.get(a, a) for a in missing) + ")", 12)
        return
    if not _LOCK.acquire(timeout=15):
        logger.info(f"Ciblage auto de {name} abandonne : une autre sequence occupe la carte")  # 1.2.54
        return
    keys = None
    try:
        import ctypes
        from .inputsim import _wait_modifiers_released

        user32 = ctypes.windll.user32
        keys = _Keys(user32, found)
        _wait_modifiers_released(user32)
        _OURS.clear()
        _OURS.update(n.lower() for n in [name] + list(alts or []) if n)
        _OURS_PREFIX[0] = (prefix or "").lower()
        if S.game_target:
            _OURS.add(S.game_target.lower())
        try:
            from .itineraire import _read_navroute
            old = _read_navroute()
            # 1.2.54 (cas de l'auteur, 2026-12-21 17:19) : toute la route du jeu deja tracee compte
            # (avant : sa fin seulement). Un essai par icones sur un nom introuvable a vise
            # Phoo Phlai BC-Y b42-0, prochain saut de cette route : pris pour un detour du joueur,
            # le saut auto se coupait.
            for r in old:
                _OURS.add(str(r.get("StarSystem") or "").lower())
        except Exception as ex:
            logger.debug("Route du jeu illisible", exc_info=ex)
        global _HUNT
        hunt = next_alt is not None
        if hunt:
            _HUNT = gen
        tried = []
        queue_ = [name] + [a for a in (alts or []) if a and a != name]
        cur_xyz = xyz
        # 1.2.38 (demande de l'auteur) : la chasse aux probables continue jusqu'au nouvel appui
        hunt_max = max(15, int(getattr(next_alt, "max_tries", 15)))
        player_map = S.gui_focus == GUI_GALAXY  # 1.2.9 : carte ouverte par le joueur
        back = not player_map
        slow_done: dict[str, int] = {}
        paste_failed: set[str] = set()  # 1.2.36 : noms colles sans resultat
        slow = 0
        while queue_:
            cand = queue_.pop(0)
            tried.append(cand)
            _OURS.add(cand.lower())
            cont = hunt and len(tried) > 1
            if cont and S.gui_focus != GUI_GALAXY:
                # 1.2.7 (cas de l'auteur, Alt+1) : la carte s'est fermee pendant la recherche de
                # boxels : on s'arrete au lieu de la rouvrir et de taper le nom suivant ailleurs
                raise _Abort(_L('galaxy map closed'))
            if S.gui_focus != GUI_GALAXY:
                _check(gen, 0)
            _paste_load()
            # 1.2.58 (demande de l'auteur : « ça me remplit mon presse-papier ») : plus de collage ;
            # le nom est tape en Unicode (caracteres eux-memes, sans le presse-papiers ni les
            # touches du clavier : pas de « @ » meme en AZERTY)
            pasted = False
            t_cand = time.time()
            got = _sequence(keys, user32, found, gen, cand, cur_xyz, prefix, stay_open=hunt,
                            cont=cont, back=back,
                            player_map=player_map, slow=slow, paste=pasted)
            if not got and not hunt:
                # 1.2.59 : route arrivee en retard (longue route) : pas d'essai lent, qui referait
                # un appui long et effacerait la route
                got = _wait_confirm(gen, cand, prefix, t_cand, 3.0)
                if got:
                    logger.info(f"Ciblage auto : {cand} confirme en retard, pas de nouvel essai")
            if got and pasted and _PASTE[0] is not True:
                _paste_set(True)
                logger.info("Ciblage auto : le collage du nom marche dans la carte")
            elif got and not pasted and cand.lower() in paste_failed and _PASTE[0] is None:
                _paste_set(False)  # colle : rien ; tape : trouve -> le jeu ignore le collage
                logger.info("Ciblage auto : collage ignore par le jeu, noms tapes lettre par lettre")
            elif not got and not pasted and cand.lower() in paste_failed and _PASTE[0] is None:
                # 1.2.49 : ni colle ni tape -> le nom n'existe pas ; deux fois de suite : le
                # collage marche (sinon chaque nom serait essaye deux fois, ~21 s par nom)
                _BOTH_FAILED[0] += 1
                if _BOTH_FAILED[0] >= 2:
                    _paste_set(True)
                    logger.info("Ciblage auto : noms absents colles comme tapes, collage garde")
            slow = 0
            if got:
                _toast(_L('Target: {got} ✓ (route plotted)').format(got=got))
                if on_done:
                    try:
                        on_done(got)
                    except Exception as ex:
                        logger.debug("Suite du ciblage en erreur", exc_info=ex)
                return
            refused = _REJECTED.pop(cand, "") if hunt else ""
            back = bool(refused)  # panneau du systeme ouvert seulement si le jeu l'a cible
            if pasted:
                paste_failed.add(cand.lower())
            if hunt and pasted and _PASTE[0] is None and not refused:
                # 1.2.36 : tant qu'on ne sait pas si le collage marche, un nom colle sans
                # resultat est retape une fois lettre par lettre (la recherche n'a pas d'essai lent)
                logger.info(f"Ciblage auto : {cand} colle sans resultat, nouvel essai tape")
                queue_.insert(0, cand)
                slow = 1
                continue
            if not hunt and slow_done.get(cand.lower(), 0) < 2:
                # 1.2.15 : second essai du meme nom, carte refermee puis rouverte, attentes longues
                # 1.2.17 : puis un troisieme, saisie Unicode (independante de la langue du clavier)
                slow_done[cand.lower()] = slow_done.get(cand.lower(), 0) + 1
                logger.info(f"Ciblage auto : {cand} non confirme, nouvel essai lent"
                            + (" (saisie Unicode)" if slow_done[cand.lower()] >= 2 else ""))
                if S.gui_focus == GUI_GALAXY and not player_map:
                    keys.tap("GalaxyMapOpen")
                    _wait_focus(gen, 0, 6.0)
                    _sleep(gen, 0.5)
                queue_.insert(0, cand)
                slow = slow_done[cand.lower()]
                continue
            if hunt and len(tried) < hunt_max:
                nxt = next_alt(cand, not refused)
                if gen != _GEN:
                    raise _Abort(_L('stopped'))
                if nxt:
                    name, cur_xyz = nxt[0], nxt[1]
                    queue_.append(name)
                    why = _L('{refused} star refused').format(refused=refused) if refused else _L('unknown to the game')
                    _toast(_L('{cand}: {why}: trying {name} (same key to stop)').format(cand=cand, why=why, name=name), 8)
                    continue
            if queue_:
                _toast(_L('{cand} not found: trying the next name…').format(cand=cand), 6)
                _sleep(gen, 1.0)
        if S.gui_focus == GUI_GALAXY and (hunt or not player_map):
            # 1.2.44 (demande de l'auteur) : fin de la chasse (tous les noms essayes) -> carte
            # refermee meme s'il l'avait ouverte lui-meme, l'itineraire reprend ensuite
            keys.tap("GalaxyMapOpen")  # plus rien a essayer : carte refermee
            if hunt:
                try:
                    _wait_focus(gen, 0, 4.0)
                except _Abort:
                    pass
        if hunt:
            _toast(_L('Boxel search: no name found by the game ({v1} tries)').format(v1=len(tried)), 12)
        if on_fail:  # 1.2.43 : aussi en fin de chasse (reprise du saut auto de l'itineraire)
            try:
                on_fail(name)
            except Exception as ex:
                logger.debug("Suite de l'echec du ciblage en erreur", exc_info=ex)
        else:
            _copy_name(name)
            _toast(_L('Auto-targeting of {name} not confirmed by the game: Shift+1 pastes the name').format(name=name), 12)
    except _Abort as ab:
        logger.debug(f"Ciblage automatique arrete : {ab}")
        if gen == _GEN and next_alt is not None and on_fail:
            try:
                on_fail(name)  # 1.2.43 : chasse arretee (carte fermee) -> suite prevue
            except Exception as ex:
                logger.debug("Suite de l'arret de la chasse en erreur", exc_info=ex)
        if gen == _GEN:
            _copy_name(name)
            _toast(_L('Auto-targeting of {name} stopped ({ab}): Shift+1 pastes the name').format(name=name, ab=ab), 10)
    except Exception as ex:
        logger.debug("Ciblage automatique en erreur", exc_info=ex)
        _copy_name(name)
        _toast(_L('Auto-targeting of {name} failed: Shift+1 pastes the name').format(name=name), 10)
    finally:
        if keys is not None:
            keys.release_all()
        if _HUNT == gen:
            _HUNT = -1
        global _LAST_END
        _LAST_END = time.time()
        _LOCK.release()
