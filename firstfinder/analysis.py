"""Analyse copiable, aide, rapport developpeur et journal du plugin."""
from __future__ import annotations

from .i18n import _L, fix
from typing import Any
import collections
import logging
import sys
import time

from .constants import (
    K_SCOOP_UNK,
    ANALYSIS_SECTIONS,
    DEFAULT_THEME,
    K_DEADKEY,
    K_HKSCOPE,
    K_HORIZ,
    K_KEY_ANALYSIS,
    K_KEY_EXPLORE,
    K_KEY_TARGET,
    K_KEY_HERE,
    K_KEY_DEST,
    K_KEY_OVL,
    K_KEY_SCAN,
    K_KILL,
    K_KILLKEY,
    K_MAXW,
    K_MODBOXEL,
    K_MODCOPY,
    K_MODROUTE,
    K_NEXTKEY,
    K_NX,
    K_NY,
    K_REPEATKEY,
    K_SCOOP,
    K_SHIPPROF,
    K_THEME,
    MAX_SHORTCUT,
    VERSION,
    _INT_DEFAULTS,
    _INT_SETTINGS,
)
from .core import (
    S,
    _set_message,
    _setting_int,
    _setting_str,
    logger,
)
from .constants import DEFAULT_EXTRA, DEFAULT_KEYS
from .keys import (
    _combo_text,
    _extra_text,
    _key_label,
    _keys_human,
    _shortcut_text,
)
from .net import (
    LIMITER,
)
from .store import (
    _lay,
)
from .scoring import (
    _boxel_radius,
)
from .verify import (
    _boxel_list,
    _boxel_pool,
)
from .route import (
    _bubble_details,
    _plan_route,
    _visit_details,
    _visit_entries,
)
from .hotkeys import (
    _hotkey_specs,
    _hotkey_status_text,
)
from .overlay import (
    _overlay_allowed,
)
from .native import (
    NATIVE,
    _native_active,
)
from .display import (
    _build_lines,
)


def _analysis_data() -> dict[str, Any]:
    """Collecte les donnees brutes de l'analyse (sans filtre)."""
    data: dict[str, Any] = {
        "state": [], "visit": [], "boxel": [], "net": [], "keys": "", "errors": [],
    }
    try:
        data["state"] = [text for text, _color in _build_lines(full=True)]
        from .scoring import star_refused
        from .constants import STAR_CLASSES
        off = star_refused()
        if off:
            ok = " ".join(c for c in STAR_CLASSES if c not in off)
            data["state"].append(
                fix(_L('Star filter active ({v1}): {hidden} system(s) dropped').format(v1=ok or _L('none'), hidden=S.scoop_hidden))
            )
    except Exception as ex:
        data["errors"].append(_L('state unavailable: {v1}: {ex}').format(v1=type(ex).__name__, ex=ex))
    try:
        data["visit"] = list(_visit_details())
    except Exception as ex:
        data["errors"].append(_L('list unavailable: {v1}: {ex}').format(v1=type(ex).__name__, ex=ex))
    try:
        data["boxel"] = list(_boxel_pool())
    except Exception as ex:
        data["errors"].append(_L('boxels unavailable: {v1}: {ex}').format(v1=type(ex).__name__, ex=ex))
    data["net"] = LIMITER.describe()
    with S.lock:
        data["net"].append(
            _L('Known systems remembered: {v1} | checks in progress: {v2} | not found, dropped: {v3}').format(v1=len(S.known), v2=len(S.verifying), v3=len(S.dead))
        )
    data["keys"] = _hotkey_status_text()
    return data


def _default_filters() -> dict[str, Any]:
    return {
        "sections": {key for key, _label in ANALYSIS_SECTIONS},
        "text": "", "vstate": _L('all'), "level": _L('all levels'), "maxdist": 0.0, "limit": 0,
    }


def _analysis_text(data: dict[str, Any], flt: dict[str, Any] | None = None) -> str:
    """Met en forme l'analyse en appliquant les filtres (texte, etat, niveau, distance, nombre)."""
    flt = flt or _default_filters()
    sections = flt["sections"]
    words = [w for w in str(flt["text"]).lower().split() if w]
    vstate = flt["vstate"]
    level = flt["level"]
    maxdist = float(flt["maxdist"] or 0)
    limit = int(flt["limit"] or 0)

    def match(line: str) -> bool:
        low = line.lower()
        return all(w in low for w in words)

    def cut(rows: list[str]) -> list[str]:
        return rows[:limit] if limit > 0 else rows

    out: list[str] = [
        _L('FirstFinder {VERSION} - analysis of {v2}').format(VERSION=VERSION, v2=time.strftime('%Y-%m-%d %H:%M:%S'))
    ]
    active = []
    if words:
        active.append(_L('text "{v1}"').format(v1=flt['text']))
    if vstate != _L('all'):
        active.append(_L('check: {vstate}').format(vstate=vstate))
    if level != _L('all levels'):
        active.append(_L('relevance: {level}').format(level=level))
    if maxdist > 0:
        active.append(_L('distance <= {maxdist:.0f} ly').format(maxdist=maxdist))
    if limit > 0:
        active.append(_L('{limit} lines max').format(limit=limit))
    if active:
        out.append(_L('Filters: ') + ", ".join(active))

    def section(title: str) -> None:
        out.append("")
        out.append(f"== {title} ==")

    names: list[str] = []
    if "state" in sections:
        section(_L('State'))
        rows = [t for t in data["state"] if match(t)]
        out.extend(cut(rows) or [_L('(no line)')])
    if "visit" in sections:
        rows, row_names = [], []
        for i, (name, dist, info) in enumerate(data["visit"], 1):
            if maxdist > 0 and dist > maxdist:
                continue
            if level != _L('all levels') and not str(info).lower().startswith(level):
                continue
            line = _L('{i}. {name} | {dist:.0f} ly | {info}').format(i=i, name=name, dist=dist, info=info)
            if match(line):
                rows.append(line)
                row_names.append(name)
        section(_L('Systems to visit ({v1} of {v2})').format(v1=len(rows), v2=len(data['visit'])))
        out.extend(cut(rows) or [_L('(none)')])
        names.extend(row_names[:limit] if limit > 0 else row_names)
    if "boxel" in sections:
        rows, row_names = [], []
        for i, e in enumerate(data["boxel"], 1):
            state = e.get("vstate", "?")
            if maxdist > 0 and e["dist"] > maxdist:
                continue
            if vstate == _L('unknown only') and state not in ("unknown", "off"):
                continue
            if vstate == _L('not checked') and state not in ("error", "skipped"):
                continue
            if vstate == _L('pending') and state != "pending":
                continue
            line = (
                _L('{i}. {v2} | ~{v3:.0f} ly | check: {state} | {v5}').format(i=i, v2=e['name'], v3=e['dist'], state=state, v5=e['label'])
            )
            if match(line):
                rows.append(line)
                row_names.append(e["name"])
        section(_L('Estimated boxels ({v1} of {v2})').format(v1=len(rows), v2=len(data['boxel'])))
        out.extend(cut(rows) or [_L('(none)')])
        names.extend(row_names[:limit] if limit > 0 else row_names)
    if "net" in sections:
        section(_L('Network requests'))
        out.extend(r for r in data["net"] if match(r))
    if "keys" in sections:
        section(_L('Shortcuts'))
        out.append(data["keys"])
    if "names" in sections and names:
        section(_L('Names only (one per line)'))
        seen: set[str] = set()
        for name in names:
            if name not in seen:
                seen.add(name)
                out.append(name)
    for err in data["errors"]:
        out.append(f"({err})")
    return "\n".join(out)


def _analysis_report() -> str:
    """Analyse complete, sans filtre (bouton de la fenetre principale)."""
    return _analysis_text(_analysis_data())


_LOG_RING: collections.deque = collections.deque(maxlen=200)


class _LogRing(logging.Handler):
    """Garde les derniers messages du plugin pour le rapport developpeur."""

    def emit(self, record: logging.LogRecord) -> None:
        try:
            msg = record.getMessage()
            if record.exc_info and record.exc_info[0] is not None:
                msg += f" | {record.exc_info[0].__name__}: {record.exc_info[1]}"
            _LOG_RING.append(f"{time.strftime('%H:%M:%S')} {record.levelname} {msg}"[:300])
        except Exception:
            pass


def _chance_lines() -> list[str]:
    try:
        from .chances import summary
        return summary() or [_L('  (reading journals)')]
    except Exception:
        return []


def _norm_keys(text: str) -> str:
    t = (text or "").lower().replace(" ", "").replace("shift", "maj")
    return t


def _with_default(current: str, default: str) -> str:
    """1.1.46 : « Ctrl+Maj+K (défaut : Ctrl+Maj+J) » quand le réglage diffère du défaut."""
    cur = _keys_human((current or "").strip()) or _L('(not assigned)')
    default = _keys_human(default)
    if not default:
        return _L('{cur} (default: none)').format(cur=cur) if (current or "").strip() else cur
    if _norm_keys(current) == _norm_keys(default):
        return cur
    return _L('{cur} (default: {default})').format(cur=cur, default=default)


def _help_text() -> str:
    """Aide pour quelqu'un qui decouvre le plugin : d'abord a quoi il sert et comment
    demarrer, puis chaque fonction en mots simples, les raccourcis et un petit lexique."""
    sys_k, around_k, route_k = (_shortcut_text(g, 1) for g in ("sys", "around", "route"))
    target_k = _keys_human(_extra_text(K_KEY_TARGET)) or _L('(shortcut not assigned)')
    lines = [
        _L('FIRSTFINDER {VERSION} - HELP').format(VERSION=VERSION),
        "",
        _L('WHAT IS IT FOR?'),
        _L('  FirstFinder helps you be the FIRST to discover systems in Elite Dangerous.'),
        _L('  It looks around you for systems nobody has reported yet, computes'),
        _L('  a route through them, can target the jumps for you (experimental option),'),
        _L('  watches your fuel and shows you the value of the bio left to map.'),
        _L('  It also points out what is worth a detour in your current system ("Worth a look" card):'),
        _L('  signals, remarkable planets, rare stars.'),
        _L('  Everything is shown in the EDMC window and as an in-game overlay.'),
        "",
        # 1.2.9 (choix de l'auteur) : une phrase au lieu du tableau par tranche de distance
        _L('WHERE TO FIND PRISTINE SYSTEMS'),
        _L('  The chances of finding never-discovered systems rise mainly as you move away'),
        _L('  from the bubble and from busy routes (such as the one to Colonia).'),
        _L('  Guide: almost 0 % within 1,000 ly of Sol, 40 to 60 % beyond 5,000 ly'),
        _L('  off the beaten routes.'),
        "",
        _L('QUICK START (5 minutes)'),
        _L('  1. Start the game then EDMC. Make a jump: FirstFinder learns your position and your'),
        _L('     ship (jump range, fuel tank).'),
        _L('  2. To explore: the "Map" button opens the map of the galaxy with 3 suggested'),
        _L('     journeys (near, medium, far); pick one then "Go".'),
        _L('  3. To go to a specific place: type its name in "Destination", choose the'),
        _L('     mode ("Auto" is almost always fine) then "Calculate".'),
        _L('  4. At each step, the next system is copied: paste it in the search box of the'),
        _L('     galaxy map (Ctrl+V). Option: "Auto jump" types the name and plots the route for you'),
        _L('     (off by default, see EXPERIMENTAL OPTIONS).'),
        _L('  5. Hover over a button in the window: a tooltip explains what it does.'),
        _L('  In the game, bind on the KEYBOARD: open galaxy map, UI up and'),
        _L('  UI select, galaxy map: yaw right and zoom out (for the auto jump).'),
        "",
        _L('THE EDMC WINDOW, LINE BY LINE'),
        _L('  • Name of your current system, and what the databases know (known, number of bodies,'),
        _L('    or UNKNOWN = nobody has reported it).'),
        _L('  • BIO to map: planets with life to analyse here, and what it is worth.'),
        _L('  • Fuel: reserve, number of possible jumps, and whether the star is scoopable.'),
        _L('  • ROUTE → destination: jumps left, mode, "target ✓" when the game is targeting'),
        _L('    the next step, and the next 3 steps with their shortcut.'),
        _L('  Buttons:'),
        _L('  • Destination + "Calculate": computes the route. "✕" stops it.'),
        _L('  • Mode ▾: Auto, Fast, Economical or Neutrons (see ROUTE), and "FSD'),
        _L('    supercharged at start" if you have just scooped a neutron star cone.'),
        _L('  • Bubble: looks for systems to discover around you. It starts by itself on'),
        _L('    each arrival; while travelling, the one of the next step is searched during the jump.'),
        _L('    In "To discover near you": ★ UNKNOWN = guessed name that no database knows;'),
        _L('    ★ TO CHECK = guessed name shown right away, check in progress (it disappears'),
        _L('    if it is already known). The auto jump targets UNKNOWN first.'),
        _L('  • Copy #1: copies the best suggested system (to paste in the galaxy map).'),
        _L('  • Map (right of "✕"): map of the galaxy, your route and suggested journeys (see THE MAP).'),
        _L('  • Worth a look: everything worth a detour in the current system, and the window'),
        _L('    "Black holes, Wolf-Rayet".'),
        _L('  • Back to bubble: fastest route to Sol (or your home system).'),
        _L('  • Auto jump: yes / no: targets the steps automatically or not.'),
        _L('  • Refuel nearby: the 3 nearest stations and the 3 nearest fleet carriers'),
        _L('    where you can sell your exploration and exobiology data (Spansh), fitting your'),
        _L('    ship, and Sol, on a map (wheel: zoom, drag: move, double-click:'),
        _L('    reframe). Two boxes choose what you sell. "Go" computes the route. A fleet'),
        _L('    carrier seen less than 30 days ago is preferred (it can move).'),
        _L('  • More ▾: route history (each saved route is drawn on a map), copy the current'),
        _L('    system or the final destination, clear the list, copy the full analysis, check'),
        _L('    for updates.'),
        _L('  Names copied by FirstFinder do not go into the clipboard history'),
        _L('  of Windows (Win+V).'),
        "",
        _L('THE OVERLAY (in game)'),
        _L('  Translucent cards over the game, visible only when the game is in the'),
        _L('  foreground: current system, bio, fuel, route, suggested systems. The'),
        _L('  mouse goes through them. Settings > Overlay: what is shown and where (cockpit, SRV,'),
        _L('  on foot, maps), position (vertical or at the top of the screen), theme and colours,'),
        _L('  layout remembered for each ship.'),
        _L('  Settings > Overlay > Text > "Banners shown": 12 boxes to show or'),
        _L('  hide each card (system, planets, bio, scans, to discover, route, Worth a look,'),
        _L('  fuel, radar, messages, UNDISCOVERED banner). Themes: Settings > Overlay > Theme.'),
        _L('  System panel (in the centre): name, star and status, then "Planets" (types'),
        _L('  present and position of important worlds), the bio total and ONE bio planet:'),
        _L('  the one where a sample is in progress, else the one you are near, else the'),
        _L('  most valuable one left to sample. Unfolded: all bio planets, then "Planet'),
        _L('  scans" (scan and mapping value of each planet).'),
        _L('  Lights: on "To discover near you", "42/100 ly" = distance already analysed'),
        _L('  around you; the dot is grey under half, orange after, green at 100/100.'),
        _L('  On the route, the dot is green if the next step has already been examined'),
        _L('  (replaceable or not), grey otherwise; "Calculating…" during a calculation.'),
        _L('  Next to the name of the current system, its status updates with each scan:'),
        _L('  UNDISCOVERED · 3/12 scanned (your scans / total), DISCOVERED BY YOU ✓, PARTIAL · n to'),
        _L('  scan, or KNOWN. When arriving in a pristine system, a pink banner'),
        _L('  "UNDISCOVERED SYSTEM" is shown for 4 seconds at the top centre.'),
        _L('  FSS spectrum: when the FSS opens in a pristine system, the "spectral'),
        _L('  analysis" bar is captured and read; a line "Spectrum: rocky · WATER WORLD …"'),
        _L('  gives the types present (at least one planet per peak), corrected by your scans.'),
        _L('  The capture is cleared when you leave the system.'),
        _L('  "Worth a look" (right of the system): what deserves a detour here. Signals of the system'),
        _L('  and of planets, remarkable planets (rare worlds, terraformables, rings...),'),
        _L('  rare stars and bodies reported by Spansh, in 4 levels: ★★★ must see (Guardian,'),
        _L('  Thargoid, Titan, non-human signal, stellar phenomenon: a sound plays), ★★ rare'),
        _L('  (rare worlds, rare stars), ★ worth seeing, no star: if you pass by. A lower level'),
        _L('  never goes ahead of a higher one. Folded: the best one only; unfolded: everything.'),
        _L('  Combat and'),
        _L('  distress signals are ignored. Settings > Points of interest: categories and sound.'),
        _L('  Ground sites (Guardian, Thargoid, geology...): visible on arrival if the'),
        _L('  system is known to Spansh; otherwise only after the FSS scan of the planet'),
        _L('  (the honk alone does not give the planet signals).'),
        _L('  Automatic FSS (experimental option, off by default): in an undiscovered system,'),
        _L('  or a known one with bodies missing from the databases, the FSS opens by itself for ~1 s'),
        _L('  (your "Open FSS" key, on the keyboard), the bar is read then the auto jump continues.'),
        _L('  The game only opens the FSS at zero throttle: the plugin first sets throttle to 0 %, then'),
        _L('  back to 100 % when leaving the FSS. You need KEYBOARD keys in the game for "Set'),
        _L('  speed to 0 %" and "Set speed to 100 %" (Ship controls >'),
        _L('  Flight throttle). With a throttle lever, move it to take back control.'),
        _L('  Neutron star: the FSS waits for the FSD to be supercharged (scoop the cone), opens'),
        _L('  about 3 s later, then the auto jump targets the next step.'),
        _L('  Option: Settings > Experimental > "After the honk, open the FSS by itself".'),
        _L('  Known and complete system: "Planets: …" line taken from Spansh, without opening the FSS.'),
        _L('  Shortcuts {0}…, {2}…, {4}…: with "Auto jump" ticked, the chosen system is'),
        _L('  targeted by itself in the galaxy map (Settings > Route, shortcuts box).'),
        _L('  Boxels ({2}…): if the game does not know the name and "Boxel not found: try'),
        _L('  the next names" is ticked (Experimental, off by default), the map stays'),
        _L('  open and the next boxel is tried (15 attempts at most). Press the same'),
        _L('  combination again to stop the search.'),
        _L('  Sounds: a soft water drop when the FSS finds bio, two rising drops'),
        _L('  for an Earth-like, water or ammonia world (Settings > Sounds, volume).'),
        _L('  Folded overlay (default): one line per card; hold one of the chosen keys'),
        _L('  (Ctrl, Alt or Shift by default) to unfold everything. Fuel alerts stay'),
        _L('  always visible. Keys: Settings > Overlay > "Keys that unfold".'),
        _L('  • Galaxy map: the cards stay hidden so they do not cover the map icons.'),
        _L('    Hold Ctrl, Alt or Shift: they appear, unfolded, on the left. Release: they go.'),
        "",
        _L('FINDING SYSTEMS TO DISCOVER'),
        _L('  • Bubble: compares EDSM, Spansh (and EDAstro if enabled) around you and'),
        _L('    ranks systems by interest: unknown, partially discovered (planets'),
        _L('    left to scan), star, distance. Shortcuts {0}..{1}: copy the n-th one.'),
        _L('    Settings > Sources: what makes an already discovered system interesting (partial):'),
        _L('    undiscovered stars or planets, bio never mapped, non-bio signals'),
        _L('    (geology, sites, Thargoid...) or rings never mapped.'),
        _L('  • Accepted star types (Settings > Route): one box per class, sorted by'),
        _L('    group; buttons "Scoopable only", "All", "None". Applies to'),
        _L('    the bubble, boxels, detours and auto jump. "Keep systems whose'),
        _L('    star is still unknown" lets guessed names and undiscovered systems through.'),
        _L('    Alt+1 (boxel search): a system the game finds but whose star is refused'),
        _L('    is skipped and the next name is tried. In brown dwarf zones (L, T, Y),'),
        _L('    tick them in Advanced > Route > Accepted stars, or Alt+1 finds nothing.'),
        _L('  • Guessed boxels: in a sector, systems are numbered. The plugin guesses'),
        _L('    the numbers nobody has reported yet (e.g. "…d1-24" after "…d1-23").'),
        _L('    Shortcuts {2}..{1}, "next" and "not found" (the name does not exist in the'),
        _L('    game: it is dropped). Settings > Boxels.'),
        _L('  • Black holes and Wolf-Rayet (Settings > To discover): one line at a time, in'),
        _L('    2nd place in "To discover near you", shown even when folded (Wolf-Rayet first,'),
        _L('    then black hole, otherwise the nearest probable). Conditions:'),
        _L('    - ● BLACK HOLE / ✦ WOLF-RAYET (confirmed): the game gave the star type. That'),
        _L('      happens only when the system is targeted (Alt+1…, auto jump, by hand) or is'),
        _L('      on the route plotted in the galaxy map. Unknown to the databases = probably'),
        _L('      undiscovered. A sound plays once per star (low note: black hole; two bright'),
        _L('      notes: Wolf-Rayet).'),
        _L('    - ◇ PROBABLE: guessed names of the nearest f, g, h boxels within 1000 ly,'),
        _L('      range set in Settings > To discover (100 to 1000 ly),'),
        _L('      or automatic: it grows when the checks are idle and shrinks when they are busy;'),
        _L('      unknown to the databases. The mass letter of a name (a to h) gives the size'),
        _L('      of the main star: black holes are mostly in e, f, g boxels, Wolf-Rayet in h'),
        _L('      boxels. The distance is approximate (centre of the boxel: up to 1,280 ly'),
        _L('      wide for h). Alt+n starts a hunt: probables are targeted one after the other'),
        _L('      until a rare star is found or you press the key again. The % is the learned'),
        _L('      chance: each try is noted (not found, ordinary star, rare), the best comes first.'),
        _L('      A mass letter under 2 % chance is skipped; a hunt tries 15 names at most,'),
        _L('      2 per boxel at most.'),
        _L('    - Window "Black holes, Wolf-Rayet" (button in "Worth a look"): one list with those'),
        _L('      seen by the game (kept even after a restart) and those already known to players'),
        _L('      (Spansh, within 500 ly). Each line says UNDISCOVERED, ALREADY DISCOVERED or VISITED'),
        _L('      BY YOU; two boxes filter the list, "✕" removes a line, "Go" plots a fast route.'),
        _L('    - Settings > To discover: for black holes and for Wolf-Rayet, tick'),
        _L('      “undiscovered”, “already discovered” (in grey, the nearest) or both.'),
        _L('    - Best method: in the galaxy map, filter the stars by type (black holes,'),
        _L('      Wolf-Rayet) and click one. A banner tells at once: UNDISCOVERED (with the'),
        _L('      sound), ALREADY DISCOVERED, or CHECKING….'),
        _L('  • Star check: when plotting the route to a pasted name, the game gives the'),
        _L('    star class; if you cannot refuel there, the next one is suggested.'),
        _L('  • Real chances: "no known body" does not mean "undiscovered" (many'),
        _L('    players send nothing to the databases). So the plugin shows a chance, learned'),
        _L('    from YOUR journals: near the bubble almost everything is discovered, far away (6000 ly'),
        _L('    and more) much less. A system where someone has already jumped (EDSM) is dropped.'),
        _L('    If you arrive in a system that turns out to be discovered, the next one is copied.'),
        "",
        _L('GOING SOMEWHERE: THE ROUTE'),
        _L('  Modes (each one says whether it looks for pristine systems on the way):'),
        _L('  • Auto: straight to the destination, jump by jump, without detours through'),
        _L('    neutrons. LOOKS FOR pristine systems: steps are replaced by better ones (guessed'),
        _L('    boxel, system with no known body, partial) and a few detours are added'),
        _L('    (20 % more jumps at most, adjustable).'),
        _L('  • Fast: like Auto, jumps close to maximum range, and through'),
        _L('    neutrons if the "neutrons" box of the settings is ticked. LOOKS FOR pristine systems,'),
        _L('    but with less room to replace a step without an extra jump.'),
        _L('  • Economical: shorter jumps that use less fuel. THE BEST FOR'),
        _L('    DISCOVERING: more systems crossed for the same distance, so more'),
        _L('    possible replacements. More jumps than the other modes.'),
        _L('  • Neutrons: "highway" through neutron stars. By scooping their cone, your FSD'),
        _L('    reaches 4 times further. The fastest over long distances, but does NOT'),
        _L('    LOOK FOR ANY pristine system (0 out of 16 measured): only neutron stars are'),
        _L('    given, the game plots the route between them. In the galaxy map, enable'),
        _L('    "Use jet-cone boost" (route options).'),
        _L('  • Route plotted yourself in the galaxy map: handled like Auto, its steps'),
        _L('    can be replaced by systems to discover.'),
        _L('  • Grand voyage (Map, Medium or Far): the destination itself is chosen'),
        _L('    in little explored sectors.'),
        _L('  • In every mode, a neutron star on the route is never replaced'),
        _L('    (its boost is kept).'),
        _L('  On the way:'),
        _L('  • Auto jump (experimental option, enable it first): it only starts'),
        _L('    by hand, with {3} (never by itself when opening'),
        _L('    the game or a new route). Then, a few seconds after each'),
        _L('    step, the plugin opens the galaxy'),
        _L('    map, searches the next step, plots the route, closes the map, and the game'),
        _L('    confirms ("Target: X ✓"). Do not touch the keyboard during these ~10 seconds.'),
        _L('    It waits until you are in the cockpit, safe, FSD idle, and stops if'),
        _L('    you take back control. It stops at the destination. Pressing {3} again'),
        _L('    while it is running stops it (and cancels the current targeting).'),
        _L('    A choice shortcut ({0}…, {2}…, {4}…) pauses it: the route is kept and'),
        _L('    the overlay shows "Auto jump paused". {3} resumes it from where you are.'),
        _L('  Keyboard: keep the same Windows keyboard language while playing.'),
        _L('    Ctrl+Shift or Alt+Shift can switch it without you noticing. The names of systems are'),
        _L('    typed correctly whatever the language, without using your clipboard, but the game keys'),
        _L('    (map, confirm…) may no longer be in the same place.'),
        _L('    On any neutron star, it waits for your FSD to be supercharged (cone'),
        _L('    scooped) before targeting the next step (5 min at most; {3} twice: right away).'),
        _L('  • Without auto jump: the next system is copied at each step; paste it in the'),
        _L('    search box of the galaxy map ({4} pastes it for you).'),
        _L('  • Fuel: the plugin simulates consumption and shows "REFUEL HERE" on a'),
        _L('    scoopable star before a stretch that needs it. Red alert in'),
        _L('    the overlay if you risk running dry.'),
        _L('    If you would arrive at a non-scoopable star with less than 2 jumps of'),
        _L('    fuel, one more jump to a known scoopable star is added.'),
        _L('    When you must scoop before jumping to go on (arrival with less than one jump of fuel'),
        _L('    on a star that is not scoopable), a red line says so in the Route card; the auto'),
        _L('    jump is not blocked.'),
        _L('    Neutron highway (steps several jumps apart): the next neutron star is always'),
        _L('    targeted, then the fuel is checked jump by jump on the route the game plotted'),
        _L('    (refuel assumed at each scoopable star); an alert names the nearest one.'),
        _L('    When the tank gets too low, the auto jump goes to that scoopable star first, then'),
        _L('    resumes the route.'),
        _L('    If the game route already goes to the next step, it is not targeted again'),
        _L('    (validating it again in the map would erase the route).'),
        _L('    Name not confirmed by the game: a second, slower try (the search result list can'),
        _L('    stay greyed for a few seconds). On a neutron highway, the next step is then targeted.'),
        _L('    After the FSD is supercharged, the auto jump waits about 3 s before opening the map.'),
        _L('    Keep Ctrl and Alt released while the name is typed (Ctrl+Alt = AltGr: “@”).'),
        _L('  • Supercharged FSD (neutron star cone scooped): in Auto, Fast or'),
        _L('    Economical, the route is recalculated by itself with this ×4 jump, once per'),
        _L('    system. Also after an EDMC restart (read back from the journal).'),
        _L('  • Replaced steps: a step is only replaced by a better one (guessed boxel or'),
        _L('    system with no known body, then partial). A guessed boxel ("instead of X") is'),
        _L('    missing from all databases: that is where most pristine systems are found.'),
        _L('    If the game does not find it, the auto jump targets X instead.'),
        _L('  • Boxels and the "Only stars I can scoop" box: the star of a guessed boxel'),
        _L('    is unknown, it may not be scoopable. The plugin accepts it anyway if'),
        _L('    your fuel lets you go on without scooping there (one full jump reserve kept).'),
        _L('  • A route you plotted yourself in the galaxy map is picked up by the plugin.'),
        _L('    Exception: a short detour (1 or 2 jumps to a nearby system) keeps the current'),
        _L('    route but stops the auto jump; {3} resumes it from where you are.'),
        _L('  • Off route, it recalculates. On arrival, the route stops by itself.'),
        _L('  • EDMC restarted mid-route: the saved route resumes where you are;'),
        _L('    it is only recalculated if you have left the current step.'),
        _L('  • Every route is saved: More ▾ > Route history shows it on a map and replays it.'),
        "",
        _L('THE MAP ("Map" button)'),
        _L('  The top-down map shows sectors (1280 ly cubes) from EDAstro: bright'),
        _L('  green = almost nobody has been there, red = heavily travelled. Wheel = zoom, drag ='),
        _L('  move, hover = sector name. Three journeys are suggested: 1 Near (a probably'),
        _L('  pristine system), 2 Medium (≈10,000 ly), 3 Far (≈40,000 ly); "◂ Previous /'),
        _L('  Next ▸" show the other suggestions. 4 Manual: "Pick on the map" then'),
        _L('  click a point. "Go" starts the route; one way or loop for 2 and 3.'),
        _L('  Your current route is drawn in pink (steps done in dark, next step circled) and the'),
        _L('  map opens framed on it. A destination that needs a permit is reported before leaving.'),
        _L('  The plugin chains the least travelled sectors (legs of 1500 to 3500 ly, the'),
        _L('  first one may be longer to leave busy areas). As Spansh only'),
        _L('  knows systems already reported, each leg targets a GUESSED SYSTEM NAME'),
        _L('  in the sector, and the galaxy map plotter makes the route: it'),
        _L('  goes through every star, even those nobody has reported. If a name'),
        _L('  does not exist, the auto jump tries the backup names, then accepts any system of the'),
        _L('  same sector. Refuel on the way (the overlay fuel alert keeps watch), and'),
        _L('  enable "Use jet-cone boost" in the map route options.'),
        _L('  EDAstro data (1.5 MB) is downloaded once then every 30 days.'),
        "",
        _L('BIO (life on planets)'),
        _L('  • In your current system: planets with life, likely species, prices, and'),
        _L('    what scan + mapping is worth. Species already analysed are ticked.'),
        _L('  • Each species name is written in the colour of the plant to look for on the'),
        _L("    ground (predicted from the star or the planet's elements, then the colour"),
        _L('    noted by the game after your first sample). Several possible colours: name'),
        _L('    in white, with one small dot per colour.'),
        _L('  • In the bubble: planets with bio never mapped are flagged'),
        _L('    (BIO badge).'),
        _L('  • Surface mini radar: on a planet, shows your path and the minimum distance'),
        _L('    to keep between two samples of the same species.'),
        _L('  Settings > Overlay > Bio: where to show it (cockpit, SRV, on foot, maps, probe scan'),
        _L('  of a planet: only the system panel, with its bio).'),
        "",
        _L('AUTOMATIC DISCOVERY SCANNER (option)'),
        _L('  When arriving in a new system, the plugin holds the discovery scanner'),
        _L('  key for you (the "honk"), once per system. Settings > Experimental,'),
        _L('  off by default.'),
        _L('  If your HUD is in Combat mode, it first switches to Analysis mode (you need a'),
        _L('  KEYBOARD key for "HUD mode" in the game controls), then fires the scanner.'),
        _L('  It also remembers the fire group where the scanner worked (for each ship)'),
        _L('  and goes back to it before pressing, for example after a probe scan (you'),
        _L('  need KEYBOARD keys for "Next fire group" and "previous").'),
        "",
        _L('EMERGENCY EXIT (option)'),
        _L('  Pressing the key twice within 5 s closes Elite Dangerous, wherever you'),
        _L('  are in the game. Off by default: Settings > Experimental.'),
        "",
        _L('SHORTCUTS (with your current settings; "default" = original key)'),
        _L('  {v1}..{SHORTCUT}   Bubble: copies the n-th system (and pastes it if the option is on)').format(v1=_with_default(sys_k, 'Ctrl+1'), SHORTCUT=MAX_SHORTCUT),
        _L('  {v1}..{SHORTCUT}  Guessed boxels: copy + paste the n-th one').format(v1=_with_default(around_k, 'Alt+1'), SHORTCUT=MAX_SHORTCUT),
        _L('  {v1}..{SHORTCUT}  Route: copy + paste step n').format(v1=_with_default(route_k, 'Ctrl+Shift+1'), SHORTCUT=MAX_SHORTCUT),
        _L('  {v1}  Next boxel: copy + paste').format(v1=_with_default(_key_label(K_NEXTKEY), DEFAULT_KEYS[K_NEXTKEY])),
        _L('  {v1}  Boxel not found, then the next one').format(v1=_with_default(_key_label(K_DEADKEY), DEFAULT_KEYS[K_DEADKEY])),
        _L('  {v1}  Repeat the last name').format(v1=_with_default(_key_label(K_REPEATKEY), DEFAULT_KEYS[K_REPEATKEY])),
    ]
    for key, label in (
        (K_KEY_SCAN, _L('Start the bubble')), (K_KEY_OVL, _L('Show / hide the overlay')),
        (K_KEY_ANALYSIS, _L('Copy the analysis')), (K_KEY_EXPLORE, _L('Map')),
        (K_KEY_TARGET, _L('Auto jump: target the next step now')),
        (K_KEY_HERE, _L('Copy current system')),
        (K_KEY_DEST, _L('Copy final destination')),
    ):
        value = _extra_text(key)
        lines.append(f"  {_with_default(value, DEFAULT_EXTRA.get(key, ''))}  {label}")
    from .constants import K_FOLD_KEYS, FOLD_KEYS_DEFAULT, K_O_FOLD
    if _setting_int(K_O_FOLD, 1):
        fold = (_setting_str(K_FOLD_KEYS, FOLD_KEYS_DEFAULT) or FOLD_KEYS_DEFAULT).strip()
        lines.append(_L('  {v1} (hold)  Unfold the folded overlay (Settings > Overlay)').format(v1=_with_default(fold, FOLD_KEYS_DEFAULT)))
    if _setting_int(K_KILL, 0):
        lines.append(
            _L('  {v1}  Emergency exit (2 presses)').format(v1=_with_default(_setting_str(K_KILLKEY, '') or 'Ctrl+²', 'Ctrl+²'))
        )
        lines.append(
            _L('      refused in combat or interdiction against another player (combat logging, punished by Frontier); allowed against an NPC or if the game is frozen')
        )
    lines += [
        _L('  Shortcuts are active in EDMC and in the ship cockpit.')
        if _setting_int(K_HKSCOPE, 1) else _L('  Shortcuts are active everywhere.'),
        _L('  All of them can be changed in Settings > Shortcuts.'),
        "",
        _L('TROUBLESHOOTING'),
        _L('  • Auto jump does nothing: Settings > Route says which game keys'),
        _L('    are missing; the game must be in the foreground, you in the cockpit.'),
        _L('  • "sources unavailable" or pauses: the sites limit the number of requests.'),
        _L('    Keep the original limits (Settings > Expert > Request limits: EDSM 10,'),
        _L('    Spansh 30, EDAstro 20 per minute); a smaller bubble (Settings > Sources)'),
        _L('    needs fewer requests.'),
        _L('  • EDMC not responding: FirstFinder records what each thread was doing in'),
        _L('    donnees/gels/; attach this file to your help request.'),
        _L('  • "Unknown FSD": switch ship or restart the game (the plugin must read your'),
        _L('    equipment).'),
        _L('  • To ask for help: More ▾ > Copy analysis, then paste the text in'),
        _L('    your message (the Analysis tab also has a "Developer report").'),
        _L('  • Update: once a day at most, FirstFinder looks for a new version on GitHub. More ▾ >'),
        _L('    "Update to version…" installs it, then restart EDMC. By hand: replace load.py, L10n'),
        _L('    and the firstfinder/ folder. The donnees/ folder (your analyses, routes, learned names'),
        _L('    and copied settings) is always kept.'),
        _L('  • Settings: Simple mode (the essentials) or Advanced (everything), at the top of the page.'),
        "",
        _L('SMALL GLOSSARY'),
        _L('  ly: light-year.  Bubble: the inhabited area around Sol.'),
        _L('  Boxel: a cube of the galaxy; systems in it are numbered (letter a..h = size).'),
        _L('  EDSM, Spansh, EDAstro: player databases. A system missing from the databases'),
        _L('  has been reported by nobody, which does not prove it is pristine.'),
        _L('  Partial: already discovered system with planets that have not been scanned.'),
        _L('  FSD: the jump drive.  Scoop: fill the tank near a star (classes'),
        _L('  K, G, B, F, O, A, M) or get boosted in the cone of a neutron star.'),
        _L('  Honk / FSS: the system discovery scanner.'),
    ]
    text = "\n".join(lines)
    return text.replace("{0}", sys_k).replace("{1}", str(MAX_SHORTCUT)).replace(
        "{2}", around_k).replace("{3}", target_k).replace("{4}", route_k)


def _dev_report() -> str:
    """Resume les informations utiles au developpement (sans nom de commandant)."""
    out: list[str] = [f"# FirstFinder {VERSION} - rapport developpeur {time.strftime('%Y-%m-%d %H:%M:%S')}"]
    try:
        from config import appversion

        edmc = str(appversion())
    except Exception:
        edmc = "?"
    out.append(f"Python {sys.version.split()[0]} | {sys.platform} | EDMC {edmc}")

    def section(title: str) -> None:
        out.append("")
        out.append(f"## {title}")

    section(_L('Settings'))
    for key, name, _lo, _hi in _INT_SETTINGS:
        out.append(f"{name} = {_setting_int(key, _INT_DEFAULTS.get(key, 0))}")
    for key in (K_NEXTKEY, K_DEADKEY, K_REPEATKEY):
        out.append(f"touche {key[-4:]} = {_combo_text(key)}")
    for key in (K_MODCOPY, K_MODBOXEL, K_MODROUTE):
        out.append(f"modificateurs {key[-6:]} = {_setting_str(key, '')}")
    out.append(f"theme = {_setting_str(K_THEME, DEFAULT_THEME)}")

    section(_L('State'))
    out.append(
        f"contexte = {S.ctx} | jeu lance = {S.game_up} | jeu au premier plan = {S.fg_game} | "
        f"GuiFocus = {S.gui_focus} | overlay autorise = {_overlay_allowed()} | "
        f"overlay integre = {_native_active()} (affiche = {NATIVE.shown})"
    )
    out.append(
        f"vaisseau = {S.ship_type or '?'} | profils par vaisseau = {_setting_int(K_SHIPPROF, 0)} "
        f"(enregistres : {len(S.layouts)}) | horizontal = {_lay(K_HORIZ, 1)} | "
        f"largeur max = {_lay(K_MAXW, 0)} | X/Y = {_lay(K_NX, 24)}/{_lay(K_NY, 380)}"
    )
    rs = S.route_state
    out.append(
        f"recherche le long du chemin : en cours={rs['running']} spheres={len(S.route_spheres)} "
        f"cache={len(S.route_cache)} {rs.get('msg') or ''}"
    )
    out.append(
        f"systeme = {S.current or '-'} | destination = {S.dest['name'] if S.dest else '-'} | "
        f"portee max = {S.max_range or 0:.1f} | portee boxel = {_boxel_radius():.0f}"
    )
    out.append(f"carburant = {S.fuel_level} / {S.fuel_cap} | etoile d'arrivee = {S.arrival_class or '-'}")
    scan = S.scan
    out.append(
        f"bulle : etat={scan.get('state')} rayon={scan.get('radius')} trouves={scan.get('found')} "
        f"edsm={scan.get('edsm_n')} spansh={scan.get('spansh_n')} outrider={scan.get('out_n')} "
        f"non verifies={scan.get('unverified')}"
    )
    for key in ("message", "edsm_msg", "spansh_msg", "outrider_msg", "edastro_msg"):
        if scan.get(key):
            out.append(f"  {key} : {scan[key]}")

    section(_L('Lists'))
    try:
        around = _boxel_list(filter_stars=False)
        states: dict[str, int] = {}
        for e in around:
            states[e.get("vstate", "?")] = states.get(e.get("vstate", "?"), 0) + 1
        out.append(f"boxels autour de moi : {len(around)} {states}")
        out.append(f"bulle : {len(_bubble_details())} systemes")
        plan = _plan_route(_visit_entries(True))
        if plan:
            out.append(
                f"itineraire : {len(plan['stops'])} etape(s), {plan.get('undiscovered', 0)} non decouvert(s), "
                f"{sum(1 for st in plan['stops'] if st.get('fallback'))} de repli partiel, "
                f"{plan['total']:.0f} al (direct {plan['direct']:.0f} al)"
            )
        else:
            out.append("itineraire : aucun")
    except Exception as ex:
        out.append(f"(listes indisponibles : {type(ex).__name__}: {ex})")
    from .scoring import star_refused
    from .constants import STAR_CLASSES
    off = star_refused()
    out.append(f"filtre etoiles refusees : {' '.join(c for c in STAR_CLASSES if c in off) or 'aucune'} | "
               f"inconnues gardees = {_setting_int(K_SCOOP_UNK, 1)} | ecartes = {S.scoop_hidden}")

    section(_L('Network'))
    out.extend(LIMITER.describe())
    with S.lock:
        out.append(
            f"connus memorises = {len(S.known)} | verifications en cours = {len(S.verifying)} | "
            f"introuvables = {len(S.dead)} | candidats = {len(S.cands)}"
        )

    section(_L('Shortcuts'))
    out.append(_hotkey_status_text())
    try:
        out.append("enregistrables : " + ", ".join(x[4] for x in _hotkey_specs()))
    except Exception as ex:
        out.append(f"(specifications indisponibles : {ex})")

    section(_L('Recent journal events'))
    out.extend(f"{t} {e} {d}" for t, e, d in list(S.events)[-40:]) if S.events else out.append(_L('(none)'))

    section(_L('Plugin messages (latest)'))
    out.extend(list(_LOG_RING)[-80:]) if _LOG_RING else out.append(_L('(no message)'))
    return "\n".join(out)


def _copy_analysis() -> None:
    """Copie toute l'analyse dans le presse-papiers (bouton de la fenetre principale)."""
    if S.frame is None:
        return
    try:
        S.frame.clipboard_clear()
        S.frame.clipboard_append(_analysis_report())
        S.frame.update()
        _set_message(_L('Analysis copied to the clipboard'))
    except Exception as ex:
        logger.debug("Analysis copy failed", exc_info=ex)
        _set_message(_L('Could not copy the analysis'))
