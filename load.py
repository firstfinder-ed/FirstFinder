"""FirstFinder - plugin EDMarketConnector : point d'entree.

EDMC charge ce fichier et appelle les fonctions ci-dessous (voir PLUGINS.md du depot
EDCD/EDMarketConnector). Tout le code est dans le paquet ``firstfinder/`` situe a cote :

    constants, core, keys, net, store, scoring, filters, sources, scan, verify, route,
    inputsim, actions, hotkeys, honk, gamestate, overlay, native, display,
    analysis, prefs, plugin
"""
from __future__ import annotations

try:
    # Import relatif : evite les conflits de noms entre plugins (PLUGINS.md).
    from .firstfinder import plugin as _plugin
    from .firstfinder import prefs as _prefs
    from .firstfinder.constants import VERSION
except ImportError as _first_error:
    # Charge comme module de premier niveau : le dossier du plugin doit etre importable.
    import os
    import sys

    _here = os.path.dirname(os.path.abspath(__file__))
    if not os.path.isfile(os.path.join(_here, "firstfinder", "plugin.py")):
        raise ImportError(
            "FirstFinder: the 'firstfinder' folder was not found next to load.py "
            f"({_here}). Copy ALL the content of the FirstFinder archive into this folder: "
            "load.py, L10n AND the firstfinder folder (with its ressources subfolder). / "
            "FirstFinder : le dossier 'firstfinder' est introuvable à côté de load.py. Copiez TOUT "
            "le contenu de l'archive FirstFinder dans ce dossier : load.py, L10n ET le dossier "
            "firstfinder (avec son sous-dossier ressources)."
        ) from _first_error
    if _here not in sys.path:
        sys.path.insert(0, _here)
    from firstfinder import plugin as _plugin
    from firstfinder import prefs as _prefs
    from firstfinder.constants import VERSION

__version__ = VERSION

# Points d'entree EDMC
plugin_start3 = _plugin.plugin_start3
plugin_stop = _plugin.plugin_stop
plugin_app = _plugin.plugin_app
journal_entry = _plugin.journal_entry
dashboard_entry = _plugin.dashboard_entry
plugin_prefs = _prefs.plugin_prefs
prefs_changed = _prefs.prefs_changed

__all__ = [
    "VERSION", "__version__", "plugin_start3", "plugin_stop", "plugin_app",
    "journal_entry", "dashboard_entry", "plugin_prefs", "prefs_changed",
]
