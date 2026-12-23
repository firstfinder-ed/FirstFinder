"""Noms des bios comme dans le jeu (1.1.14, choix de l'auteur).

Les regles de bio (bio_rules.json) sont en anglais (« Tussock Albata ») ; le jeu en francais
dit « Touradon Albata ». On garde l'anglais comme cle interne (prix, couleurs, regles) et on
ne traduit qu'a l'affichage, d'apres l'identifiant du Codex ($Codex_Ent_..._Name;).

Sources des noms, de la plus forte a la plus faible :
1. les noms appris en jeu (Genus_Localised / Species_Localised des evenements SAASignalsFound
   et ScanOrganic), gardes dans donnees/noms_bio.json ;
2. ressources/noms_bio.json, releve dans les journaux de l'auteur (jeu en francais) ;
3. sinon le nom anglais des regles.
La langue suit celle du jeu (Fileheader « language ») : un jeu en anglais garde les noms anglais.
"""
from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any

from .core import _data_dir, logger
from .i18n import _is_fr

_RES = Path(__file__).resolve().parent / "ressources" / "noms_bio.json"
_FILE = "noms_bio.json"
_lock = threading.RLock()
_seed: dict[str, dict[str, dict[str, str]]] | None = None
_learned: dict[str, Any] | None = None   # {"langue": "French/FR", "French/FR": {genres, especes}}
_ids: dict[str, dict[str, str]] | None = None   # nom anglais -> identifiant Codex
_dirty = False


def _load() -> None:
    global _seed, _learned
    if _seed is not None:
        return
    try:
        raw = json.loads(_RES.read_text(encoding="utf-8"))
        _seed = {k: v for k, v in raw.items() if isinstance(v, dict)}
    except (OSError, ValueError) as ex:
        logger.debug("Noms bio du jeu illisibles", exc_info=ex)
        _seed = {}
    try:
        raw = json.loads((_data_dir() / _FILE).read_text(encoding="utf-8"))
        _learned = raw if isinstance(raw, dict) else {}
    except (OSError, ValueError):
        _learned = {}


def _index() -> dict[str, dict[str, str]]:
    """{"genres": {anglais: id}, "especes": {anglais: id}} d'apres les regles."""
    global _ids
    if _ids is None:
        ids: dict[str, Any] = {"genres": {}, "especes": {}, "genre_de": {}}
        try:
            from . import biorules
            # regles brutes : la version preparee de biorules n'a plus l'identifiant d'espece
            for sp in biorules._read_json("bio_rules.json").get("species") or []:
                ids["genres"].setdefault(sp["genus"], sp["genus_id"])
                ids["especes"][sp["name"]] = sp["id"]
                ids["genre_de"][sp["name"]] = sp["genus"]
        except Exception as ex:
            logger.debug("Index des noms bio impossible", exc_info=ex)
        _ids = ids
    return _ids


def _lang() -> str:
    # 1.2.76 : tant que le jeu n'a pas donne sa langue, celle d'EDMC (avant : toujours le francais)
    return str((_learned or {}).get("langue") or ("French/FR" if _is_fr() else "English/UK"))


def _name(kind: str, codex_id: str) -> str:
    with _lock:
        _load()
        lang = _lang()
        got = (((_learned or {}).get(lang) or {}).get(kind) or {}).get(codex_id)
        if got:
            return got
        return (((_seed or {}).get(lang) or {}).get(kind) or {}).get(codex_id) or ""


def genre(en: str) -> str:
    """« Tussock » -> « Touradon » (nom anglais si le jeu ne l'a jamais donne)."""
    gid = _index()["genres"].get(en)
    return (_name("genres", gid) if gid else "") or en


def espece(en: str) -> str:
    """« Tussock Albata » -> « Touradon Albata »."""
    idx = _index()
    sid = idx["especes"].get(en)
    got = _name("especes", sid) if sid else ""
    if got:
        return got
    # espece jamais vue en jeu : genre traduit + nom latin (« Touradon Albata »),
    # genres rares : genre + adjectif latin, comme le jeu (« Céphalobore roseum »)
    g = idx["genre_de"].get(en, "")
    gl = genre(g) if g else ""
    if not g or gl == g:
        return en
    if en.startswith(g + " "):
        return gl + en[len(g):]
    words = en.split()
    return f"{gl} {words[0].lower()}" if len(words) > 1 else gl


def epithete(genus_en: str, short: str) -> str:
    """Nom court d'une espece (sans le genre), dans la langue du jeu.
    « Tussock » + « Albata » -> « Albata » ; « Brain Trees » + « Roseum Brain Tree » -> nom du jeu."""
    full = f"{genus_en} {short}"
    if full in _index()["especes"]:
        loc, g = espece(full), genre(genus_en)
        return loc[len(g) + 1:] if loc.startswith(g + " ") else loc
    return espece(short)


def complet(genus_en: str, short: str) -> str:
    """Nom complet affiche : « Touradon Albata », « Céphalobore roseum »."""
    full = f"{genus_en} {short}"
    if full in _index()["especes"]:
        return espece(full)
    return espece(short)


def _put(kind: str, codex_id: Any, loc: Any) -> None:
    global _dirty
    if not codex_id or not loc or str(loc) == str(codex_id):
        return
    codex_id, loc = str(codex_id), str(loc)
    if kind == "genres" and codex_id in _index()["especes"].values():
        # genres rares (Tubercules, Anemones…) : le jeu donne au genre le nom d'une espece ;
        # on ne l'apprend pas pour ne pas afficher « Tubercules sinueux roseum » comme genre
        return
    if kind == "especes" and codex_id not in _index()["especes"].values():
        return
    with _lock:
        _load()
        bucket = _learned.setdefault(_lang(), {}).setdefault(kind, {})
        if bucket.get(codex_id) != loc:
            bucket[codex_id] = loc
            _dirty = True


def apprendre(entry: dict[str, Any]) -> None:
    """Retient les noms donnes par le jeu (evenements du journal)."""
    global _dirty
    event = entry.get("event")
    try:
        if event == "Fileheader" and entry.get("language"):
            with _lock:
                _load()
                if _learned.get("langue") != entry["language"]:
                    _learned["langue"] = str(entry["language"])
                    _dirty = True
        elif event == "SAASignalsFound":
            for g in entry.get("Genuses") or []:
                if isinstance(g, dict):
                    _put("genres", g.get("Genus"), g.get("Genus_Localised"))
        elif event == "ScanOrganic":
            _put("genres", entry.get("Genus"), entry.get("Genus_Localised"))
            _put("especes", entry.get("Species"), entry.get("Species_Localised"))
        else:
            return
        if _dirty:
            _save()
    except Exception as ex:
        logger.debug("Apprentissage des noms bio impossible", exc_info=ex)


def _save() -> None:
    global _dirty
    with _lock:
        data = json.dumps(_learned, ensure_ascii=False, indent=1, sort_keys=True)
        _dirty = False
    try:
        path = _data_dir() / _FILE
        tmp = path.with_suffix(".tmp")
        tmp.write_text(data, encoding="utf-8")
        tmp.replace(path)
    except OSError as ex:
        logger.debug("Noms bio non enregistres", exc_info=ex)
