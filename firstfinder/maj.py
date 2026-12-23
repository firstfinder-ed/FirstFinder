"""Mises a jour de FirstFinder depuis GitHub (1.2.25, demande de l'auteur, 2026-12-18).

Au demarrage d'EDMC (une fois par jour au plus), FirstFinder lit la derniere version publiee
sur GitHub (releases/latest du depot firstfinder-ed/FirstFinder). Si elle est plus recente,
la fenetre EDMC le dit et le menu « Plus ▾ » propose « Mettre a jour ». Rien n'est telecharge
ni installe sans ce clic. L'installation garde le dossier donnees (reglages, caches), garde une
copie de la version actuelle dans donnees/maj, puis demande de relancer EDMC.
"""
from __future__ import annotations

import io
import json
import re
import threading
import time
import zipfile
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from .constants import PLUGIN_DIR, PLUGIN_NAME, VERSION
from .core import DATA_SUBDIR, S, _data_dir, _notify, logger
from .i18n import _L

REPO = "firstfinder-ed/FirstFinder"
API_URL = f"https://api.github.com/repos/{REPO}/releases/latest"
PAGE_URL = f"https://github.com/{REPO}/releases/latest"
CHECK_EVERY = 24 * 3600
_ALLOWED_HOSTS = ("github.com", "api.github.com", "objects.githubusercontent.com",
                  "release-assets.githubusercontent.com", "codeload.github.com")
_lock = threading.Lock()


def _vtuple(text: str) -> tuple[int, ...]:
    nums = re.findall(r"\d+", str(text or ""))
    return tuple(int(n) for n in nums[:4]) or (0,)


def newer(remote: str, local: str = VERSION) -> bool:
    return _vtuple(remote) > _vtuple(local)


def _state_file() -> Path:
    return _data_dir() / "maj.json"


def _load_state() -> dict[str, Any]:
    try:
        data = json.loads(_state_file().read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _save_state(data: dict[str, Any]) -> None:
    try:
        _state_file().write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    except Exception as ex:
        logger.debug("Etat des mises a jour non enregistre", exc_info=ex)


def _safe_url(url: str) -> bool:
    try:
        p = urlparse(url)
    except Exception:
        return False
    return p.scheme == "https" and (p.hostname or "") in _ALLOWED_HOSTS


def _publish(info: dict[str, Any] | None) -> None:
    if info and newer(str(info.get("version") or "")):
        S.update_info = info
    else:
        S.update_info = None
    _notify()


def start(force: bool = False) -> None:
    """Verification en arriere-plan ; sans force, au plus une fois par jour (le resultat de la
    derniere verification est reaffiche aussitot)."""
    state = _load_state()
    if not force and time.time() - float(state.get("checked") or 0) < CHECK_EVERY:
        _publish(state.get("latest"))
        return
    threading.Thread(target=_check, args=(force,), name=f"{PLUGIN_NAME}-maj", daemon=True).start()


def _check(force: bool) -> None:
    from .net import _new_session
    try:
        session = _new_session(20)
        session.headers["Accept"] = "application/vnd.github+json"
        resp = session.get(API_URL, timeout=20)
        resp.raise_for_status()
        rel = resp.json() or {}
        tag = str(rel.get("tag_name") or "")
        zip_url = ""
        for asset in rel.get("assets") or []:
            name = str(asset.get("name") or "")
            url = str(asset.get("browser_download_url") or "")
            if name.lower().endswith(".zip") and _safe_url(url):
                zip_url = url
                break
        page = str(rel.get("html_url") or PAGE_URL)
        info = {"version": tag.lstrip("vV"), "url": page if _safe_url(page) else PAGE_URL,
                "zip": zip_url}
        _save_state({"checked": time.time(), "latest": info})
        logger.info(f"Mise a jour : derniere version publiee {info['version']} (installee {VERSION})")
        _publish(info)
        if force:
            S.toast = ((_L('New version {v1} available: More ▾ > Update').format(v1=info["version"])
                        if newer(info["version"]) else _L('FirstFinder is up to date ({v1}).').format(v1=VERSION)),
                       time.time() + 10)
            _notify()
    except Exception as ex:
        logger.debug("Verification des mises a jour impossible", exc_info=ex)
        if force:
            S.toast = (_L('Update check impossible (GitHub unreachable).'), time.time() + 10)
            _notify()


def open_page() -> None:
    import webbrowser
    info = getattr(S, "update_info", None) or {}
    webbrowser.open(str(info.get("url") or PAGE_URL))


def install() -> None:
    """Clic sur « Mettre a jour » : telechargement et installation en arriere-plan."""
    info = getattr(S, "update_info", None)
    if not info or not info.get("zip"):
        open_page()
        return
    if not _lock.acquire(blocking=False):
        return
    threading.Thread(target=_install, args=(dict(info),), name=f"{PLUGIN_NAME}-maj-install",
                     daemon=True).start()


def _install(info: dict[str, Any]) -> None:
    from .net import _new_session
    try:
        S.toast = (_L('Downloading FirstFinder {v1}…').format(v1=info["version"]), time.time() + 30)
        _notify()
        url = str(info["zip"])
        if not _safe_url(url):
            raise ValueError("adresse refusee")
        resp = _new_session(60).get(url, timeout=60)
        resp.raise_for_status()
        if not _safe_url(str(getattr(resp, "url", url))):
            raise ValueError("redirection refusee")
        data = resp.content
        zf = zipfile.ZipFile(io.BytesIO(data))
        names = [n for n in zf.namelist() if not n.endswith("/")]
        root = "FirstFinder/"
        if not names or any(not n.startswith(root) or ".." in n.split("/") for n in names):
            raise ValueError("archive inattendue")
        if root + "load.py" not in names or root + "firstfinder/constants.py" not in names:
            raise ValueError("archive incomplete")
        const = zf.read(root + "firstfinder/constants.py").decode("utf-8", "replace")
        m = re.search(r'^VERSION\s*=\s*"([^"]+)"', const, re.M)
        if not m or not newer(m.group(1)):
            raise ValueError("version de l'archive pas plus recente")
        folder = _data_dir() / "maj"
        folder.mkdir(exist_ok=True)
        (folder / f"FirstFinder-{m.group(1)}.zip").write_bytes(data)
        # copie de la version actuelle (sans les donnees) pour revenir en arriere a la main
        with zipfile.ZipFile(folder / f"avant-{VERSION}.zip", "w", zipfile.ZIP_DEFLATED) as old:
            for p in PLUGIN_DIR.rglob("*"):
                rel = p.relative_to(PLUGIN_DIR)
                if p.is_file() and rel.parts and rel.parts[0] != DATA_SUBDIR \
                        and "__pycache__" not in rel.parts:
                    old.write(p, str(Path("FirstFinder") / rel))
        written = 0
        for n in names:
            rel = Path(*n[len(root):].split("/"))
            if not rel.parts or rel.parts[0] == DATA_SUBDIR:
                continue  # jamais toucher aux donnees de l'utilisateur
            dest = PLUGIN_DIR / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(zf.read(n))
            written += 1
        logger.info(f"Mise a jour : FirstFinder {m.group(1)} installe ({written} fichiers), "
                    f"ancienne version dans {folder / f'avant-{VERSION}.zip'}")
        S.update_info = None
        S.update_done = m.group(1)
        S.toast = (_L('FirstFinder {v1} installed: restart EDMC to use it.').format(v1=m.group(1)),
                   time.time() + 120)
    except Exception as ex:
        logger.warning(f"Mise a jour impossible : {ex}")
        S.toast = (_L('Update failed ({v1}): download it from the GitHub page.').format(v1=ex),
                   time.time() + 20)
    finally:
        if _lock.locked():
            _lock.release()
        _notify()
