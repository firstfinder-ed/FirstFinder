"""Petits sons de decouverte (0.62.0, souhait de l'auteur) : bio trouvee au FSS, monde important scanne.

Sons fabriques ici (ondes sinus avec fondu, au format WAV en memoire) et joues sans bloquer
EDMC par PlaySound de Windows (winmm via ctypes ; winsound s'il existe). Aucun fichier externe.
Le Python d'EDMC n'a pas le module `wave` : l'en-tete WAV est ecrit a la main (0.63.2).
"""
from __future__ import annotations

from typing import Any
import math
import struct
import threading

from .constants import K_SND_BIO, K_SND_VOL, K_SND_WORLD
from .core import S, _setting_int, logger

RATE = 22050
# classes de planete du journal qui declenchent le son « monde important »
WORLD_CLASSES = {"earthlike body", "water world", "ammonia world"}

# (frequence Hz, duree s) ; 0 Hz = silence
TUNES = {
    "world": [(659, 0.08), (0, 0.02), (988, 0.08), (0, 0.02), (1319, 0.18)],  # carillon trois notes
}

_cache: dict[tuple[str, int], bytes] = {}
_heard: set[str] = set()  # corps deja signales (un seul son par corps)
_lock = threading.Lock()


def _goutte(volume: int) -> list[float]:
    """Son bio (0.68.1, choisi par l'auteur) : une goutte d'eau, un sinus qui glisse de 520 a 330 Hz.
    Crete a -15 dBFS pour 60 % (le kalimba de 0.65.2 saturait : trop fort et strident)."""
    peak = 0.18 * 32767 * max(0, min(100, volume)) / 60.0
    n = int(RATE * 0.45)
    raw: list[float] = []
    phase = 0.0
    for i in range(n):
        freq = 330 + 190 * math.exp(-i / (RATE * 0.05))
        phase += 2 * math.pi * freq / RATE
        raw.append(math.sin(phase) * min(1.0, i / (RATE * 0.012)) * math.exp(-i / (RATE * 0.12)))
    top = max(abs(v) for v in raw) or 1.0
    return [v / top * peak for v in raw]


def _updrop(f0: float, f1: float, dur: float) -> list[float]:
    """Goutte qui monte de f0 a f1 Hz (sinus pur, attaque 10 ms, extinction douce)."""
    out: list[float] = []
    phase = 0.0
    for i in range(int(RATE * dur)):
        phase += 2 * math.pi * (f1 - (f1 - f0) * math.exp(-i / (RATE * 0.04))) / RATE
        out.append(math.sin(phase) * min(1.0, i / (RATE * 0.01)) * math.exp(-i / (RATE * 0.10)))
    return out


def _deux_gouttes(volume: int) -> list[float]:
    """Son monde important (0.68.3, choisi par l'auteur) : deux gouttes qui montent, meme famille
    que le son bio mais a l'envers. Crete a -15 dBFS pour 60 % (l'ancien carillon etait strident)."""
    out = [0.0] * int(RATE * 0.7)
    for start, f0, f1, dur, k in ((0.0, 330, 440, 0.4, 1.0), (0.16, 440, 587, 0.45, 0.9)):
        o = int(RATE * start)
        for i, v in enumerate(_updrop(f0, f1, dur)):
            if o + i < len(out):
                out[o + i] += k * v
    peak = 0.18 * 32767 * max(0, min(100, volume)) / 60.0
    top = max(abs(v) for v in out) or 1.0
    return [v / top * peak for v in out]


def _point_interet(volume: int) -> list[float]:
    """Son des sites incontournables (1.2.19, choix de l'auteur « trois notes mysterieuses ») :
    re 294 Hz, la 220 Hz puis fa 175 Hz, graves et doux, qui descendent. Meme niveau que les
    gouttes (crete -15 dBFS pour 60 %), regle de l'auteur : grave et doux."""
    out = [0.0] * int(RATE * 1.5)
    for start, freq, k, length in ((0.0, 294.0, 1.0, 0.7), (0.2, 220.0, 0.9, 0.7), (0.4, 175.0, 0.85, 1.0)):
        o = int(RATE * start)
        for i in range(int(RATE * length)):
            if o + i >= len(out):
                break
            t = i / RATE
            env = min(1.0, i / (RATE * 0.015)) * math.exp(-t / 0.25)
            v = math.sin(2 * math.pi * freq * t) + 0.15 * math.sin(4 * math.pi * freq * t)
            out[o + i] += k * env * v
    peak = 0.18 * 32767 * max(0, min(100, volume)) / 60.0
    top = max(abs(v) for v in out) or 1.0
    return [v / top * peak for v in out]


def _norm(out: list[float], volume: int) -> list[float]:
    peak = 0.18 * 32767 * max(0, min(100, volume)) / 60.0
    top = max(abs(v) for v in out) or 1.0
    return [v / top * peak for v in out]


def _trou_noir(volume: int) -> list[float]:
    """Nouveau trou noir (1.2.27, demande de l'auteur) : une note grave qui tombe et s'eteint,
    comme aspiree (190 -> 70 Hz). Meme niveau que les gouttes (-15 dBFS pour 60 %)."""
    out: list[float] = []
    phase = 0.0
    for i in range(int(RATE * 1.4)):
        t = i / RATE
        phase += 2 * math.pi * (70 + 120 * math.exp(-t / 0.35)) / RATE
        env = min(1.0, i / (RATE * 0.03)) * math.exp(-t / 0.45)
        out.append(env * (math.sin(phase) + 0.3 * math.sin(2 * phase)))
    return _norm(out, volume)


def _wolf_rayet(volume: int) -> list[float]:
    """Nouvelle Wolf-Rayet (1.2.27) : etoile tres chaude, deux notes claires qui montent
    (mi 330 -> si 494 Hz) avec un leger scintillement."""
    out = [0.0] * int(RATE * 1.1)
    for start, freq, k, length in ((0.0, 330.0, 1.0, 0.6), (0.14, 494.0, 0.85, 0.9)):
        o = int(RATE * start)
        for i in range(int(RATE * length)):
            if o + i >= len(out):
                break
            t = i / RATE
            env = min(1.0, i / (RATE * 0.012)) * math.exp(-t / 0.22) * (1 + 0.15 * math.sin(2 * math.pi * 9 * t))
            out[o + i] += k * env * (math.sin(2 * math.pi * freq * t) + 0.2 * math.sin(4 * math.pi * freq * t))
    return _norm(out, volume)


def _wav(name: str, volume: int) -> bytes:
    key = (name, volume)
    if key in _cache:
        return _cache[key]
    amp = 32767 * max(0, min(100, volume)) / 100.0
    frames = bytearray()
    if name in ("bio", "world", "poi", "bh", "wr"):
        gen = {"bio": _goutte, "world": _deux_gouttes, "poi": _point_interet,
               "bh": _trou_noir, "wr": _wolf_rayet}[name]
        for v in gen(volume):
            frames += struct.pack("<h", max(-32767, min(32767, int(v))))
        return _store(key, bytes(frames))
    for freq, dur in TUNES[name]:
        n = int(RATE * dur)
        fade = max(1, int(RATE * 0.012))
        for i in range(n):
            if not freq:
                frames += struct.pack("<h", 0)
                continue
            env = min(1.0, i / fade, (n - i) / fade)
            # sinus + un peu d'harmonique : son doux, proche d'une clochette
            v = math.sin(2 * math.pi * freq * i / RATE) + 0.25 * math.sin(4 * math.pi * freq * i / RATE)
            frames += struct.pack("<h", int(amp * env * v / 1.25))
    return _store(key, bytes(frames))


def _store(key: tuple[str, int], pcm: bytes) -> bytes:
    # en-tete RIFF/WAVE : PCM 16 bits mono
    header = b"RIFF" + struct.pack("<I", 36 + len(pcm)) + b"WAVE" + b"fmt " + struct.pack(
        "<IHHIIHH", 16, 1, 1, RATE, RATE * 2, 2, 16) + b"data" + struct.pack("<I", len(pcm))
    _cache[key] = header + pcm
    return _cache[key]


SND_MEMORY = 0x0004
SND_NODEFAULT = 0x0002


def _play_bytes(data: bytes) -> None:
    try:
        import winsound
        winsound.PlaySound(data, winsound.SND_MEMORY | winsound.SND_NODEFAULT)
        return
    except ImportError:
        pass
    import ctypes
    buf = ctypes.create_string_buffer(data, len(data))
    ctypes.windll.winmm.PlaySoundW(buf, None, SND_MEMORY | SND_NODEFAULT)


def play(name: str) -> None:
    """Joue un son sans bloquer (fil separe)."""
    data = _wav(name, _setting_int(K_SND_VOL, 60))

    def run() -> None:
        try:
            _play_bytes(data)
        except Exception as ex:
            logger.debug("Son impossible", exc_info=ex)

    threading.Thread(target=run, name="FirstFinder-son", daemon=True).start()


def on_event(entry: dict[str, Any]) -> None:
    """Evenement du journal : son si bio detectee au FSS ou monde important scanne."""
    event = entry.get("event")
    body = str(entry.get("BodyName") or entry.get("BodyID") or "")
    if event == "FSSBodySignals" and _setting_int(K_SND_BIO, 1):
        bio = any(
            "biological" in str(s.get("Type") or "").lower() and int(s.get("Count") or 0) > 0
            for s in entry.get("Signals") or [] if isinstance(s, dict)
        )
        if bio and _first(f"bio:{body}"):
            play("bio")
    elif event == "Scan" and _setting_int(K_SND_WORLD, 1):
        cls = str(entry.get("PlanetClass") or "").lower()
        if cls in WORLD_CLASSES and _first(f"world:{body}"):
            play("world")


def _first(key: str) -> bool:
    with _lock:
        if key in _heard:
            return False
        if len(_heard) > 5000:
            _heard.clear()
        _heard.add(key)
        return True
