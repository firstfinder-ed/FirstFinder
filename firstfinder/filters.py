"""Filtres des systemes decouverts partiellement : ce qui reste a decouvrir.

Quatre categories separees, chacune avec sa case, alimentees par toutes les sources :
- corps (etoiles / planetes) : total du detecteur (EDSM, Spansh, EDAstro) contre corps connus
  (EDSM, Spansh, Outrider, EDAstro) ;
- scans de surface : planetes avec signaux biologiques dont les especes sont inconnues (Spansh) ;
- signaux et porte-vaisseaux : systeme marque partiel par ED Outrider alors que les corps
  sont connus (aucune base publique ne liste les signaux encore inconnus) ;
- anneaux / asteroides : anneaux sans points chauds connus, donc jamais cartographies (Spansh).
"""
from __future__ import annotations

from .i18n import _L, tt, fix, dsep
from typing import Any

from .constants import K_F_BODIES, K_F_RINGS, K_F_SIGNALS, K_F_SURFACE, world_role
from .core import S, _setting_int, logger
from .store import _is_discovered
from . import noms  # 1.1.14 : noms des bios comme dans le jeu (choix de l'auteur)

SPANSH_DUMP_URL = "https://spansh.co.uk/api/dump"


def _filters() -> dict[str, bool]:
    return {
        "bodies": bool(_setting_int(K_F_BODIES, 1)),
        "surface": bool(_setting_int(K_F_SURFACE, 0)),
        "signals": bool(_setting_int(K_F_SIGNALS, 0)),
        "rings": bool(_setting_int(K_F_RINGS, 0)),
    }


def _needs_detail(f: dict[str, bool]) -> bool:
    """Scans de surface et anneaux : il faut le detail Spansh du systeme."""
    return f["surface"] or f["rings"] or f["signals"]


def _int(value: Any) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _bio_estimates(system: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Estimation exobiologie du systeme (module biorules) ; {} si indisponible."""
    try:
        from . import biorules
        return biorules.estimate_bio(system)
    except Exception as ex:
        logger.debug("Estimation bio impossible", exc_info=ex)
        return {}


def _carto(body: dict[str, Any]) -> int | None:
    try:
        from . import biorules
        return biorules.carto_value(body)
    except Exception:
        return None


def _fmt_cr(value: int) -> str:
    """12345678 -> "12,3 M" ; 72500 -> "73 k"."""
    if value < 1e6:
        return f"{value / 1e3:.0f} k"
    return f"{value / 1e6:.1f} M".replace(".", dsep())


_SIGNAL_LABEL = {
    "$SAA_SignalType_Geological;": "géologiques", "$SAA_SignalType_Human;": "humains",
    "$SAA_SignalType_Thargoid;": "thargoïdes", "$SAA_SignalType_Guardian;": "gardiens",
    "$SAA_SignalType_Other;": "autres",
}
# multilangue : libelle affiche (singulier, pluriel) ; la cle interne reste en francais
_SIGNAL_EN = {
    "géologiques": ("geological site", "geological sites"), "humains": ("human site", "human sites"),
    "thargoïdes": ("Thargoid site", "Thargoid sites"), "gardiens": ("Guardian site", "Guardian sites"),
    "autres": ("other signal", "other signals"),
}


def _signal_word(k: str, v: int) -> str:
    en = _SIGNAL_EN.get(k)
    if not en:
        return k if v > 1 else k[:-1]
    return _L(en[1] if v > 1 else en[0])


def _signals_left(r: dict[str, Any]) -> list[list[Any]]:
    """Planetes a signaux (non bio) jamais cartographiees, d'apres Spansh."""
    sig = r.get("signals")
    return sig if isinstance(sig, list) else []


def _signals_text(bodies: list[list[Any]]) -> str:
    kinds: dict[str, int] = {}
    for _name, counts in bodies:
        for k, v in (counts or {}).items():
            kinds[k] = kinds.get(k, 0) + v
    what = ", ".join(f"{v} {_signal_word(k, v)}" for k, v in sorted(kinds.items(), key=lambda x: -x[1]))
    n = len(bodies)
    return _L('{n} unmapped planet{v2} with signals ({what})').format(n=n, v2='s' if n > 1 else '', v3='s' if n > 1 else '', what=what)


def _genus_short(genus: str, name: str) -> str:
    return name[len(genus) + 1:] if name.startswith(genus + " ") else name


def _spansh_detail(session, id64: int) -> dict[str, Any] | None:
    """Detail Spansh d'un systeme : total, corps connus, surface et anneaux restants."""
    from .net import _get_json
    payload = _get_json(session, f"{SPANSH_DUMP_URL}/{id64}", None, 30)
    system = payload.get("system") if isinstance(payload, dict) else None
    if not isinstance(system, dict):
        return None
    bodies = system.get("bodies")
    bodies = [b for b in bodies if isinstance(b, dict)] if isinstance(bodies, list) else []
    surface = 0
    rings = 0
    geo_bodies: list[list[Any]] = []   # [nom court, {type: nombre}] : signaux non bio non cartographies
    sysname = str(system.get("name") or "")
    # [nom court, signaux bio, valeur bio max, valeur scan+carto, [[genre, [[espece, prix]]]]]
    surface_bodies: list[list[Any]] = []
    estimates = _bio_estimates(system)
    for body in bodies:
        sig = body.get("signals")
        if isinstance(sig, dict):
            counts = sig.get("signals") if isinstance(sig.get("signals"), dict) else {}
            bio = sum(
                v for k, v in counts.items()
                if "Biological" in str(k) and isinstance(v, int)
            )
            # signaux geologiques, humains, thargoides… sans liste d'especes = planete jamais
            # cartographiee a la sonde (Spansh ne dit pas mieux) : remplace le statut partiel
            # d'Outrider (choix de l'auteur, 2026-12-10)
            others = {
                _SIGNAL_LABEL.get(str(k), str(k)): v for k, v in counts.items()
                if "Biological" not in str(k) and isinstance(v, int) and v > 0
            }
            if others and not sig.get("genuses"):
                short = str(body.get("name") or "")
                if sysname and short.startswith(sysname + " "):
                    short = short[len(sysname) + 1:]
                geo_bodies.append([short or "?", others])
            if bio > 0 and not sig.get("genuses"):
                surface += 1
                name = str(body.get("name") or "")
                if sysname and name.startswith(sysname + " "):
                    name = name[len(sysname) + 1:]
                est = estimates.get(name) or {}
                genera = [
                    [g["genus"], [[_genus_short(g["genus"], s["name"]), s["value"]]
                                  for s in g["species"]]]
                    for g in est.get("genera") or []
                ]
                surface_bodies.append(
                    [name or "?", bio, est.get("max") or None, _carto(body), genera]
                )
        for ring in body.get("rings") or []:
            if isinstance(ring, dict) and not ring.get("signals"):
                rings += 1
    return {
        "total": _int(system.get("bodyCount")),
        "known": len(bodies),
        "surface": surface,
        "surface_bodies": surface_bodies,
        "rings": rings,
        "signals": geo_bodies,
    }


def _bodies_left(r: dict[str, Any]) -> int | None:
    """Corps restants : nombre, 0 si complet, None si nombre inconnu mais il en reste."""
    known = r.get("discovered") or 0
    total = r.get("total")
    if total is not None:
        return max(0, total - known)
    if known == 0:
        return None  # rien de connu : tout est a decouvrir
    if r.get("edastro") == "stars":
        return None  # EDAstro : etoiles seules connues, planetes jamais scannees
    return 0  # corps connus sans total du detecteur : considere comme explore


def _mine(r: dict[str, Any]) -> bool:
    """Systeme deja vu par le joueur (detecteur lance ou corps scannes tous connus)."""
    return bool(r.get("name")) and _is_discovered(str(r["name"]))


def _surface_left(r: dict[str, Any]) -> list[list[Any]] | int:
    """Planetes bio non cartographiees, sans celles que le joueur a cartographiees."""
    bodies = r.get("surface_bodies") or []
    if not bodies:
        return r.get("surface") or 0
    system = str(r.get("name") or "")
    with S.lock:
        mapped = set(S.my_mapped)
    return [b for b in bodies if f"{system} {b[0]}" not in mapped]


def _surface_count(r: dict[str, Any]) -> int:
    left = _surface_left(r)
    return len(left) if isinstance(left, list) else int(left)


def _keep(r: dict[str, Any], f: dict[str, bool]) -> bool:
    """Garde le systeme si au moins une categorie cochee a encore quelque chose.
    Systeme deja vu par le joueur : seules la bio et les anneaux comptent encore."""
    mine = _mine(r)
    if f["surface"] and _surface_count(r) > 0:
        return True
    if f["rings"] and (r.get("rings") or 0) > 0:
        return True
    if mine:
        return False
    left = _bodies_left(r)
    if f["bodies"] and (left is None or left > 0):
        return True
    if f["signals"] and _signals_left(r):
        return True
    return False


def _remaining_text(r: dict[str, Any]) -> str:
    """Ce qui reste a decouvrir, pour l'affichage (categories cochees seulement)."""
    f = _filters()
    known = r.get("discovered") or 0
    total = r.get("total")
    parts: list[str] = []
    mine = _mine(r)
    if f["bodies"] and not mine:
        left = _bodies_left(r)
        if total is not None and left:
            # estimation : les bases ignorent les corps scannes sans envoi (EDDN)
            src = []
            if r.get("total_src"):
                src.append(_L('total {v1}').format(v1=r['total_src']))
            if r.get("known_src"):
                src.append(_L('bodies {v1}').format(v1=r['known_src']))
            note = f" ; {', '.join(src)}" if src else ""
            parts.append(_L('{left} likely bodies ({known}/{total} known{note})').format(left=left, known=known, total=total, note=note))
        elif left is None and known == 0:
            from .chances import pct_text
            from .scoring import undisc_chance, visited_unscanned
            p = undisc_chance(r) or 0.0
            if visited_unscanned(r):
                parts.append(_L('no known body, but already visited (EDSM): star probably discovered'))
            elif p < 0.05:
                parts.append(_L('no known body, probably already discovered ({v1} chance)').format(v1=pct_text(p)))
            else:
                parts.append(_L('no known body: undiscovered {v1}').format(v1=pct_text(p)))
        elif left is None:
            parts.append(_L('planets (only stars known, {known} bodies)').format(known=known))
    surf = _surface_left(r) if f["surface"] else 0
    if surf:
        if isinstance(surf, list):
            parts.append(_bio_list_text(surf))
        else:
            parts.append(fix(_L('{surf} unmapped bio planet(s)').format(surf=surf)))
    if f["rings"] and r.get("rings"):
        parts.append(fix(_L('{v1} ring(s) to map').format(v1=r['rings'])))
    if f["signals"] and _signals_left(r) and not mine:
        parts.append(_signals_text(_signals_left(r)))
    if not parts:
        return _L('nothing known to discover')
    return ", ".join(parts)


def _result_kind(r: dict[str, Any]) -> str:
    """Badge : "partial" (corps restants ou Outrider partiel), sinon "bio" ou "rings"."""
    f = _filters()
    if not _mine(r):
        left = _bodies_left(r)
        if f["bodies"] and (left is None or left > 0):
            return "partial"
        if f["signals"] and _signals_left(r):
            return "partial"
    if f["surface"] and _surface_count(r) > 0:
        return "bio"
    if f["rings"] and (r.get("rings") or 0) > 0:
        return "rings"
    return "partial"


# ----------------------------------------------------------------- Systeme actuel
def _here_journal(address: int) -> tuple[dict[str, list[str]], dict[int, dict[str, str]], set[str]]:
    """Dans les derniers journaux du jeu, pour ce systeme : genres trouves a la sonde
    {nom du corps: [genres]}, especes analysees {BodyID: {genre: espece}}, corps cartographies."""
    import json as _json
    from .honk import _journal_dir
    found: dict[str, list[str]] = {}
    done: dict[int, dict[str, str]] = {}
    mapped: set[str] = set()
    folder = _journal_dir()
    if folder is None:
        return found, done, mapped
    # les plus recents par date de modification (les anciens noms AAMMJJ trient mal par nom)
    for path in sorted(folder.glob("Journal.*.log"), key=lambda p: p.stat().st_mtime)[-6:]:
        try:
            with open(path, encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    if str(address) not in line:
                        continue
                    try:
                        _here_event(_json.loads(line), address, found, done, mapped)
                    except ValueError:
                        continue
        except OSError:
            continue
    return found, done, mapped


# 1.2.12 : couleurs des plantes deja prelevees : {(adresse, BodyID, genre): (espece, couleur)}
_VARIANTS: dict[tuple[Any, Any, str], tuple[str, str]] = {}


def _here_event(entry: dict[str, Any], address: Any, found, done, mapped) -> bool:
    """Applique un evenement du journal aux donnees du systeme actuel ; True s'il compte."""
    if entry.get("SystemAddress") != address:
        return False
    event = entry.get("event")
    if event == "SAASignalsFound" and entry.get("BodyName"):
        ids = [g.get("Genus") for g in entry.get("Genuses") or [] if isinstance(g, dict)]
        if ids:
            found[str(entry["BodyName"])] = [i for i in ids if i]
        return True
    if event == "SAAScanComplete" and entry.get("BodyName"):
        mapped.add(str(entry["BodyName"]))
        return True
    if event == "ScanOrganic" and entry.get("Variant") and isinstance(entry.get("Body"), int):
        # 1.2.12 : couleur notee par le jeu, par planete et par genre (relue a la relance)
        try:
            from . import biorules
            col = biorules.variant_colour(entry.get("Species"), entry.get("Variant"),
                                          entry.get("Variant_Localised"))
        except Exception:
            col = None
        if col and entry.get("Genus"):
            _VARIANTS[(address, entry["Body"], str(entry["Genus"]))] = (str(entry.get("Species") or ""), col)
        if entry.get("ScanType") != "Analyse":
            return bool(col)
    if event == "ScanOrganic" and entry.get("ScanType") == "Analyse":
        body = entry.get("Body")
        if isinstance(body, int) and entry.get("Genus"):
            done.setdefault(body, {})[str(entry["Genus"])] = str(
                entry.get("Species_Localised") or entry.get("Species") or ""
            )
        return True
    return False


# ----------------------------------------------------------------- Corps lus dans le journal
# Systeme non decouvert : Spansh n'a rien (404). Les scans du jeu (FSS, sonde) donnent tout ce
# qu'il faut pour estimer la bio : ils sont convertis au format de Spansh (unites comprises :
# gravite en g, pression en atm, periode en jours) et fusionnes avec ce que Spansh connait.
_G0 = 9.80665
_ATM = 101325.0


def _journal_body(entry: dict[str, Any]) -> dict[str, Any] | None:
    """Evenement Scan du journal -> corps au format Spansh (None : ceinture, anneau...)."""
    name = entry.get("BodyName")
    if not name:
        return None
    b: dict[str, Any] = {"name": str(name), "bodyId": entry.get("BodyID"),
                         "distanceToArrival": entry.get("DistanceFromArrivalLS")}
    if entry.get("Parents"):
        b["parents"] = entry["Parents"]
    # orbite, taille, rotation, anneaux : pour les points d'interet (0.69.0)
    if isinstance(entry.get("SemiMajorAxis"), (int, float)):
        b["semiMajorAxis"] = entry["SemiMajorAxis"] / 149_597_870_700.0  # m -> UA
    if isinstance(entry.get("Eccentricity"), (int, float)):
        b["orbitalEccentricity"] = entry["Eccentricity"]
    if isinstance(entry.get("RotationPeriod"), (int, float)):
        b["rotationalPeriod"] = entry["RotationPeriod"] / 86400.0  # s -> jours
    if isinstance(entry.get("Rings"), list):
        b["rings"] = [{"name": r.get("Name"), "type": r.get("RingClass")}
                      for r in entry["Rings"] if isinstance(r, dict)]
    if isinstance(entry.get("Radius"), (int, float)):
        if entry.get("StarType"):
            b["solarRadius"] = entry["Radius"] / 695_700_000.0  # m -> rayons solaires
        else:
            b["radius"] = entry["Radius"] / 1000.0  # m -> km
    if entry.get("StarType"):
        b.update({"type": "Star", "subType": entry["StarType"],
                  "luminosity": entry.get("Luminosity"),
                  "mainStar": entry.get("DistanceFromArrivalLS") == 0})
        return b
    if not entry.get("PlanetClass"):
        return None
    for key, field in (("wasDiscovered", "WasDiscovered"), ("wasMapped", "WasMapped"),
                       ("wasFootfalled", "WasFootfalled")):
        if field in entry:
            b[key] = bool(entry[field])
    b.update({"type": "Planet", "subType": entry["PlanetClass"],
              "atmosphereType": entry.get("AtmosphereType") or entry.get("Atmosphere") or "None",
              "volcanismType": entry.get("Volcanism") or "No volcanism",
              "surfaceTemperature": entry.get("SurfaceTemperature"),
              "earthMasses": entry.get("MassEM"), "terraformingState": entry.get("TerraformState"),
              "isLandable": entry.get("Landable")})
    if isinstance(entry.get("SurfaceGravity"), (int, float)):
        b["gravity"] = entry["SurfaceGravity"] / _G0
    if isinstance(entry.get("SurfacePressure"), (int, float)):
        b["surfacePressure"] = entry["SurfacePressure"] / _ATM
    if isinstance(entry.get("OrbitalPeriod"), (int, float)):
        b["orbitalPeriod"] = entry["OrbitalPeriod"] / 86400.0
    comp = entry.get("AtmosphereComposition")
    if isinstance(comp, list):
        b["atmosphereComposition"] = {str(c.get("Name")): c.get("Percent") for c in comp if isinstance(c, dict)}
    mats = entry.get("Materials")
    if isinstance(mats, list):
        b["materials"] = {str(m.get("Name")): m.get("Percent") for m in mats if isinstance(m, dict)}
    return b


def _journal_merge(dump: dict[str, Any], entry: dict[str, Any]) -> bool:
    """Ajoute un evenement du jeu (Scan, FSSBodySignals, SAASignalsFound, FSSDiscoveryScan) au
    dump du systeme ; True si quelque chose a change."""
    event = entry.get("event")
    bodies = dump.setdefault("bodies", [])
    by_name = {str(b.get("name") or ""): b for b in bodies if isinstance(b, dict)}
    if event == "FSSDiscoveryScan":
        if isinstance(entry.get("BodyCount"), int) and not dump.get("bodyCount"):
            dump["bodyCount"] = entry["BodyCount"]
            return True
        return False
    if event == "Scan":
        nb = _journal_body(entry)
        if not nb:
            return False
        old = by_name.get(nb["name"])
        if old is None:
            bodies.append(nb)
            return True
        changed = False
        for k, v in nb.items():
            if v is not None and old.get(k) is None:
                old[k] = v
                changed = True
        return changed
    if event in ("FSSBodySignals", "SAASignalsFound") and entry.get("BodyName"):
        name = str(entry["BodyName"])
        b = by_name.get(name)
        if b is None:
            b = {"name": name, "bodyId": entry.get("BodyID"), "type": "Planet"}
            bodies.append(b)
        sig = b.setdefault("signals", {})
        counts = sig.setdefault("signals", {})
        changed = False
        for s in entry.get("Signals") or []:
            if isinstance(s, dict) and s.get("Type") and isinstance(s.get("Count"), int):
                if counts.get(s["Type"]) != s["Count"]:
                    counts[s["Type"]] = s["Count"]
                    changed = True
        gen = [g.get("Genus") for g in entry.get("Genuses") or [] if isinstance(g, dict) and g.get("Genus")]
        if gen and not sig.get("genuses"):
            sig["genuses"] = gen
            changed = True
        return changed
    return False


def _journal_dump(system: str, address: int) -> tuple[dict[str, Any], dict[str, Any]]:
    """Systeme actuel relu dans les derniers journaux : dump au format Spansh, et l'etat du
    systeme (etoile d'arrivee deja decouverte ?, nombre de corps) pour une relance d'EDMC."""
    import json as _json
    from .honk import _journal_dir
    dump: dict[str, Any] = {"name": system, "bodies": []}
    if S.pos:
        dump["coords"] = {"x": S.pos[0], "y": S.pos[1], "z": S.pos[2]}
    facts: dict[str, Any] = {}
    folder = _journal_dir()
    if folder is None:
        return dump, facts
    for path in sorted(folder.glob("Journal.*.log"), key=lambda p: p.stat().st_mtime)[-3:]:
        try:
            with open(path, encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    if str(address) not in line:
                        continue
                    try:
                        e = _json.loads(line)
                    except ValueError:
                        continue
                    if e.get("SystemAddress") != address:
                        continue
                    _journal_merge(dump, e)
                    if e.get("event") == "Scan" and e.get("StarType") \
                            and e.get("DistanceFromArrivalLS") == 0 and "WasDiscovered" in e:
                        facts["arrival_disc"] = bool(e["WasDiscovered"])
                    if e.get("event") == "Scan" and "WasDiscovered" in e \
                            and (e.get("StarType") or e.get("PlanetClass")):
                        facts.setdefault("scans", []).append((e.get("BodyID"), bool(e["WasDiscovered"])))
                    if e.get("event") == "FSSDiscoveryScan":
                        facts["body_count"] = e.get("BodyCount")
        except OSError:
            continue
    return dump, facts


def _merge_dumps(spansh: dict[str, Any] | None, journal: dict[str, Any]) -> dict[str, Any]:
    if not spansh:
        return journal
    names = {str(b.get("name") or "") for b in spansh.get("bodies") or [] if isinstance(b, dict)}
    spansh.setdefault("bodies", [])
    for b in journal.get("bodies") or []:
        if b["name"] not in names:
            spansh["bodies"].append(b)
        else:
            old = next(x for x in spansh["bodies"] if str(x.get("name") or "") == b["name"])
            if b.get("signals") and not old.get("signals"):
                old["signals"] = b["signals"]
    if journal.get("bodyCount") and not spansh.get("bodyCount"):
        spansh["bodyCount"] = journal["bodyCount"]
    return spansh


def _here_live(entry: dict[str, Any]) -> bool:
    """Scan / signaux / FSS en direct dans le systeme actuel : estimation mise a jour, meme si
    Spansh ne connait pas le systeme. True si quelque chose a change."""
    # toujours suivi (lignes permanentes Scans/Bio), meme si le filtre « surface (bio) » est coupe
    if not S.current:
        return False
    address = entry.get("SystemAddress")
    here = S.here_bio
    if not here or here.get("system") != S.current:
        if not isinstance(address, int):
            return False
        S.here_bio = here = {"system": S.current, "address": address, "dump": {
            "name": S.current, "bodies": [],
            **({"coords": {"x": S.pos[0], "y": S.pos[1], "z": S.pos[2]}} if S.pos else {})},
            "found": {}, "done": {}, "mapped": set()}
    if isinstance(address, int) and here.get("address") not in (None, address):
        return False
    if not _journal_merge(here.setdefault("dump", {"name": S.current, "bodies": []}), entry):
        return False
    _here_recompute()
    return True


def _here_recompute() -> None:
    """Recalcule l'estimation du systeme actuel (sans reseau) apres un evenement du jeu."""
    here = S.here_bio
    dump = here.get("dump") if here else None
    if not dump:
        return
    try:
        from . import biorules
        system = str(dump.get("name") or "")
        found = {
            (k[len(system) + 1:] if k.startswith(system + " ") else k): v
            for k, v in here.get("found", {}).items()
        }
        est = biorules.estimate_bio(dump, with_known=True, found=found)
        virgin = S.arrival_disc.get(system) is False  # etoile d'arrivee non decouverte
        bodies = {
            (str(b.get("name") or "")[len(system) + 1:]): b
            for b in dump.get("bodies") or [] if isinstance(b, dict)
        }
        for short, e in est.items():
            b = bodies.get(short) or {}
            first_disc = b.get("wasDiscovered") is False or (b.get("wasDiscovered") is None and virgin)
            first_map = b.get("wasMapped") is False or (b.get("wasMapped") is None and virgin)
            e["carto"] = biorules.carto_value(b, first_disc, first_map) if b else None
            # premier pas sur la planete : especes payees x5 (prime du premier a les signaler)
            foot = b.get("wasFootfalled")
            e["mult"] = 5 if (foot is False or (foot is None and virgin)) else 1
        here["est"] = est
    except Exception as ex:
        logger.debug("Estimation bio du systeme actuel impossible", exc_info=ex)


def _here_bio_worker(system: str, address: int | None) -> None:
    """Systeme ou l'on arrive : dump Spansh, puis genres trouves et especes analysees par le
    joueur (journaux), et estimation de toutes ses planetes bio."""
    from .core import _notify
    from .net import _get_json, _new_session
    try:
        if not isinstance(address, int):
            address = S.addr.get(system)
        if not isinstance(address, int):
            return
        dump = None
        try:
            payload = _get_json(_new_session(), f"{SPANSH_DUMP_URL}/{address}", None, 30)
            dump = payload.get("system") if isinstance(payload, dict) else None
        except Exception as ex:
            logger.debug(f"Spansh ne connait pas {system} (non decouvert ?)", exc_info=ex)
        if system != S.current:
            return
        # scans du jeu (systeme non decouvert, ou relance d'EDMC en plein systeme)
        jdump, facts = _journal_dump(system, address)
        dump = _merge_dumps(dump if isinstance(dump, dict) else None, jdump)
        if facts.get("arrival_disc") is not None:
            S.arrival_disc.setdefault(system, facts["arrival_disc"])
        if isinstance(facts.get("body_count"), int) and not S.body_count:
            S.body_count = facts["body_count"]
        if facts.get("scans"):
            from .store import _record_scan
            for body_id, was in facts["scans"]:
                _record_scan(system, body_id, was)
        S.native_dirty = True
        if system != S.current:
            return
        found, done, mapped = _here_journal(address)
        S.here_bio = {"system": system, "address": address, "dump": dump,
                      "found": found, "done": done, "mapped": mapped}
        _here_recompute()
        _notify()
    except Exception as ex:
        logger.debug(f"Detail Spansh du systeme actuel impossible : {system}", exc_info=ex)


def _here_journal_event(entry: dict[str, Any]) -> bool:
    """Evenement en direct (sonde, analyse) : met a jour le systeme actuel ; True si change."""
    here = S.here_bio
    if not here or not here.get("dump"):
        return False
    here.setdefault("found", {})
    here.setdefault("done", {})
    here.setdefault("mapped", set())
    if not _here_event(entry, here.get("address"), here["found"], here["done"], here["mapped"]):
        return False
    _here_recompute()
    return True


def _start_here_bio(system: str, address: int | None) -> None:
    S.here_bio = {}
    # charge toujours le systeme actuel : les lignes Scans/Bio du bordereau sont permanentes
    # (souhait de l'auteur) ; l'affichage detaille « Bio ici » reste soumis au filtre surface
    if not system:
        return
    import threading
    threading.Thread(
        target=_here_bio_worker, args=(system, address), name="FirstFinder-bio-ici", daemon=True
    ).start()


def _here_rows(always: bool = False) -> list[dict[str, Any]]:
    """Planetes bio du systeme actuel : {name, signals, left, carto, known, mapped, genera:
    [{genus, species: [(nom court, prix)], done: espece analysee ou ""}]}."""
    here = S.here_bio
    if not here or here.get("system") != S.current or not (always or _filters()["surface"]):
        return []
    system = here["system"]
    rows = []
    for short, e in (here.get("est") or {}).items():
        done = here.get("done", {}).get(e.get("body_id")) or {}
        done_genus = {}
        seen_col: dict[str, tuple[str, str]] = {}  # 1.2.12 : genre -> (espece, couleur du jeu)
        for (addr, bid, gid), v in _VARIANTS.items():
            if addr == here.get("address") and bid == e.get("body_id"):
                try:
                    from . import biorules
                    seen_col[biorules.genus_name(gid)] = v
                except Exception:
                    seen_col[gid] = v
        for gid, species in done.items():
            try:
                from . import biorules
                done_genus[biorules.genus_name(gid)] = species
            except Exception:
                done_genus[gid] = species
        genera = []
        left = 0
        for i, g in enumerate(e["genera"]):
            finished = done_genus.get(g["genus"], "")
            counted = e["known"] or i < e["signals"]
            mult = e.get("mult") or 1
            if counted and not finished:
                left += g["max"] * mult
            seen = seen_col.get(g["genus"])
            genera.append({
                "genus": g["genus"], "done": finished,
                "species": [(_genus_short(g["genus"], s["name"]), s["value"] * mult)
                            for s in g["species"]],
                # 1.2.12 : couleurs possibles de chaque espece (celle du jeu si deja prelevee)
                "colours": [([seen[1]] if seen and seen[0] == s.get("sid") else list(s.get("colours") or []))
                            for s in g["species"]],
                "seen": seen[1] if seen else "",
            })
        rows.append({
            "name": short, "signals": e["signals"], "left": left, "carto": e.get("carto"),
            "known": e["known"], "first": (e.get("mult") or 1) > 1,
            "mapped": f"{system} {short}" in here.get("mapped", set()) or f"{system} {short}" in S.my_mapped,
            "genera": genera,
        })
    rows.sort(key=lambda r: -r["left"])
    return [r for r in rows if r["left"] or any(g["done"] for g in r["genera"])]


def _here_bio_text() -> str:
    """Resume du systeme actuel : "≤13,4 M cr a gagner : 2 i (2 bio ≤5,6 M), 2 f (4 bio ≤…)"."""
    rows = _here_rows()
    if not rows:
        return ""
    total = sum(r["left"] for r in rows)
    items = ", ".join(
        _L('{v1} ({v2} bio').format(v1=r['name'], v2=r['signals']) + (f" ≤{_fmt_cr(r['left'])})" if r["left"] else " ✓)")
        for r in rows
    )
    return (_L('≤{v1} cr to earn: ').format(v1=_fmt_cr(total)) if total else "") + items


def _here_bio_lines() -> list[str]:
    """Detail : par planete, chaque espece possible avec son prix ; ✓ = deja analysee."""
    lines: list[str] = []
    for r in _here_rows():
        state = _L('known genera') if r["known"] else _L('guessed genera')
        if r.get("first"):
            state += _L(', first ×5')
        head = _L('{v1}: {v2} bio ({state})').format(v1=r['name'], v2=r['signals'], state=state)
        if r["left"]:
            head += _L(', remaining ≤{v1}').format(v1=_fmt_cr(r['left']))
        if r["carto"]:
            head += _L(' | mapped') if r["mapped"] else _L(' | scan + map {v1}').format(v1=_fmt_cr(r['carto']))
        lines.append(head)
        for g in r["genera"]:
            if g["done"]:
                price = next((v for n, v in g["species"] if g["done"].endswith(n)), None)
                gl = noms.genre(g["genus"])
                lines.append(f"    {gl} : {_genus_short(gl, g['done'])} ✓"
                             + (f" {_fmt_cr(price)}" if price else ""))
            else:
                items = ", ".join(f"{noms.epithete(g['genus'], n)} {_fmt_cr(v)}" for n, v in g["species"])
                lines.append(f"    {noms.genre(g['genus'])} : {items}")
    return lines


def _here_bio_segments(always: bool = False) -> list[list[tuple[str, str]]]:
    """Version courte pour l'overlay, en morceaux (texte, role) pour la couleur :
    head = titre, planet = nom de planete, value = credits, name = genre/espece,
    dim = separateurs et comptes, ok = coche.

    "Bio ici : ≤18,4 M cr à gagner"
    "2 f 1/4 ≤18,4 M : 2/3 Tubus Compagibus 7,8M · Frutexa Acus 7,8M · Bacterium (2) ≤1,6M"
    (1/4 = especes analysees sur la planete ; 2/3 = prelevements de l'espece en cours)
    "2 i ✓ 3/3 : Frutexa, Tussock, Bacterium"
    """
    rows = _here_rows(always=always)
    if not rows:
        return []
    total = sum(r["left"] for r in rows)
    out: list[list[tuple[str, str]]] = []
    if total:
        out.append([(_L('Bio here:'), "head"), (_L('≤{v1} cr').format(v1=_fmt_cr(total)), "total"), (_L('to earn'), "dim")])
    else:
        out.append([(_L('Bio here: all analysed'), "head"), ("✓", "ok")])
    # prelevement en cours (radar) : "2/3" devant le genre concerne
    prog_body, prog_genus, prog_n = "", "", 0
    try:
        from .radar import sample_progress
        from . import biorules
        prog = sample_progress()
        if prog:
            prog_body, prog_genus, prog_n = prog[0], biorules.genus_name(prog[1]), prog[2]
    except Exception as ex:
        logger.debug("Compteur de prelevements indisponible", exc_info=ex)
    # planete en tete (souhait de l'auteur) : 1) celle du prelevement en cours (0.65.3) ;
    # 2) 1.1.7 : sinon la planete pres de laquelle tu es, comme le mini radar (Status.json
    # donne sa latitude, en vol a quelques milliers de km ou posé) ; elle reste en tete meme
    # quand une espece vient d'etre finie. Sinon l'ordre reste celui de la valeur restante.
    focus = prog_body if prog_n else ""
    if not focus and S.gui_focus == 10:
        # 1.1.11 (souhait de l'auteur) : mode sondes (DSS) : la planete sondee = la cible du jeu
        # (Status.json Destination), sinon la planete proche (Status.json BodyName)
        prefix = f"{S.current} ".lower() if S.current else ""
        for cand in (S.game_target or "", S.status_body or ""):
            if prefix and cand.lower().startswith(prefix):
                focus = cand
                break
    if not focus:
        try:
            from .radar import SURF
            if SURF.lat is not None and SURF.body:
                focus = SURF.body
        except Exception as ex:
            logger.debug("Planete actuelle indisponible", exc_info=ex)
    if focus:
        rows = sorted(rows, key=lambda r: 0 if focus == f"{S.current} {r['name']}" else 1)
    for r in rows:
        done = [g for g in r["genera"] if g["done"]]
        todo = [g for g in r["genera"] if not g["done"]]
        sampling = prog_n and prog_body == f"{S.current} {r['name']}"
        if not r["left"]:
            line = [(r["name"], "planet"), ("✓", "ok"), (f"{len(done)}/{r['signals']} :", "dim")]
            # 0.66.0 (souhait de l'auteur) : especes completes analysees, pas seulement le genre
            # 0.70.0 : chaque espece dans la couleur de son genre
            for i, g in enumerate(done):
                label = str(g["done"]) if isinstance(g["done"], str) and g["done"] else noms.genre(g["genus"])
                cols = [g["seen"]] if g.get("seen") else _done_colours(g)
                line.extend(_plant_segs(label, cols))
                if i < len(done) - 1:
                    line.append(("·", "dim"))
            out.append(line)
            continue
        line = [(r["name"], "planet"), (f"{len(done)}/{r['signals']}", "ok" if done else "dim"),
                (f"≤{_fmt_cr(r['left'])}", "value")]
        if r["carto"] and not r["mapped"]:
            line.append((_L('(+map {v1})').format(v1=_fmt_cr(r['carto'])), "dim"))
        line.append((":", "dim"))
        for i, g in enumerate(todo):
            if i:
                line.append(("·", "dim"))
            vals = [v for _n, v in g["species"] if isinstance(v, int)]
            if sampling and g["genus"] == prog_genus:
                line.append((f"{prog_n}/3", "prog"))
            # un seul genre a faire : son prix = le total de la planete, deja affiche
            alone = len(todo) == 1
            # 1.2.12 (souhait de l'auteur) : le nom dans la couleur reelle de la plante (prevue
            # par l'etoile ou les elements, puis celle notee par le jeu) ; plusieurs couleurs
            # possibles : nom en blanc + pastilles. La couleur du genre (0.70.0) ne sert plus ici.
            cols = _union_colours(g.get("colours") or [])
            if len(g["species"]) == 1 and vals:
                line.extend(_plant_segs(noms.complet(g["genus"], g["species"][0][0]), cols))  # 1.1.14
                if not alone:
                    line.append((_fmt_cr(vals[0]).replace(" ", ""), "value"))
            elif vals:
                line.extend(_plant_segs(noms.genre(g["genus"]), cols))
                line.append((f"({len(g['species'])})", "dim"))
                if not alone:
                    line.append((f"≤{_fmt_cr(max(vals)).replace(' ', '')}", "value"))
            else:
                line.extend(_plant_segs(noms.genre(g["genus"]), cols))
        out.append(line)
    return out


PASTILLE = "●"  # 1.2.12 : une pastille par couleur possible
PASTILLE_MAX = 3


def _union_colours(per_species: list[list[str]]) -> list[str]:
    """Couleurs possibles d'un genre : celles de toutes ses especes encore possibles
    ([] si l'une d'elles n'en a aucune de connue : on ne sait pas)."""
    out: list[str] = []
    for cols in per_species:
        if not cols:
            return []
        out.extend(cols)
    return list(dict.fromkeys(out))


def _done_colours(g: dict[str, Any]) -> list[str]:
    """Espece analysee sans couleur du jeu (journal absent) : prevision de cette espece."""
    for (n, _v), cols in zip(g.get("species") or [], g.get("colours") or []):
        if isinstance(g.get("done"), str) and g["done"].endswith(n):
            return cols
    return []


def _plant_segs(name: str, cols: list[str]) -> list[tuple[str, str]]:
    """Nom d'une plante en morceaux colores : une seule couleur possible -> nom dans cette
    couleur ; sinon nom en blanc suivi d'une pastille par couleur (3 au plus). Le nom de la
    couleur n'est jamais ecrit (souhait de l'auteur)."""
    if len(cols) == 1:
        return [(name, f"p:{cols[0]}")]
    return [(name, "plain")] + [(PASTILLE, f"p:{c}") for c in cols[:PASTILLE_MAX]]


_TYPE_SHORT = {
    "icy body": "glacé", "rocky body": "rocheux", "rocky ice body": "rocheux glacé",
    "high metal content body": "métaux", "metal rich body": "riche en métaux",
    "earthlike body": "TELLURIQUE", "earth-like world": "TELLURIQUE", "water world": "AQUATIQUE",
    "ammonia world": "AMMONIAQUE", "water giant": "géante aquatique",
    "helium rich gas giant": "géante hélium", "helium gas giant": "géante hélium",
    # 1.2.76 : noms de Spansh, qui restaient en anglais dans la ligne « Scans planètes »
    "high metal content world": "métal élevé", "metal-rich body": "riche en métaux",
    "rocky ice world": "rocheux glacé", "helium-rich gas giant": "géante hélium",
    "gas giant with water-based life": "géante vie aqua.",
    "gas giant with ammonia-based life": "géante vie amm.",
    "gas giant with water based life": "géante vie aqua.",
    "gas giant with ammonia based life": "géante vie amm.",
}


def _type_short(body: dict[str, Any]) -> str:
    """Type de planete en clair et court (« glacé », « géante III », « AQUATIQUE terraf. »)."""
    sub = str(body.get("subType") or "")
    low = sub.lower()
    label = _TYPE_SHORT.get(low)
    if label is None and low.startswith("sudarsky class "):
        label = "géante " + sub.split()[2]
    elif label is None and low.startswith("class ") and low.endswith(" gas giant"):
        label = "géante " + sub.split()[1]
    label = label or sub
    terra = str(body.get("terraformingState") or "").lower()
    if terra and "not" not in terra and "terraform" in terra:
        label += " terraf."
    return label


def planet_label(short: str) -> str:
    """1.1.16 (choix de l'auteur) : « 7 » -> « n°7 », pour ne pas lire « 7 AQUATIQUE » comme
    « 7 aquatiques ». Un nom qui commence par une lettre (« A 2 ») ne change pas."""
    s = str(short or "")
    return _L('#{v1}').format(v1=s) if s[:1].isdigit() else s


def _here_summary_segments() -> list[list[tuple[str, str]]]:
    """Bordereau du systeme, TOUJOURS affiche (souhait de l'auteur, 2026-12-10), meme replie :
    "Scans ≤393 k à gagner : A 1 géante I 58k · A 5 géante I 48k · +34 (31 glacé, 3 géante I)"
    "Bio ≤72,8 M à gagner" puis une ligne detaillee par planete bio (especes et prix), lignes
    qui commencent par « ▸ ». Sans donnees : « Scans : aucune planète connue (FSS) »."""
    if not S.current:
        return []
    here = S.here_bio
    ok = bool(here) and here.get("system") == S.current and bool(here.get("dump"))
    out: list[list[tuple[str, str]]] = []
    vals: list[tuple[str, int, str]] = []
    if ok:
        from . import biorules
        system = here["system"]
        virgin = S.arrival_disc.get(system) is False
        for b in here["dump"].get("bodies") or []:
            if not isinstance(b, dict) or b.get("type") != "Planet":
                continue
            first_disc = b.get("wasDiscovered") is False or (b.get("wasDiscovered") is None and virgin)
            first_map = b.get("wasMapped") is False or (b.get("wasMapped") is None and virgin)
            v = biorules.carto_value(b, first_disc, first_map)
            if v:
                name = str(b.get("name") or "")
                short = name[len(system) + 1:] if name.startswith(system + " ") else name
                vals.append((short, v, _type_short(b)))
    if vals:
        vals.sort(key=lambda x: -x[1])
        line = [(_L('Planet scans'), "head"), (f"≤{_fmt_cr(sum(v for _n, v, _t in vals))}", "total"),
                (_L('to earn:'), "dim")]
        for i, (n, v, t) in enumerate(vals[:3]):
            line += ([("·", "dim")] if i else []) + [
                (planet_label(n), "planet"), (tt(t), world_role(t) or "type"),
                (_fmt_cr(v).replace(" ", ""), "value")]
        if len(vals) > 3:
            kinds: dict[str, int] = {}
            for _n, _v, t in vals[3:]:
                kinds[t] = kinds.get(t, 0) + 1
            rest = ", ".join(f"{c} {tt(t)}" for t, c in sorted(kinds.items(), key=lambda x: -x[1])[:3])
            line.append((f"· +{len(vals) - 3} ({rest})", "dim"))
        out.append(line)
    else:
        out.append([(_L('Planet scans:'), "head"), (_L('no known planet (FSS to do)'), "dim")])
    # bio : en-tete + detail par planete (especes et prix), l'ancien affichage detaille
    rows = [r for r in _here_rows(always=True)] if ok else []
    if rows:
        detail = _here_bio_segments(always=True)
        if detail:
            head = [(t.replace(_L('Bio here:'), "Bio").replace(_L('Bio: all'), _L('Bio: all')) if i == 0 else t, r)
                    for i, (t, r) in enumerate(detail[0])]
            head[0] = (head[0][0].replace(_L('Bio all'), _L('Bio: all')), head[0][1])
            out.append(head)
            for segs in detail[1:]:
                out.append([("▸", "dim")] + segs)
    else:
        out.append([(_L('Bio:'), "head"), (_L('no known bio signal'), "dim")])
    return out


def _here_bio_compact() -> list[str]:
    """Meme contenu en texte simple (une ligne par planete)."""
    return [" ".join(t for t, _r in segs) for segs in _here_bio_segments()]


def _bio_list_text(bodies: list[list[Any]]) -> str:
    """[["2 i", 3, 12300000], ...] -> "≤12,3 M : 2 i (3 bio ≤12,3 M)" (total en tete, coupe a 40 car.)."""
    total = sum(b[2] for b in bodies if len(b) > 2 and isinstance(b[2], int))
    items = []
    for b in bodies:
        val = b[2] if len(b) > 2 and isinstance(b[2], int) else None
        items.append(_L('{v1} ({v2} bio').format(v1=b[0], v2=b[1]) + (f" ≤{_fmt_cr(val)})" if val else ")"))
    text = ", ".join(items)
    return _L('≤{v1} cr: {text}').format(v1=_fmt_cr(total), text=text) if total else text


def _bio_detail_lines(bodies: list[list[Any]]) -> list[str]:
    """Detail par planete : bio max, valeur scan + cartographie, puis chaque espece possible
    avec son prix, par genre (le plus rentable d'abord)."""
    lines: list[str] = []
    for b in bodies:
        val = b[2] if len(b) > 2 and isinstance(b[2], int) else None
        carto = b[3] if len(b) > 3 and isinstance(b[3], int) else None
        head = _L('{v1}: {v2} bio').format(v1=b[0], v2=b[1]) + (_L(', up to {v1}').format(v1=_fmt_cr(val)) if val else "")
        if carto:
            head += _L(' | scan + map {v1}').format(v1=_fmt_cr(carto))
        lines.append(head)
        for genus, species in (b[4] if len(b) > 4 and isinstance(b[4], list) else []):
            items = ", ".join(f"{noms.epithete(genus, n)} {_fmt_cr(v)}"
                              for n, v in species if isinstance(v, int))
            lines.append(f"    {noms.genre(genus)} : {items}")
    return lines


def _bio_total(r: dict[str, Any]) -> int:
    """Valeur maximale des planetes bio encore a cartographier (0 si inconnue)."""
    left = _surface_left(r)
    if not isinstance(left, list):
        return 0
    return sum(b[2] for b in left if len(b) > 2 and isinstance(b[2], int))
