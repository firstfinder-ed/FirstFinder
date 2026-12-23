"""Acces reseau : limiteur de requetes par serveur et session HTTP."""
from __future__ import annotations

from .i18n import _L
from typing import Any
from urllib.parse import urlparse
import json
import threading
import time

from config import config
import timeout_session

from .constants import (
    BACKOFF_BASE,
    BACKOFF_MAX,
    K_RL_EDASTRO,
    K_RL_EDSM,
    K_RL_GAP,
    K_RL_SPANSH,
    LOCAL_HOSTS,
    MAX_BLOCK,
    PLUGIN_NAME,
    RETRY_STATUS,
    RL_RESERVE,
    VERSION,
)
from .core import (
    S,
    _setting_int,
)


class _RateLimited(RuntimeError):
    """Serveur mis en pause (quota ou erreur 429/5xx) : on n'insiste pas."""

    def __init__(self, host: str, wait: float, why: str = "") -> None:
        detail = f" ({why})" if why else ""
        super().__init__(_L('{host} paused {wait:.0f} s{detail}').format(host=host, wait=wait, detail=detail))
        self.host = host
        self.wait = wait


def _header(headers: Any, *names: str) -> str | None:
    for name in names:
        try:
            value = headers.get(name)
        except Exception:
            value = None
        if value not in (None, ""):
            return str(value)
    return None


def _to_float(value: str | None) -> float | None:
    try:
        return float(value) if value is not None else None
    except ValueError:
        return None


class _Limiter:
    """Espace les requetes par serveur et coupe tout apres une erreur 429/503.

    - jetons (rafale courte puis debit regulier) + ecart minimal entre deux requetes ;
    - suit les en-tetes de quota (X-Rate-Limit-Remaining/Reset) quand le serveur
      les envoie et s'arrete avant d'epuiser le quota ;
    - apres 429/500/502/503/504 : pause du serveur concerne, de plus en plus
      longue en cas de repetition (30 s, 60 s, 120 s ... 15 min), sans reessai.
    """

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.hosts: dict[str, dict[str, Any]] = {}

    def _st(self, host: str) -> dict[str, Any]:
        st = self.hosts.get(host)
        if st is None:
            st = {
                "tokens": None, "t": 0.0, "next_at": 0.0, "cool_until": 0.0,
                "fails": 0, "remaining": None, "reset_at": 0.0, "last": None,
                "total": 0, "paused": 0, "scale": 1.0,
            }
            self.hosts[host] = st
        return st

    @staticmethod
    def _policy(host: str) -> tuple[float, float, float]:
        """(requetes par seconde, rafale, ecart minimal en secondes)."""
        if "edsm" in host:
            per_min = _setting_int(K_RL_EDSM, 10)
        elif "spansh" in host:
            per_min = _setting_int(K_RL_SPANSH, 30)
        elif "edastro" in host:
            per_min = _setting_int(K_RL_EDASTRO, 20)
        else:
            per_min = 30
        per_min = max(5, min(240, per_min))
        gap = max(0.2, min(10.0, _setting_int(K_RL_GAP, 5) / 10.0))
        burst = max(2.0, min(10.0, per_min / 5.0))
        if "edsm" in host:
            burst = 2.0  # EDSM coupe vite (429) et ne donne plus son quota
        return per_min / 60.0, burst, gap

    def acquire(self, host: str, max_block: float | None = None, priority: bool = False) -> None:
        # max_block : attente maximale permise a cet appelant (None = MAX_BLOCK).
        # Les recherches presses (bulle a l'arrivee) passent une attente courte
        # et preferent abandonner la source plutot que bloquer tout le scan.
        deadline = time.time() + (MAX_BLOCK if max_block is None else max(0.0, max_block))
        while True:
            with self.lock:
                st = self._st(host)
                now = time.time()
                if st["cool_until"] > now:
                    st["paused"] += 1
                    raise _RateLimited(host, st["cool_until"] - now, _L('server overloaded'))
                if (
                    st["remaining"] is not None and st["remaining"] <= RL_RESERVE
                    and st["reset_at"] > now
                ):
                    raise _RateLimited(host, st["reset_at"] - now, _L('quota almost used up'))
                rate, burst, gap = self._policy(host)
                if priority:
                    # 1.2.51 (cas de l'auteur, 2026-12-21 16:30) : le calcul de l'itineraire
                    # attendait derriere les verifications de noms (etoiles rares probables) et le
                    # saut auto ne repartait pas. Requete prioritaire : pas de file d'attente,
                    # seulement 1 s entre deux requetes prioritaires ; elle consomme quand meme
                    # un jeton (les autres requetes ralentissent d'autant). La pause apres un
                    # 429 / 5xx reste respectee (test plus haut).
                    wait = max(st.get("prio_next", 0.0) - now, 0.0)
                    if wait <= 0.0:
                        if st["tokens"] is not None:
                            st["tokens"] -= 1.0
                        st["prio_next"] = now + 1.0
                        st["total"] += 1
                        return
            if priority:
                # attente hors du verrou (les autres fils continuent)
                if S.stop.wait(wait):
                    raise RuntimeError(_L('stop requested'))
                continue
            with self.lock:
                st = self._st(host)
                now = time.time()
                rate, burst, gap = self._policy(host)
                rate *= st["scale"]  # cadence reduite apres un 429 / 5xx
                gap = gap / max(st["scale"], 0.15)
                burst = max(1.0, burst * st["scale"])
                if st["tokens"] is None:
                    st["tokens"] = burst
                    st["t"] = now
                st["tokens"] = min(burst, st["tokens"] + (now - st["t"]) * rate)
                st["t"] = now
                wait = max(st["next_at"] - now, 0.0)
                if st["tokens"] < 1.0:
                    wait = max(wait, (1.0 - st["tokens"]) / rate)
                if wait <= 0.0:
                    if st["remaining"] is not None and st["reset_at"] > now:
                        # etale le quota restant jusqu'a la remise a zero
                        pace = (st["reset_at"] - now) / max(st["remaining"] - RL_RESERVE, 1.0)
                        gap = max(gap, min(pace, 30.0))
                    st["tokens"] -= 1.0
                    st["next_at"] = now + gap
                    st["total"] += 1
                    return
            if time.time() + wait > deadline:
                raise _RateLimited(host, wait, _L('queue full'))
            if S.stop.wait(wait):
                raise RuntimeError(_L('stop requested'))

    def report(self, host: str, status: int, headers: Any) -> None:
        with self.lock:
            st = self._st(host)
            now = time.time()
            st["last"] = status
            remaining = _to_float(_header(
                headers, "X-Rate-Limit-Remaining", "X-RateLimit-Remaining",
                "RateLimit-Remaining",
            ))
            reset = _to_float(_header(
                headers, "X-Rate-Limit-Reset", "X-RateLimit-Reset", "RateLimit-Reset",
            ))
            if remaining is not None:
                st["remaining"] = remaining
                if reset is not None:
                    if reset > 1e12:
                        reset /= 1000.0
                    # valeur absolue (epoch) ou delai en secondes selon le serveur
                    at = reset if reset > 1e9 else now + reset
                    st["reset_at"] = min(at, now + 3600.0)
                elif remaining <= RL_RESERVE:
                    st["reset_at"] = now + 60.0
            if status == 429 or status in RETRY_STATUS:
                st["scale"] = max(0.15, st["scale"] * 0.5)
                st["fails"] += 1
                wait = min(BACKOFF_MAX, BACKOFF_BASE * 2 ** (st["fails"] - 1))
                retry_after = _to_float(_header(headers, "Retry-After"))
                if retry_after is not None:
                    wait = max(wait, min(BACKOFF_MAX, retry_after))
                if status == 429:
                    wait = max(wait, 60.0)
                st["cool_until"] = now + wait
            elif status < 400:
                st["fails"] = 0
                st["scale"] = min(1.0, st["scale"] + 0.02)  # remonte doucement

    def report_error(self, host: str) -> None:
        with self.lock:
            st = self._st(host)
            st["fails"] += 1
            st["last"] = _L('network error')
            pause = min(300.0, 10.0 * 2 ** (st["fails"] - 1))
            st["cool_until"] = max(st["cool_until"], time.time() + pause)

    def describe(self) -> list[str]:
        now = time.time()
        out: list[str] = []
        with self.lock:
            for host, st in sorted(self.hosts.items()):
                parts = [f"{st['total']} requete(s)"]
                if st["remaining"] is not None:
                    parts.append(_L('remaining quota {v1:.0f}').format(v1=st['remaining']))
                if st["cool_until"] > now:
                    parts.append(
                        _L('PAUSED {v1:.0f} s (last status {v2})').format(v1=st['cool_until'] - now, v2=st['last'])
                    )
                elif st["last"] not in (None, 200):
                    parts.append(_L('last status {v1}').format(v1=st['last']))
                if st["scale"] < 0.99:
                    parts.append(_L('rate reduced to {v1:.0f} %').format(v1=st['scale'] * 100))
                out.append(f"{host} : " + ", ".join(parts))
        return out or [_L('No network request yet')]

    def paused_for(self, host_part: str) -> float:
        now = time.time()
        with self.lock:
            return max(
                (st["cool_until"] - now for h, st in self.hosts.items() if host_part in h),
                default=0.0,
            )


LIMITER = _Limiter()


class _ThrottledSession:
    """Enveloppe la session requests : toute requete passe par le limiteur."""

    def __init__(self, inner: Any, max_block: float | None = None, priority: bool = False) -> None:
        self._inner = inner
        self._max_block = max_block
        self._priority = priority

    def __getattr__(self, name: str) -> Any:
        return getattr(self._inner, name)

    def _call(self, method: str, url: str, **kwargs: Any) -> Any:
        host = (urlparse(url).hostname or "").lower()
        send = getattr(self._inner, method)
        if host in LOCAL_HOSTS:
            return send(url, **kwargs)
        LIMITER.acquire(host, self._max_block, self._priority)
        try:
            response = send(url, **kwargs)
        except Exception:
            LIMITER.report_error(host)
            raise
        LIMITER.report(host, response.status_code, response.headers)
        return response

    def get(self, url: str, **kwargs: Any) -> Any:
        return self._call("get", url, **kwargs)

    def post(self, url: str, **kwargs: Any) -> Any:
        return self._call("post", url, **kwargs)


def _new_session(max_block: float | None = None, priority: bool = False):
    """Session limitee ; max_block borne l'attente d'un jeton (voir acquire). priority (1.2.51) :
    calcul d'itineraire, passe avant les autres requetes."""
    session = timeout_session.new_session()
    agent = getattr(config, "user_agent", "EDMarketConnector")
    session.headers["User-Agent"] = f"{agent} {PLUGIN_NAME}/{VERSION}"
    return _ThrottledSession(session, max_block, priority)


def _loads_lenient(response) -> Any:
    """JSON de la reponse ; ignore toute donnee superflue apres la premiere valeur."""
    try:
        return response.json()
    except ValueError:
        text = (response.text or "").strip()
        if not text:
            return None
        value, _end = json.JSONDecoder().raw_decode(text)
        return value


def _busy(url: str, code: int) -> _RateLimited:
    """Erreur 'serveur occupe' : le limiteur a deja mis ce serveur en pause."""
    host = (urlparse(url).hostname or "").lower()
    return _RateLimited(host, max(LIMITER.paused_for(host), 5.0), f"HTTP {code}")


def _get_json(session, url: str, params: dict[str, Any], timeout: int = 15) -> Any:
    """GET JSON sans reessai : un 429/5xx met le serveur en pause (voir _Limiter)."""
    response = session.get(url, params=params, timeout=timeout)
    code = response.status_code
    if code == 429 or code in RETRY_STATUS:
        raise _busy(url, code)
    response.raise_for_status()
    return response.json()
