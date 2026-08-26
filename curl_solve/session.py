from __future__ import annotations

from typing import Any, Mapping, Sequence

from .exceptions import (
    ChallengeUnsolved,
    CurlSolveConnectionError,
    CurlSolveTimeoutError,
    DependencyError,
    raise_solve,
)
from .solvers import ChallengeSolver, builtin_solvers
from .types import ChallengeKind, Detection
from .utils.core.logger import get_logger
from .utils.core.response import SolvedResponse
from .utils.detection.antibot import detect
from .utils.network.dns import build_curl_resolve, validate_dns_overrides
from .utils.network.http import default_http_version, resolve_http_version

try:
    from curl_cffi import CurlOpt
    from curl_cffi.requests import BrowserTypeLiteral, Session
except ImportError as exc:
    DependencyError.check("curl_cffi", exc)

try:
    from curl_cffi.requests.exceptions import ConnectionError as CurlConn
    from curl_cffi.requests.exceptions import DNSError as CurlDNS
    from curl_cffi.requests.exceptions import ProxyError as CurlProxy
    from curl_cffi.requests.exceptions import Timeout as CurlTimeout
except ImportError:  # pragma: no cover - older curl_cffi
    CurlConn = ConnectionError  # type: ignore[misc, assignment]
    CurlDNS = OSError  # type: ignore[misc, assignment]
    CurlProxy = ConnectionError  # type: ignore[misc, assignment]
    CurlTimeout = TimeoutError  # type: ignore[misc, assignment]

logger = get_logger()


class ChallengeSession:
    """
    Impersonated HTTP session that detects challenges and runs solver plugins.

    Unsolved Turnstile / managed / vendor challenges are returned with
    ``response.challenge.kind`` in ``BROWSER_ONLY_KINDS`` so a caller can
    escalate to a real browser. Nothing here claims to bypass those.
    """

    def __init__(
        self,
        *,
        impersonate: BrowserTypeLiteral = "chrome",
        proxy: str | None = None,
        timeout: float = 30,
        http2: bool = True,
        http3: bool = False,
        dns_overrides: Mapping[str, str] | None = None,
        solvers: Sequence[ChallengeSolver] | None = None,
        max_solves: int = 1,
        raise_on_unsolved: bool = False,
        default_headers: bool = True,
        persist_cookies: bool = True,
        **session_kwargs: Any,
    ) -> None:
        self.impersonate: BrowserTypeLiteral = impersonate
        self.proxy = proxy
        self.timeout = timeout
        self.http_version = default_http_version(http2=http2, http3=http3)
        self.max_solves = max_solves
        self.raise_on_unsolved = raise_on_unsolved
        self.persist_cookies = persist_cookies
        self.dns_overrides = validate_dns_overrides(dns_overrides)
        self.solvers: list[ChallengeSolver] = (
            list(solvers) if solvers is not None else builtin_solvers()
        )

        kwargs: dict[str, Any] = {
            "impersonate": impersonate,
            "default_headers": default_headers,
            **session_kwargs,
        }
        if proxy:
            kwargs.setdefault("proxy", proxy)
        if self.dns_overrides:
            # Port is filled per-request; seed 80/443 so the session is pinned.
            resolve = build_curl_resolve(self.dns_overrides, "https://placeholder")
            kwargs["curl_options"] = {CurlOpt.RESOLVE: resolve}

        self._session = Session(**kwargs)

    @property
    def http(self) -> Session:
        """Underlying curl_cffi session (no challenge loop)."""
        return self._session

    @property
    def cookies(self) -> Any:
        return self._session.cookies

    @cookies.setter
    def cookies(self, value: Any) -> None:
        self._session.cookies = value

    @property
    def headers(self) -> Any:
        return self._session.headers

    @headers.setter
    def headers(self, value: Any) -> None:
        self._session.headers = value

    def inspect(self, response: Any) -> Detection:
        """Classify *response* using the shared detector."""
        return detect(response)

    def close(self) -> None:
        close = getattr(self._session, "close", None)
        if close is not None:
            close()

    def __enter__(self) -> ChallengeSession:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def get(self, url: str, **kwargs: Any) -> SolvedResponse:
        return self.request("GET", url, **kwargs)

    def post(self, url: str, **kwargs: Any) -> SolvedResponse:
        return self.request("POST", url, **kwargs)

    def put(self, url: str, **kwargs: Any) -> SolvedResponse:
        return self.request("PUT", url, **kwargs)

    def patch(self, url: str, **kwargs: Any) -> SolvedResponse:
        return self.request("PATCH", url, **kwargs)

    def delete(self, url: str, **kwargs: Any) -> SolvedResponse:
        return self.request("DELETE", url, **kwargs)

    def head(self, url: str, **kwargs: Any) -> SolvedResponse:
        return self.request("HEAD", url, **kwargs)

    def options(self, url: str, **kwargs: Any) -> SolvedResponse:
        return self.request("OPTIONS", url, **kwargs)

    def request(
        self,
        method: str,
        url: str,
        *,
        solve: bool = True,
        proxy: str | None = None,
        timeout: float | None = None,
        http_version: Any = None,
        persist_cookies: bool | None = None,
        **kwargs: Any,
    ) -> SolvedResponse:
        """
        Fetch *url* and optionally run detect → solver → retry.

        ``solve=False`` is a raw impersonated request (used by solver plugins).
        ``persist_cookies`` overrides the session default for this call only.
        """
        persist = self.persist_cookies if persist_cookies is None else persist_cookies

        def fetch() -> Any:
            return self._raw_request(
                method,
                url,
                persist,
                proxy=proxy,
                timeout=timeout,
                http_version=http_version,
                **kwargs,
            )

        raw = fetch()
        detection = detect(raw)
        if not solve or detection.kind is ChallengeKind.NONE:
            return SolvedResponse(raw, detection)

        for _ in range(self.max_solves):
            solver = self._pick_solver(raw, detection)
            if solver is None:
                break
            logger.debug(
                "Trying solver %s for %s on %s", solver.name, detection.kind, url
            )
            outcome = solver.solve(self, raw, detection)
            if persist and outcome.cookies:
                self.cookies.update(outcome.cookies)
            if not outcome.success:
                break
            if not outcome.retry:
                return self._finish(raw, detect(raw))
            raw = fetch()
            detection = detect(raw)
            if detection.kind is ChallengeKind.NONE:
                return SolvedResponse(raw, detection)

        return self._finish(raw, detection)

    def _finish(self, raw: Any, detection: Detection) -> SolvedResponse:
        if detection.kind is not ChallengeKind.NONE and self.raise_on_unsolved:
            raise ChallengeUnsolved(detection, raw)
        return SolvedResponse(raw, detection)

    def _pick_solver(
        self, response: Any, detection: Detection
    ) -> ChallengeSolver | None:
        for solver in self.solvers:
            try:
                if solver.can_handle(response, detection):
                    return solver
            except Exception:
                logger.exception("Solver %s.can_handle failed", solver.name)
        return None

    def _raw_request(
        self,
        method: str,
        url: str,
        persist: bool,
        *,
        proxy: str | None = None,
        timeout: float | None = None,
        http_version: Any = None,
        **kwargs: Any,
    ) -> Any:
        jar = self.cookies
        saved = dict(jar) if not persist and self.persist_cookies else None
        if not persist:
            jar.clear()
        req: dict[str, Any] = {
            **kwargs,
            "timeout": timeout if timeout is not None else self.timeout,
        }
        version = resolve_http_version(
            http_version if http_version is not None else self.http_version
        )
        if version is not None:
            req.setdefault("http_version", version)
        proxy = proxy if proxy is not None else self.proxy
        if proxy:
            req.setdefault("proxies", {"http": proxy, "https": proxy})
        try:
            return self._session.request(method, url, **req)
        except CurlTimeout:
            raise_solve(
                CurlSolveTimeoutError,
                f"Request timed out after {req['timeout']}s fetching {url!r}",
            )
        except (CurlConn, CurlDNS, CurlProxy) as exc:
            raise_solve(
                CurlSolveConnectionError,
                f"Connection failed fetching {url!r}: {exc}",
            )
        finally:
            if saved is not None:
                jar.clear()
                jar.update(saved)
