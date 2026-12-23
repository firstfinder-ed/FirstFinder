"""Radar de surface : distance entre prelevements biologiques et trajet parcouru.

Une carte FirstFinder (meme style que les cartes de l'overlay integre), transparente et
insensible a la souris, s'affiche au-dessus du jeu pres d'une planete (vaisseau a basse
altitude, SRV ou a pied) :

* plan carre quadrille, nord en haut (ou cap en haut, au choix), echelle en bas a gauche ;
* le vaisseau est une fleche orientee selon son cap ; le trajet recent est une trainee de
  points qui s'estompe ;
* chaque prelevement de l'espece en cours est un losange numerote, entoure en pointilles de
  la distance minimale entre deux colonies du genre : rouge tant qu'on est dedans, vert ensuite ;
* en bas : l'espece, les prelevements faits (pastilles) et une jauge « distance / minimum ».

Source des positions : Status.json (Latitude, Longitude, Heading, Altitude, PlanetRadius,
BodyName) via dashboard_entry ; source des prelevements : evenements ScanOrganic du journal.
Code ecrit pour FirstFinder ; les distances entre colonies sont des valeurs du jeu,
recoupees avec la table d'ED Outrider.
"""
from __future__ import annotations

from .i18n import _L, dsep
from collections import deque
from typing import Any
import json
import math
import sys
import time

from config import config

from .constants import (
    K_OVALPHA,
    K_RADAR_HEADUP,
    K_RADAR,
    K_RADAR_ALT,
    K_RADAR_BG,
    K_RADAR_FOOT,
    K_RADAR_SHIP,
    K_RADAR_SRV,
    K_RADAR_RANGE,
    K_RADAR_SIZE,
    K_RADAR_TRACK,
    K_RADAR_X,
    K_RADAR_Y,
    NATIVE_KEY,
)
from .core import S, _data_dir, _dim, _pal, _setting_int, _skin, logger
from .native import _NativeOverlay, _game_rect, _round_rect_points

# Distance minimale (metres) entre deux prelevements d'une meme espece, par genre.
# Cle : identifiant du genre dans le journal, sans "$Codex_Ent_" ni "_Genus_Name;" / "_Name;".
COLONY_M: dict[str, int] = {
    "aleoids": 150, "bacterial": 500, "cactoid": 300, "clypeus": 150, "conchas": 150,
    "electricae": 1000, "fonticulus": 500, "fumerolas": 100, "fungoids": 300,
    "osseus": 800, "recepta": 150, "shrubs": 150, "stratum": 500, "tubus": 800,
    "tussocks": 200, "ingensradices": 15,
    # anciennes formes (Horizons) : toutes a 100 m
    "cone": 100, "brancae": 100, "seed": 100, "sphere": 100, "tube": 100, "vents": 100,
    "ground_struct_ice": 100,
}

TRACK_STEP_M = 15.0     # nouveau point de trajet tous les 15 m
TRACK_MAX = 600         # points gardes (le plus ancien part)
SAVE_FILE = "radar_prelevements.json"

TOO_CLOSE = "#ff5a4e"
FAR_ENOUGH = "#4be07a"


def genus_key(genus: str) -> str:
    """'$Codex_Ent_Shrubs_Genus_Name;' -> 'shrubs' ; '$Codex_Ent_SphereEFGH_Name;' -> 'sphere'."""
    key = (genus or "").strip().lower()
    for head in ("$codex_ent_",):
        if key.startswith(head):
            key = key[len(head):]
    for tail in ("_genus_name;", "_name;"):
        if key.endswith(tail):
            key = key[: -len(tail)]
            break
    if key.endswith("efgh"):
        key = key[:-4]
    if key.startswith("ingensradices"):
        key = "ingensradices"
    return key


def colony_distance(genus: str) -> int | None:
    return COLONY_M.get(genus_key(genus))


def surface_distance(lat1: float, lon1: float, lat2: float, lon2: float, radius: float) -> float:
    """Distance au sol (metres) entre deux points d'un corps de rayon `radius` (metres)."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * radius * math.asin(min(1.0, math.sqrt(h)))


def local_offset(
    lat0: float, lon0: float, lat: float, lon: float, radius: float,
) -> tuple[float, float]:
    """(est, nord) en metres du point (lat, lon) vu depuis (lat0, lon0) ; exact a courte portee."""
    dlon = (lon - lon0 + 540.0) % 360.0 - 180.0  # passe proprement l'antimeridien
    east = math.radians(dlon) * radius * math.cos(math.radians(lat0))
    north = math.radians(lat - lat0) * radius
    return east, north


def to_screen(east: float, north: float, heading: float) -> tuple[float, float]:
    """Repere du radar, cap vers le haut : (droite, avant) en metres."""
    h = math.radians(heading)
    right = east * math.cos(h) - north * math.sin(h)
    ahead = east * math.sin(h) + north * math.cos(h)
    return right, ahead


class _SurfaceState:
    """Position courante, trajet et prelevements en cours."""

    def __init__(self) -> None:
        self.body = ""
        self.radius = 0.0
        self.lat: float | None = None
        self.lon: float | None = None
        self.heading = 0.0
        self.alt = 0.0
        self.seen = 0.0
        self.track: deque[tuple[float, float]] = deque(maxlen=TRACK_MAX)
        # prelevements : {"body", "genus", "name", "species", "points": [[lat, lon], ...]}
        self.samples: dict[str, Any] = {}
        self.changed = True

    # --- persistance (les prelevements survivent a un redemarrage d'EDMC) ---
    def load(self) -> None:
        try:
            data = json.loads((_data_dir() / SAVE_FILE).read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("points"), list):
                self.samples = data
        except FileNotFoundError:
            pass
        except Exception as ex:
            logger.debug("Lecture des prelevements impossible", exc_info=ex)

    def save(self) -> None:
        path = _data_dir() / SAVE_FILE
        try:
            if self.samples:
                path.write_text(json.dumps(self.samples, ensure_ascii=False), encoding="utf-8")
            elif path.exists():
                path.unlink()
        except Exception as ex:
            logger.debug("Ecriture des prelevements impossible", exc_info=ex)

    # --- Status.json ---
    def status(self, entry: dict[str, Any]) -> None:
        lat, lon = entry.get("Latitude"), entry.get("Longitude")
        if not isinstance(lat, (int, float)) or not isinstance(lon, (int, float)):
            if self.lat is not None:
                self.lat = self.lon = None
                self.changed = True
            return
        body = str(entry.get("BodyName") or "")
        radius = entry.get("PlanetRadius")
        if isinstance(radius, (int, float)) and radius > 0:
            self.radius = float(radius)
        if body and body != self.body:
            self.body = body
            self.track.clear()
        self.lat, self.lon = float(lat), float(lon)
        heading = entry.get("Heading")
        if isinstance(heading, (int, float)):
            self.heading = float(heading)
        alt = entry.get("Altitude")
        self.alt = float(alt) if isinstance(alt, (int, float)) else 0.0
        self.seen = time.time()
        if self.radius > 0:
            last = self.track[-1] if self.track else None
            if last is None or surface_distance(
                last[0], last[1], self.lat, self.lon, self.radius
            ) >= TRACK_STEP_M:
                self.track.append((self.lat, self.lon))
        self.changed = True

    # --- journal ---
    def organic(self, entry: dict[str, Any]) -> None:
        kind = entry.get("ScanType")
        genus = str(entry.get("Genus") or "")
        species = str(entry.get("Species") or "")
        if kind == "Analyse":
            self.samples = {}
        elif kind in ("Log", "Sample"):
            here = [self.lat, self.lon] if self.lat is not None else None
            same = (
                self.samples.get("species") == species
                and self.samples.get("body") == self.body
                and kind == "Sample"
            )
            if not same:
                self.samples = {
                    "body": self.body, "genus": genus, "species": species,
                    "name": str(entry.get("Species_Localised") or entry.get("Genus_Localised")
                                or genus_key(genus).capitalize()),
                    "points": [],
                }
            # nombre de prelevements faits (meme sans position connue)
            self.samples["count"] = self.samples.get("count", 0) + 1
            if here is not None:
                self.samples["points"].append(here)
        else:
            return
        self.changed = True
        self.save()

    # --- calculs pour l'affichage ---
    def pending(self) -> list[list[float]]:
        if self.samples.get("body") != self.body:
            return []
        return [p for p in self.samples.get("points", []) if len(p) == 2]

    def nearest(self) -> float | None:
        if self.lat is None or self.radius <= 0:
            return None
        dists = [
            surface_distance(self.lat, self.lon, p[0], p[1], self.radius) for p in self.pending()
        ]
        return min(dists) if dists else None


SURF = _SurfaceState()


def radar_status(entry: dict[str, Any]) -> None:
    SURF.status(entry)


def sample_progress() -> tuple[str, str, int] | None:
    """Prelevement en cours : (corps complet, identifiant du genre, nombre fait sur 3)."""
    s = SURF.samples
    count = int(s.get("count") or len(s.get("points") or []))
    if not s or not count:
        return None
    return str(s.get("body") or ""), str(s.get("genus") or ""), min(count, 3)


def radar_journal(entry: dict[str, Any]) -> None:
    if entry.get("event") == "ScanOrganic":
        SURF.organic(entry)


def _fmt_m(m: float) -> str:
    return f"{m / 1000:.1f} km".replace(".", dsep()) if m >= 1000 else f"{int(round(m))} m"


def _auto_half(colony: int | None, pending: list[list[float]]) -> float:
    """Demi-largeur du plan en metres : assez pour voir les prelevements et leur cercle."""
    half = 400.0
    if colony:
        half = max(half, colony * 1.6)
    if pending and SURF.lat is not None:
        far = max(surface_distance(SURF.lat, SURF.lon, p[0], p[1], SURF.radius) for p in pending)
        half = max(half, far + (colony or 0) * 0.5)
    return min(half, 8000.0)


def _nice_step(span: float) -> float:
    """Pas de quadrillage « rond » (1, 2 ou 5 x 10^n) donnant environ 4 cases."""
    raw = span / 4.0
    mag = 10 ** math.floor(math.log10(raw))
    for m in (1, 2, 5, 10):
        if raw <= m * mag:
            return m * mag
    return 10 * mag


def _clip_poly(pts: list[tuple[float, float]], box: tuple[float, float, float, float]) -> list[list[float]]:
    """Coupe une ligne brisee aux points hors du cadre ; renvoie les morceaux visibles."""
    x1, y1, x2, y2 = box
    parts: list[list[float]] = []
    cur: list[float] = []
    for x, y in pts:
        if x1 <= x <= x2 and y1 <= y <= y2:
            cur += [x, y]
        else:
            if len(cur) >= 4:
                parts.append(cur)
            cur = []
    if len(cur) >= 4:
        parts.append(cur)
    return parts


class _RadarWindow(_NativeOverlay):
    """Carte « radar » : reprend la fenetre transparente de l'overlay integre."""

    HEAD_H = 30
    FOOT_H = 64
    PAD = 10

    def __init__(self) -> None:
        super().__init__()
        self.last_draw = 0.0
        # Le fond est une 2e fenetre, plus transparente, posee sous la fenetre des traits :
        # Tk ne sait regler l'opacite que par fenetre entiere.
        self.bg_win: Any = None
        self.bg_canvas: Any = None

    def _bg_alpha(self) -> float:
        return max(0.0, min(1.0, _setting_int(K_RADAR_BG, 55) / 100.0))

    def _ensure_bg(self) -> bool:
        if self.bg_win is not None:
            return True
        if S.frame is None:
            return False
        try:
            import tkinter as tk

            win = tk.Toplevel(S.frame)
            win.withdraw()
            win.overrideredirect(True)
            win.attributes("-topmost", True)
            try:
                win.attributes("-transparentcolor", NATIVE_KEY)
            except Exception as ex:
                logger.debug("Transparence indisponible", exc_info=ex)
            win.configure(bg=NATIVE_KEY)
            canvas = tk.Canvas(win, bg=NATIVE_KEY, highlightthickness=0, bd=0)
            canvas.pack(fill="both", expand=True)
            self.bg_win, self.bg_canvas = win, canvas
            self.bg_shown = False
            return True
        except Exception as ex:
            logger.debug("Fond du radar indisponible", exc_info=ex)
            return False

    def hide(self) -> None:
        if self.bg_win is not None and getattr(self, "bg_shown", False):
            try:
                self.bg_win.withdraw()
            except Exception as ex:
                logger.debug("Hide failed", exc_info=ex)
            self.bg_shown = False
        super().hide()

    def close(self) -> None:
        if self.bg_win is not None:
            try:
                self.bg_win.destroy()
            except Exception as ex:
                logger.debug("Close failed", exc_info=ex)
        self.bg_win = self.bg_canvas = None
        super().close()

    def _wanted(self) -> bool:
        if not _setting_int(K_RADAR, 1) or sys.platform != "win32" or not S.native_ok:
            return False
        if not S.game_up or not S.fg_game or S.gui_focus != 0:
            return False
        if SURF.lat is None or SURF.radius <= 0 or S.in_station:
            return False  # jamais a quai ni dans une station, meme un port planetaire
        # jamais dans les cartes (GuiFocus 6/7 exclus plus haut) ; sinon selon les cases
        if S.ctx == "foot":
            return bool(_setting_int(K_RADAR_FOOT, 1))
        if S.ctx == "srv":
            return bool(_setting_int(K_RADAR_SRV, 1))
        if S.ctx != "ship" or not _setting_int(K_RADAR_SHIP, 1):
            return False
        # au-dessus de l'altitude reglee : masque, meme avec des prelevements en cours (0.64.2 :
        # avant, un prelevement en cours le gardait affiche jusqu'en orbite)
        return SURF.alt <= max(100, _setting_int(K_RADAR_ALT, 2500))

    def tick(self) -> None:
        if not self._wanted():
            self.hide()
            return
        if not self._ensure():
            return
        use_bg = self._bg_alpha() > 0 and self._ensure_bg()
        if not use_bg and self.bg_win is not None and getattr(self, "bg_shown", False):
            self.bg_win.withdraw()
            self.bg_shown = False
        size = max(120, min(500, _setting_int(K_RADAR_SIZE, 220)))
        w, h = size + 2 * self.PAD, size + self.HEAD_H + self.FOOT_H
        if SURF.changed or time.time() - self.last_draw > 1.0:
            self._draw(size, w, h)
            SURF.changed = False
            self.last_draw = time.time()
            self.win.attributes("-alpha", max(0.4, min(1.0, _setting_int(K_OVALPHA, 92) / 100.0)))
            if use_bg:
                self.bg_win.attributes("-alpha", self._bg_alpha())
        rect = _game_rect()
        left, top = (rect[0], rect[1]) if rect else (0, 0)
        right = rect[2] if rect else self.win.winfo_screenwidth()
        rx, ry = _setting_int(K_RADAR_X, -40), _setting_int(K_RADAR_Y, 160)
        x = (right + rx - w) if rx < 0 else (left + rx)
        y = top + ry
        geom = f"{w}x{h}+{x}+{y}"
        bg_new = use_bg and not getattr(self, "bg_shown", False)
        if geom != self.geom or not self.shown or bg_new:
            self.canvas.config(width=w, height=h)
            self.win.geometry(geom)
            if use_bg:
                self.bg_canvas.config(width=w, height=h)
                self.bg_win.geometry(geom)
            self.geom = geom
        if bg_new:  # le fond d'abord, la fenetre des traits ensuite (au-dessus)
            self.bg_win.deiconify()
            self.bg_win.update_idletasks()
            self._click_through(self.bg_win)
            self.bg_win.attributes("-topmost", True)
            self.bg_shown = True
            if self.shown:
                self.win.lift()
        if not self.shown:
            self.win.deiconify()
            self.win.update_idletasks()
            self._click_through()
            self.win.attributes("-topmost", True)
            self.shown = True

    def _fonts_radar(self) -> dict[str, Any]:
        if not self.fonts:
            import tkinter.font as tkfont

            self.fonts = {
                "t": tkfont.Font(family="Segoe UI", size=10, weight="bold"),
                "n": tkfont.Font(family="Segoe UI", size=9),
                "b": tkfont.Font(family="Segoe UI", size=9, weight="bold"),
                "s": tkfont.Font(family="Segoe UI", size=7, weight="bold"),
            }
        return self.fonts

    def _draw(self, size: int, w: int, h: int) -> None:
        f = self._fonts_radar()
        c = self.canvas
        c.delete("all")
        c.configure(bg=NATIVE_KEY)
        # Surfaces pleines sur la fenetre de fond (semi-transparente) ; opacite 0 : pas de fond.
        if self.bg_canvas is not None:
            self.bg_canvas.delete("all")

        class _NoBg:
            def __getattr__(self, _name):
                return lambda *a, **k: None

        b = self.bg_canvas if (self.bg_canvas is not None and self._bg_alpha() > 0) else _NoBg()
        accent = _pal("accent")
        pending = SURF.pending()
        colony = colony_distance(SURF.samples.get("genus", "")) if pending else None
        fixed = _setting_int(K_RADAR_RANGE, 0)
        half = float(fixed) if fixed > 0 else _auto_half(colony, pending)
        head_up = bool(_setting_int(K_RADAR_HEADUP, 0))
        rot = SURF.heading if head_up else 0.0

        # carte (meme forme que les cartes de l'overlay) et bandeau de titre
        b.create_polygon(_round_rect_points(1, 1, w - 1, h - 1, _skin("radius")), smooth=True,
                         fill=_skin("bg"), outline="")
        c.create_polygon(_round_rect_points(1, 1, w - 1, h - 1, _skin("radius")), smooth=True,
                         fill="", outline=_skin("edge"), width=1)
        c.create_rectangle(self.PAD, 9, self.PAD + 4, self.HEAD_H - 7, fill=accent, outline="")
        c.create_text(self.PAD + 10, self.HEAD_H / 2 + 1, text="SURFACE", fill=accent,
                      font=f["t"], anchor="w")
        c.create_text(w - self.PAD, self.HEAD_H / 2 + 1, fill=_skin("dim"), font=f["n"], anchor="e",
                      text=_L('heading {v1:03d}°  ·  {v2}').format(v1=int(round(SURF.heading)) % 360, v2=_fmt_m(SURF.alt))
                      if S.ctx == "ship" else _L('heading {v1:03d}°').format(v1=int(round(SURF.heading)) % 360))

        # plan carre quadrille
        x1, y1 = self.PAD, self.HEAD_H
        x2, y2 = x1 + size, y1 + size
        box = (x1, y1, x2, y2)
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        k = (size / 2) / half
        b.create_rectangle(x1, y1, x2, y2, fill=_dim(_skin("bg"), 0.75), outline="")
        c.create_rectangle(x1, y1, x2, y2, outline=_skin("sep"))
        step = _nice_step(2 * half)
        grid = _dim(accent, 0.22)
        n = int(half // step) + 1
        for i in range(-n, n + 1):
            d = i * step * k
            if abs(d) < size / 2:
                c.create_line(cx + d, y1, cx + d, y2, fill=grid)
                c.create_line(x1, cy + d, x2, cy + d, fill=grid)

        def point(lat: float, lon: float) -> tuple[float, float]:
            e, nn = local_offset(SURF.lat, SURF.lon, lat, lon, SURF.radius)
            r, a = to_screen(e, nn, rot)
            return cx + r * k, cy - a * k

        def inside(x: float, y: float) -> bool:
            return x1 <= x <= x2 and y1 <= y <= y2

        # trainee du trajet : points de plus en plus vifs vers le present
        if _setting_int(K_RADAR_TRACK, 1) and SURF.track:
            pts = list(SURF.track)
            tone = _pal("partial")
            for i, (lat, lon) in enumerate(pts):
                x, y = point(lat, lon)
                if inside(x, y):
                    age = (i + 1) / len(pts)
                    r = 1.5 + 1.2 * age
                    c.create_oval(x - r, y - r, x + r, y + r, outline="",
                                  fill=_dim(tone, 0.25 + 0.75 * age))

        # prelevements : losange numerote + cercle de distance en pointilles
        nearest = SURF.nearest()
        too_close = nearest is not None and colony is not None and nearest < colony
        for num, (lat, lon) in enumerate(pending, start=1):
            x, y = point(lat, lon)
            dist = surface_distance(SURF.lat, SURF.lon, lat, lon, SURF.radius)
            col = TOO_CLOSE if (colony and dist < colony) else FAR_ENOUGH
            if colony:
                rr = colony * k
                ring = [(x + rr * math.cos(t * math.pi / 32), y + rr * math.sin(t * math.pi / 32))
                        for t in range(65)]
                for part in _clip_poly(ring, box):
                    c.create_line(*part, fill=col, width=2, dash=(6, 4))
            if inside(x, y):
                c.create_polygon(x, y - 7, x + 7, y, x, y + 7, x - 7, y, fill=col, outline=_skin("bg"))
                c.create_text(x, y, text=str(num), fill=_skin("bg"), font=f["s"])
            else:  # hors du plan : fleche au bord, dans sa direction
                ang = math.atan2(y - cy, x - cx)
                ex = cx + math.cos(ang) * (size / 2 - 8)
                ey = cy + math.sin(ang) * (size / 2 - 8)
                c.create_text(ex, ey, text=str(num), fill=col, font=f["b"])

        # le vaisseau : fleche orientee selon le cap
        a = math.radians(SURF.heading - rot)

        def rp(dx: float, dy: float) -> tuple[float, float]:
            return (cx + dx * math.cos(a) - dy * math.sin(a), cy + dx * math.sin(a) + dy * math.cos(a))

        arrow = [rp(0, -11), rp(7, 8), rp(0, 4), rp(-7, 8)]
        c.create_polygon(*[v for p in arrow for v in p], fill=_skin("main"), outline=_skin("bg"))

        # nord (en haut si plan nord en haut) et echelle
        nr, na = to_screen(0.0, 1.0, rot)
        c.create_text(cx + nr * (size / 2 - 9), cy - na * (size / 2 - 9), text="N",
                      fill=accent, font=f["b"])
        bar = step * k
        c.create_line(x1 + 8, y2 - 8, x1 + 8 + bar, y2 - 8, fill=_skin("dim"), width=2)
        c.create_text(x1 + 8, y2 - 11, text=_fmt_m(step), fill=_skin("dim"), font=f["s"], anchor="sw")

        # pied : espece, pastilles de prelevement, jauge distance / minimum
        fy = y2 + 8
        if pending:
            name = SURF.samples.get("name") or _L('Sample')
            c.create_text(self.PAD, fy + 8, text=name, fill=_skin("main"), font=f["b"], anchor="w")
            for i in range(3):
                px = w - self.PAD - 6 - (2 - i) * 14
                done = i < max(len(pending), int(SURF.samples.get("count") or 0))
                c.create_oval(px - 5, fy + 3, px + 5, fy + 13, outline=accent,
                              fill=accent if done else "")
            gy = fy + 24
            gw = w - 2 * self.PAD
            b.create_rectangle(self.PAD, gy, self.PAD + gw, gy + 8, fill=_dim(_skin("bg"), 0.6),
                               outline="")
            c.create_rectangle(self.PAD, gy, self.PAD + gw, gy + 8, outline=_skin("sep"))
            if colony and nearest is not None:
                ratio = min(1.0, nearest / colony)
                c.create_rectangle(self.PAD, gy, self.PAD + gw * ratio, gy + 8, outline="",
                                   fill=TOO_CLOSE if too_close else FAR_ENOUGH)
                txt = (_L('{v1} / {v2}: {v3} to go').format(v1=_fmt_m(nearest), v2=_fmt_m(colony), v3=_fmt_m(colony - nearest))
                       if too_close else _L('{v1} / {v2}: sample now!').format(v1=_fmt_m(nearest), v2=_fmt_m(colony)))
                col = TOO_CLOSE if too_close else FAR_ENOUGH
            else:
                txt = _L('minimum distance unknown') if nearest is not None else _L('position unknown')
                col = _skin("dim")
            c.create_text(self.PAD, gy + 20, text=txt, fill=col, font=f["n"], anchor="w")
        else:
            c.create_text(self.PAD, fy + 8, text=_L('No sampling in progress'), fill=_skin("dim"),
                          font=f["n"], anchor="w")
            c.create_text(self.PAD, fy + 26, text=SURF.body, fill=_skin("dim"), font=f["n"], anchor="w")


RADAR = _RadarWindow()


def _radar_poll() -> None:
    if config.shutting_down or S.frame is None:
        return
    try:
        RADAR.tick()
    except Exception as ex:
        logger.debug("Radar tick failed", exc_info=ex)
    S.frame.after(200, _radar_poll)
