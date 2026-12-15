"""Traduction de FirstFinder par le mecanisme officiel des plugins EDMC.

Le texte du code est en anglais ; la traduction francaise est dans L10n/fr.strings (dossier
du plugin). EDMC choisit la langue dans ses reglages ; par defaut, celle de Windows. Une
phrase absente du fichier reste en anglais. Hors d'EDMC (tests), le texte anglais est rendu.
Les noms qui viennent du jeu (bio, etc.) suivent la langue du jeu : voir noms.py."""
from __future__ import annotations

import os

try:
    from l10n import translations as _tr
except Exception:  # hors d'EDMC
    _tr = None

# le nom du plugin est tire du chemin : <plugins>/<FirstFinder>/...
_CTX = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "load.py")


def _L(text: str) -> str:
    """Texte anglais -> texte dans la langue d'EDMC (les retours a la ligne s'ecrivent {CR}
    dans les fichiers .strings)."""
    if _tr is None:
        return text
    try:
        return _tr.tl(text.replace("\n", "{CR}"), context=_CTX)
    except Exception:
        return text


# types de planetes : cles internes en francais (spectre, filtres, points d'interet), affichees
# dans la langue d'EDMC. Les plus longs d'abord.
_TYPE_WORDS = (
    ("géante vie aqua.", "giant water life"), ("géante vie amm.", "giant ammonia life"),
    ("géante aquatique", "water giant"), ("géante hélium", "helium giant"),
    ("géante gazeuse", "gas giant"), ("riche en métaux", "metal rich"),
    ("rocheux glacé", "rocky ice"), ("métal élevé", "high metal"),
    ("tellurique", "earth-like"), ("aquatique", "water world"), ("ammoniaque", "ammonia"),
    ("métaux", "metal"), ("rocheux", "rocky"), ("glacé", "icy"), ("géante", "giant"),
    ("autre", "other"),
)


def tt(text: str) -> str:
    """Type de planete (cle interne francaise) dans la langue d'EDMC."""
    out = str(text)
    for fr, en in _TYPE_WORDS:
        if fr in out or fr.upper() in out:
            loc = _L(en)
            out = out.replace(fr, loc).replace(fr.upper(), loc.upper())
    return out
