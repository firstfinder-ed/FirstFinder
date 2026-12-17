"""Estimation des gains d'exploration pour FirstFinder : exobiologie et cartographie.

Exobiologie : quelles especes une planete peut accueillir, d'apres ses caracteristiques
(type, atmosphere, gravite, temperature, pression, volcanisme, etoiles, region galactique...)
et ce qu'elles rapportent chez Vista Genomics. Cartographie : valeur de la planete une fois
scannee (FSS) et cartographiee a la sonde (DSS).

Ecrit pour FirstFinder. La facon d'evaluer les regles suit celle d'ED Outrider
(outrider/bio.py, GPL v3), qui suit elle-meme le plugin BioScan. Un fait inconnu
n'elimine jamais une espece : le resultat est un plafond, pas une promesse.

Donnees (firstfinder/ressources/), travail de la communaute :
- bio_rules.json : conditions d'apparition maintenues par EDMC-BioScan (GPL-2.0-or-later),
  carte des regions d'EliteDangerousRegionMap (MIT), telle qu'ED Outrider la distribue ;
- bio_colours.json : variantes de couleur d'EDMC-ExploData (GPL-2.0) ;
- bio_prix.json : prix Vista Genomics par espece (table d'ED Outrider).
Valeur cartographique : formule communautaire d'EDDiscovery (EstimatedValues.cs, apres 3.3).
"""
from __future__ import annotations

import json
import math
import re
import threading
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable

_DIR = Path(__file__).resolve().parent / "ressources"
_REGION_ORIGIN_X, _REGION_ORIGIN_Z = -49985.0, -24105.0
_REGION_CELLS = 83 / 4096  # cases de la carte des regions par annee-lumiere

_lock = threading.Lock()
_data: dict[str, Any] | None = None

UNKNOWN = None  # resultat d'un test quand la donnee manque : ni oui ni non


# ----------------------------------------------------------------- Noms normalises
_LANDABLE = {
    "rocky body": "Rocky body", "icy body": "Icy body",
    "high metal content body": "High metal content body",
    "high metal content world": "High metal content body",
    "rocky ice body": "Rocky ice body", "rocky ice world": "Rocky ice body",
    "metal rich body": "Metal rich body", "metal-rich body": "Metal rich body",
}
_OTHER_PLANETS = {
    "earth-like world": "Earthlike body", "earthlike body": "Earthlike body",
    "gas giant with water-based life": "Gas giant with water based life",
    "gas giant with ammonia-based life": "Gas giant with ammonia based life",
}
_STAR_WORDS = {
    "Neutron Star": "N", "Black Hole": "H", "Supermassive Black Hole": "SupermassiveBlackHole",
    "T Tauri Star": "TTS", "Herbig Ae/Be Star": "AeBe", "Wolf-Rayet Star": "W",
    "MS-type Star": "MS", "S-type Star": "S",
}
_GIANT_COLOUR = {"A": "BlueWhite", "B": "BlueWhite", "F": "White", "G": "White", "K": "Orange", "M": "Red"}


def planet_class(name: Any) -> str:
    key = str(name or "").strip().lower()
    return _LANDABLE.get(key) or _OTHER_PLANETS.get(key) or str(name or "").strip()


def atmosphere(name: Any) -> str:
    """'Thin Carbon dioxide' / 'CarbonDioxide' -> 'carbondioxide' ; aucune -> 'none'."""
    a = str(name or "").strip().lower()
    if a in ("", "none", "no atmosphere"):
        return "none"
    a = re.sub(r"^((thin|thick|hot)\s+)+", "", a)
    a = re.sub(r"\s+atmosphere$", "", a)
    return re.sub(r"[\s\-]", "", a)


def volcanism(name: Any) -> str:
    v = str(name or "").strip().lower()
    if v in ("", "none", "no volcanism"):
        return ""
    return v if v.endswith(" volcanism") else v + " volcanism"


def star_type(name: Any) -> str | None:
    """Code d'etoile du journal ('M', 'DA', 'M_RedGiant') depuis un nom Spansh ou un code."""
    s = str(name or "").strip()
    if " " not in s:
        return s or None
    if s in _STAR_WORDS:
        return _STAR_WORDS[s]
    for pattern, fmt in ((r"^White Dwarf \((\w+)\)", "{}"), (r"^Wolf-Rayet (\w+) Star$", "W{}")):
        m = re.match(pattern, s)
        if m:
            return fmt.format(m.group(1))
    m = re.match(r"^([A-Z]+)(?:-type)? (?:\(([^)]*)\) )?Star$", s)
    if not m:
        return s
    code, detail = m.group(1), (m.group(2) or "").lower()
    if code in _GIANT_COLOUR:
        for word, suffix in (("super giant", "SuperGiant"), ("giant", "Giant")):
            if detail.endswith(word):
                return f"{code}_{_GIANT_COLOUR[code]}{suffix}"
    return code


def _star_is(query: str, code: str | None) -> bool:
    """Une lettre de classe couvre aussi ses geantes ; D, C et W couvrent leurs sous-types."""
    if not code:
        return False
    if query == "Ae":
        return code.startswith("Ae")
    if query in _GIANT_COLOUR:
        return code == query or code.startswith(query + "_")
    if query in ("D", "C", "W"):
        return code.startswith(query)
    return code == query


def _luminosity_is(want: str, have: Any) -> bool:
    return bool(have) and str(have) in {want + x for x in ("", "a", "b", "ab", "z")}


# ----------------------------------------------------------------- Donnees
def _read_json(name: str) -> Any:
    with open(_DIR / name, encoding="utf-8") as fh:
        return json.load(fh)


def _load() -> dict[str, Any] | None:
    """Regles, couleurs et prix, prepares une seule fois (None si un fichier manque)."""
    global _data
    with _lock:
        if _data is not None:
            return _data or None
        try:
            rules = _read_json("bio_rules.json")
            colours = _read_json("bio_colours.json").get("colors") or {}
            prices = _read_json("bio_prix.json").get("prix") or {}
        except (OSError, ValueError, AttributeError):
            _data = {}
            return None
        species = []
        for sp in rules.get("species") or []:
            sets = []
            for raw in sp.get("rulesets") or []:
                rs = dict(raw)
                if "region" in rs and "regions" not in rs:
                    rs["regions"] = rs.pop("region")
                if isinstance(rs.get("atmosphere"), list):
                    rs["atmosphere"] = {atmosphere(a) for a in rs["atmosphere"]}
                if isinstance(rs.get("volcanism"), list):
                    rs["volcanism"] = [str(v).lower() for v in rs["volcanism"]]
                for key in ("body_type", "bodies"):
                    if isinstance(rs.get(key), list):
                        rs[key] = {planet_class(b) for b in rs[key]}
                if isinstance(rs.get("atmosphere_component"), dict):
                    rs["atmosphere_component"] = {
                        atmosphere(k): v for k, v in rs["atmosphere_component"].items()
                    }
                sets.append(rs)
            species.append({
                "name": sp["name"], "genus": sp["genus"], "genus_id": sp.get("genus_id"),
                "id": sp.get("id"),
                "rulesets": sets,
                "value": prices.get(sp["name"]) or sp.get("value") or 0,
                "colours": sp.get("colors") or colours.get(f"{sp.get('genus_id')}|{sp.get('id')}"),
            })
        _data = {
            "species": species,
            "region_map": {k: set(v) for k, v in rules["region_map"].items()},
            "grid": rules["region_grid"],
            "guardian": [(d, tuple(c)) for d, c in rules["guardian_nebulae"].values()],
            "tubers": {z: (tuple(r), tuple(c)) for z, (r, c) in rules["tuber_zones"].items()},
            "sectors": tuple(rules["sectors"]),
            "neb_large": [tuple(c) for c in rules["nebulae_large"].values()],
            "neb_planetary": [tuple(c) for c in rules["nebulae_planetary"].values()],
        }
        return _data


def available() -> bool:
    return _load() is not None


# ----------------------------------------------------------------- Position dans la galaxie
@lru_cache(maxsize=4096)
def _region(x: float, z: float) -> int | None:
    grid = _load()["grid"]
    col = int((x - _REGION_ORIGIN_X) * _REGION_CELLS)
    row = int((z - _REGION_ORIGIN_Z) * _REGION_CELLS)
    if col < 0 or row < 0 or row >= len(grid):
        return None
    start = 0
    for length, value in grid[row]:
        if col < start + length:
            return value or None
        start += length
    return None


def _ly(a: tuple, b: tuple) -> float:
    return math.dist(a, b)


@lru_cache(maxsize=1024)
def _in_nebula(name: str, pos: tuple | None, kind: str) -> bool | None:
    d = _load()
    if name and name.startswith(d["sectors"]):
        return True
    if pos is None:
        return None
    if any(_ly(pos, c) < 150.0 for c in d["neb_large"]):
        return True
    return kind == "all" and any(_ly(pos, c) < 100.0 for c in d["neb_planetary"])


# ----------------------------------------------------------------- Tests des regles
# Chaque test rend True, False ou UNKNOWN (donnee absente : n'elimine pas l'espece).
def _bound(value: Any, ok: Callable[[float], bool], zero_unknown: bool = False):
    if value is None or (zero_unknown and not value):
        return UNKNOWN
    return ok(value)


def _t_volcanism(want, b, s):
    v = b["volc"]
    if v is None:
        return UNKNOWN
    if isinstance(want, list):
        return any(v == w[1:] if w.startswith("=") else w in v for w in want)
    if want == "Any":
        return v != ""
    if want == "None":
        return v == ""
    if want.startswith("!"):
        return v != "" and want[1:] not in v
    return want in v


def _t_regions(want, b, s):
    if s["region"] is None:
        return UNKNOWN
    rmap = _load()["region_map"]
    if any(s["region"] in rmap.get(r[1:], ()) for r in want if r.startswith("!")):
        return False
    wanted = [r for r in want if not r.startswith("!")]
    return not wanted or any(s["region"] in rmap.get(r, ()) for r in wanted)


def _t_tuber(want, b, s):
    if s["pos"] is None:
        return UNKNOWN
    return any(
        (want == "Any" or zone in want) and lo <= _ly(s["pos"], centre) <= hi
        for zone, ((lo, hi), centre) in _load()["tubers"].items()
    )


def _stars_match(want, stars) -> bool:
    for st in stars:
        for w in want if isinstance(want, list) else [want]:
            if isinstance(w, (list, tuple)):
                if _star_is(w[0], st["type"]) and _luminosity_is(w[1], st.get("luminosity")):
                    return True
            elif _star_is(w, st["type"]):
                return True
    return False


def _luminosity_missing(want, stars) -> bool:
    return any(
        isinstance(w, (list, tuple)) and _star_is(w[0], st["type"]) and not st.get("luminosity")
        for st in stars for w in (want if isinstance(want, list) else [want])
    )


def _t_main_star(want, b, s):
    main = [s["main"]] if s["main"] else []
    if _stars_match(want, main):
        return True
    return UNKNOWN if _luminosity_missing(want, main) else False


def _t_parent_star(want, b, s):
    if s["main"] and any(_star_is(w, s["main"]["type"]) for w in want):
        return True
    if b["parents"] is None:
        return UNKNOWN
    return any(_star_is(w, p) for w in want for p in b["parents"])


def _t_star(want, b, s):
    if _stars_match(want, s["stars"]):
        return True
    if not s["complete"] or _luminosity_missing(want, s["stars"]):
        return UNKNOWN
    return False


def _t_nebula(want, b, s):
    if want not in ("all", "large"):
        return True
    found = _in_nebula(s["name"], s["pos"], want)
    return UNKNOWN if found is None else found


def _t_guardian(want, b, s):
    if not want:
        return True
    if s["pos"] is None:
        return UNKNOWN
    return any(_ly(s["pos"], c) < d for d, c in _load()["guardian"])


def _t_component(want, b, s):
    comp = b["composition"]
    if comp is None:
        return UNKNOWN
    return all(comp.get(gas, 0) >= pct for gas, pct in want.items())


_TESTS: dict[str, Callable] = {
    "atmosphere": lambda w, b, s: b["atm"] != "none" if w == "Any" else b["atm"] in w,
    "atmosphere_component": _t_component,
    "min_gravity": lambda w, b, s: _bound(b["g"], lambda v: v >= w),
    "max_gravity": lambda w, b, s: _bound(b["g"], lambda v: v <= w),
    "min_temperature": lambda w, b, s: _bound(b["t"], lambda v: v >= w, True),
    "max_temperature": lambda w, b, s: _bound(b["t"], lambda v: v <= w, True),
    "min_pressure": lambda w, b, s: _bound(b["p"], lambda v: v >= w, True),
    "max_pressure": lambda w, b, s: _bound(b["p"], lambda v: v < w, True),
    "max_orbital_period": lambda w, b, s: _bound(b["period"], lambda v: v < w),
    "distance": lambda w, b, s: _bound(b["dist"], lambda v: v >= w),
    "volcanism": _t_volcanism,
    "body_type": lambda w, b, s: b["cls"] in w,
    "bodies": lambda w, b, s: UNKNOWN if s["planets"] is None else any(t in w for t in s["planets"]),
    "regions": _t_regions,
    "guardian": _t_guardian,
    "tuber": _t_tuber,
    "main_star": _t_main_star,
    "parent_star": _t_parent_star,
    "star": _t_star,
    "nebula": _t_nebula,
    "system": lambda w, b, s: s["name"] == w,
}


def _colour_possible(col, b, s) -> bool:
    """Une espece a variantes de couleur doit en avoir une pour cette planete (etoile ou
    materiau) ; une etoile ou des materiaux inconnus n'eliminent rien."""
    if not col:
        return True
    if "star" in col:
        main = (s["main"] or {}).get("type")
        if main and (main == "H" or main.startswith("SupermassiveBlackHole")):
            return True
        if b["parents"] is not None:
            stars = [c for c in b["parents"] if c] + ([main] if main else [])
        elif s["complete"] and len(s["stars"]) == 1 and main:
            stars = [main]
        else:
            return True
        return not stars or any(_star_is(q, c) for q in col["star"] for c in stars)
    if "element" in col:
        return b["materials"] is None or any(e in b["materials"] for e in col["element"])
    return True


# ----------------------------------------------------------------- Depuis un dump Spansh
def _system_facts(system: dict[str, Any]) -> dict[str, Any]:
    bodies = [b for b in system.get("bodies") or [] if isinstance(b, dict)]
    stars, planets, by_id = [], [], {}
    bary: dict[Any, list[str]] = {}  # 1.2.12 : barycentre -> etoiles qui tournent autour
    for b in bodies:
        if b.get("type") == "Star":
            code = star_type(b.get("subType"))
            if code:
                stars.append({"type": code, "luminosity": b.get("luminosity"),
                              "main": bool(b.get("mainStar"))})
            if b.get("bodyId") is not None:
                by_id[b["bodyId"]] = code
            first = next((p for p in b.get("parents") or [] if isinstance(p, dict)), None)
            if code and first and "Null" in first:
                bary.setdefault(first["Null"], []).append(code)
        elif b.get("type") == "Planet":
            planets.append(planet_class(b.get("subType")))
    count = system.get("bodyCount")
    complete = isinstance(count, int) and len(stars) + len(planets) >= count
    c = system.get("coords") if isinstance(system.get("coords"), dict) else {}
    pos = (c["x"], c["y"], c["z"]) if all(isinstance(c.get(k), (int, float)) for k in "xyz") else None
    return {
        "name": str(system.get("name") or ""), "pos": pos, "stars": stars, "by_id": by_id,
        "bary": bary,
        "main": next((st for st in stars if st["main"]), None),
        "region": _region(round(pos[0], 1), round(pos[2], 1)) if pos else None,
        "planets": planets if complete else None, "complete": complete,
    }


def _body_facts(b: dict[str, Any], s: dict[str, Any]) -> dict[str, Any]:
    parents = [p["Star"] for p in b.get("parents") or [] if isinstance(p, dict) and "Star" in p]
    comp = b.get("atmosphereComposition")
    mats = b.get("materials")
    period = b.get("orbitalPeriod")
    volc = b.get("volcanismType")
    return {
        "cls": _LANDABLE.get(str(b.get("subType") or "").strip().lower()),
        "atm": atmosphere(b.get("atmosphereType")),
        "g": b.get("gravity"), "t": b.get("surfaceTemperature"), "p": b.get("surfacePressure"),
        "volc": volcanism(volc) if volc is not None else None,
        "dist": b.get("distanceToArrival"),
        "period": round(period * 86400) if period else None,
        "composition": {atmosphere(k): v for k, v in comp.items()} if isinstance(comp, dict) else None,
        "parents": ([s["by_id"][p] for p in parents]
                    if parents and all(p in s["by_id"] for p in parents) else None),
        "materials": {str(k).lower() for k in mats} if isinstance(mats, dict) else None,
        "cstars": _colour_stars(b, s),
    }


def _colour_stars(b: dict[str, Any], s: dict[str, Any]) -> list[str] | None:
    """1.2.12 : etoile(s) qui donnent la couleur d'une plante : l'etoile autour de laquelle
    tourne la planete (premier parent etoile) ; si la planete tourne autour d'un barycentre
    d'etoiles, les etoiles de ce barycentre. None si on ne sait pas."""
    for p in b.get("parents") or []:
        if not isinstance(p, dict) or "Planet" in p:
            continue
        if "Star" in p:
            code = s["by_id"].get(p["Star"])
            return [code] if code else None
        if "Null" in p and p["Null"] in s.get("bary", {}):
            return list(dict.fromkeys(s["bary"][p["Null"]]))
    return None


def colour_options(col: Any, b: dict[str, Any], s: dict[str, Any]) -> list[str]:
    """1.2.12 : couleurs possibles d'une espece sur cette planete (noms ExploData, « Teal »...).
    Par etoile : l'etoile parente, sinon toutes les etoiles connues du systeme. Par element :
    les elements de la planete s'ils sont connus, sinon toutes les couleurs de l'espece.
    [] = espece sans variante connue."""
    if not isinstance(col, dict):
        return []
    out: list[str] = []
    if isinstance(col.get("star"), dict):
        stars = b.get("cstars") or list(dict.fromkeys(st["type"] for st in s["stars"]))
        for code in stars:
            for q, c in col["star"].items():
                if _star_is(q, code):
                    out.append(c)
                    break
    elif isinstance(col.get("element"), dict):
        mats = b.get("materials")
        out = [c for e, c in col["element"].items() if mats is None or e in mats]
    return list(dict.fromkeys(out))


def variant_colour(species_id: Any, variant: Any, localised: Any = None) -> str | None:
    """1.2.12 : couleur notee par le jeu apres un prelevement (ScanOrganic Variant) :
    '$Codex_Ent_Tubus_02_M_Name;' -> 'Teal' (classe d'etoile M) ;
    '$Codex_Ent_Bacterial_02_Antimony_Name;' -> 'Magenta' (element)."""
    d = _load()
    sid, var = str(species_id or ""), str(variant or "")
    sp = next((x for x in (d or {}).get("species") or [] if x.get("id") == sid), None)
    col = (sp or {}).get("colours")
    if isinstance(col, dict) and sid.endswith("_Name;") and var.endswith("_Name;"):
        prefix = sid[: -len("_Name;")] + "_"
        if var.startswith(prefix):
            key = var[len(prefix): -len("_Name;")]
            if isinstance(col.get("star"), dict):
                if key in col["star"]:
                    return col["star"][key]
            if isinstance(col.get("element"), dict):
                hit = col["element"].get(key.lower())
                if hit:
                    return hit
    # jeu en anglais : « Tubus Sororibus - Teal »
    tail = str(localised or "").rsplit(" - ", 1)
    if len(tail) == 2 and tail[1].strip() in _COLOUR_NAMES:
        return tail[1].strip()
    return None


_COLOUR_NAMES = {
    "Amethyst", "Aquamarine", "Blue", "Cobalt", "Cyan", "Emerald", "Gold", "Green", "Grey",
    "Indigo", "Lime", "Magenta", "Maroon", "Mauve", "Mulberry", "Ocher", "Orange", "Peach",
    "Red", "Sage", "Teal", "Turquoise", "White", "Yellow",
}


def possible_species(b: dict[str, Any], s: dict[str, Any]) -> list[dict[str, Any]]:
    """Especes possibles sur la planete, la plus chere d'abord : [{name, genus, value}]."""
    d = _load()
    if not d or not b["cls"]:
        return []
    found = []
    for sp in d["species"]:
        if not _colour_possible(sp["colours"], b, s):
            continue
        for rs in sp["rulesets"]:
            if all(_TESTS.get(k, lambda *_: True)(w, b, s) is not False for k, w in rs.items()):
                found.append({"name": sp["name"], "genus": sp["genus"], "value": sp["value"],
                              "sid": sp.get("id"),
                              "colours": colour_options(sp["colours"], b, s)})
                break
    found.sort(key=lambda x: -x["value"])
    return found


def by_genus(species: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Regroupe par genre, le genre le plus rentable d'abord : [{genus, species:[...], max, min}]."""
    groups: dict[str, dict[str, Any]] = {}
    for sp in species:
        g = groups.setdefault(sp["genus"], {"genus": sp["genus"], "species": [], "max": 0, "min": 0})
        g["species"].append(sp)
        g["max"] = max(g["max"], sp["value"])
        g["min"] = min(g["min"] or sp["value"], sp["value"])
    return sorted(groups.values(), key=lambda g: -g["max"])


def genus_name(codex_id: Any) -> str:
    """'$Codex_Ent_Shrubs_Genus_Name;' -> 'Frutexa' (nom des regles), sinon l'identifiant."""
    d = _load()
    for sp in (d or {}).get("species") or []:
        if sp["genus_id"] == codex_id:
            return sp["genus"]
    return str(codex_id or "")


def _genus_group(genus: str) -> dict[str, Any]:
    """Genre trouve par la sonde mais qu'aucune regle ne prevoit ici : toutes ses especes."""
    sps = [{"name": sp["name"], "genus": genus, "value": sp["value"], "sid": sp.get("id"),
            "colours": []}
           for sp in (_load() or {}).get("species") or [] if sp["genus"] == genus]
    sps.sort(key=lambda x: -x["value"])
    vals = [s["value"] for s in sps] or [0]
    return {"genus": genus, "species": sps, "max": max(vals), "min": min(vals), "unruled": True}


def _short(system: str, name: str) -> str:
    return name[len(system) + 1:] if system and name.startswith(system + " ") else name


def estimate_bio(
    system: dict[str, Any], with_known: bool = False,
    found: dict[str, list[str]] | None = None,
) -> dict[str, dict[str, Any]]:
    """Planetes a signaux bio : {nom court: {signals, max, genera, known, body_id}}.
    Genres inconnus : max = somme des genres les plus rentables, un par signal. Genres connus
    (Spansh ou `found`, la sonde du joueur : {nom court: [identifiants]}) : seulement ces
    genres. with_known=False ne garde que les planetes aux genres inconnus. Bonus x5 non compte."""
    if not _load():
        return {}
    found = found or {}
    s = _system_facts(system)
    out: dict[str, dict[str, Any]] = {}
    for b in system.get("bodies") or []:
        if not isinstance(b, dict) or b.get("type") != "Planet":
            continue
        short = _short(s["name"], str(b.get("name") or ""))
        sig = b.get("signals") if isinstance(b.get("signals"), dict) else {}
        counts = sig.get("signals") if isinstance(sig.get("signals"), dict) else {}
        n = sum(v for k, v in counts.items() if "Biological" in str(k) and isinstance(v, int))
        ids = found.get(short) or sig.get("genuses") or []
        if n <= 0 and not ids:
            continue
        if ids and not with_known:
            continue
        genera = by_genus(possible_species(_body_facts(b, s), s))
        if ids:
            wanted = [genus_name(g.get("name") if isinstance(g, dict) else g) for g in ids]
            have = {g["genus"]: g for g in genera}
            genera = sorted((have.get(w) or _genus_group(w) for w in dict.fromkeys(wanted)),
                            key=lambda g: -g["max"])
            total = sum(g["max"] for g in genera)
        else:
            total = sum(g["max"] for g in genera[:n])
        out[short] = {"signals": max(n, len(ids)), "max": total, "genera": genera,
                      "known": bool(ids), "body_id": b.get("bodyId")}
    return out


# ----------------------------------------------------------------- Valeur cartographique
_TERRAFORM = ("terraformable", "candidate for terraforming", "terraforming", "terraformed")


def _planet_k(cls: str, terraformable: bool) -> float:
    c = cls.lower()
    bonus = {"metal-rich body": (21790, 65631), "metal rich body": (21790, 65631),
             "high metal content world": (9654, 100677), "high metal content body": (9654, 100677),
             "class ii gas giant": (9654, 100677), "sudarsky class ii gas giant": (9654, 100677),
             "water world": (64831, 116295)}
    if c in ("earth-like world", "earthlike body"):
        return 64831 + 116295
    if c == "ammonia world":
        return 96932
    if c in ("class i gas giant", "sudarsky class i gas giant"):
        return 1656
    base, extra = bonus.get(c, (300, 93328))
    return base + (extra if terraformable else 0)


def carto_value(b: dict[str, Any], first_disc: bool = False, first_map: bool = False) -> int | None:
    """Credits pour une planete scannee puis cartographiee a la sonde (sans bonus d'efficacite).
    first_disc : premier a la decouvrir (x2,6) ; first_map : premier a la cartographier
    (multiplicateur de cartographie 3,70 si aussi premier decouvreur, 8,10 sinon, au lieu de
    3,33). Formules publiques de la communaute (valeurs d'exploration, MattG).
    None si la masse ou le type manque."""
    if b.get("type") != "Planet" or not b.get("subType") or not b.get("earthMasses"):
        return None
    tf = str(b.get("terraformingState") or "").lower() in _TERRAFORM
    k = _planet_k(str(b["subType"]), tf)
    scan = k + k * 0.56591828 * float(b["earthMasses"]) ** 0.2
    mult = 3.699622554 if (first_disc and first_map) else 8.0956 if first_map else 3.3333333
    mapped = scan * mult
    mapped += max(mapped * 0.3, 555.0)  # +30 % depuis Odyssey (555 au minimum)
    value = max(mapped, 500.0)
    return int(value * (2.6 if first_disc else 1.0))
