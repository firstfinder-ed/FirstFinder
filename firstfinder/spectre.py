"""Lecture du spectre du FSS (scanner de decouverte en mode analyse) par capture d'ecran.

Le jeu n'ecrit pas le spectre dans le journal : a l'ouverture du FSS dans un systeme non
decouvert, FirstFinder capture la barre « ANALYSE SPECTRALE FILTREE », repere les pics et en
deduit les types de planetes presents (au moins une planete par pic). Les positions des types
sur la barre ont ete relevees par l'auteur en jeu (2026-12-09). La capture est effacee quand on
quitte le systeme ; seules les positions des pics et les types trouves ensuite au scan sont
gardees dans donnees/fss/calibrage.jsonl pour affiner les zones.
"""
from __future__ import annotations

from .i18n import _L, tt
import json
import struct
import sys
import threading
import time
import zlib
from typing import Any

from .core import S, _data_dir, _setting_int, logger
from .constants import world_role, K_FSS_SPECTRE, K_FSS_AUTO

# position du curseur (fraction de la barre, de FAIBLE a ELEVE) ou le jeu affiche chaque type,
# et ecart toleré. 1.1.18 : recale sur donnees/fss/calibrage.jsonl (38 systemes scannes) apres un
# faux « tellurique » (pic 0,519 = rocheux glaces, Phielue II-Q d6-2) ; tellurique reel vu a 0,548. Les mondes precieux ont un
# ecart etroit : mieux vaut un « autre » qu'un faux tellurique. Les geantes gazeuses (pics vers
# 0,539 et 0,564) sont comptees « autre » pour ne pas passer pour un monde precieux.
ANCHORS: list[tuple[float, str, float]] = [
    (0.400, "métaux", 0.02),       # metal eleve 0,396-0,412
    (0.432, "rocheux", 0.012),     # 0,425-0,439
    (0.460, "glacé", 0.012),       # le plus frequent (0,460)
    (0.482, "glacé", 0.01),        # 2e pic des corps glaces (0,479-0,489)
    (0.513, "rocheux glacé", 0.01),  # 0,509-0,519
    (0.540, "autre", 0.004),       # geante gazeuse
    (0.548, "tellurique", 0.006),  # Phylur RU-G c10-12 1 (2026-12-13) : pic 0,5481
    (0.564, "autre", 0.003),       # geante gazeuse
    # ammoniaque pas encore vu dans un scan : releve de l'auteur au curseur (0,554) + le decalage
    # constate sur le tellurique (0,532 au curseur, 0,548 reel)
    (0.570, "ammoniaque", 0.004),
    (0.590, "aquatique", 0.02),    # 0,575-0,607
]
PRECIOUS = {"tellurique", "ammoniaque", "aquatique"}

# PlanetClass du journal -> libelle de la ligne (correction apres scan)
CLASS_LABEL = {
    "metal rich body": "métaux", "high metal content body": "métal élevé",
    "rocky body": "rocheux", "rocky ice body": "rocheux glacé", "icy body": "glacé",
    "earthlike body": "tellurique", "water world": "aquatique", "ammonia world": "ammoniaque",
}


def classify(frac: float) -> str:
    # 1.1.21 : parmi les types dont l'ecart tolere contient le pic, le plus proche. Avant, seul
    # le plus proche etait teste : l'ammoniaque (0,570, ±0,004) masquait un aquatique a 0,580.
    fits = [a for a in ANCHORS if abs(a[0] - frac) <= a[2]]
    return min(fits, key=lambda a: abs(a[0] - frac))[1] if fits else "autre"


# ----------------------------------------------------------------- Analyse de l'image
def _hud(px: bytes, i: int, strict: bool) -> bool:
    """Pixel du bleu du HUD (BGRA). strict : trace du signal, plus lumineux que le fond."""
    b, g, r = px[i], px[i + 1], px[i + 2]
    if strict:
        return b >= 70 and b > r + 50 and g * 2 > b
    return b >= 60 and b > r + 40


def analyze(px: bytes, w: int, h: int, scale: float = 1.0) -> dict[str, Any] | None:
    """Image BGRA (w x h, lignes de haut en bas) contenant la barre du spectre.
    Retour : {"peaks": [fraction...], "x0", "x1", "base"} ou None si la barre est introuvable."""
    stride = w * 4
    lines = []
    for y in range(h):
        row = y * stride
        n = sum(1 for x in range(0, w, 2) if _hud(px, row + x * 4, False))
        if n * 2 >= 0.45 * w:
            lines.append(y)
    if not lines:
        return None
    groups: list[list[int]] = []
    for y in lines:
        if groups and y - groups[-1][-1] <= 2:
            groups[-1].append(y)
        else:
            groups.append([y])
    if len(groups) < 2:
        return None
    base = groups[0][len(groups[0]) // 2]      # ligne du signal (la plus haute)
    axis = groups[1][len(groups[1]) // 2]      # axe gradue en dessous
    if not (8 * scale <= axis - base <= 120 * scale):
        return None
    row = axis * stride
    xs = [x for x in range(w) if _hud(px, row + x * 4, False)]
    x0, x1 = xs[0], xs[-1]
    span = x1 - x0
    if span < 0.3 * w:
        return None
    top = max(0, base - int(40 * scale))
    bottom = min(h, base + max(2, (axis - base) // 2))
    margin = int(0.012 * span)
    amp: dict[int, int] = {}
    for x in range(x0 + margin, x1 - margin):
        a = 0
        for y in range(top, base - 1):  # trace au-dessus de la ligne
            if _hud(px, y * stride + x * 4, True):
                a = base - y
                break
        for y in range(bottom - 1, base + 1, -1):  # et en dessous (avant les graduations)
            if _hud(px, y * stride + x * 4, True):
                a = max(a, y - base)
                break
        if a >= 3 * scale:
            amp[x] = a
    clusters: list[list[int]] = []
    gap = max(3, int(0.006 * span))
    for x in sorted(amp):
        if clusters and x - clusters[-1][-1] <= gap:
            clusters[-1].append(x)
        else:
            clusters.append([x])
    peaks = []
    for c in clusters:
        if c[-1] - c[0] < 2 * scale:
            continue  # point isole (etoile, poussiere) : pas une trace
        best = max(c, key=lambda x: amp[x])
        peaks.append(round((best - x0) / span, 4))
    return {"peaks": peaks, "x0": x0, "x1": x1, "base": base}


# ----------------------------------------------------------------- Capture (Windows)
def _region(cw: int, ch: int) -> tuple[int, int, int, int]:
    """Zone de la barre dans la fenetre du jeu (le HUD suit la hauteur, centre en largeur)."""
    half = int(0.42 * ch)
    x = max(0, cw // 2 - half)
    return x, int(0.70 * ch), min(cw - x, 2 * half), int(0.13 * ch)


def capture() -> tuple[bytes, int, int, float] | None:
    """Capture de la zone de la barre : (BGRA, largeur, hauteur, echelle) ou None."""
    if sys.platform != "win32":
        return None
    import ctypes
    from ctypes import wintypes
    user32, gdi32 = ctypes.windll.user32, ctypes.windll.gdi32
    try:
        user32.SetThreadDpiAwarenessContext.restype = ctypes.c_void_p
        user32.SetThreadDpiAwarenessContext.argtypes = [ctypes.c_void_p]
        old_ctx = user32.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))  # pixels reels
    except Exception:
        old_ctx = None
    user32.FindWindowW.restype = wintypes.HWND
    user32.GetForegroundWindow.restype = wintypes.HWND
    hwnd = user32.FindWindowW("FrontierDevelopmentsAppWinClass", None) or user32.GetForegroundWindow()
    rect = wintypes.RECT()
    if not hwnd or not user32.GetClientRect(hwnd, ctypes.byref(rect)):
        return None
    pt = wintypes.POINT(0, 0)
    user32.ClientToScreen(hwnd, ctypes.byref(pt))
    cw, ch = rect.right, rect.bottom
    if cw < 400 or ch < 300:
        return None
    rx, ry, w, h = _region(cw, ch)
    user32.GetDC.restype = ctypes.c_void_p
    user32.GetDC.argtypes = [ctypes.c_void_p]
    user32.ReleaseDC.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    gdi32.CreateCompatibleDC.restype = ctypes.c_void_p
    gdi32.CreateCompatibleDC.argtypes = [ctypes.c_void_p]
    gdi32.CreateCompatibleBitmap.restype = ctypes.c_void_p
    gdi32.CreateCompatibleBitmap.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
    gdi32.SelectObject.restype = ctypes.c_void_p
    gdi32.SelectObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    gdi32.BitBlt.argtypes = [ctypes.c_void_p] + [ctypes.c_int] * 4 + [ctypes.c_void_p] + [ctypes.c_int] * 2 + [wintypes.DWORD]
    gdi32.GetDIBits.argtypes = [ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT, wintypes.UINT,
                                ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT]
    gdi32.DeleteObject.argtypes = [ctypes.c_void_p]
    gdi32.DeleteDC.argtypes = [ctypes.c_void_p]
    screen = user32.GetDC(None)
    mem = gdi32.CreateCompatibleDC(screen)
    bmp = gdi32.CreateCompatibleBitmap(screen, w, h)
    old = gdi32.SelectObject(mem, bmp)
    try:
        gdi32.BitBlt(mem, 0, 0, w, h, screen, pt.x + rx, pt.y + ry, 0x00CC0020 | 0x40000000)
        header = struct.pack("<IiiHHIIiiII", 40, w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
        info = ctypes.create_string_buffer(header + b"\0" * 16)
        buf = ctypes.create_string_buffer(w * h * 4)
        if not gdi32.GetDIBits(mem, bmp, 0, h, buf, info, 0):
            return None
        return buf.raw, w, h, ch / 1440.0
    finally:
        gdi32.SelectObject(mem, old)
        gdi32.DeleteObject(bmp)
        gdi32.DeleteDC(mem)
        user32.ReleaseDC(None, screen)
        if old_ctx:
            try:
                user32.SetThreadDpiAwarenessContext(ctypes.c_void_p(old_ctx))
            except Exception:
                pass


def _save_png(path, px: bytes, w: int, h: int) -> None:
    """PNG sans bibliotheque (BGRA -> RGB), pour verifier la lecture."""
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        row = px[y * w * 4:(y + 1) * w * 4]
        for x in range(0, len(row), 4):
            raw += bytes((row[x + 2], row[x + 1], row[x]))

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    with open(path, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                 + chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b""))


# ----------------------------------------------------------------- Etat du systeme actuel
_lock = threading.Lock()
_early: dict[str, Any] = {"system": None, "labels": set()}  # scans avant la 1re lecture
_state: dict[str, Any] = {"system": None, "peaks": [], "types": [], "scanned": set(), "busy": False,
                         "auto_done": None, "neutron": None}
# 1.2.16 (demande de l'auteur) : sur une etoile a neutrons, le FSS auto attend la surcharge du FSD
# (JetConeBoost), puis environ 3 s (autotarget.BOOST_SETTLE), et passe juste avant le saut auto


def _dir():
    path = _data_dir() / "fss"
    try:
        path.mkdir(exist_ok=True)
    except OSError:
        pass
    return path


def enabled() -> bool:
    return bool(_setting_int(K_FSS_SPECTRE, 1))


def on_focus(gui_focus: int) -> None:
    """GuiFocus 9 = FSS ouvert : lecture du spectre, dans tous les systemes (souhait de l'auteur)."""
    if gui_focus != 9 or not enabled() or not S.current:
        return
    with _lock:
        if _state["busy"]:
            return
        _state["busy"] = True
    threading.Thread(target=_worker, args=(S.current,), name="FirstFinder-spectre", daemon=True).start()


def on_honk() -> None:
    """Klaxon fait (FSSDiscoveryScan) : les pics viennent d'apparaitre. FSS deja ouvert :
    lecture ; sinon, systeme non decouvert ou partiel : ouverture automatique du FSS (~1 s)."""
    if S.gui_focus == 9:
        on_focus(9)
        return
    if not enabled() or not _setting_int(K_FSS_AUTO, 0) or not S.current:
        return
    count, progress = S.body_count, S.honk_progress
    if S.arrival_disc.get(S.current) is True and not (
            isinstance(progress, (int, float)) and progress < 0.999):
        # 1.2.8 (demande de l'auteur) : systeme deja decouvert ET entierement connu : types tires
        # des bases (Spansh). Un systeme PARTIEL (detecteur < 100 %) a des corps a trouver : FSS ouvert.
        return
    if S.arrival_disc.get(S.current) is True and not _db_missing(count):
        # 1.2.25 (cas de l'auteur, 2026-12-19 04:20, autoroute a neutrons) : le detecteur compte ce
        # que LE JOUEUR connait, il est donc presque toujours sous 100 % dans un systeme connu et
        # le FSS s'ouvrait partout. Systeme deja decouvert : FSS seulement s'il manque des corps
        # dans les bases (definition de l'auteur d'un systeme partiel).
        logger.info(f"Spectre auto : {S.current} deja decouvert et connu des bases, FSS non ouvert")
        return
    if (isinstance(count, int) and count <= 1) or (
            isinstance(progress, (int, float)) and progress >= 0.999):
        # 1.1.27 (demande de l'auteur) : une etoile seule, ou detecteur a 100 % (le jeu a deja tout
        # trouve et scanne, par ex. 4 etoiles sans planete) : le FSS n'apprendrait rien
        logger.info(f"Spectre auto : {S.current} entierement trouve par le detecteur "
                    f"({count} corps), FSS non ouvert")
        return
    with _lock:
        if _state["busy"] or _state["auto_done"] == S.current:
            return
        _state["auto_done"] = S.current
        if neutron_here() and S.boosted_in != S.current:
            # 1.2.16 : etoile a neutrons, FSD pas encore surcharge : le FSS attendra JetConeBoost
            _state["neutron"] = S.current
            logger.info(f"Spectre auto : {S.current} est une etoile a neutrons, FSS apres la surcharge du FSD")
            return
        _state["busy"] = True
    S.spectre_busy = S.current  # le saut auto attend la fin de la lecture
    threading.Thread(target=_auto_worker, args=(S.current,), name="FirstFinder-spectre-auto",
                     daemon=True).start()


def _db_missing(total) -> bool:
    """1.2.25 : True si les bases (Spansh, EDSM...) listent moins de corps que le detecteur n'en
    annonce ; False si elles les ont tous, ou si on ne sait pas encore (pas de FSS au doute)."""
    if not isinstance(total, int) or total <= 0:
        return False
    with S.lock:
        info = S.cache.get(S.current or "")
    if not info:
        return False
    try:
        from .sources import _summary
        status, known, _names, _failed = _summary(info)
    except Exception:
        return False
    if status == "unknown":
        return True  # decouvert mais absent des bases : tout reste a trouver
    return status == "known" and isinstance(known, int) and known < total


def neutron_here() -> bool:
    """Etoile d'arrivee a neutrons (Scan de l'arrivee, sinon StarClass du StartJump)."""
    if not S.current:
        return False
    if S.arrival_class:
        return S.arrival_class == "N"
    sysname, cls = getattr(S, "jump_star", ("", "")) or ("", "")
    return bool(sysname) and sysname.lower() == S.current.lower() and cls == "N"


def neutron_pending() -> bool:
    """FSS auto en attente de la surcharge dans le systeme actuel."""
    return bool(S.current) and _state.get("neutron") == S.current


def on_boost() -> None:
    """JetConeBoost : FSS auto en attente sur cette etoile a neutrons -> il part environ 3 s apres
    (meme pause que le saut auto, BOOST_SETTLE), et le saut auto attend la fin de la lecture."""
    system = S.current
    with _lock:
        if not system or _state.get("neutron") != system or _state["busy"]:
            return
        _state["neutron"] = None
        _state["busy"] = True
    S.spectre_busy = system  # pose tout de suite : le saut auto ne passe pas avant le FSS
    threading.Thread(target=_boost_worker, args=(system,), name="FirstFinder-spectre-neutron",
                     daemon=True).start()


def cancel_neutron() -> None:
    """« Viser maintenant » (Ctrl+Maj+J) : le FSS en attente de la surcharge est abandonne
    (une lecture deja partie se termine, quelques secondes)."""
    with _lock:
        if _state.get("neutron"):
            logger.info(f"Spectre auto : attente de la surcharge abandonnee dans {_state['neutron']} (viser maintenant)")
        _state["neutron"] = None
        waiting = _state.get("boost_wait_sys")
    if waiting and S.spectre_busy == waiting:
        _state["boost_cancel"] = waiting


def _boost_worker(system: str) -> None:
    from .autotarget import BOOST_SETTLE
    started = False
    try:
        _state["boost_wait_sys"] = system
        _state["boost_cancel"] = None
        end = (getattr(S, "boosted_at", 0.0) or time.time()) + BOOST_SETTLE
        while time.time() < end:
            if S.current != system or _state.get("boost_cancel") == system or S.stop.is_set():
                logger.info(f"Spectre auto {system} : FSS apres surcharge annule")
                return
            time.sleep(0.1)
        _state["boost_wait_sys"] = None
        logger.info(f"Spectre auto {system} : FSD surcharge, ouverture du FSS")
        started = True
        _auto_worker(system, pause=0.0)  # libere busy et spectre_busy a la fin
    finally:
        _state["boost_wait_sys"] = None
        if not started:
            with _lock:
                _state["busy"] = False
            if S.spectre_busy == system:
                S.spectre_busy = ""


def _read_once(system: str) -> bool:
    """Une capture de la barre : pics ajoutes a l'etat du systeme ; True si la barre est lue."""
    shot = capture()
    if not shot:
        logger.info("Spectre FSS : capture impossible")
        return False
    px, w, h, scale = shot
    res = analyze(px, w, h, scale)
    if res is None:
        return False
    try:
        _save_png(_dir() / "capture.png", px, w, h)
    except OSError as ex:
        logger.debug("Capture du spectre non enregistree", exc_info=ex)
    with _lock:
        if _state["system"] != system:
            # 1.1.23 : corps deja scannes avant la 1re lecture (balayage auto a l'arrivee)
            early = set(_early["labels"]) if _early["system"] == system else set()
            _state.update(system=system, peaks=[], types=[], scanned=early)
        for p in res["peaks"]:
            if all(abs(p - q) > 0.01 for q in _state["peaks"]):
                _state["peaks"].append(p)
        _state["peaks"].sort()
        _state["types"] = _types_of(_state["peaks"])
    logger.info(f"Spectre FSS {system} : pics {res['peaks']} -> {_state['types']}")
    S.native_dirty = True
    return True


def _worker(system: str) -> None:
    try:
        for delay in (1.3, 1.4, 2.0):  # transition d'ouverture du FSS, puis confirmation
            time.sleep(delay)
            if S.gui_focus != 9 or S.current != system:
                break
            if not _read_once(system):
                logger.info("Spectre FSS : barre introuvable dans la capture")
    except Exception as ex:
        logger.debug("Lecture du spectre FSS ratee", exc_info=ex)
    finally:
        with _lock:
            _state["busy"] = False


FSS_ACTIONS = ("ExplorationFSSEnter", "ExplorationFSSQuit", "SetSpeedZero", "SetSpeed100")


def _foreground_class() -> str:
    """Classe de la fenetre au premier plan (diagnostic du FSS auto)."""
    try:
        import ctypes
        user32 = ctypes.windll.user32
        buf = ctypes.create_unicode_buffer(128)
        user32.GetClassNameW(user32.GetForegroundWindow(), buf, 128)
        return buf.value
    except Exception:
        return "?"


def _auto_worker(system: str, pause: float = 0.3) -> None:
    """Ouvre le FSS avec les touches du joueur, lit la barre des que possible, le referme."""
    keys = None
    locked = False
    try:
        if sys.platform != "win32":
            return
        from . import autotarget, binds
        from .honk import _honk_context_ok
        time.sleep(pause)  # fin du klaxon (le vrai blocage etait les gaz, regle par la touche 0 % tenue)
        ok, why = _honk_context_ok()
        if not ok:
            logger.info(f"Spectre auto non lance : {why}")
            return
        found, missing, _used = binds.load(FSS_ACTIONS)
        kb = found.get("ExplorationFSSEnter") or {}
        logger.info(f"Spectre auto : touche « Ouvrir le FSS » = {'+'.join(kb.get('mods', []) + [kb.get('key', '?')])}"
                    f" ({_used}), focus actuel {S.gui_focus}")
        if "ExplorationFSSEnter" in missing:
            S.toast = (_L('Auto spectrum: no KEYBOARD key for “Open FSS” in the game'), time.time() + 10)
            return
        locked = autotarget._LOCK.acquire(timeout=10)  # jamais en meme temps que le saut auto
        if not locked:
            return
        import ctypes
        from .inputsim import _wait_modifiers_released
        user32 = ctypes.windll.user32
        keys = autotarget._Keys(user32, found)
        _wait_modifiers_released(user32)
        t0 = time.time()
        read = False
        opened_at = None
        # 1) ouverture : le FSS est ouvert si le jeu le dit (Status.json GuiFocus 9) OU si la
        #    barre se lit deja a l'ecran (Status.json peut arriver en retard : un 2e appui
        #    refermerait alors le FSS). Trois essais espaces : juste apres le klaxon, le jeu
        #    ignorait la touche (log 2026-12-10).
        # le jeu n'ouvre le FSS que gaz a zero (trouve par l'auteur le 2026-12-10) ; avec une manette
        # des gaz, un simple appui sur « Vitesse 0 % » ne tient pas (l'axe reprend la main) :
        # la touche 0 % est TENUE pendant l'appui sur « Ouvrir le FSS », et la duree de maintien
        # avant l'appui augmente a chaque essai. Les durees reelles sont notees dans le log.
        from .inputsim import _scan_key

        def combo(action: str) -> list[tuple[int, bool]]:
            kb = found[action]
            return [binds.scan_of(m) for m in kb["mods"]] + [binds.scan_of(kb["key"])]

        def down(scs: list[tuple[int, bool]]) -> None:
            for sc in scs:
                _scan_key(user32, sc[0], False, 0.01, sc[1])

        def up(scs: list[tuple[int, bool]]) -> None:
            for sc in reversed(scs):
                _scan_key(user32, sc[0], True, 0.01, sc[1])

        zero = combo("SetSpeedZero") if "SetSpeedZero" in found else []
        fss = combo("ExplorationFSSEnter")
        if not zero:
            logger.info("Spectre auto : aucune touche CLAVIER pour « Vitesse 0 % » (SetSpeedZero)")
            S.toast = (_L('Auto spectrum: bind a KEYBOARD key to “Set speed to 0%” in the game'),
                       time.time() + 10)
        held_for = 0.0
        # mesures du 2026-12-10 (4 systemes) : 0,5 s de 0 % a toujours suffi au 1er essai,
        # ouverture 0,4-0,8 s apres l'appui, fermeture 0,9-1,0 s
        for attempt, before in enumerate((0.3, 0.6, 1.0, 2.0, 4.0)):
            if S.current != system:
                break
            if (getattr(S, "status_flags", 0) or 0) & ((1 << 17) | (1 << 30)):
                # 1.1.29 (cas de l'auteur, Prooe Hypue YV-O b12-12) : saut lance (FSD en charge) :
                # le jeu refuse le FSS, inutile d'insister pendant 20 s
                logger.info(f"Spectre auto {system} : FSD en charge, FSS auto abandonné")
                break
            try:
                if zero:
                    down(zero)
                z0 = time.time()
                time.sleep(before)
                down(fss)
                time.sleep(0.25)
                up(fss)
                tap_at = time.time()
                while time.time() - tap_at < 2.0 and S.current == system:
                    if S.gui_focus == 9:
                        opened_at = time.time()
                        break
                    if time.time() - tap_at > 0.6 and _read_once(system):
                        opened_at = time.time()
                        read = True
                        break
                    time.sleep(0.1)
                held_for = time.time() - z0
            finally:
                if zero:
                    up(zero)
            if opened_at is not None:
                logger.info(f"Spectre auto {system} : FSS ouvert à l'essai {attempt + 1} : 0 % tenu "
                            f"{before:.1f} s avant l'appui FSS, ouverture {opened_at - tap_at + 0.25:.1f} s "
                            f"après l'appui" + ("" if S.gui_focus == 9 else " (vu à l'écran avant Status.json)"))
                break
            logger.info(f"Spectre auto {system} : FSS pas ouvert (essai {attempt + 1}, 0 % tenu "
                        f"{held_for:.1f} s, focus {S.gui_focus})")
        # 2) lecture : la barre apparait apres l'animation d'ouverture
        if opened_at is not None and not read:
            time.sleep(0.15)
            while time.time() - opened_at < 3.5 and S.current == system and S.gui_focus == 9:
                if _read_once(system):
                    read = True
                    time.sleep(0.15)
                    _read_once(system)  # confirmation (pic encore en train de s'afficher)
                    break
                time.sleep(0.12)
        if opened_at is not None:
            # fermeture : touche « Quitter le FSS », sinon la meme touche qu'a l'ouverture ;
            # temps de fermeture mesure (log), nouvel appui si le jeu ne l'a pas pris
            quit_action = "ExplorationFSSQuit" if "ExplorationFSSQuit" in found else "ExplorationFSSEnter"
            if S.gui_focus == 9 or read:
                shown = time.time() - opened_at
                for n in range(3):
                    keys.tap(quit_action, hold=0.15)
                    q0 = time.time()
                    while time.time() - q0 < 1.5 and S.gui_focus == 9:
                        time.sleep(0.05)
                    if S.gui_focus != 9:
                        logger.info(f"Spectre auto {system} : FSS fermé {time.time() - q0:.1f} s après "
                                    f"l'appui ({n + 1} appui(s)), resté ouvert {shown:.1f} s")
                        break
                else:
                    logger.info(f"Spectre auto {system} : le FSS ne s'est pas refermé (3 appuis)")
        if "SetSpeedZero" in found:
            # gaz remis a 100 % en sortant (choix de l'auteur, 2026-12-10)
            if "SetSpeed100" in found:
                time.sleep(0.1)
                keys.tap("SetSpeed100", hold=0.15)
            else:
                logger.info("Spectre auto : aucune touche CLAVIER pour « Vitesse 100 % » (SetSpeed100)")
                S.toast = (_L('Auto spectrum: bind a KEYBOARD key to “Set speed to 100%” in the game'),
                           time.time() + 10)
        state = ("lu" if read else _L('FSS never opened') if opened_at is None
                 else _L('bar not found (FSS opened in {v1:.1f} s)').format(v1=opened_at - t0))
        logger.info(f"Spectre auto {system} : {state}, {time.time() - t0:.1f} s au total")
    except Exception as ex:
        logger.debug("Spectre auto rate", exc_info=ex)
    finally:
        if keys is not None:
            keys.release_all()
        if locked:
            from . import autotarget
            autotarget._LOCK.release()
        with _lock:
            _state["busy"] = False
        S.spectre_busy = ""


def _types_of(peaks: list[float]) -> list[str]:
    out: list[str] = []
    for p in peaks:
        t = classify(p)
        if t not in out:
            out.append(t)
    return out


def on_scan(entry: dict[str, Any]) -> None:
    """Planete scannee dans le systeme lu : confirme ou corrige le type."""
    cls = str(entry.get("PlanetClass") or "").lower()
    if not cls:
        return
    label = CLASS_LABEL.get(cls, "géante gazeuse" if "giant" in cls else cls)
    system = entry.get("StarSystem")
    with _lock:
        if system != _state["system"]:
            # 1.1.23 (retour de l'auteur) : un monde trouve par le balayage auto de l'arrivee (avant le
            # FSS) n'apparait plus en pic sur la barre ; on le garde pour la future lecture
            if _early["system"] != system:
                _early.update(system=system, labels=set())
            _early["labels"].add(label)
            return
        _state["scanned"].add(label)
    S.native_dirty = True


# sous-types Spansh (systemes connus) -> libelle de la ligne
_SUBTYPE = (
    ("earth", "tellurique"), ("water world", "aquatique"), ("ammonia", "ammoniaque"),
    ("high metal", "métal élevé"), ("metal-rich", "métaux"), ("metal rich", "métaux"),
    ("rocky ice", "rocheux glacé"), ("rocky", "rocheux"), ("icy", "glacé"), ("giant", "géante gazeuse"),
)


def _db_line(system: str) -> list[tuple[str, str]] | None:
    """Systeme connu, sans lecture du spectre : types et nombres tires des bases (Spansh)."""
    here = getattr(S, "here_bio", None) or {}
    dump = here.get("dump") if here.get("system") == system else None
    bodies = (dump or {}).get("bodies") or []
    counts: dict[str, int] = {}
    where: dict[str, list[str]] = {}  # mondes importants : position dans le systeme (« A 2 »)
    for b in bodies:
        if not isinstance(b, dict) or b.get("type") != "Planet":
            continue
        sub = str(b.get("subType") or "").lower()
        label = next((lab for key, lab in _SUBTYPE if key in sub), None)
        if label:
            counts[label] = counts.get(label, 0) + 1
            if label in PRECIOUS:
                name = str(b.get("name") or "")
                short = name[len(system):].strip() if name.lower().startswith(system.lower()) else name
                where.setdefault(label, []).append(short or name)
    if not counts:
        return None
    order = sorted(counts, key=lambda t: (t not in PRECIOUS, t))
    segs: list[tuple[str, str]] = [(_L('Planets:'), "head")]
    for i, t in enumerate(order):
        # 0.61.0 : separateur, type et nombre en trois couleurs (la ligne etait toute blanche)
        if i:
            segs.append(("·", "sep"))
        segs.append((tt(t.upper() if t in PRECIOUS else t), (world_role(t) or "precious") if t in PRECIOUS else "dim"))
        segs.append((str(counts[t]), "count"))
        if where.get(t):
            # 0.66.0 (souhait de l'auteur) : position des mondes importants, ex. « (A 2, B 1) »
            # sans espace (« B1 ») et en blanc (0.66.1, souhait de l'auteur)
            segs.append(("(" + ", ".join(sorted(n.replace(" ", "") for n in where[t])) + ")", "pos"))
    return segs


def line(system: str | None) -> list[tuple[str, str]] | None:
    """Segments (texte, role) de la ligne « Spectre » pour l'overlay, ou None."""
    with _lock:
        if not system:
            return None
        if _state["system"] != system or not (_state["types"] or _state["scanned"]):
            fallback = True
        else:
            fallback = False
    if fallback:
        return _db_line(system) if enabled() else None
    with _lock:
        types, scanned = list(_state["types"]), set(_state["scanned"])
    segs: list[tuple[str, str]] = [(_L('Spectrum:'), "head")]
    shown = [t for t in types if t != "autre"] + sorted(scanned - set(types))
    if "autre" in types:
        shown.append("autre")
    for i, t in enumerate(shown):
        mark = " ✓" if t in scanned else ""
        if i:
            segs.append(("·", "sep"))
        label = t.upper() if t in PRECIOUS else t
        segs.append((tt(label) + mark, (world_role(t) or "precious") if t in PRECIOUS else "dim"))
    return segs


def reset() -> None:
    """Systeme quitte : calibrage garde (positions et types scannes), capture effacee."""
    with _lock:
        st = dict(_state, scanned=set(_state["scanned"]))
        _state.update(system=None, peaks=[], types=[], scanned=set(), auto_done=None, neutron=None)
    try:
        if st["system"] and st["peaks"]:
            with open(_dir() / "calibrage.jsonl", "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"system": st["system"], "peaks": st["peaks"], "types": st["types"],
                                     "scanned": sorted(st["scanned"])}, ensure_ascii=False) + "\n")
        (_dir() / "capture.png").unlink(missing_ok=True)
    except OSError as ex:
        logger.debug("Nettoyage du spectre FSS rate", exc_info=ex)
