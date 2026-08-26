"""Shared helpers for curl-solve.

Subpackages
-----------
core
    Package metadata, logging, response wrappers.
detection
    Anti-bot and JS-challenge heuristics.
network
    DNS overrides and HTTP version helpers.

Typical imports::

    from curl_solve.utils.detection.antibot import detect
    from curl_solve.utils.network.dns import validate_dns_overrides

Subpackages are also available lazily::

    from curl_solve.utils import detection
"""

from __future__ import annotations

import importlib
from typing import Any

_SUBPACKAGES = frozenset({"core", "detection", "network"})

_LAZY_EXPORTS: dict[str, tuple[str, str]] = {
    # Core
    "SolvedResponse": (".core.response", "SolvedResponse"),
    "get_logger": (".core.logger", "get_logger"),
    # Detection
    "detect": (".detection.antibot", "detect"),
    "is_blocked": (".detection.antibot", "is_blocked"),
    "is_js_challenge": (".detection.antibot", "is_js_challenge"),
    "is_session_ban": (".detection.antibot", "is_session_ban"),
    # Network
    "build_curl_resolve": (".network.dns", "build_curl_resolve"),
    "default_http_version": (".network.http", "default_http_version"),
    "default_port_for_url": (".network.dns", "default_port_for_url"),
    "resolve_http_version": (".network.http", "resolve_http_version"),
    "validate_dns_overrides": (".network.dns", "validate_dns_overrides"),
}

__all__ = sorted(_SUBPACKAGES | _LAZY_EXPORTS.keys())


def __getattr__(name: str) -> Any:
    if name in _SUBPACKAGES:
        return importlib.import_module(f"{__name__}.{name}")
    if name in _LAZY_EXPORTS:
        module_path, attr = _LAZY_EXPORTS[name]
        module = importlib.import_module(module_path, __name__)
        return getattr(module, attr)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__() -> list[str]:
    return sorted(set(globals()) | set(__all__))
