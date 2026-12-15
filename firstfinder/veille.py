"""Veille anti-gel (1.1.35, cas de l'auteur du 2026-12-15 : fenetre EDMC figee, aucune erreur au log).

Le fil principal de Tk (fenetre EDMC, overlay) note l'heure toutes les secondes. Un fil de veille
verifie cette heure : si elle n'avance plus depuis GEL_S secondes, il ecrit la pile de TOUS les
fils dans le log d'EDMC et dans donnees/gels/gel_<date>.txt. Au prochain gel, on saura donc
exactement quelle ligne bloquait. Aucun effet sur le fonctionnement : lecture seule.
"""
from __future__ import annotations

import sys
import threading
import time
import traceback

from .core import S, _data_dir, logger

GEL_S = 12.0
_state = {"beat": time.time(), "started": False, "reported": 0.0}


def _beat(widget) -> None:
    _state["beat"] = time.time()
    try:
        widget.after(1000, _beat, widget)
    except Exception:
        pass  # fenetre detruite (arret d'EDMC)


def _dump(late: float) -> None:
    names = {t.ident: t.name for t in threading.enumerate()}
    main_id = threading.main_thread().ident
    parts = [f"Gel du fil principal depuis {late:.0f} s ({time.strftime('%Y-%m-%d %H:%M:%S')})"]
    for ident, frame in sys._current_frames().items():
        tag = " (FIL PRINCIPAL)" if ident == main_id else ""
        parts.append(f"\n--- fil {names.get(ident, ident)}{tag} ---\n"
                     + "".join(traceback.format_stack(frame)))
    text = "\n".join(parts)
    logger.warning(text)
    try:
        folder = _data_dir() / "gels"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"gel_{time.strftime('%Y%m%d-%H%M%S')}.txt").write_text(text, encoding="utf-8")
    except OSError:
        pass


def _watch() -> None:
    while not S.stop.wait(2.0):
        late = time.time() - _state["beat"]
        if late > GEL_S and _state["reported"] < _state["beat"]:
            _state["reported"] = time.time()  # une seule pile par gel
            try:
                _dump(late)
            except Exception as ex:
                logger.info(f"Veille anti-gel : pile non ecrite ({ex})")


def start(widget) -> None:
    _state["beat"] = time.time()
    _beat(widget)
    if not _state["started"]:
        _state["started"] = True
        threading.Thread(target=_watch, name="FirstFinder-veille", daemon=True).start()
