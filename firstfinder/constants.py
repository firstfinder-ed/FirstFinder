"""Constantes, cles de reglages, themes et valeurs par defaut (aucune dependance)."""
from __future__ import annotations

from .i18n import _L
from pathlib import Path
import re
import subprocess


PLUGIN_DIR = Path(__file__).resolve().parent.parent  # dossier du plugin (celui de load.py)


PLUGIN_NAME = "FirstFinder"


VERSION = "1.2.76"


__version__ = VERSION


EVENT = "<<FirstFinderUpdate>>"


HOTKEY_EVENT = "<<FirstFinderHotkey>>"


EDSM_SYSTEM_URL = "https://www.edsm.net/api-v1/system"


EDSM_BODIES_URL = "https://www.edsm.net/api-system-v1/bodies"


EDSM_SPHERE_URL = "https://www.edsm.net/api-v1/sphere-systems"


SPANSH_SYSTEM_URL = "https://spansh.co.uk/api/system"


SPANSH_SEARCH_URL = "https://spansh.co.uk/api/systems/search"


EDASTRO_URL = "https://edastro.com/api/starsystem"


EDASTRO_BATCH = 10


EDASTRO_MAX_CALLS = 90


EDASTRO_WINDOW = 900


OUTRIDER_DEFAULT_PORT = 8025


BOXEL_RE = re.compile(r"^(.+?) ([A-Z]{2}-[A-Z]) ([a-h])(\d*)(?:-(\d+))?$")


GAME_EXE = "EliteDangerous64.exe"


CONFIRM_S = 5


SC_SUPERSCRIPT2 = 0x29


MAPVK_VSC_TO_VK_EX = 3


VK_OEM_7 = 0xDE


_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


SCOOPABLE = {"O", "B", "A", "F", "G", "K", "M"}


FUEL_LOW = 0.25


FUEL_WARN = 0.50


FUEL_MARGIN = 0.85


MAX_RECENT_JUMPS = 10


NEUTRON_MULT = 4.0


OK_TTL = 3600


ERROR_TTL = 60


RECHECK_AFTER = 86400


REQUEST_DELAY = 0.5


SCAN_DELAY = 0.15


# 15 s -> 3 s (2026-12-12, l'auteur : rien n'apparaissait avant longtemps apres un saut)
AUTO_DELAY_MS = 3000


SCAN_COOLDOWN = 3600

# EDSM (derriere Cloudflare) ne publie plus son quota : on le menage
EDSM_SPHERE_MAX = 50     # rayon maximal de la sphere EDSM (al) ; Spansh couvre le reste
EDSM_BODIES_MAX = 25     # requetes de corps EDSM au plus par analyse
# 1.1.4 : bulle rapide en voyage (EDSM ne bloque plus le scan)
EDSM_FAST_BLOCK = 4.0        # attente max d'un jeton EDSM pendant un scan (s)
EDSM_SPHERE_WAIT = 6.0       # attente d'EDSM une fois Spansh arrive (s)
EDSM_SPHERE_WAIT_ALONE = 25.0  # attente d'EDSM quand Spansh n'a rien donne (s)
VERIFY_MAX_BLOCK = 3.0       # verif des noms devines : serveur lent -> saute (s)
PENDING_SHOWN = 3            # 1.1.6 : noms « À VÉRIFIER » montres au plus
NEUTRON_WAIT = 300           # 1.1.9 : saut auto, attente max de la surcharge (s)
PRELOAD_VERIFY = 12          # 1.1.6 : noms devines verifies d'avance pour l'arrivee
# secondes minimum entre deux analyses automatiques ; 120 s faisait attendre jusqu'a 2 min
# apres un saut (vu par l'auteur le 2026-12-12) ; les limites de debit de net.py protegent les serveurs
AUTO_SCAN_GAP = 30

# Partir explorer : destination hors du plan de la bulle humaine
EXPLORE_DIST = 200       # al au-dessus / au-dessous du vaisseau
EXPLORE_SEARCH = 100     # rayon de recherche d'un systeme connu autour du point vise


SPANSH_PAGE = 100


SPANSH_MAX_PAGES = 10


RETRY_STATUS = (500, 502, 503, 504)


RETRY_DELAYS = (5, 15)


EDSM_MAX_FAILS = 3


COPY_MSG_MS = 15000


HOTKEY_POLL_MS = 100


OVERLAY_TTL = 45


PREVIEW_TTL = 12


TICK_MS = 20000


LINE_SPACING = 10


ENTRY_GAP = 4


MOD_CONTROL = 0x0002


MOD_SHIFT = 0x0004


MOD_ALT = 0x0001


MOD_NOREPEAT = 0x4000


WM_HOTKEY = 0x0312


WM_QUIT = 0x0012


HOTKEY_BASE_ID = 0x4F50


KILL_KEY = 10


DEAD_KEY = 11


ALT_BASE = 20


DIGIT_KEYSYMS = [
    ("1", "ampersand", "KP_1"),
    ("2", "eacute", "KP_2"),
    ("3", "quotedbl", "KP_3"),
    ("4", "apostrophe", "KP_4"),
    ("5", "parenleft", "KP_5"),
    ("6", "minus", "KP_6"),
    ("7", "egrave", "KP_7"),
    ("8", "underscore", "KP_8"),
    ("9", "ccedilla", "KP_9"),
]


DEAD_KEYSYMS = ("0", "agrave", "KP_0")


K_OVERLAY = "firstfinder_overlay"


K_X = "firstfinder_x"


K_Y = "firstfinder_y"


K_BIG = "firstfinder_big"


K_LINESP = "firstfinder_linesp"


K_EDSM = "firstfinder_src_edsm"


K_SPANSH = "firstfinder_src_spansh"


K_OUT = "firstfinder_src_outrider"


K_OUTPORT = "firstfinder_outrider_port"


# Systemes partiels : categories d'objets restant a decouvrir (une case chacune)
K_F_BODIES = "firstfinder_filter_bodies"
K_F_SURFACE = "firstfinder_filter_surface"
K_F_SIGNALS = "firstfinder_filter_signals"
K_F_RINGS = "firstfinder_filter_rings"


K_LOOKUPS = "firstfinder_lookups"


K_RESULTS = "firstfinder_results"


K_RADIUS = "firstfinder_radius"


K_SCANMAX = "firstfinder_scanmax"


K_AUTO = "firstfinder_auto"


K_EDASTRO = "firstfinder_edastro"


K_HOTKEYS = "firstfinder_hotkeys"


K_HKMOD = "firstfinder_hotkey_mod"


K_KILL = "firstfinder_kill"


K_DEST = "firstfinder_destination"


K_MINSCORE = "firstfinder_route_minscore"


K_DETOUR = "firstfinder_route_detour"


K_STOPS = "firstfinder_route_stops"


K_BOXEL = "firstfinder_boxel"


K_MAXGAPS = "firstfinder_boxel_gaps"


K_BOXELROUTE = "firstfinder_boxel_route_v2"


K_NEUTRON = "firstfinder_neutron"


K_COMPACT = "firstfinder_compact"


K_AUTOPASTE = "firstfinder_autopaste"


K_VERIFY = "firstfinder_verify"


K_CHAIN = "firstfinder_boxel_chain"


K_NEXTKEY = "firstfinder_key_next"


K_DEADKEY = "firstfinder_key_dead"


K_REPEATKEY = "firstfinder_key_repeat"


K_NUMPAD = "firstfinder_numpad"


K_PASTEMODE = "firstfinder_paste_mode"


K_PASTEENTER = "firstfinder_paste_enter"


K_RL_EDSM = "firstfinder_rl_edsm"
K_RL_EDSM_MIG = "firstfinder_rl_edsm_migre"  # ancien defaut 40 ramene a 10 une fois
K_ALLEGE_MIG = "firstfinder_allege_migre"  # 1.1.33 : Spansh <= 30/min, EDAstro <= 20/min, scanmax <= 60, une fois


K_RL_SPANSH = "firstfinder_rl_spansh"


K_RL_EDASTRO = "firstfinder_rl_edastro"


K_RL_GAP = "firstfinder_rl_gap"


K_VERIFYMAX = "firstfinder_verify_max"


K_ROUTE = "firstfinder_route"


K_MODCOPY = "firstfinder_mod_copy"


K_MODROUTE = "firstfinder_mod_route"


K_KEY_SCAN = "firstfinder_key_scan"


K_KEY_OVL = "firstfinder_key_overlay"


K_KEY_ANALYSIS = "firstfinder_key_analysis"
K_KEY_EXPLORE = "firstfinder_key_explore"
K_KEY_DEST = "firstfinder_key_dest"   # copier la destination finale
K_KEY_HERE = "firstfinder_key_here"   # copier le systeme actuel dans le presse-papiers
K_KEY_TARGET = "firstfinder_key_target"   # saut auto : viser la prochaine etape maintenant


K_BOXRANGE_MAX = "firstfinder_boxrange_max"


K_BOXRANGE = "firstfinder_boxrange"


K_THEME = "firstfinder_theme"


K_O_TITLE = "firstfinder_o_title"


K_O_AROUND = "firstfinder_o_around"


K_O_BUBBLE = "firstfinder_o_bubble"


K_O_ROUTE = "firstfinder_o_route"


K_O_FUEL = "firstfinder_o_fuel_v2"  # v2 (0.40.0) : activee par defaut


K_O_STATE = "firstfinder_o_state"


K_O_TOAST = "firstfinder_o_toast"


K_O_SHORT = "firstfinder_o_short"


COLOR_KEYS = ("accent", "around", "route", "system", "info", "warn", "undisc", "partial", "bio")


K_COLOR = {k: f"firstfinder_color_{k}" for k in COLOR_KEYS}


COLOR_LABELS = {
    "accent": _L('Title and shortcuts'), "around": _L('Around me (boxels, bubble)'),
    "route": _L('Suggested route'), "system": _L('System names'),
    "info": _L('Details'), "warn": _L('Alerts'),
    "undisc": _L('Undiscovered system'), "partial": _L('Partially discovered system'),
    "bio": _L('Bio data'),
}


# themes de couleurs inspires des interfaces d'Elite Dangerous
THEMES: dict[str, dict[str, str]] = {
    # 0.38.0 : style « Graphite cyan » choisi par l'auteur (cartes graphite, bord cyan)
    "FirstFinder (compact, par défaut)": {
        "undisc": "#ff5ad1", "partial": "#4fd8ff",
        "accent": "#ff7a1a", "around": "#3ff0b4", "route": "#ffd23f",
        "system": "#f0f7f8", "info": "#c8d6da", "warn": "#ff6060", "bio": "#7dff5a",
    },
    "Orange ED (HUD)": {
        "undisc": "#ff5ad1", "partial": "#4dd0ff",
        "accent": "#ff7100", "around": "#ffc27a", "route": "#ffe14d",
        "system": "#fff2e4", "info": "#dcbc9e", "warn": "#ff4a4a",
    },
    "Bleu glacier (HUD bleu)": {
        "undisc": "#ff9a6b", "partial": "#ffd54f",
        "accent": "#74ccff", "around": "#9cf0ea", "route": "#c3b4ff",
        "system": "#eef8ff", "info": "#bcd7ea", "warn": "#ff7a7a",
    },
    "Vert militaire (HUD vert)": {
        "undisc": "#ff7ab8", "partial": "#7fdcff",
        "accent": "#e0c46a", "around": "#c8e6a8", "route": "#ffa94d",
        "system": "#eff5e2", "info": "#bccaa8", "warn": "#ff4d6a",
    },
    "Rouge alerte (HUD rouge)": {
        "undisc": "#5cf2ff", "partial": "#c3b0ff",
        "accent": "#ff5245", "around": "#ffa04a", "route": "#ffc9a8",
        "system": "#fff0ee", "info": "#e0bdb8", "warn": "#ffe14d",
    },
    "Violet Thargoid": {
        "undisc": "#ffb347", "partial": "#8fd0ff",
        "accent": "#c084ff", "around": "#6ff7e0", "route": "#ff8ad6",
        "system": "#f6f0ff", "info": "#d0c2e6", "warn": "#ff6060",
    },
    "Empire (or)": {
        "undisc": "#ff7b9c", "partial": "#7fe3ff",
        "accent": "#ebc155", "around": "#f4e2a6", "route": "#ff9a3c",
        "system": "#fffaf0", "info": "#d8cfae", "warn": "#ff5a4f",
    },
    "Fédération (blanc-bleu)": {
        "undisc": "#ff9ec7", "partial": "#7fe8ff",
        "accent": "#8a9dff", "around": "#d6defa", "route": "#ffd479",
        "system": "#ffffff", "info": "#b8c6da", "warn": "#ff5a5a",
    },
    "Alliance (turquoise)": {
        "undisc": "#ff8fb3", "partial": "#e2a8ff",
        "accent": "#2de2c4", "around": "#8fc0ff", "route": "#ffcf70",
        "system": "#effffa", "info": "#aad8cf", "warn": "#ff7a6a",
    },
}

# texte des donnees bio en vert (souhait de l'auteur) pour tous les themes
for _t in THEMES.values():
    _t.setdefault("bio", "#7dff5a")


DEFAULT_THEME = "FirstFinder (compact, par défaut)"
# 1.2.23 : nom affiche des themes (texte anglais traduit par _L) ; les cles francaises restent
# celles enregistrees dans les reglages.
THEME_EN = {
    "FirstFinder (compact, par défaut)": "FirstFinder (compact, default)",
    "Orange ED (HUD)": "ED orange (HUD)",
    "Bleu glacier (HUD bleu)": "Glacier blue (blue HUD)",
    "Vert militaire (HUD vert)": "Military green (green HUD)",
    "Rouge alerte (HUD rouge)": "Alert red (red HUD)",
    "Violet Thargoid": "Thargoid violet",
    "Empire (or)": "Empire (gold)",
    "Fédération (blanc-bleu)": "Federation (blue-white)",
    "Alliance (turquoise)": "Alliance (turquoise)",
}


K_MODBOXEL = "firstfinder_mod_boxel"


K_KILLKEY = "firstfinder_key_kill"


K_HKSCOPE = "firstfinder_hk_scope"


K_CTRLPASTE = "firstfinder_ctrl_paste"


K_SKIN = "firstfinder_skin_v2"


K_SKINBG = "firstfinder_skin_bg_v2"


K_CHARW = "firstfinder_charw"


K_ROUTESCAN = "firstfinder_routescan"


K_OVL_MAPS = "firstfinder_ovl_maps"


K_NATIVE = "firstfinder_native"


K_OVSCALE = "firstfinder_ovscale"


K_OVALPHA = "firstfinder_ovalpha"


K_NX = "firstfinder_nx"


K_PADY = "firstfinder_pady"


# Radar de surface (prelevements bio et trajet)
K_RADAR = "firstfinder_radar"
K_RADAR_X = "firstfinder_radar_x"
K_RADAR_Y = "firstfinder_radar_y"
K_RADAR_SIZE = "firstfinder_radar_size"
K_RADAR_RANGE = "firstfinder_radar_range"
K_RADAR_TRACK = "firstfinder_radar_track"
K_RADAR_ALT = "firstfinder_radar_alt"
K_RADAR_HEADUP = "firstfinder_radar_headup"
K_RADAR_BG = "firstfinder_radar_bg"

# Itineraire saut par saut (Spansh + remplacements)
K_ROUTE_SPANSH = "firstfinder_route_spansh"
K_ROUTE_ECO = "firstfinder_route_eco"
K_ROUTE_SUPER = "firstfinder_route_super"
K_ROUTE_SUBST = "firstfinder_route_subst"
K_ROUTE_SCOOPONLY = "firstfinder_route_scooponly"
K_ROUTE_GAME = "firstfinder_route_game"
K_ROUTE_AHEAD = "firstfinder_route_ahead"
K_ROUTE_EXTRA = "firstfinder_route_extra"
# 0.39.0 : autoroute a neutrons (traceur « neutron » de Spansh) pour les longues distances
K_ROUTE_HIGHWAY = "firstfinder_route_highway"      # autoroute automatique au-dela du seuil
K_HIGHWAY_MIN = "firstfinder_highway_min"          # seuil en al
K_HIGHWAY_EFF = "firstfinder_highway_eff"          # efficacite Spansh (1-100)
K_HOME = "firstfinder_home"                        # systeme du bouton « Retour bulle »
K_ROUTE_AUTOCOPY = "firstfinder_route_autocopy"    # copie du prochain systeme a l'arrivee
K_HK_TARGET = "firstfinder_hk_target"  # Ctrl/Alt/Ctrl+Maj+n : saut auto vers le systeme choisi (0.63.0)
K_AUTOTARGET = "firstfinder_autotarget"            # ciblage auto dans la carte galactique
K_AUTOTARGET_DELAY = "firstfinder_autotarget_delay"  # secondes apres l'arrivee
K_AUTOTARGET_SPEED = "firstfinder_autotarget_speed"  # vitesse : selection du systeme (ouverture, recherche, resultats), en %
K_AUTOTARGET_SPEED_VAL = "firstfinder_autotarget_speed_val"  # vitesse : touches suivantes (vol de la camera, icones, validation), en %
K_ROUTE_MODE = "firstfinder_route_mode"          # auto / rapide / eco / neutrons (fenetre)
K_WIN_BIO_DETAIL = "firstfinder_win_bio_detail"  # detail des especes dans la fenetre EDMC
# 0.42.0 : chances de non decouverte (chances.py)
K_EXPLORE_MIN = "firstfinder_explore_min"          # Partir explorer : distance mini a Sol (al)
K_CHANCE_MIN = "firstfinder_chance_min"            # chance mini (%) pour un detour de l'itineraire
K_SWITCH = "firstfinder_switch_on_known"           # bascule au candidat suivant si deja decouvert


K_HONK = "firstfinder_honk"
K_BOXEL_HUNT = "firstfinder_boxel_hunt"  # 1.1.39 : recherche de boxels en chaine dans la carte (experimental)


K_HONKKEY = "firstfinder_honk_key"


K_HONKHOLD = "firstfinder_honk_hold"


K_HONKDELAY = "firstfinder_honk_delay"


K_HNX = "firstfinder_hnx"


K_HNY = "firstfinder_hny"


# 0.72.0 : « bubble » fusionne dans « around » (bordereau « À découvrir près de toi »)
BLOCKS = ("notes", "around", "route", "poi")


BLOCK_LABELS = {
    "notes": _L('Message / system (top card)'), "around": _L('To discover near you'),
    "route": _L('Suggested route'),
    "poi": _L('Worth a look (points of interest)'),
}


# decalage de chaque bloc (x, y) pour chaque mode : v = vertical, h = horizontal
K_BLK = {(m, b, a): f"firstfinder_blk_{m}_{b}_{a}" for m in "vh" for b in BLOCKS for a in "xy"}


K_MAXW = "firstfinder_maxw"
K_O_BANNER = "firstfinder_o_banner"  # bandeau « SYSTEME NON DECOUVERT » a l'arrivee
K_O_FOLD = "firstfinder_o_fold"  # overlay plie (1re ligne) ; touches de K_FOLD_KEYS : deplie
K_FOLD_KEYS = "firstfinder_fold_keys"  # touches qui deplient l'overlay, separees par des virgules
FOLD_KEYS_DEFAULT = "Ctrl, Alt, Maj"
K_SND_BIO = "firstfinder_snd_bio"  # son quand le FSS trouve de la bio (0.62.0)
K_SND_WORLD = "firstfinder_snd_world"  # son pour tellurique / aquatique / ammoniaque scanne
K_SND_VOL = "firstfinder_snd_vol"  # volume des sons, en %
# points d'interet du systeme actuel (0.69.0, demande de l'auteur) : carte « À voir »
K_POI = "firstfinder_poi"  # afficher la carte
K_POI_SHIP = "firstfinder_poi_ship"  # dans le cockpit
K_POI_SYSMAP = "firstfinder_poi_sysmap"  # dans la carte du systeme
K_POI_SND = "firstfinder_poi_snd"  # son doux pour un point rare
K_POI_SYS = "firstfinder_poi_sys"  # 1) signaux du systeme
K_POI_MATS = "firstfinder_poi_mats"  #    + emissions degradees / codees (materiaux courants)
K_POI_SURF = "firstfinder_poi_surf"  # 2) signaux sur les planetes
K_POI_PLAN = "firstfinder_poi_plan"  # 3) planetes remarquables, avec le detail ci-dessous
K_POI_RARE = "firstfinder_poi_rare"  #    mondes rares et terraformables
K_POI_RINGS = "firstfinder_poi_rings"  #    anneaux
K_POI_MOON = "firstfinder_poi_moon"  #    lunes de lunes
K_POI_CLOSE = "firstfinder_poi_close"  #    orbites tres serrees (aussi etoiles jumelles)
K_POI_FAST = "firstfinder_poi_fast"  #    rotation rapide
K_POI_ATMO = "firstfinder_poi_atmo"  #    posables avec atmosphere
K_POI_GRAV = "firstfinder_poi_grav"  #    gravite forte
K_POI_STAR = "firstfinder_poi_star"  # 4) etoiles rares
K_POI_SPANSH = "firstfinder_poi_spansh"  # 5) systemes connus : corps de Spansh
POI_DEFAULTS = {
    K_POI: 1, K_POI_SHIP: 1, K_POI_SYSMAP: 1, K_POI_SND: 1, K_POI_SYS: 1, K_POI_MATS: 0,
    K_POI_SURF: 1, K_POI_PLAN: 1, K_POI_RARE: 1, K_POI_RINGS: 1, K_POI_MOON: 1, K_POI_CLOSE: 1,
    K_POI_FAST: 1, K_POI_ATMO: 1, K_POI_GRAV: 0, K_POI_STAR: 1, K_POI_SPANSH: 1,
}
POI_NAMES = {
    K_POI: "poi", K_POI_SHIP: "poi_ship", K_POI_SYSMAP: "poi_sysmap", K_POI_SND: "poi_snd",
    K_POI_SYS: "poi_sys", K_POI_MATS: "poi_mats", K_POI_SURF: "poi_surf", K_POI_PLAN: "poi_plan",
    K_POI_RARE: "poi_rare", K_POI_RINGS: "poi_rings", K_POI_MOON: "poi_moon",
    K_POI_CLOSE: "poi_close", K_POI_FAST: "poi_fast", K_POI_ATMO: "poi_atmo",
    K_POI_GRAV: "poi_grav", K_POI_STAR: "poi_star", K_POI_SPANSH: "poi_spansh",
}
K_FSS_AUTO = "firstfinder_fss_auto"  # ouverture auto du FSS ~1 s apres le klaxon (non decouvert)
K_FSS_SPECTRE = "firstfinder_fss_spectre"  # lecture du spectre du FSS par capture (types presents)
K_CARDW = "firstfinder_cardw"  # largeur fixe des cartes de l'overlay (0 = selon le texte)


K_HORIZ = "firstfinder_horiz"


K_HALIGN = "firstfinder_halign"


K_OVL_GAL = "firstfinder_ovl_gal"
# 1.2.7 (souhait de l'auteur) : carte galactique : bandeaux caches, visibles a gauche seulement
# tant qu'une touche de depliage (K_FOLD_KEYS) est tenue ; prioritaire sur K_OVL_GAL
K_GAL_HOLD = "firstfinder_gal_hold"


K_OVL_SYS = "firstfinder_ovl_sys"


# Infos du systeme actuel (bio ici) : seulement dans la carte du systeme
K_HERE_SYSMAP = "firstfinder_here_sysmap"
K_HERE_COMPACT = "firstfinder_here_compact"
# Ou afficher la bio du systeme actuel (onglet Overlay > Bio)
K_BIO_SHIP = "firstfinder_bio_ship"
K_BIO_SRV = "firstfinder_bio_srv"
K_BIO_FOOT = "firstfinder_bio_foot"
K_BIO_SYS = "firstfinder_bio_sys"
K_BIO_GAL = "firstfinder_bio_gal"
K_BIO_SAA = "firstfinder_bio_saa"  # 1.1.10 : mode scan de planete (sondes DSS)
# Ou afficher le radar (jamais dans les cartes)
K_RADAR_SHIP = "firstfinder_radar_ship"
K_RADAR_SRV = "firstfinder_radar_srv"
K_RADAR_FOOT = "firstfinder_radar_foot"


K_SHIPPROF = "firstfinder_shipprof"


K_DETAIL_BELOW = "firstfinder_detail_below"


K_O_STAR = "firstfinder_o_star"
# 1.1.12 (demande de l'auteur) : lignes du bordereau du systeme, chacune masquable
K_O_PLANETS = "firstfinder_o_planets"   # ligne « Planètes : » / « Spectre : »
K_O_BIO = "firstfinder_o_bio"           # ligne « Bio » et ses planetes « ▸ »
K_O_SCANS = "firstfinder_o_scans"       # ligne « Scans planètes »


K_NY = "firstfinder_ny"


ROUTE_LOOKAHEAD = 6


ROUTE_RADIUS = 60.0


ROUTE_CACHE_TTL = 3600


ROUTE_CACHE_MAX = 80


MAX_SHORTCUT = 5


FLAG2_IN_TAXI = 1 << 1
# A pied dans une station (y compris un port planetaire), un hangar ou un hall social
FLAG2_IN_STATION = (1 << 3) | (1 << 13) | (1 << 14)
FLAG_DOCKED = 1 << 0


PM_REMOVE = 0x0001


K_SCOOP = "firstfinder_scoop_only"


K_STARCHECK = "firstfinder_starcheck"


K_STARPASTE = "firstfinder_starpaste"


K_SCOOP_UNK = "firstfinder_scoop_unknown"
# 1.2.0 (choix de l'auteur) : carte de vente, ce que l'on veut vendre (1 = coche, par defaut)
K_SELL_UC = "firstfinder_sell_uc"   # Cartographie universelle (donnees d'exploration)
K_SELL_VG = "firstfinder_sell_vg"   # Vista Genomics (exobiologie)
# 0.68.0 (souhait de l'auteur) : filtre par type d'etoile (bulle, detours, boxels, saut auto).
# Une case par classe, rangees par groupe ; la case du groupe coche ou decoche tout le groupe.
STAR_ROWS = (
    (_L('Scoopable'), ("O", "B", "A", "F", "G", "K", "M")),
    (_L('Brown dwarfs'), ("L", "T", "Y")),
    (_L('Proto-stars'), ("TTS", "AeBe")),
    ("Wolf-Rayet", ("W", "WN", "WNC", "WC", "WO")),
    (_L('Carbon'), ("C", "CN", "CJ", "CH", "CHd", "CS", "MS", "S")),
    (_L('White dwarfs'), ("D", "DA", "DAB", "DAO", "DAZ", "DAV", "DB", "DBZ", "DBV",
                         "DO", "DOV", "DQ", "DC", "DCV", "DX")),
    (_L('Neutron stars / black holes'), ("N", "H", "SMBH")),
)
STAR_CLASSES = tuple(c for _g, classes in STAR_ROWS for c in classes)
# couleur du texte « Étoile X » dans l'overlay = couleur reelle de l'etoile (souhait de l'auteur,
# 2026-12-12) ; classes absentes : couleur de leur premiere lettre (W*, D*, C*), sinon blanc
STAR_COLORS = {
    "O": "#8fb4ff", "B": "#a9c8ff", "A": "#dfe8ff", "F": "#fff3d6", "G": "#ffe04a",
    "K": "#ffa940", "M": "#ff6b4a", "L": "#d0605a", "T": "#b0607e", "Y": "#9a6a9a",
    "TTS": "#ffc37a", "AeBe": "#ffd9a0", "W": "#7fd8ff", "C": "#ff5a3c", "S": "#ff7a50",
    "MS": "#ff7a50", "D": "#eef3ff", "N": "#b8e0ff", "H": "#b09cff", "SMBH": "#b09cff",
}
# classes refusees, separees par des espaces ; jamais reglee = reprise de K_SCOOP
K_ST_OFF = "firstfinder_st_off"


K_OVL_SHIP = "firstfinder_ovl_ship"


K_OVL_SRV = "firstfinder_ovl_srv"


K_OVL_FOOT = "firstfinder_ovl_foot"


try:  # module d'EDMC explicitement autorise par PLUGINS.md
    import edmc_data as _edmc_data
except ImportError:  # pragma: no cover - hors EDMC
    _edmc_data = None


def _edmc_flag(name: str, default: int) -> int:
    value = getattr(_edmc_data, name, default) if _edmc_data else default
    return value if isinstance(value, int) else default


FLAG_SUPERCRUISE = _edmc_flag("FlagsSupercruise", 1 << 4)
FLAG_ANALYSIS = _edmc_flag("FlagsAnalysisMode", 1 << 27)  # HUD en mode Analyse


FLAG_HARDPOINTS = _edmc_flag("FlagsHardpointsDeployed", 1 << 6)


FLAG_MAIN_SHIP = _edmc_flag("FlagsInMainShip", 1 << 24)


FLAG_FIGHTER = _edmc_flag("FlagsInFighter", 1 << 25)


FLAG_SRV = _edmc_flag("FlagsInSRV", 1 << 26)


FLAG2_ON_FOOT = _edmc_flag("Flags2OnFoot", 1 << 0)


K_VERIFYHOUR = "firstfinder_verify_hour"


DEFAULT_KEYS = {
    K_NEXTKEY: "Alt+C",
    K_DEADKEY: "Alt+X",
    K_REPEATKEY: "Alt+W",
}


DEFAULT_EXTRA = {
    K_KEY_SCAN: "Ctrl+Shift+B",
    K_KEY_OVL: "Ctrl+Shift+O",
    K_KEY_ANALYSIS: "Ctrl+Shift+A",
    K_KEY_EXPLORE: "",  # non attribuee par defaut
    K_KEY_TARGET: "Ctrl+Shift+J",
    K_KEY_HERE: "Ctrl+Shift+C",
    K_KEY_DEST: "Ctrl+Shift+D",
}


# anciennes valeurs par defaut (deja enregistrees dans la config) : migrees
OLD_DEFAULT_KEYS = {
    K_NEXTKEY: {"ctrl+shift+n", "ctrl+shift+w"},
    K_DEADKEY: {"ctrl+shift+x"},
    K_REPEATKEY: {"ctrl+shift+r", "ctrl+shift+c"},
}


# touches physiques de la rangee du bas, main gauche (AZERTY : W X C ; QWERTY : Z X C) :
# C = index (suivant), X = majeur (introuvable), W/Z = annulaire (repeter)
DEFAULT_SCANCODES = {K_NEXTKEY: 0x2E, K_DEADKEY: 0x2D, K_REPEATKEY: 0x2C}


MOD_WIN = 0x0008


PROPOSED_TTL = 900


PASTE_DELAY = 0.12


ERROR_TTL_VERIFY = 120


VERIFY_SAVE_EVERY = 20


MAX_BLOCK = 90.0


RL_RESERVE = 5


BACKOFF_BASE = 30


BACKOFF_MAX = 900


KNOWN_MAX = 20000


LOCAL_HOSTS = ("127.0.0.1", "localhost", "::1")


LABELS = {"edsm": "EDSM", "spansh": "Spansh"}


ORANGE = "#ffb347"


GREEN = "#7CFC00"


WHITE = "#ffffff"


GREY = "#aaaaaa"


RED = "#ff6060"


_VK_MODS = (0x10, 0x11, 0x12, 0x5B, 0x5C)  # Maj, Ctrl, Alt, Win gauche/droite


SC_SHIFT = 0x2A


SC_ALT = 0x38


SC_CTRL = 0x1D


SC_V = 0x2F


SC_ENTER = 0x1C


_NAMED_VK = {
    "enter": 0x0D, "entree": 0x0D, "espace": 0x20, "space": 0x20, "tab": 0x09,
    "haut": 0x26, "up": 0x26, "bas": 0x28, "down": 0x28,
    "gauche": 0x25, "left": 0x25, "droite": 0x27, "right": 0x27,
    "pgup": 0x21, "pgdn": 0x22, "inser": 0x2D, "insert": 0x2D,
    "suppr": 0x2E, "del": 0x2E, "origine": 0x24, "home": 0x24,
    "fin": 0x23, "end": 0x23,
    "numplus": 0x6B, "numminus": 0x6D, "nummul": 0x6A, "numdiv": 0x6F,
}


_COMBO_MODS = {
    "ctrl": MOD_CONTROL, "control": MOD_CONTROL, "alt": MOD_ALT,
    "shift": MOD_SHIFT, "maj": MOD_SHIFT, "win": MOD_WIN,
}


# combinaisons qu'on ne detourne jamais : copier/coller, fermer, changer de fenetre...
_RESERVED = (
    {(MOD_CONTROL, ord(c)) for c in "CVXAZY"}
    | {(MOD_ALT, 0x73), (MOD_ALT, 0x09), (MOD_ALT, 0x1B), (MOD_ALT, 0x20),
       (MOD_CONTROL, 0x1B), (MOD_CONTROL | MOD_ALT, 0x2E)}
)


_MOD_KEYSYMS = {
    "Control_L": "ctrl", "Control_R": "ctrl", "Shift_L": "shift", "Shift_R": "shift",
    "Alt_L": "alt", "Alt_R": "alt", "Meta_L": "alt", "Meta_R": "alt",
    "ISO_Level3_Shift": "alt", "Super_L": "win", "Super_R": "win",
}


_IGNORED_KEYSYMS = {"Caps_Lock", "Num_Lock", "Scroll_Lock", "Shift_Lock"}


_VK_CAPTURE = {
    0x0D: "Enter", 0x20: "Space", 0x09: "Tab", 0x26: "Up", 0x28: "Down", 0x25: "Left",
    0x27: "Right", 0x21: "PgUp", 0x22: "PgDn", 0x2D: "Insert", 0x2E: "Del", 0x24: "Home",
    0x23: "End", 0x6B: "NumPlus", 0x6D: "NumMinus", 0x6A: "NumMul", 0x6F: "NumDiv",
}


# Maj + pave numerique (verrouillage numerique actif) = touches de navigation
NUMPAD_NAV = {1: 0x23, 2: 0x28, 3: 0x22, 4: 0x25, 5: 0x0C, 6: 0x27, 7: 0x24, 8: 0x26, 9: 0x21}


NAV_NAMES = {1: "End", 2: "Down", 3: "PgDn", 4: "Left", 5: "Centre", 6: "Right",
             7: "Home", 8: "Up", 9: "PgUp"}  # 1.2.23 : en anglais, traduits par _L


ORANGE_ED = "#ff7100"


ORANGE_DIM = "#7a3600"


PANEL_BG = "#0b0e12"


LAYOUT_KEYS = {
    K_NX: "nx", K_NY: "ny", K_HORIZ: "horiz", K_HALIGN: "halign",
    K_OVSCALE: "scale", K_MAXW: "maxw",
}


LAYOUT_KEYS.update({K_HNX: "hnx", K_HNY: "hny"})


LAYOUT_KEYS.update({key: f"b_{m}_{b}_{a}" for (m, b, a), key in K_BLK.items()})


# ----------------------------------------------------------------- Overlay integre
NATIVE_KEY = "#010203"  # couleur rendue transparente


CARD_BG = "#11171a"  # graphite (0.38.0)

# 0.60.0 (souhait de l'auteur) : mondes importants en couleur dans les lignes Planètes/Spectre/Scans
WORLD_COLORS = {"elw": "#4dff88", "ww": "#4fa8ff"}


def world_role(text: str) -> str | None:
    """Role de couleur d'un type de planete : tellurique -> vert, aquatique -> bleu."""
    low = str(text).lower()
    if "tellurique" in low:
        return "elw"
    if "aquatique" in low and "géante" not in low:
        return "ww"
    return None


# 0.70.0 (souhait de l'auteur) : une couleur par genre biologique, sur le nom du bio dans le bordereau.
# Teintes inspirees des couleurs d'ED Outrider (VARIANT_COLOURS), choisies pour rester lisibles sur
# le fond graphite et distinctes des couleurs des planetes (cyan), des prix (jaune) et du total (rouge).
GENUS_COLORS = {
    "Fonticulua": "#9cc8ff", "Stratum": "#e05a7a", "Tussock": "#a6e04a", "Concha": "#ff8fc0",
    "Cactoida": "#5cc95c", "Clypeus": "#c8a2f0", "Fumerola": "#ff9a6a", "Recepta": "#d2b04c",
    "Aleoida": "#3cc98a", "Osseus": "#e6dcc0", "Tubus": "#b070e0", "Frutexa": "#a3bf8f",
    "Bacterium": "#6a9cff", "Electricae": "#8a7dff", "Fungoida": "#c25a8f",
    "Crystalline Shards": "#6fe3d8", "Amphora Plant": "#4fb0c0", "Brain Trees": "#ffb48a",
    "Sinuous Tubers": "#c99ad6", "Anemone": "#e85ad8", "Bark Mounds": "#b88a5a", "Radicoida": "#a8adb3",
}
# roles de couleur « g:<genre> » pour les lignes en morceaux (texte, role)
GENUS_ROLES = {f"g:{g}": c for g, c in GENUS_COLORS.items()}


def genus_role(text: str) -> str | None:
    """Role de couleur d'un genre ou d'une espece (« Stratum Tectonicas » -> « g:Stratum »)."""
    t = str(text or "").strip()
    for g in sorted(GENUS_COLORS, key=len, reverse=True):
        if t == g or t.startswith(g + " "):
            return f"g:{g}"
    return None


# 1.2.12 (souhait de l'auteur) : couleurs reelles des plantes (noms de variantes d'ExploData),
# proches de celles du jeu mais assez claires pour le fond graphite (#11171a) : le nom de
# l'espece est ecrit dans la couleur a chercher au sol, sans jamais ecrire le nom de la couleur.
PLANT_COLORS = {
    "Amethyst": "#b98cff", "Aquamarine": "#6fe8c8", "Blue": "#4f8cff", "Cobalt": "#5d7dff",
    "Cyan": "#3fe0ff", "Emerald": "#2fd27c", "Gold": "#ffc93a", "Green": "#5fe35f",
    "Grey": "#a9b3b8", "Indigo": "#8a7bff", "Lime": "#c2f23d", "Magenta": "#ff4fd8",
    "Maroon": "#d0606a", "Mauve": "#d69ad9", "Mulberry": "#d0629f", "Ocher": "#d9a440",
    "Orange": "#ff8c33", "Peach": "#ffb48f", "Red": "#ff4b4b", "Sage": "#a9c79b",
    "Teal": "#2fc4b2", "Turquoise": "#52ecdf", "White": "#f4f4f4", "Yellow": "#ffec4d",
}
PLANT_ROLES = {f"p:{c}": h for c, h in PLANT_COLORS.items()}


CARD_EDGE = "#1f4a52"  # bord cyan


CARD_SEP = "#21393f"


TXT_MAIN = "#f0f7f8"


TXT_DIM = "#8eaab2"
TXT_SEP = "#4a6a72"  # separateurs « · » des lignes Planetes/Spectre (0.61.0)
ED_ORANGE = "#ff7100"  # orange Elite Dangerous : nom du systeme (0.72.1, souhait de l'auteur)
ED_ORANGE_LIGHT = "#ffa04d"  # orange ED plus clair : destination de l'itineraire (0.72.3, l'auteur)
ALERT_RED = "#ff3b3b"  # 1.2.15 : alerte carburant de la carte Itineraire (demande de l'auteur)
STATE_GREY = "#6b777c"  # 1.1.37 : voyant gris (examen / analyse pas finis), choix de l'auteur
SYS_DOT = "#4dff88"  # point vert devant « Systeme : » (0.61.0, souhait de l'auteur)


# 0.74.0 (aperçus validés par l'auteur) : chaque thème a sa propre matière de carte (fond, bord,
# filets, textes, coins). Le thème par défaut garde le graphite à bord cyan ci-dessus.
SKIN_DEFAULT: dict[str, object] = {
    "bg": CARD_BG, "edge": CARD_EDGE, "sep": CARD_SEP, "main": TXT_MAIN, "dim": TXT_DIM,
    "tsep": TXT_SEP, "radius": 12,
}
THEME_SKINS: dict[str, dict[str, object]] = {
    "Orange ED (HUD)": {"bg": "#150d06", "edge": "#7a3c12", "sep": "#3b2210", "main": "#fff2e4", "dim": "#c9a07e", "tsep": "#6e4a30", "radius": 5},
    "Bleu glacier (HUD bleu)": {"bg": "#08131b", "edge": "#3b7c98", "sep": "#17384a", "main": "#eef8ff", "dim": "#93b8cc", "tsep": "#3d6478", "radius": 14},
    "Vert militaire (HUD vert)": {"bg": "#0c1209", "edge": "#45632c", "sep": "#223018", "main": "#eff5e2", "dim": "#a3b78d", "tsep": "#526a42", "radius": 3},
    "Rouge alerte (HUD rouge)": {"bg": "#170808", "edge": "#7a1f1f", "sep": "#3d1414", "main": "#fff0ee", "dim": "#d3a29c", "tsep": "#7a4040", "radius": 3},
    "Violet Thargoid": {"bg": "#120b1b", "edge": "#55347c", "sep": "#2b1c40", "main": "#f6f0ff", "dim": "#b1a0cc", "tsep": "#5a4878", "radius": 18},
    "Empire (or)": {"bg": "#16110a", "edge": "#7a6128", "sep": "#33291a", "main": "#fffaf0", "dim": "#c6b892", "tsep": "#6a5d3e", "radius": 8},
    "Fédération (blanc-bleu)": {"bg": "#0a1325", "edge": "#335c9e", "sep": "#19294d", "main": "#ffffff", "dim": "#a3b5cf", "tsep": "#445a80", "radius": 10},
    "Alliance (turquoise)": {"bg": "#071815", "edge": "#22695d", "sep": "#123a33", "main": "#effffa", "dim": "#93c6bb", "tsep": "#3e6c64", "radius": 12},
}


ANALYSIS_SECTIONS = [
    ("state", _L('Status')), ("visit", _L('Systems to visit')), ("boxel", _L('Estimated boxels')),
    ("net", _L('Requests')), ("keys", _L('Shortcuts')), ("names", _L('Names only')),
]


# (cle de config, nom de variable, minimum, maximum) pour les reglages entiers
_INT_SETTINGS: list[tuple[str, str, int, int]] = [
    (K_OVERLAY, "overlay", 0, 1), (K_X, "x", 0, 100000), (K_Y, "y", 0, 100000),
    (K_LINESP, "linesp", 6, 40), (K_BIG, "big", 0, 1), (K_COMPACT, "compact", 0, 1),
    (K_EDSM, "edsm", 0, 1), (K_SPANSH, "spansh", 0, 1), (K_OUT, "outrider", 0, 1),
    (K_OUTPORT, "outport", 1024, 65535),
    (K_F_BODIES, "f_bodies", 0, 1), (K_F_SURFACE, "f_surface", 0, 1),
    (K_F_SIGNALS, "f_signals", 0, 1), (K_F_RINGS, "f_rings", 0, 1),
    (K_AUTO, "auto", 0, 1), (K_EDASTRO, "edastro", 0, 1),
    (K_HOTKEYS, "hotkeys", 0, 1), (K_HKMOD, "hkmod", 0, 1), (K_KILL, "kill", 0, 1),
    (K_NUMPAD, "numpad", 0, 1),
    (K_MINSCORE, "minscore", 0, 100), (K_DETOUR, "detour", 0, 300),
    (K_STOPS, "stops", 1, 20), (K_BOXEL, "boxel", 0, 1),
    (K_MAXGAPS, "maxgaps", 0, 20), (K_CHAIN, "chain", 1, 10),
    (K_BOXELROUTE, "boxelroute", 0, 1), (K_NEUTRON, "neutron", 0, 1),
    (K_AUTOPASTE, "autopaste", 0, 1), (K_PASTEENTER, "pasteenter", 0, 1),
    (K_PASTEMODE, "pastemode", 0, 1), (K_VERIFY, "verify", 0, 1),
    (K_ROUTE, "route", 0, 1), (K_ROUTESCAN, "routescan", 0, 1), (K_OVL_MAPS, "ovl_maps", 0, 1),
    (K_NATIVE, "native", 0, 1), (K_OVSCALE, "ovscale", 60, 200), (K_OVALPHA, "ovalpha", 40, 100),
    (K_NX, "nx", -3000, 10000), (K_NY, "ny", 0, 10000),
    (K_PADY, "pady", 0, 40), (K_HONK, "honk", 0, 1), (K_HONKHOLD, "honkhold", 1, 10),
    (K_HONKDELAY, "honkdelay", 0, 30), (K_MAXW, "maxw", 0, 900), (K_CARDW, "cardw", 0, 1200), (K_O_BANNER, "o_banner", 0, 1), (K_FSS_SPECTRE, "fss_spectre", 0, 1), (K_FSS_AUTO, "fss_auto", 0, 1), (K_SND_BIO, "snd_bio", 0, 1), (K_SND_WORLD, "snd_world", 0, 1), (K_SND_VOL, "snd_vol", 0, 100), (K_O_FOLD, "o_fold", 0, 1), (K_HORIZ, "horiz", 0, 1),
    (K_HALIGN, "halign", 0, 2), (K_OVL_GAL, "ovl_gal", 0, 1), (K_GAL_HOLD, "gal_hold", 0, 1), (K_OVL_SYS, "ovl_sys", 0, 1), (K_HERE_COMPACT, "here_compact", 0, 1),
    (K_BIO_SHIP, "bio_ship", 0, 1), (K_BIO_SRV, "bio_srv", 0, 1), (K_BIO_FOOT, "bio_foot", 0, 1),
    (K_BIO_SYS, "bio_sys", 0, 1), (K_BIO_GAL, "bio_gal", 0, 1), (K_BIO_SAA, "bio_saa", 0, 1),
    (K_RADAR_SHIP, "radar_ship", 0, 1), (K_RADAR_SRV, "radar_srv", 0, 1), (K_RADAR_FOOT, "radar_foot", 0, 1),
    (K_SHIPPROF, "shipprof", 0, 1), (K_DETAIL_BELOW, "detailbelow", 0, 1), (K_O_STAR, "o_star", 0, 1), (K_O_PLANETS, "o_planets", 0, 1), (K_O_BIO, "o_bio", 0, 1), (K_O_SCANS, "o_scans", 0, 1), (K_BOXRANGE_MAX, "boxrangemax", 0, 1), (K_BOXRANGE, "boxrange", 10, 500),
    (K_O_TITLE, "o_title", 0, 1), (K_O_AROUND, "o_around", 0, 1), (K_O_BUBBLE, "o_bubble", 0, 1),
    (K_O_ROUTE, "o_route", 0, 1), (K_O_FUEL, "o_fuel", 0, 1), (K_O_STATE, "o_state", 0, 1),
    (K_O_TOAST, "o_toast", 0, 1), (K_O_SHORT, "o_short", 0, 1), (K_CHARW, "charw", 20, 100), (K_HKSCOPE, "hkscope", 0, 1), (K_CTRLPASTE, "ctrlpaste", 0, 1),
    (K_SKIN, "skin", 0, 1), (K_SKINBG, "skinbg", 0, 1), (K_SCOOP, "scoop", 0, 1), (K_STARCHECK, "starcheck", 0, 1), (K_STARPASTE, "starpaste", 0, 1), (K_SCOOP_UNK, "scoopunk", 0, 1), (K_OVL_SHIP, "ovl_ship", 0, 1),
    (K_OVL_SRV, "ovl_srv", 0, 1), (K_OVL_FOOT, "ovl_foot", 0, 1),
    (K_VERIFYMAX, "verifymax", 4, 60), (K_VERIFYHOUR, "verifyhour", 20, 1000),
    (K_LOOKUPS, "lookups", 10, 300), (K_RESULTS, "results", 1, 20),
    (K_RADIUS, "radius", 10, 100), (K_SCANMAX, "scanmax", 20, 800),
    (K_RL_EDSM, "rl_edsm", 5, 240), (K_RL_SPANSH, "rl_spansh", 5, 240),
    (K_RL_EDASTRO, "rl_edastro", 5, 240), (K_RL_GAP, "rl_gap", 2, 100),
    (K_RADAR, "radar", 0, 1), (K_RADAR_X, "radar_x", -10000, 10000),
    (K_RADAR_Y, "radar_y", 0, 10000), (K_RADAR_SIZE, "radar_size", 120, 500),
    (K_RADAR_RANGE, "radar_range", 0, 20000), (K_RADAR_TRACK, "radar_track", 0, 1),
    (K_RADAR_ALT, "radar_alt", 100, 20000), (K_RADAR_HEADUP, "radar_headup", 0, 1), (K_RADAR_BG, "radar_bg", 0, 100),
    (K_ROUTE_SPANSH, "route_spansh", 0, 1), (K_ROUTE_ECO, "route_eco", 0, 1),
    (K_ROUTE_SUPER, "route_super", 0, 1), (K_ROUTE_SUBST, "route_subst", 0, 1),
    (K_ROUTE_SCOOPONLY, "route_scooponly", 0, 1), (K_ROUTE_GAME, "route_game", 0, 1),
    (K_ROUTE_AHEAD, "route_ahead", 3, 60), (K_ROUTE_EXTRA, "route_extra", 0, 100),
    (K_ROUTE_HIGHWAY, "route_highway", 0, 1), (K_HIGHWAY_MIN, "highway_min", 200, 20000), (K_HIGHWAY_EFF, "highway_eff", 1, 100), (K_ROUTE_AUTOCOPY, "route_autocopy", 0, 1), (K_AUTOTARGET, "autotarget", 0, 1), (K_BOXEL_HUNT, "boxel_hunt", 0, 1), (K_HK_TARGET, "hk_target", 0, 1), (K_AUTOTARGET_DELAY, "autotarget_delay", 1, 30), (K_AUTOTARGET_SPEED, "autotarget_speed", 50, 800), (K_AUTOTARGET_SPEED_VAL, "autotarget_speed_val", 50, 800), (K_WIN_BIO_DETAIL, "win_bio_detail", 0, 1),
    (K_EXPLORE_MIN, "explore_min", 1000, 30000), (K_CHANCE_MIN, "chance_min", 0, 90), (K_SWITCH, "switch", 0, 1),
]


_INT_DEFAULTS: dict[str, int] = {
    K_OVERLAY: 1, K_X: 1050, K_Y: 300, K_LINESP: LINE_SPACING, K_BIG: 0,
    K_COMPACT: 1, K_EDSM: 1, K_SPANSH: 1, K_OUT: 0, K_OUTPORT: OUTRIDER_DEFAULT_PORT,
    K_F_BODIES: 1, K_F_SURFACE: 0, K_F_SIGNALS: 0, K_F_RINGS: 0, K_AUTO: 1, K_EDASTRO: 1, K_HOTKEYS: 1, K_HKMOD: 0, K_KILL: 0,
    K_NUMPAD: 0, K_MINSCORE: 45, K_DETOUR: 40, K_STOPS: 8, K_BOXEL: 0, K_MAXGAPS: 6,
    K_CHAIN: 4, K_BOXELROUTE: 1, K_NEUTRON: 0, K_AUTOPASTE: 1, K_PASTEENTER: 1,
    K_PASTEMODE: 0, K_VERIFY: 1, K_VERIFYMAX: 12, K_ROUTE: 1, K_ROUTESCAN: 1, K_OVL_MAPS: 0, K_NATIVE: 1, K_OVSCALE: 100,
    K_OVALPHA: 92, K_NX: 24, K_NY: 380, K_PADY: 0, K_HONK: 0, K_HONKHOLD: 5, K_HONKDELAY: 4, K_MAXW: 0, K_CARDW: 460, K_O_BANNER: 1, K_FSS_SPECTRE: 1, K_FSS_AUTO: 1, K_SND_BIO: 1, K_HK_TARGET: 1, K_SND_WORLD: 1, K_SND_VOL: 60, K_O_FOLD: 1, K_HORIZ: 1, K_HALIGN: 1, K_OVL_GAL: 0, K_GAL_HOLD: 1, K_OVL_SYS: 0, K_HERE_COMPACT: 1, K_BIO_SHIP: 0, K_BIO_SRV: 1, K_BIO_FOOT: 1, K_BIO_SYS: 1, K_BIO_GAL: 0, K_BIO_SAA: 1, K_RADAR_SHIP: 1, K_RADAR_SRV: 1, K_RADAR_FOOT: 1, K_SHIPPROF: 0, K_DETAIL_BELOW: 1, K_O_STAR: 1, K_O_PLANETS: 1, K_O_BIO: 1, K_O_SCANS: 1, K_BOXRANGE_MAX: 1, K_BOXRANGE: 50, K_O_TITLE: 1, K_O_AROUND: 1,
    K_O_BUBBLE: 1, K_O_ROUTE: 1, K_O_FUEL: 1, K_O_STATE: 1, K_O_TOAST: 1, K_O_SHORT: 1, K_CHARW: 46, K_HKSCOPE: 1, K_CTRLPASTE: 1, K_SKIN: 1, K_SKINBG: 1, K_SCOOP: 0, K_STARCHECK: 0, K_STARPASTE: 0, K_SCOOP_UNK: 1, K_OVL_SHIP: 1, K_OVL_SRV: 0, K_OVL_FOOT: 0, K_VERIFYHOUR: 240, K_LOOKUPS: 80, K_RESULTS: 8,
    K_RADIUS: 50, K_SCANMAX: 200, K_RL_EDSM: 10, K_RL_SPANSH: 30, K_RL_EDASTRO: 20,
    K_RL_GAP: 5,
    K_RADAR: 1, K_RADAR_X: -40, K_RADAR_Y: 160, K_RADAR_SIZE: 220, K_RADAR_RANGE: 0,
    K_RADAR_TRACK: 1, K_RADAR_ALT: 2500, K_RADAR_HEADUP: 0, K_RADAR_BG: 55, K_ROUTE_SPANSH: 1, K_ROUTE_ECO: 0, K_ROUTE_SUPER: 0, K_ROUTE_SUBST: 1, K_ROUTE_SCOOPONLY: 0, K_ROUTE_GAME: 1, K_ROUTE_AHEAD: 15, K_ROUTE_EXTRA: 20, K_ROUTE_HIGHWAY: 1, K_HIGHWAY_MIN: 1000, K_HIGHWAY_EFF: 60, K_ROUTE_AUTOCOPY: 1, K_AUTOTARGET: 1, K_AUTOTARGET_DELAY: 5, K_AUTOTARGET_SPEED: 100, K_AUTOTARGET_SPEED_VAL: 100, K_WIN_BIO_DETAIL: 0, K_EXPLORE_MIN: 6000, K_CHANCE_MIN: 5, K_SWITCH: 1,
}
# 1.1.32 (choix de l'auteur, 2026-12-15) : sa configuration devient le defaut d'installation, sauf
# positions (ecran), destination, vieux reglages, mode Avance des Reglages, detecteur auto,
# fermeture du jeu et limites des sites (Spansh 30/min, EDAStro 20/min), gardes prudents.
_INT_DEFAULTS.update({
    K_RESULTS: 3, K_RADIUS: 100, K_MINSCORE: 30, K_DETOUR: 30, K_STOPS: 20, K_BOXEL: 1,
    K_MAXGAPS: 20, K_NEUTRON: 1, K_SCOOP: 1, K_STARCHECK: 1, K_STARPASTE: 1, K_BOXRANGE: 500,
    K_O_TITLE: 0, K_OVL_MAPS: 1, K_OVL_GAL: 1, K_HORIZ: 0, K_SHIPPROF: 1, K_HONKHOLD: 8,
    K_F_SURFACE: 1, K_F_SIGNALS: 1, K_HERE_COMPACT: 0, K_RADAR_HEADUP: 1, K_BIO_SHIP: 1,
    K_ROUTE_SCOOPONLY: 1, K_AUTOTARGET_SPEED: 350, K_AUTOTARGET_SPEED_VAL: 500,
})
# 1.1.33 (audit, choix de l'auteur) : 60 systemes detailles au plus par analyse (au lieu de 200) :
# avec la bulle de 100 al, ~70 requetes Spansh par analyse au lieu de ~210.
_INT_DEFAULTS[K_SCANMAX] = 60
# 1.1.39 (choix de l'auteur, version hors registre) : tout ce qui envoie des touches au jeu sans que le
# joueur appuie est « Experimental », desactive par defaut, avec avertissement (Reglages > Experimental).
_INT_DEFAULTS.update({K_AUTOTARGET: 0, K_FSS_AUTO: 0, K_BOXEL_HUNT: 0, K_HONK: 0, K_KILL: 0})
# 1.1.45 (audit, choix de l'auteur) : le collage auto du boxel suivant apres une etoile non
# ravitaillable envoie Ctrl+V/Entree sans action du joueur -> Experimental, desactive par defaut.
_INT_DEFAULTS[K_STARPASTE] = 0


_INT_SETTINGS += [(K_HNX, "hnx", -3000, 10000), (K_HNY, "hny", -1000, 10000)] + [
    (key, f"blk_{m}_{b}_{a}", -3000, 3000) for (m, b, a), key in K_BLK.items()
]


_INT_DEFAULTS.update({K_HNX: 0, K_HNY: 8, **{key: 0 for key in K_BLK.values()}})
_INT_SETTINGS += [(key, name, 0, 1) for key, name in POI_NAMES.items()]
_INT_DEFAULTS.update(POI_DEFAULTS)
# 1.2.27 (demande de l'auteur) : onglet « À découvrir » : ce que montre la carte « À découvrir
# près de toi », trous noirs et Wolf-Rayet en tete avec leur son
K_TD_UNDISC = "firstfinder_td_undisc"    # ○ systemes non decouverts
K_TD_PARTIAL = "firstfinder_td_partial"  # ◐ partiels (planetes, bio, anneaux a scanner)
K_TD_GUESS = "firstfinder_td_guess"      # ★ noms devines (Alt+n)
K_TD_BH = "firstfinder_td_bh"            # ● trous noirs
K_TD_WR = "firstfinder_td_wr"            # ✦ Wolf-Rayet
K_TD_ONLY = "firstfinder_td_only"        # seulement les trous noirs et Wolf-Rayet
K_SND_BH = "firstfinder_snd_bh"          # son d'un nouveau trou noir
K_SND_WR = "firstfinder_snd_wr"          # son d'une nouvelle Wolf-Rayet
K_TD_PROB = "firstfinder_td_prob"        # 1.2.29 : ◇ probables (boxels f, g, h a 500 al)
# 1.2.46 (demande de l'auteur) : trous noirs et Wolf-Rayet (chacun ses cases) non decouverts,
# deja decouverts, ou les deux
K_TD_BH_NEW = "firstfinder_td_bh_new"
K_TD_BH_KNOWN = "firstfinder_td_bh_known"
K_TD_WR_NEW = "firstfinder_td_wr_new"
K_TD_WR_KNOWN = "firstfinder_td_wr_known"
TD_DEFAULTS = {K_TD_UNDISC: 1, K_TD_PARTIAL: 1, K_TD_GUESS: 1, K_TD_BH: 1, K_TD_WR: 1,
               K_TD_ONLY: 0, K_SND_BH: 1, K_SND_WR: 1, K_TD_PROB: 1,
               K_TD_BH_NEW: 1, K_TD_BH_KNOWN: 0, K_TD_WR_NEW: 1, K_TD_WR_KNOWN: 0}
TD_NAMES = {K_TD_UNDISC: "td_undisc", K_TD_PARTIAL: "td_partial", K_TD_GUESS: "td_guess",
            K_TD_BH: "td_bh", K_TD_WR: "td_wr", K_TD_ONLY: "td_only", K_SND_BH: "snd_bh",
            K_SND_WR: "snd_wr", K_TD_PROB: "td_prob",
            K_TD_BH_NEW: "td_bh_new", K_TD_BH_KNOWN: "td_bh_known",
            K_TD_WR_NEW: "td_wr_new", K_TD_WR_KNOWN: "td_wr_known"}
_INT_SETTINGS += [(key, name, 0, 1) for key, name in TD_NAMES.items()]
# 1.2.47 (demande de l'auteur) : portee des probables reglable, jusqu'a 1000 al (avant : 500 fixe)
K_TD_PROB_LY = "firstfinder_td_prob_ly"
_INT_SETTINGS += [(K_TD_PROB_LY, "td_prob_ly", 100, 1000)]
_INT_DEFAULTS[K_TD_PROB_LY] = 1000
# 1.2.48 (demande de l'auteur) : portee automatique selon la charge des verifications (case a part)
K_TD_PROB_AUTO = "firstfinder_td_prob_auto"
_INT_SETTINGS += [(K_TD_PROB_AUTO, "td_prob_auto", 0, 1)]
_INT_DEFAULTS[K_TD_PROB_AUTO] = 0
_INT_DEFAULTS.update(TD_DEFAULTS)


INT_NAMES = {key: name for key, name, _lo, _hi in _INT_SETTINGS}


# apparence des cartes appliquee quand on choisit le theme (les autres themes ne changent
# que les couleurs)
THEME_LOOKS: dict[str, dict[str, int]] = {
    "FirstFinder (compact, par défaut)": {
        K_SKIN: 1, K_SKINBG: 1, K_OVSCALE: 100, K_OVALPHA: 92, K_MAXW: 0, K_PADY: 0,
        K_DETAIL_BELOW: 1, K_CHARW: 46,
    },
}
