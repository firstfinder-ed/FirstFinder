"""Traduction de FirstFinder par le mecanisme officiel des plugins EDMC.

Le texte du code est en anglais ; la traduction francaise est dans L10n/fr.strings (dossier
du plugin). EDMC choisit la langue dans ses reglages ; par defaut, celle de Windows. Une
phrase absente du fichier reste en anglais. Hors d'EDMC (tests), le texte anglais est rendu.
Les noms qui viennent du jeu (bio, etc.) suivent la langue du jeu : voir noms.py."""
from __future__ import annotations

import os
import re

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


# 1.2.18 (demande de l'auteur) : accords et virgules des phrases assemblees
_PL_RE = re.compile(r"(\d+(?:[.,]\d+)?)|([^\W\d_]+)\(s\)")
_DEC_RE = re.compile(r"(\d)\.(\d+)(?=\s?(?:t|al|%)(?!\w))")


def _is_fr() -> bool:
    return _L("scoopable") != "scoopable"


def dsep() -> str:
    """1.2.23 : separateur decimal de la langue (virgule en francais, point en anglais)."""
    return "," if _is_fr() else "."


def fix(text: str) -> str:
    """« saut(s) » -> « saut » ou « sauts » selon le dernier nombre qui precede (francais : 0 et 1
    au singulier, anglais : 1 seul) ; en francais, virgule decimale devant t, al et %."""
    if not text or not isinstance(text, str):
        return text
    fr = _is_fr()
    last = [None]

    def rep(m):
        if m.group(1) is not None:
            try:
                last[0] = float(m.group(1).replace(",", "."))
            except ValueError:
                last[0] = None
            return m.group(0)
        n = last[0]
        single = n is not None and (n < 2 if fr else n == 1)
        return m.group(2) + ("" if single else "s")

    if "(s)" in text:
        text = _PL_RE.sub(rep, text)
    if fr:
        text = _DEC_RE.sub(r"\1,\2", text)
    return text
