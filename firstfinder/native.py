"""Overlay integre : cartes arrondies dessinees dans une fenetre Tk."""
from __future__ import annotations

from .i18n import _L
from typing import Any
import re
import sys
import time
import tkinter as tk

from config import config

from .constants import (
    ALERT_RED,
    SYS_DOT,
    BLOCKS,
    K_BLK,
    K_DETAIL_BELOW,
    K_HALIGN,
    K_HNX,
    K_HNY,
    K_HORIZ,
    K_MAXW,
    K_CARDW,
    K_O_BANNER,
    K_O_FOLD,
    K_NATIVE,
    K_NX,
    K_NY,
    K_OVALPHA,
    K_OVERLAY,
    K_OVSCALE,
    K_PADY,
    NATIVE_KEY,
    ED_ORANGE_LIGHT,
)
from .core import (
    S,
    _pal,
    _setting_int,
    _skin,
    logger,
)
from .store import (
    _lay,
)
from .overlay import (
    _is_types_note,
    _overlay_allowed,
)


def _round_rect_points(x1: float, y1: float, x2: float, y2: float, r: float) -> list[float]:
    return [
        x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
        x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1,
    ]


def _fit_text(text: str, max_width: float, measure) -> str:
    """Raccourcit le texte (avec '…') pour qu'il tienne dans max_width pixels."""
    if max_width <= 0 or measure(text) <= max_width:
        return text
    cut = text
    while len(cut) > 1 and measure(cut + "\u2026") > max_width:
        cut = cut[:-1]
    return cut.rstrip() + "\u2026"


WRAP_MAX_LINES = 4
NOTE_MAX_LINES = 8  # notes (bio, carburant...) : plus de lignes avec une largeur fixe


def _wrap_text(
    text: str, first_room: float, room: float, measure, max_lines: int = WRAP_MAX_LINES,
) -> list[str]:
    """Coupe le texte en lignes (aux espaces) : la 1re tient dans first_room, les suivantes dans room.

    Un mot trop long pour sa ligne est raccourci avec '\u2026', comme la derniere ligne si le texte
    depasse max_lines. La 1re ligne peut rester vide si meme le 1er mot n'y tient pas.
    """
    words = text.split()
    if not words:
        return []
    lines: list[str] = []
    cur = ""
    for word in words:
        limit = first_room if not lines else room
        cand = f"{cur} {word}" if cur else word
        if measure(cand) <= limit:
            cur = cand
        elif not cur:
            if not lines and room > first_room and measure(word) <= room:
                lines.append("")  # 1re ligne trop etroite (badge) : le texte passe dessous
            cur = word
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[: max_lines - 1] + [" ".join(lines[max_lines - 1:])]
    return [
        _fit_text(line, first_room if i == 0 else room, measure) for i, line in enumerate(lines)
    ]


def _card_layout(
    data: dict[str, Any], measure, scale: float = 1.0, line_h: int = 0,
    pad_y: int | None = None, detail_below: bool = False, max_w: int = 0,
    horizontal: bool = False, offsets: dict[str, tuple[int, int]] | None = None,
    note_h: int = 0, fixed_w: int = 0,
) -> dict[str, Any]:
    """Geometrie des cartes (calcul pur).

    pad_y        : marge verticale entre le bord de la carte et le texte.
    detail_below : le detail gris passe sous le nom, a partir du raccourci.
    max_w        : largeur maximale d'une carte en pixels (0 = automatique) ; les textes
                   trop longs passent a la ligne (detail, notes), les noms sont raccourcis.
    horizontal   : cartes cote a cote (affichage en haut de l'ecran) au lieu d'empilees.
    fixed_w      : largeur FIXE de toutes les cartes (0 = selon le texte) ; ce qui depasse
                   passe a la ligne (souhait de l'auteur : les cartes ne s'etirent plus).
    """
    pad = int(14 * scale)
    pady = int((14 if pad_y is None else pad_y) * scale)
    row_h = max(int(22 * scale), line_h + 6)
    sub_h = max(int(18 * scale), line_h) if detail_below else 0
    title_h = max(int(30 * scale), line_h + 12)
    gap = int(8 * scale)
    cg = int(14 * scale)
    min_w = int(240 * scale)
    cap = max(int(160 * scale), int(max_w * scale)) if max_w else 0
    notes = data["notes"]
    # hauteur d'une ligne de note : celle de sa propre police (plus serree que les cartes)
    note_row = max(int(15 * scale), note_h + 2) if note_h else row_h
    secs = data["sections"]
    if horizontal:
        # en haut de l'ecran : titres courts pour des cartes plus etroites (souhait de l'auteur)
        # 0.72.0 : « À découvrir près de toi » garde son titre en entier (bordereau unique)
        short: dict[str, str] = {}
        def _short_title(sec: dict) -> str:
            title = str(sec.get("title") or "")
            if sec.get("key") == "route" and ">" in title:
                return "→ " + title.split(">", 1)[1].strip()
            return short.get(sec.get("key"), title)
        secs = [dict(sec, title=_short_title(sec),
                     **({"title_color": ED_ORANGE_LIGHT} if sec.get("key") == "route" else {}))
                for sec in secs]
    else:
        # vertical (0.70.2, souhait de l'auteur) : itineraire = « Itineraire » seul en titre, nom de
        # la destination sur la ligne du dessous, distance et sauts en pied, a droite du
        # raccourci du saut auto
        def _split_route(sec: dict) -> dict:
            title = str(sec.get("title") or "")
            if sec.get("key") != "route" or ">" not in title:
                return sec
            head, dest = (t.strip() for t in title.split(">", 1))
            return dict(sec, title=head, title2=dest, sub="", foot_right=sec.get("sub", ""))
        secs = [_split_route(sec) for sec in secs]

    need_notes = 0
    if notes:
        need_notes = max(min_w, max(measure("note", nt[0]) for nt in notes) + 2 * pad)
    metrics: list[dict[str, Any]] = []
    for sec in secs:
        rows = sec["rows"]
        pw = max((measure("prefix", r[0]) for r in rows), default=0)
        nw = max((measure("name", r[1]) for r in rows), default=0)
        def detail_w(r: tuple) -> int:
            badge = r[4] if len(r) > 4 else None
            return measure("detail", r[3]) + ((measure("badge", badge[0]) + 8) if badge else 0)

        # « À voir » : une decouverte par ligne, detail a cote du nom (souhait de l'auteur, 0.69.1)
        inline = sec.get("key") == "poi"
        dw = 0 if (detail_below and not inline) else max((detail_w(r) for r in rows), default=0)
        mw = max((measure("dist", r[2]) for r in rows), default=0)
        title_w = measure("title", sec["title"])
        body = pw + (cg if pw else 0) + nw + (cg if dw else 0) + dw + (cg if mw else 0) + mw
        if inline and rows:
            # 1.2.22 (auteur) : « À voir » deplie, le detail colle au nom de SA ligne (avant, il
            # commencait apres le nom le plus long de la carte, loin a droite)
            body = max(pw + (cg if pw else 0) + measure("name", r[1]) + (cg if detail_w(r) else 0)
                       + detail_w(r) + (cg if mw else 0) + mw for r in rows)
        head = 14 + title_w + cg + measure("sub", sec["sub"])
        hr = sec.get("head_row")
        if hr:
            # 1.2.22 (auteur) : « À voir » replie sur une seule ligne : titre, etoiles, nom, distance
            head = (14 + title_w + cg + (measure("prefix", hr[0]) + cg if hr[0] else 0)
                    + measure("name", hr[1]) + (cg + measure("dist", hr[2]) if hr[2] else 0))
        if sec.get("title2"):
            head = max(head, 14 + measure("name", sec["title2"]))
        if sec.get("foot2"):
            head = max(head, measure("detail", sec["foot2"]))
        if sec.get("foot") or sec.get("foot_right"):
            foot_w = measure("detail", sec.get("foot") or "")
            if sec.get("foot_dot"):
                foot_w += int(12 * scale)
            if sec.get("foot_right"):
                foot_w += (cg if sec.get("foot") else 0) + measure("detail", sec["foot_right"])
            head = max(head, foot_w)
        if horizontal and detail_below and sec.get("key") in ("bubble", "around"):
            # en haut de l'ecran (souhait de l'auteur) : une partie du detail par ligne (coupure aux
            # « | »), largeur = nom + distance ou partie la plus longue ; le titre ne compte pas
            def seg_w(r: tuple) -> int:
                badge = r[4] if len(r) > 4 else None
                parts = [p for p in str(r[3] or "").split(" | ") if p]
                if not parts:
                    return 0
                first = measure("detail", parts[0]) + ((measure("badge", badge[0]) + 8) if badge else 0)
                return max([first] + [measure("detail", p) for p in parts[1:]])
            # titre en entier, jamais tronque (auteur, 2026-12-10)
            need = max(int(200 * scale), max([body, head] + [seg_w(r) for r in rows]) + 2 * pad)
        elif detail_below and sec.get("key") in ("bubble", "around"):
            # mode vertical (0.69.2, souhait de l'auteur) : une partie du detail par ligne ; carte a
            # la largeur de son texte. 0.72.0 (auteur) : le repere (★ INCONNU...) sur la meme
            # ligne que la premiere partie du detail, pour gagner de la hauteur
            def seg_v(r: tuple) -> int:
                badge = r[4] if len(r) > 4 else None
                parts = [p for p in str(r[3] or "").split(" | ") if p]
                bw = (measure("badge", badge[0]) + 8) if badge else 0
                first = bw + (measure("detail", parts[0]) if parts else 0)
                return max([first] + [measure("detail", p) for p in parts[1:]])
            need = max(int(200 * scale), max([body, head] + [seg_v(r) for r in rows]) + 2 * pad)
        else:
            need = max(min_w, max(body, head) + 2 * pad)
        metrics.append({"pw": pw, "nw": nw, "dw": dw, "mw": mw, "title_w": title_w, "need": need})
    if fixed_w and horizontal and metrics:
        # en haut de l'ecran : bulle et itineraire a la largeur de leur texte (titre, nom +
        # distance ; le detail passe a la ligne), la meme pour les deux, au plus la largeur fixe
        fw = max(int(200 * scale), int(fixed_w * scale))
        # chaque carte a sa largeur ; « À voir » peut deborder un peu (une decouverte par
        # ligne, souhait de l'auteur, 0.69.1)
        widths = [min(int(fw * 1.3) if sec.get("key") == "poi" else fw, m["need"])
                  for sec, m in zip(secs, metrics)]
        notes_w = fw
    elif fixed_w:
        # mode vertical : chaque carte a la largeur de son texte, au plus la largeur fixe
        # (0.69.2, souhait de l'auteur : cartes trop larges)
        fw = max(int(200 * scale), int(fixed_w * scale))
        widths = [min(int(fw * 1.3) if sec.get("key") == "poi" else fw, m["need"])
                  for sec, m in zip(secs, metrics)]
        notes_w = fw
    elif horizontal:
        widths = [min(m["need"], cap) if cap else m["need"] for m in metrics]
        notes_w = min(need_notes, cap) if cap and need_notes else need_notes
    else:
        widest = max([need_notes] + [m["need"] for m in metrics] + [min_w])
        widest = min(widest, cap) if cap else widest
        widths = [widest] * len(metrics)
        notes_w = widest

    if notes:
        # cadre des notes (systeme, alertes) : largeur de sa PREMIERE ligne, les lignes
        # suivantes trop longues passent a la ligne (souhait de l'auteur)
        dot_w = int(12 * scale) if str(notes[0][0]).startswith(_L('System:')) else 0
        notes_w = max(int(120 * scale), measure("note", notes[0][0]) + 2 * pad + dot_w)
        if not horizontal and widths:
            # 1.2.25 (demande de l'auteur, 2026-12-18, carte galactique) : cadres empiles, le
            # bordereau du systeme n'est plus plus etroit que les cartes du dessous
            notes_w = max(notes_w, max(widths))

    cards: list[dict[str, Any]] = []
    x = y = 0

    def advance(card_w: int, card_h: int) -> None:
        nonlocal x, y
        if horizontal:
            x += card_w + gap
        else:
            y += card_h + gap

    line_step = max(int(18 * scale), line_h)  # hauteur d'une ligne de detail repliee
    min_inline = int(110 * scale)  # en dessous, le detail passe sous le nom (pour cette ligne)

    if notes:
        note_lines: list[tuple[str, str, list | None]] = []
        room = notes_w - 2 * pad
        for note in notes:
            text, color = note[0], note[1]
            segs = note[2] if len(note) > 2 else None
            parts = _wrap_text(text, room, room, lambda t: measure("note", t),
                               NOTE_MAX_LINES) or [""]
            if not segs:
                note_lines.extend((p, color, None) for p in parts)
                continue
            # chaque mot garde la couleur de son morceau, meme apres le retour a la ligne
            words = [(w, col) for seg, col in segs for w in seg.split()]
            k = 0
            for p in parts:
                line = []
                for w in p.split():
                    col = words[k][1] if k < len(words) else color
                    line.append((w, col))
                    k += 1
                note_lines.append((p, color, line))
        h = 2 * pady + note_row * len(note_lines)
        cards.append({"kind": "notes", "key": "notes", "x": x, "y": y, "w": notes_w, "h": h,
                      "notes": note_lines, "pad": pad, "pad_y": pady, "row_h": note_row,
                      "dot": int(12 * scale) if str(notes[0][0]).startswith(_L('System:')) else 0})
        advance(notes_w, h)
    for sec, m, w in zip(secs, metrics, widths):
        name_x = pad + m["pw"] + (cg if m["pw"] else 0)
        dist_left = w - pad - m["mw"] - (cg if m["mw"] else 0)
        detail_x = name_x + m["nw"] + cg
        geo: list[dict[str, Any]] = []
        title2_h = line_step if sec.get("title2") else 0
        # 1.2.15 : alerte carburant rouge sous le titre (carte Itineraire), coupee a la largeur
        alert_lines = (_wrap_text(sec["alert"], w - 2 * pad, w - 2 * pad, lambda t: measure("detail", t))
                       if sec.get("alert") else [])
        alert_h = (line_step * len(alert_lines) + 6) if alert_lines else 0
        top = pady + title_h + title2_h + alert_h
        for r in sec["rows"]:
            detail = r[3]
            badge = r[4] if len(r) > 4 else None
            badge_w = (measure("badge", badge[0]) + 8) if badge else 0
            detail_x = (name_x + measure("name", r[1]) + cg) if sec.get("key") == "poi" \
                else name_x + m["nw"] + cg  # 1.2.22 : « À voir », detail colle au nom
            under = (detail_below and sec.get("key") != "poi") or (dist_left - detail_x) < min_inline
            if under and sec.get("key") == "poi" and detail and \
                    (dist_left - detail_x) >= measure("detail", detail) + badge_w:
                # 0.73.5 (auteur) : « À voir » : le detail court tient a cote du nom -> meme ligne
                # (avant, sous 110 px il passait dessous et laissait la place reservee vide)
                under = False
            room = (w - 2 * pad) if under else (dist_left - detail_x)
            if detail and horizontal and under and sec.get("key") in ("bubble", "around"):
                lines = []
                for k, part in enumerate(p for p in str(detail).split(" | ") if p):
                    first_room = room - badge_w if k == 0 else room
                    lines += _wrap_text(part, first_room, room, lambda t: measure("detail", t))
            elif detail and not horizontal and detail_below and sec.get("key") in ("bubble", "around"):
                # vertical : badge puis detail sur la meme premiere ligne (0.72.0, l'auteur) ; les
                # parties courtes se partagent une ligne (« Spansh seul · absent d'EDSM »)
                lines = []
                cur = ""
                for part in (p for p in str(detail).split(" | ") if p):
                    lim = room - badge_w if not lines else room
                    joined = f"{cur} · {part}" if cur else part
                    if measure("detail", joined) <= lim:
                        cur = joined
                        continue
                    if cur:
                        lines.append(cur)
                        lim = room
                    wrapped = _wrap_text(part, lim, room, lambda t: measure("detail", t))
                    if wrapped and not wrapped[0] and not lines:
                        wrapped = wrapped[1:]  # le 1er mot ne tient pas a cote du badge
                        lines.append("")
                    lines += wrapped[:-1]
                    cur = wrapped[-1] if wrapped else ""
                if cur:
                    lines.append(cur)
            else:
                lines = (
                _wrap_text(detail, room - badge_w, room, lambda t: measure("detail", t))
                if detail else []
            )
            if under:
                # 0.73.3 : sans detail ni badge, pas de ligne vide sous le nom (« À voir » vide)
                n = max(1, len(lines)) if (detail or badge) else 0
                h_row = row_h + max(sub_h, line_step if n else 0) * n
            else:
                h_row = row_h + line_step * max(0, len(lines) - 1)
            geo.append({"top": top, "h": h_row, "under": under, "lines": lines, "dx": detail_x})
            top += h_row
        detail_x = name_x + m["nw"] + cg
        foot_top = 0
        if sec.get("foot") or sec.get("foot_right"):
            foot_top = top + 4
            top += line_step + 8
            if sec.get("foot2"):
                top += line_step + 2  # 1.1.37 : « Examen du trajet » sous le saut auto
        h = top + pady
        cards.append({
            "foot_top": foot_top,
            "kind": "section", "key": sec["key"], "x": x, "y": y, "w": w, "h": h, "sec": sec, "pad": pad,
            "pad_y": pady, "row_h": row_h, "sub_h": sub_h, "below": detail_below,
            "line_step": line_step, "rows_geo": geo,
            "title_h": title_h, "title2_h": title2_h, "title_w": m["title_w"], "cg": cg, "dist_left": dist_left,
            "alert_lines": alert_lines,
            "cols": {
                "prefix": pad, "name": name_x, "detail": detail_x,
                "dist_right": w - pad,
            },
        })
        advance(w, h)
    pivot_w = pivot_left = 0
    notes_card = next((c for c in cards if c["key"] == "notes"), None)
    if horizontal and notes_card:
        # en haut de l'ecran (souhait de l'auteur) : bordereau du systeme au centre, boxels juste a
        # sa gauche puis la bulle (ordre inverse en 0.64.2), itinéraire a sa droite
        by_key = {c["key"]: c for c in cards}
        notes_card["x"] = 0
        xl = 0
        for key in ("around", "bubble"):
            if key in by_key:
                xl -= by_key[key]["w"] + gap
                by_key[key]["x"] = xl
        xr = notes_card["w"] + gap
        if "poi" in by_key:  # « À voir » colle a droite du bordereau (0.69.0, souhait de l'auteur)
            by_key["poi"]["x"] = xr
            xr += by_key["poi"]["w"] + gap
        if "route" in by_key:
            by_key["route"]["x"] = xr
        pivot_w, pivot_left = notes_card["w"], xl
    # decalage propre a chaque bloc, puis fenetre ramenee a l'enveloppe des blocs
    for c in cards:
        dx, dy = (offsets or {}).get(c["key"], (0, 0))
        c["x"] += int(dx)
        c["y"] += int(dy)
    min_x = min((c["x"] for c in cards), default=0)
    min_y = min((c["y"] for c in cards), default=0)
    for c in cards:
        c["x"] -= min_x
        c["y"] -= min_y
    total_w = max((c["x"] + c["w"] for c in cards), default=0)
    total_h = max((c["y"] + c["h"] for c in cards), default=0)
    return {
        "w": total_w, "h": total_h, "cards": cards, "horizontal": horizontal,
        "origin": (min_x, min_y), "pivot_w": pivot_w, "pivot_left": pivot_left,
    }


def _draw_badge(canvas, x: float, y: float, badge, fonts: dict[str, Any], measure=None) -> None:
    """Badge d'une ligne ; le mot « BIO » est ecrit en vert (couleur « bio », souhait de l'auteur)."""
    text, color = badge[0], badge[1]
    if text.startswith("BIO") and measure:
        canvas.create_text(x, y, text="BIO", anchor="w", fill=_pal("bio"), font=fonts["badge"])
        rest = text[3:]
        if rest:
            canvas.create_text(x + measure("badge", "BIO"), y, text=rest, anchor="w", fill=color, font=fonts["badge"])
        return
    canvas.create_text(x, y, text=text, anchor="w", fill=color, font=fonts["badge"])


# chance d'etre vierge en feu tricolore (souhait de l'auteur, 2026-12-12, apercu A valide) :
# vert >= 50 %, jaune 25-49 %, orange 10-24 %, rouge < 10 % ; le pourcentage passe en gras
PCT_RX = re.compile(r"[≈<]\s?(\d+)\s?%")
PCT_COLORS = ((50, "#4dff7a"), (25, "#ffd23f"), (10, "#ff9a3c"), (0, "#ff5050"))


def _pct_color(value: int) -> str:
    return next(col for lim, col in PCT_COLORS if value >= lim)


def _detail_text(canvas, x: float, y: float, text: str, color: str, fonts: dict[str, Any],
                 measure=None) -> None:
    """Texte de detail ; un pourcentage de chance (« ≈62 % ») est colore et en gras."""
    m = PCT_RX.search(text) if measure else None
    if not m:
        canvas.create_text(x, y, text=text, anchor="w", fill=color, font=fonts["detail"])
        return
    pre, mid, post = text[:m.start()], m.group(0), text[m.end():]
    if pre:
        canvas.create_text(x, y, text=pre, anchor="w", fill=color, font=fonts["detail"])
        x += measure("detail", pre)
    canvas.create_text(x, y, text=mid, anchor="w", fill=_pct_color(int(m.group(1))), font=fonts["dist"])
    x += measure("dist", mid)
    if post:
        canvas.create_text(x, y, text=post, anchor="w", fill=color, font=fonts["detail"])


def _draw_cards(canvas, layout: dict[str, Any], fonts: dict[str, Any], measure=None) -> None:
    """Dessine les cartes arrondies (style ED Outrider) sur un Canvas Tk.

    measure(cle_de_police, texte) -> pixels : sert a raccourcir les textes trop longs.
    """
    canvas.delete("all")
    accent = _pal("accent")

    def fit(text: str, room: float, key: str) -> str:
        return _fit_text(text, room, lambda t: measure(key, t)) if measure else text

    for c in layout["cards"]:
        x1, y1, x2, y2 = c["x"], c["y"], c["x"] + c["w"], c["y"] + c["h"]
        canvas.create_polygon(
            _round_rect_points(x1 + 1, y1 + 1, x2 - 1, y2 - 1, _skin("radius")), smooth=True,
            fill=_skin("bg"), outline=_skin("edge"),
        )
        pad, pady, row_h = c["pad"], c.get("pad_y", c["pad"]), c["row_h"]
        if c["kind"] == "notes":
            dot = c.get("dot", 0)
            for i, (text, color, words) in enumerate(c["notes"]):
                ny = y1 + pady + i * row_h + row_h / 2
                shift = dot if i == 0 else 0
                if shift:
                    # petit point vert devant « Systeme : » (comme les cartes, en plus petit)
                    r = max(2, shift // 4)
                    cx = x1 + pad + r
                    canvas.create_oval(cx - r, ny - r, cx + r, ny + r, fill=SYS_DOT, outline="")
                if words and measure:
                    nx = x1 + pad + shift
                    space = measure("note", " ")
                    for w, col in words:
                        canvas.create_text(nx, ny, text=w, anchor="w", fill=col, font=fonts["note"])
                        nx += measure("note", w) + space
                    continue
                canvas.create_text(
                    x1 + pad + shift, ny,
                    text=fit(text, c["w"] - 2 * pad - shift, "note"), anchor="w",
                    fill=color, font=fonts["note"],
                )
            continue
        sec = c["sec"]
        cg = c["cg"]
        ty = y1 + pady + c["title_h"] / 2
        # 0.70.1 : plus de petite barre verte a gauche du titre (retiree a la demande de l'auteur)
        # 1.1.37 (choix de l'auteur) : voyant d'etat vert / gris (itineraire, a decouvrir)
        canvas.create_oval(x1 + pad, ty - 4, x1 + pad + 8, ty + 4,
                           fill=sec.get("dot_color") or sec["color"], outline="")
        title = sec["title"]
        sub_w = measure("sub", sec["sub"]) if measure else 0
        if measure:
            title = fit(title, c["w"] - 2 * pad - 14 - sub_w - cg, "title")
            title_w = measure("title", title)
        else:
            title_w = c["title_w"]
        canvas.create_text(x1 + pad + 14, ty, text=title, anchor="w",
                           fill=sec.get("title_color") or _skin("main"), font=fonts["title"])
        canvas.create_text(
            x1 + pad + 14 + title_w + cg, ty + 1, text=sec["sub"], anchor="w",
            fill=_skin("dim"), font=fonts["sub"],
        )
        hr = sec.get("head_row")
        if hr:
            # 1.2.22 (auteur) : « À voir » replie = une seule ligne (etoiles, nom, distance)
            hx = x1 + pad + 14 + title_w + cg
            right = x2 - pad
            if hr[2]:
                canvas.create_text(right, ty, text=hr[2], anchor="e", fill=sec["color"], font=fonts["dist"])
                right -= (measure("dist", hr[2]) if measure else len(hr[2]) * 7) + cg
            if hr[0]:
                canvas.create_text(hx, ty, text=hr[0], anchor="w", fill=accent, font=fonts["prefix"])
                hx += (measure("prefix", hr[0]) if measure else len(hr[0]) * 9) + cg
            canvas.create_text(hx, ty, text=fit(hr[1], right - hx, "name") if measure else hr[1],
                               anchor="w", fill=_skin("main"), font=fonts["name"])
        t2h = c.get("title2_h", 0)
        if sec.get("title2") and t2h:
            # vertical : nom de la destination sous « Itineraire » (0.70.2)
            canvas.create_text(
                x1 + pad + 14, y1 + pady + c["title_h"] + t2h / 2 - 4,
                text=fit(sec["title2"], c["w"] - 2 * pad - 14, "name"), anchor="w",
                fill=ED_ORANGE_LIGHT, font=fonts["name"],
            )
        sep = y1 + pady + c["title_h"] + t2h
        if sec["rows"] or c.get("alert_lines") or not hr:
            canvas.create_line(x1 + pad, sep, x2 - pad, sep, fill=_skin("sep"))
        for k, line in enumerate(c.get("alert_lines") or []):
            # 1.2.15 (demande de l'auteur) : ecoper avant le saut, en rouge
            canvas.create_text(
                x1 + pad, sep + 3 + c["line_step"] * (k + 0.5), text=line, anchor="w",
                fill=ALERT_RED, font=fonts["detail"],
            )
        if (sec.get("foot") or sec.get("foot_right")) and c.get("foot_top"):
            # ligne de pied (itineraire : raccourci du saut auto, souhait de l'auteur 0.70.1) ;
            # en vertical, distance et sauts a droite (0.70.2)
            fy = y1 + c["foot_top"]
            canvas.create_line(x1 + pad, fy, x2 - pad, fy, fill=_skin("sep"))
            right_w = 0
            if sec.get("foot_right"):
                canvas.create_text(
                    x2 - pad, fy + c["line_step"] / 2 + 3, text=sec["foot_right"], anchor="e",
                    fill=_skin("dim"), font=fonts["detail"],
                )
                right_w = (measure("detail", sec["foot_right"]) + cg) if measure else 0
            if sec.get("foot"):
                fx = x1 + pad
                if sec.get("foot_dot"):
                    # 0.73.2 : saut auto enclenche -> petit point vert (meme vert que « Systeme »)
                    my = fy + c["line_step"] / 2 + 3
                    canvas.create_oval(fx, my - 3, fx + 6, my + 3, fill=SYS_DOT, outline="")
                    fx += 12
                canvas.create_text(
                    fx, fy + c["line_step"] / 2 + 3,
                    text=fit(sec["foot"], c["w"] - 2 * pad - right_w - (fx - x1 - pad), "detail"),
                    anchor="w", fill=_skin("dim"), font=fonts["detail"],
                )
            if sec.get("foot2"):
                canvas.create_text(
                    x1 + pad, fy + c["line_step"] * 1.5 + 5,
                    text=fit(sec["foot2"], c["w"] - 2 * pad, "detail"),
                    anchor="w", fill=_skin("dim"), font=fonts["detail"],
                )
        cols = c["cols"]
        sub_h = c.get("sub_h", 0)
        step = row_h + sub_h
        dist_left = c.get("dist_left", cols["dist_right"])
        geo_rows = c.get("rows_geo")
        for i, row in enumerate(sec["rows"]):
            prefix, name, dist, detail = row[:4]
            badge = row[4] if len(row) > 4 else None
            detail_col = _skin("dim")
            geo = geo_rows[i] if geo_rows else None
            top = (y1 + geo["top"]) if geo else sep + i * step
            ry = top + row_h / 2 + 2
            if prefix:
                canvas.create_text(x1 + cols["prefix"], ry, text=prefix, anchor="w", fill=accent, font=fonts["prefix"])
            name_room = dist_left - cols["name"]  # dist_left contient deja l'ecart
            canvas.create_text(
                x1 + cols["name"], ry, text=fit(name, name_room, "name"), anchor="w",
                fill=_skin("main"), font=fonts["name"],
            )
            if dist:
                canvas.create_text(x1 + cols["dist_right"], ry, text=dist, anchor="e", fill=sec["color"], font=fonts["dist"])
            if not detail and not badge:
                continue
            if geo:
                lstep = c["line_step"]
                under = geo["under"]
                dx = x1 + (cols["prefix"] if under else geo.get("dx", cols["detail"]))
                dy = top + row_h + lstep / 2 - 3 if under else ry
                if badge:
                    _draw_badge(canvas, dx, dy, badge, fonts, measure)
                for k, line in enumerate(geo["lines"]):
                    if not line:
                        continue
                    lx = dx
                    if k == 0 and badge:
                        lx += (measure("badge", badge[0]) if measure else len(badge[0]) * 7) + 8
                    _detail_text(
                        canvas, lx, dy + k * lstep, line, detail_col, fonts, measure,
                    )
                continue
            below = bool(c.get("below"))
            dx = x1 + (cols["prefix"] if below else cols["detail"])
            dy = top + row_h + sub_h / 2 - 3 if below else ry
            room = (c["w"] - 2 * pad) if below else (dist_left - cols["detail"])
            if badge:
                badge_w = measure("badge", badge[0]) if measure else len(badge[0]) * 7
                _draw_badge(canvas, dx, dy, badge, fonts, measure)
                dx += badge_w + 8
                room -= badge_w + 8
            if detail:
                _detail_text(
                    canvas, dx, dy, fit(detail, room, "detail"), detail_col, fonts, measure,
                )


def _game_rect() -> tuple[int, int, int, int] | None:
    """Rectangle de la fenetre d'Elite Dangerous (None si introuvable)."""
    if sys.platform != "win32":
        return None
    try:
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        user32.FindWindowW.restype = wintypes.HWND
        hwnd = user32.FindWindowW(None, "Elite - Dangerous (CLIENT)")
        if not hwnd:
            return None
        rect = wintypes.RECT()
        user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
        if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
            return None
        return rect.left, rect.top, rect.right, rect.bottom
    except Exception:
        return None


def _native_active() -> bool:
    return bool(_setting_int(K_NATIVE, 1)) and sys.platform == "win32" and S.native_ok


class _NativeOverlay:
    """Fenetre Tk sans bordure, transparente, au-dessus du jeu et insensible a la souris."""

    def __init__(self) -> None:
        self.win: Any = None
        self.canvas: Any = None
        self.sig: Any = None
        self.shown = False
        self.fonts: dict[str, Any] = {}
        self.font_scale = 0.0
        self.geom = ""
        self.size = (0, 0)
        self.origin = (0, 0)

    def _ensure(self) -> bool:
        if self.win is not None:
            return True
        if S.frame is None:
            return False
        try:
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
            self.win, self.canvas = win, canvas
            return True
        except Exception as ex:
            logger.warning(f"Overlay integre indisponible : {ex}")
            S.native_ok = False
            return False

    def _click_through(self, win: Any = None) -> None:
        win = win or self.win
        try:
            import ctypes
            from ctypes import wintypes

            user32 = ctypes.windll.user32
            user32.GetParent.restype = wintypes.HWND
            user32.GetParent.argtypes = [wintypes.HWND]
            hwnd = user32.GetParent(win.winfo_id()) or win.winfo_id()
            gwl_exstyle = -20
            user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
            user32.GetWindowLongW.restype = ctypes.c_long
            user32.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
            style = user32.GetWindowLongW(hwnd, gwl_exstyle)
            # LAYERED | TRANSPARENT (clics traversent) | TOOLWINDOW | NOACTIVATE
            user32.SetWindowLongW(hwnd, gwl_exstyle, style | 0x80000 | 0x20 | 0x80 | 0x08000000)
        except Exception as ex:
            logger.debug("Click-through indisponible", exc_info=ex)

    def _fonts(self, scale: float) -> dict[str, Any]:
        if self.fonts and abs(self.font_scale - scale) < 1e-6:
            return self.fonts
        import tkinter.font as tkfont

        def mk(size: int, bold: bool = False):
            return tkfont.Font(
                family="Segoe UI", size=max(7, int(round(size * scale))),
                weight="bold" if bold else "normal",
            )

        self.fonts = {
            "title": mk(13, True), "sub": mk(10), "prefix": mk(9, True),
            "name": mk(10, True), "detail": mk(10), "dist": mk(10, True), "note": mk(10),
            "badge": mk(9, True),
        }
        self.font_scale = scale
        return self.fonts

    def hide(self) -> None:
        if self.win is not None and self.shown:
            try:
                self.win.withdraw()
            except Exception as ex:
                logger.debug("Hide failed", exc_info=ex)
            self.shown = False

    def close(self) -> None:
        if self.win is not None:
            try:
                self.win.destroy()
            except Exception as ex:
                logger.debug("Close failed", exc_info=ex)
        self.win = self.canvas = None
        self.shown = False

    def tick(self) -> None:
        if not _native_active():
            self.hide()
            return
        forced = time.time() < S.native_force_until
        if not (forced or (_setting_int(K_OVERLAY, 1) and _overlay_allowed())):
            self.hide()
            return
        gal = _gal_hold()
        if gal and not forced and not _mods_down():
            self.hide()  # 1.2.7 : carte galactique, rien tant qu'aucune touche de depliage n'est tenue
            return
        data = _folded(S.last_sections)
        if not data["notes"] and not data["sections"]:
            self.hide()
            return
        if not self._ensure():
            return
        scale = max(0.6, min(2.0, _lay(K_OVSCALE, 100) / 100.0))
        alpha = max(0.4, min(1.0, _setting_int(K_OVALPHA, 92) / 100.0))
        pady = _setting_int(K_PADY, 14)
        below = bool(_setting_int(K_DETAIL_BELOW, 0))
        maxw = _lay(K_MAXW, 0)
        cardw = max(0, min(1200, _setting_int(K_CARDW, 460)))
        horiz = bool(_lay(K_HORIZ, 1)) and not gal  # carte galactique : toujours empilees
        mode = "h" if horiz else "v"
        offsets = {
            b: (0, 0) if gal else (_lay(K_BLK[(mode, b, "x")], 0), _lay(K_BLK[(mode, b, "y")], 0))
            for b in BLOCKS
        }
        sig = (
            repr(data), scale, alpha, _pal("accent"), _pal("around"), _pal("route"),
            _pal("undisc"), _pal("partial"), pady, below, maxw, horiz, cardw,
            tuple(sorted(offsets.items())), gal,
        )
        if S.native_dirty or sig != self.sig:
            fonts = self._fonts(scale)
            line_h = max(f.metrics("linespace") for f in fonts.values())
            measure = lambda key, text: fonts[key].measure(text)  # noqa: E731
            layout = _card_layout(
                data, measure, scale, line_h, pady, below, maxw, horiz, offsets,
                note_h=fonts["note"].metrics("linespace"), fixed_w=cardw,
            )
            _draw_cards(self.canvas, layout, fonts, measure)
            self.canvas.config(width=layout["w"], height=layout["h"])
            self.win.attributes("-alpha", alpha)
            self.size = (layout["w"], layout["h"])
            self.origin = layout["origin"]
            self.pivot_w = layout.get("pivot_w", 0)
            self.pivot_left = layout.get("pivot_left", 0)
            self.sig = sig
            S.native_dirty = False
        rect = _game_rect()
        left, top = (rect[0], rect[1]) if rect else (0, 0)
        game_w = (rect[2] - rect[0]) if rect else self.win.winfo_screenwidth()
        if gal:
            # 1.2.7 : a gauche, juste a droite de la colonne d'icones de la carte du jeu
            game_h = (rect[3] - rect[1]) if rect else self.win.winfo_screenheight()
            x = left + int(game_w * GAL_LEFT) + self.origin[0]
            y = top + int(game_h * GAL_TOP) + self.origin[1]
        elif horiz:
            align = _lay(K_HALIGN, 1)
            pivot = getattr(self, "pivot_w", 0)
            if align == 1 and pivot:
                anchor = (game_w - pivot) // 2  # le bordereau du systeme au milieu de l'ecran
            else:
                anchor = 0 if align == 0 else (game_w - self.size[0]) // 2 if align == 1 else game_w - self.size[0]
                anchor -= getattr(self, "pivot_left", 0)  # enveloppe calee comme avant
            x = left + anchor + _lay(K_HNX, 0) + self.origin[0]
            y = top + _lay(K_HNY, 8) + self.origin[1]
        else:
            x = left + _lay(K_NX, 24) + self.origin[0]
            y = top + _lay(K_NY, 380) + self.origin[1]
        geom = f"{self.size[0]}x{self.size[1]}+{x}+{y}"
        if geom != self.geom or not self.shown:
            self.win.geometry(geom)
            self.geom = geom
        if not self.shown:
            self.win.deiconify()
            self.win.update_idletasks()
            self._click_through()
            self.win.attributes("-topmost", True)
            self.shown = True


NATIVE = _NativeOverlay()


class _Banner:
    """Bandeau d'arrivee dans un systeme non decouvert : 2 s au centre (X) et au tiers (Y)."""

    def __init__(self) -> None:
        self.win: Any = None
        self.canvas: Any = None
        self.key: Any = None
        self.shown = False
        # 1.2.65 : bandeau a duree minimale VISIBLE (5e champ de S.banner, en secondes)
        self._mban: Any = None
        self._mseen = 0.0
        self._mlast: float | None = None

    def _ensure(self) -> bool:
        if self.win is not None:
            return True
        if S.frame is None:
            return False
        try:
            win = tk.Toplevel(S.frame)
            win.withdraw()
            win.overrideredirect(True)
            win.attributes("-topmost", True)
            try:
                win.attributes("-transparentcolor", NATIVE_KEY)
            except Exception as ex:
                logger.debug("Transparence indisponible (bandeau)", exc_info=ex)
            win.configure(bg=NATIVE_KEY)
            canvas = tk.Canvas(win, bg=NATIVE_KEY, highlightthickness=0, bd=0)
            canvas.pack(fill="both", expand=True)
            self.win, self.canvas = win, canvas
            return True
        except Exception as ex:
            logger.debug("Bandeau indisponible", exc_info=ex)
            return False

    def hide(self) -> None:
        if self.win is not None and self.shown:
            try:
                self.win.withdraw()
            except Exception as ex:
                logger.debug("Bandeau : masquage rate", exc_info=ex)
        self.shown = False

    def close(self) -> None:
        if self.win is not None:
            try:
                self.win.destroy()
            except Exception as ex:
                logger.debug("Bandeau : fermeture ratee", exc_info=ex)
        self.win = self.canvas = None
        self.key = None
        self.shown = False

    def tick(self) -> None:
        ban = S.banner
        now = time.time()
        mins = ban[4] if ban and len(ban) > 4 and ban[4] else 0
        if mins:
            # 1.2.65 (demande de l'auteur) : le panneau de fin de chasse reste au moins `mins`
            # secondes reellement affiche (le temps masque, carte ou jeu en arriere-plan, ne
            # compte pas), 30 s au plus apres l'echeance
            if self._mban is not ban:
                self._mban, self._mseen, self._mlast = ban, 0.0, None
            done = self._mseen >= mins or now >= ban[2] + 30
        else:
            done = not ban or now >= ban[2]
        if done:
            if ban:
                S.banner = None
            self._mlast = None
            self.hide()
            return
        if not _setting_int(K_O_BANNER, 1):
            S.banner = None
            self.hide()
            return
        if not _native_active() or not _setting_int(K_OVERLAY, 1) or not _overlay_allowed():
            self._mlast = None
            self.hide()
            return
        if not self._ensure():
            return
        if mins:
            if self._mlast is not None:
                self._mseen += now - self._mlast
            self._mlast = now
        import tkinter.font as tkfont

        title, system = ban[0], ban[1]
        color = ban[3] if len(ban) > 3 and ban[3] else _pal("undisc")  # 1.2.36 : couleur du verdict
        scale = max(0.6, min(2.0, _lay(K_OVSCALE, 100) / 100.0))
        key = (title, system, scale, color)
        if key != self.key:
            f_title = tkfont.Font(family="Segoe UI", size=int(round(26 * scale)), weight="bold")
            f_sys = tkfont.Font(family="Segoe UI", size=int(round(15 * scale)), weight="bold")
            w = max(f_title.measure(title), f_sys.measure(system)) + int(80 * scale)
            h = int(110 * scale)
            c = self.canvas
            c.delete("all")
            c.config(width=w, height=h)
            c.create_polygon(
                _round_rect_points(2, 2, w - 2, h - 2, (_skin("radius") + 2) * scale), smooth=True,
                fill=_skin("bg"), outline=color, width=2,
            )
            c.create_text(w / 2, h * 0.38, text=title, fill=color, font=f_title)
            c.create_text(w / 2, h * 0.74, text=system, fill=_skin("main"), font=f_sys)
            self.size = (w, h)
            self.key = key
            self.geom = ""
        rect = _game_rect()
        if rect:
            left, top, gw, gh = rect[0], rect[1], rect[2] - rect[0], rect[3] - rect[1]
        else:
            left, top = 0, 0
            gw, gh = self.win.winfo_screenwidth(), self.win.winfo_screenheight()
        w, h = self.size
        geom = f"{w}x{h}+{left + (gw - w) // 2}+{top + gh // 6 - h // 2}"
        if geom != getattr(self, "geom", ""):
            self.win.geometry(geom)
            self.geom = geom
        if not self.shown:
            self.win.attributes("-alpha", max(0.4, min(1.0, _setting_int(K_OVALPHA, 92) / 100.0)))
            self.win.deiconify()
            self.win.update_idletasks()
            NATIVE._click_through(self.win)
            self.win.attributes("-topmost", True)
            self.shown = True


BANNER = _Banner()


GAL_LEFT, GAL_TOP = 0.09, 0.12  # 1.2.7, 1.2.8 (encore trop a gauche : cachait les icones du jeu) : part de l'ecran


def _gal_hold() -> bool:
    """1.2.7 : carte galactique ouverte et option « bandeaux a gauche, touche tenue » cochee."""
    from .constants import K_GAL_HOLD
    from .overlay import _where
    return _where() == "gal" and bool(_setting_int(K_GAL_HOLD, 1))


def _mods_down() -> bool:
    """Une des touches choisies (Reglages > Overlay, Ctrl, Alt, Maj par defaut) est enfoncee."""
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        from .constants import K_FOLD_KEYS, FOLD_KEYS_DEFAULT
        from .core import _setting_str
        from .keys import _parse_fold_keys
        vks = _parse_fold_keys(_setting_str(K_FOLD_KEYS, FOLD_KEYS_DEFAULT) or FOLD_KEYS_DEFAULT) \
            or _parse_fold_keys(FOLD_KEYS_DEFAULT)
        get = ctypes.windll.user32.GetAsyncKeyState
        return any(get(vk) & 0x8000 for vk in vks)
    except Exception:
        return False


def _folded(data: dict) -> dict:
    """Overlay plie (souhait de l'auteur) : premiere note, alertes carburant, et une ligne par carte."""
    if not _setting_int(K_O_FOLD, 1) or time.time() < S.native_force_until or _mods_down():
        return data
    warn = _pal("warn")
    notes = data["notes"]
    # replie : la ligne Scans n'apparait qu'au depliage, tout en bas (0.64.0, souhait de l'auteur)
    kept = notes[:1] + [n for n in notes[1:] if n[1] == warn or _is_types_note(n[0]) or str(n[0]).startswith(("Bio", "▸"))]
    # replie : seulement la planete bio la plus chere (la premiere « ▸ »), le reste au depliage
    # lignes deja triees par valeur restante : la premiere encore a prelever (sans ✓) ;
    # une planete finie passe la main a la suivante (0.64.1, souhait de l'auteur)
    bio = [i for i, n in enumerate(kept) if str(n[0]).startswith("▸")]
    first = next((i for i in bio if "✓" not in str(kept[i][0])), bio[0] if bio else None)
    if first is not None:
        kept = [n for i, n in enumerate(kept) if i == first or not str(n[0]).startswith("▸")]
    # la bulle autour du vaisseau n'apparait qu'au depliage (0.65.0, souhait de l'auteur) ; depuis
    # 0.72.0 elle est fusionnee dans « À découvrir près de toi » (cle « around »), replie = 1 ligne
    # replie : une ligne par carte ; si c'est « Chargement… », on garde aussi le meilleur
    # systeme deja connu juste dessous (vu par l'auteur le 2026-12-13 : replie, il ne voyait rien)
    def _first(rows: list) -> list:
        if len(rows) > 1 and str(rows[0][1]).startswith(_L("Loading…")):
            return rows[:2]
        return rows[:1]

    # 1.2.33 (demande de l'auteur) : la ligne trou noir / Wolf-Rayet / probable reste affichee
    # meme repliee, a sa place (2e ligne)
    # repere par son symbole (la couleur jaune existe aussi dans certains themes)
    rare_marks = ("●", "✦", "◇")

    def _rows(s: dict) -> list:
        rows = s["rows"]
        keep = _first(rows)
        if s.get("key") == "around":
            rare = [r for r in rows if len(r) > 4 and isinstance(r[4], (tuple, list))
                    and str(r[4][0]).startswith(rare_marks)]
            keep = [r for r in rows if r in keep or r in rare[:1]]
        return keep
    secs = [dict(s, rows=_rows(s), foot2="") for s in data["sections"] if s.get("key") != "bubble"]
    # 1.2.22 (auteur) : « À voir » replie tient sur UNE ligne : « ● À voir  ★★ Mars  831 ls »,
    # sans le nombre de points ni le detail
    for i, s in enumerate(secs):
        if s.get("key") == "poi" and s["rows"]:
            r = s["rows"][0]
            secs[i] = dict(s, rows=[], sub="", head_row=(r[0], r[1], r[2]))
    return {"notes": kept, "sections": secs}


def _native_poll() -> None:
    if config.shutting_down or S.frame is None:
        return
    try:
        NATIVE.tick()
    except Exception as ex:
        logger.debug("Native overlay tick failed", exc_info=ex)
    try:
        BANNER.tick()
    except Exception as ex:
        logger.debug("Bandeau tick failed", exc_info=ex)
    try:
        from .trous_noirs import check_sounds
        check_sounds()  # 1.2.34 : son des que l'etoile rare est confirmee non decouverte
    except Exception as ex:
        logger.debug("Son etoile rare : verification ratee", exc_info=ex)
    S.frame.after(150, _native_poll)
