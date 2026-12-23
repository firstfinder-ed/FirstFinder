"""Actions des raccourcis : copie, collage, boxel suivant, itineraire."""
from __future__ import annotations

from .i18n import _L, fix
import time

from config import config

from .constants import (
    K_AUTOPASTE,
    K_BOXEL,
    K_OVERLAY,
    K_STARCHECK,
    K_STARPASTE,
    PROPOSED_TTL,
    SCOOPABLE,
)
from .core import (
    S,
    _route_on,
    _set_message,
    _setting_int,
    logger,
)
from .store import (
    _save_dead,
)
from .verify import (
    _boxel_list,
    _boxel_pool,
)
from .route import (
    _route_details,
    _visit_list,
)
from .inputsim import (
    _paste_clipboard,
)


def _copy_index(n: int, explicit: bool = False) -> bool:
    if S.frame is None:
        return False
    items = _visit_list()
    if not items:
        _set_message(_L('Nothing to copy (#{n}): run a bubble first').format(n=n))
    elif n > len(items):
        _set_message(_L('No system #{n} (the list has {v2})').format(n=n, v2=len(items)))
    else:
        name = items[n - 1][0]
        if _clip(name, explicit=explicit):
            _set_message(_L('Copied #{n}: {name}').format(n=n, name=name))
            return True
        _set_message(_L('Copy failed #{n}: {name}').format(n=n, name=name))
    return False


def _copy_first() -> None:
    # 1.2.62 : bouton « Copier #1 » clique a la main -> vraie copie, meme avec le ciblage auto
    _copy_index(1, explicit=True)


def _clip(name: str, explicit: bool = False) -> bool:
    if S.frame is None:
        return False
    from . import autotarget
    if autotarget.enabled() and not explicit:
        # 1.2.58 (demande de l'auteur : « ça me remplit mon presse-papier ») : avec le ciblage
        # auto, le nom n'est plus copie ; il est garde pour Maj+1, qui le tape
        S.last_copied = name
        return True
    from . import clip
    try:
        if not clip.copy(name):  # 0.68.3 : hors de l'historique Win+V
            return False
    except Exception as ex:
        logger.debug("Clipboard failed", exc_info=ex)
        return False
    S.last_copied = name
    return True


def _copy_boxel(n: int) -> bool:
    if S.frame is None:
        return False
    from .trous_noirs import alt_list
    items = alt_list()  # Alt+n : filtre d'etoile non applique ; 1.2.27 : etoiles rares en tete
    if not items and S.verifying:
        _set_message(
            _L('No boxel checked yet ({v1} being checked): try again in a few seconds').format(v1=len(S.verifying))
        )
    elif not items:
        _set_message(_L('No estimated boxel to copy (#{n}): run a bubble').format(n=n))
    elif n > len(items):
        _set_message(_L('No boxel #{n} (the list has {v2})').format(n=n, v2=len(items)))
    else:
        entry = items[n - 1]
        name = entry["name"]
        # 1.2.41 (cas de l'auteur, 2026-12-21 09:15 : Alt+2 sur un probable « vérification… »,
        # rien ne se passait) : un probable se vise tout de suite, c'est le jeu qui tranche
        if entry.get("vstate") == "pending" and not entry.get("prob"):
            # pas encore controle dans EDSM / Spansh / EDAstro : il est peut-etre deja
            # decouvert (cas d'un nom devine pendant que l'analyse de la bulle tourne)
            _set_message(
                _L('Boxel #{n} {name}: being checked, try again in a few seconds').format(n=n, name=name)
            )
            return False
        if _clip(name):
            warn = ""
            if entry.get("vstate") in ("error", "skipped"):
                warn = _L(' (not checked)')
            S.proposed[name] = time.time()
            _set_message(_L('Boxel #{n} copied: {name}{warn}').format(n=n, name=name, warn=warn))
            return True
        _set_message(_L('Copy failed #{n}: {name}').format(n=n, name=name))
    return False


def _boxel_pick(n: int, paste: bool = True) -> None:
    """Alt+n : copie le n-ieme boxel estime puis le colle dans le jeu."""
    if _copy_boxel(n) and paste and _setting_int(K_AUTOPASTE, 1):
        _paste_clipboard()


def _boxel_next(paste: bool = True, filter_stars: bool = True) -> bool:
    """Copie (et colle) le prochain boxel estime pas encore propose.

    Saute les boxels dont la verification n'est pas terminee et ceux deja
    proposes ; les numeros deja connus ont ete ecartes en amont.
    """
    if S.frame is None:
        return False
    now = time.time()
    S.proposed = {n: t for n, t in S.proposed.items() if now - t < PROPOSED_TTL}
    entries = _boxel_pool(filter_stars)
    if not entries and S.verifying:
        _set_message(
            _L('No boxel checked yet ({v1} being checked): try again in a few seconds').format(v1=len(S.verifying))
        )
        return False
    if not entries:
        if _setting_int(K_BOXEL, 0):
            _set_message(_L('No estimated boxel: run a bubble around you'))
        else:
            _set_message(_L("Enable 'Add guessed system names' (settings)"))
        return False
    pending = 0
    fresh = [e for e in entries if e["name"] not in S.proposed]
    for e in fresh:
        if e.get("vstate") == "pending":
            pending += 1
            continue
        name = e["name"]
        if not _clip(name):
            _set_message(_L('Copy failed: {name}').format(name=name))
            return False
        S.proposed[name] = now
        warn = _L(' (not checked)') if e.get("vstate") in ("error", "skipped") else ""
        skipped = fix(_L(', {v1} known skipped').format(v1=e['crossed'])) if e.get("crossed") else ""
        _set_message(_L('Next boxel: {name} [~{v2:.0f} ly]{warn}{skipped}').format(name=name, v2=e['dist'], warn=warn, skipped=skipped))
        if paste and _setting_int(K_AUTOPASTE, 1):
            _paste_clipboard()
        return True
    if pending:
        _set_message(_L('Checking boxels: try again in a few seconds'))
    else:
        S.proposed.clear()
        _set_message(_L('All boxels have been suggested: the list starts over'))
    return False


def _check_target_star(name: str, cls: str) -> None:
    """Classe d'etoile lue dans le journal (route tracee dans la carte galactique)."""
    if not name or not cls:
        return
    S.star_seen[name] = cls
    if not _setting_int(K_STARCHECK, 0) or name != S.last_copied:
        return
    try:
        # 1.2.74 (cas de l'auteur, 23/12 05:39 : « des noms a 2 lettres, une lettre ou un
        # chiffre ») : pendant un ciblage auto (chasse aux trous noirs comprise), le ciblage juge
        # lui-meme l'etoile. Avant, une etoile TTS / B d'un probable faisait coller le boxel
        # suivant dans la recherche de la carte, en meme temps que la saisie du nom suivant.
        from . import autotarget, trous_noirs
        if autotarget.busy() or trous_noirs.is_probable(name):
            return
    except Exception as ex:
        logger.debug("Verification d'etoile : ciblage inconnu", exc_info=ex)
    now = time.time()
    if now - S.star_checked.get(name, 0.0) < 10:
        return  # NavRoute et FSDTarget arrivent ensemble : un seul traitement
    S.star_checked[name] = now
    if cls in SCOOPABLE:
        _set_message(_L('{name}: {cls} star scoopable - direct route possible').format(name=name, cls=cls))
        return
    S.proposed[name] = now
    _boxel_next(paste=bool(_setting_int(K_STARPASTE, 0)))
    _set_message(_L('{name}: {cls} star NOT scoopable - {msg}').format(name=name, cls=cls, msg=S.copy_msg))


def _route_pick(n: int, paste: bool = True) -> bool:
    """Ctrl+Maj+n : copie (et colle) l'etape n de l'itineraire conseille."""
    if S.frame is None:
        return False
    if not _route_on():
        _set_message(_L('Route disabled (settings, Route tab)'))
        return False
    rows = _route_details()
    if not rows:
        _set_message(_L('No route: set a destination'))
        return False
    if n > len(rows):
        _set_message(_L('No step #{n} (the route has {v2})').format(n=n, v2=len(rows)))
        return False
    name = rows[n - 1][0]
    if not _clip(name):
        _set_message(_L('Copy failed: {name}').format(name=name))
        return False
    S.proposed[name] = time.time()
    _set_message(_L('Route #{n} copied: {name}').format(n=n, name=name))
    if paste and _setting_int(K_AUTOPASTE, 1):
        _paste_clipboard()
    return True


def _toggle_overlay() -> None:
    from .overlay import _overlay_lines, _queue_draw
    new = 0 if _setting_int(K_OVERLAY, 1) else 1
    config.set(K_OVERLAY, new)
    _set_message(_L('Overlay shown') if new else _L('Overlay hidden'))
    _queue_draw(_overlay_lines())


def _boxel_repeat() -> None:
    """Recopie et recolle le dernier nom (si le champ de recherche n'a rien pris)."""
    name = S.last_copied
    if not name:
        _set_message(_L('Nothing to repeat: no name copied'))
        return
    if _clip(name):
        _set_message(_L('Repeated: {name}').format(name=name))
        if _setting_int(K_AUTOPASTE, 1):
            _paste_clipboard()


def _mark_last_dead() -> None:
    name = S.last_copied
    if not name:
        _set_message(_L('No copied name to mark as not found'))
        return
    with S.lock:
        S.dead[name] = time.time()
    _save_dead()
    S.last_copied = ""
    _set_message(_L('Marked not found, skipped: {name}').format(name=name))
