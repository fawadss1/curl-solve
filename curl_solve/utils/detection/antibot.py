from __future__ import annotations

from typing import Any, Mapping

from ...types import ChallengeKind, Detection

# Matches scrapy-stealth: short pages with anti-bot markers are challenge
# shells; large HTTP 200 documents may embed vendor scripts as real content.
SHORT_BODY = 2500

BLOCK_CODES: frozenset[int] = frozenset({403, 429, 503})

BLOCK_KEYWORDS: tuple[str, ...] = (
    "captcha",
    "access denied",
    "verify you are human",
    "robot check",
    "are you a human",
    "security check",
    "ddos protection",
    "please verify",
    "unusual traffic",
)

# First match wins. Specific tokens before generic Cloudflare interstitials.
_KIND_MARKERS: tuple[tuple[ChallengeKind, tuple[str, ...]], ...] = (
    (
        ChallengeKind.CLOUDFLARE_TURNSTILE,
        (
            "cf-turnstile",
            "cf-chl-widget",
            "challenges.cloudflare.com/turnstile",
        ),
    ),
    (
        ChallengeKind.CLOUDFLARE_IUAM,
        (
            "cf-browser-verification",
            "jschl-answer",
            "jschl_vc",
            "cf_chl_jschl",
        ),
    ),
    (
        ChallengeKind.CLOUDFLARE_MANAGED,
        (
            "challenges.cloudflare.com",
            "challenge-platform",
            "__cf_chl",
            "cf-challenge",
            "just a moment",
            "checking your browser",
            "verifying you are human",
        ),
    ),
    (
        ChallengeKind.AKAMAI,
        (
            "sec-if-cpt-container",
            "behavioral-content",
            "ak-challenge",
        ),
    ),
    (
        ChallengeKind.PERIMETERX,
        ("px-captcha",),
    ),
)

# Bare vendor names only count on short bodies (product pages embed these).
_SHORT_BODY_MARKERS: tuple[tuple[ChallengeKind, tuple[str, ...]], ...] = (
    (ChallengeKind.DATADOME, ("datadome",)),
    (ChallengeKind.GENERIC_JS, ("location.reload(true)",)),
)


def _body_text(body: str | bytes | None) -> str:
    if body is None:
        return ""
    if isinstance(body, bytes):
        return body.decode(errors="replace")
    return body


def _header_value(headers: Mapping[Any, Any] | None, name: str) -> str:
    if not headers:
        return ""
    target = name.lower()
    items = headers.items() if hasattr(headers, "items") else []
    for key, value in items:
        if str(key).lower() == target:
            return str(value).strip()
    return ""


def _from_response(
    response: Any,
) -> tuple[int | None, Mapping[Any, Any] | None, str, int]:
    status = getattr(response, "status_code", None)
    if status is None:
        status = getattr(response, "status", None)
    if status is not None:
        status = int(status)

    headers = getattr(response, "headers", None)

    text = getattr(response, "text", None)
    raw = getattr(response, "content", None)
    if raw is None:
        raw = getattr(response, "body", None)
    if text is None:
        text = _body_text(raw)
    elif not isinstance(text, str):
        text = _body_text(text)

    if isinstance(raw, (bytes, bytearray)):
        size = len(raw)
    else:
        size = len(text.encode(errors="replace"))
    return status, headers, text, size


def _first_marker(body_lower: str, markers: tuple[str, ...]) -> str | None:
    for marker in markers:
        if marker in body_lower:
            return marker
    return None


def _header_kind(
    headers: Mapping[Any, Any] | None,
    body_lower: str,
    short_body: bool,
    status: int | None,
) -> ChallengeKind | None:
    mitigated = _header_value(headers, "cf-mitigated").lower()
    if mitigated == "challenge":
        if "turnstile" in body_lower:
            return ChallengeKind.CLOUDFLARE_TURNSTILE
        return ChallengeKind.CLOUDFLARE_MANAGED

    datadome = _header_value(headers, "x-datadome") or _header_value(headers, "x-dd-b")
    if datadome and (short_body or (status is not None and status in BLOCK_CODES)):
        return ChallengeKind.DATADOME

    return None


def detect(
    response: Any | None = None,
    *,
    status: int | None = None,
    headers: Mapping[Any, Any] | None = None,
    body: str | bytes | None = None,
) -> Detection:
    """
    Classify a response as clean, blocked, or a specific challenge kind.

    Pass either a response object or explicit ``status`` / ``headers`` / ``body``.
    Response objects may use Scrapy (``status``, ``body``) or requests-style
    (``status_code``, ``content`` / ``text``) attributes.
    """
    if response is not None:
        resp_status, resp_headers, text, size = _from_response(response)
        if status is None:
            status = resp_status
        if headers is None:
            headers = resp_headers
        if body is not None:
            text = _body_text(body)
            size = (
                len(body)
                if isinstance(body, (bytes, bytearray))
                else len(text.encode(errors="replace"))
            )
    else:
        text = _body_text(body)
        size = (
            len(body)
            if isinstance(body, (bytes, bytearray))
            else len(text.encode(errors="replace"))
        )

    short_body = size < SHORT_BODY
    body_lower = text.lower()

    for kind, markers in _KIND_MARKERS:
        if _first_marker(body_lower, markers) is not None:
            return Detection(kind=kind)

    if short_body:
        for kind, markers in _SHORT_BODY_MARKERS:
            if _first_marker(body_lower, markers) is not None:
                return Detection(kind=kind)

    header_kind = _header_kind(headers, body_lower, short_body, status)
    if header_kind is not None:
        return Detection(kind=header_kind)

    if status in BLOCK_CODES:
        return Detection(kind=ChallengeKind.BLOCKED)

    if short_body:
        for keyword in BLOCK_KEYWORDS:
            if keyword in body_lower:
                return Detection(kind=ChallengeKind.BLOCKED)

    return Detection(kind=ChallengeKind.NONE)


def is_js_challenge(body: str | bytes) -> bool:
    """True if *body* looks like a JS-only anti-bot challenge page."""
    kind = detect(body=body).kind
    return kind not in {ChallengeKind.NONE, ChallengeKind.BLOCKED}


def is_blocked(
    response: Any | None = None,
    *,
    status: int | None = None,
    body: str | bytes | None = None,
) -> bool:
    """True if status is a block code or the body matches a block keyword."""
    if response is not None:
        if status is None:
            status = getattr(response, "status_code", None)
            if status is None:
                status = getattr(response, "status", None)
        if body is None:
            body = getattr(response, "text", None)
            if body is None:
                body = getattr(response, "content", None) or getattr(
                    response, "body", None
                )
    if status in BLOCK_CODES:
        return True
    lowered = _body_text(body).lower()
    return any(kw in lowered for kw in BLOCK_KEYWORDS)


def is_session_ban(
    response: Any | None = None,
    *,
    status: int | None = None,
    body: str | bytes | None = None,
) -> bool:
    """
    True when the HTTP session should be recycled (ban / challenge stub).

    Block status codes always count. Keyword and JS-challenge heuristics apply
    only to short pages — large documents may embed anti-bot scripts.
    """
    raw: bytes | bytearray | str | None = body
    if response is not None:
        if status is None:
            status = getattr(response, "status_code", None)
            if status is None:
                status = getattr(response, "status", None)
        raw = getattr(response, "content", None)
        if raw is None:
            raw = getattr(response, "body", None)
        if body is None:
            body = getattr(response, "text", None)
            if body is None:
                body = raw

    if status in BLOCK_CODES:
        return True
    if isinstance(raw, (bytes, bytearray)):
        size = len(raw)
    elif isinstance(body, str):
        size = len(body.encode(errors="replace"))
    else:
        size = 0
    if size >= SHORT_BODY:
        return False
    return detect(response, status=status, body=body).kind is not ChallengeKind.NONE
