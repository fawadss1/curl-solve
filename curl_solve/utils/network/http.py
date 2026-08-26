from __future__ import annotations

from typing import Any

from ...exceptions import DependencyError

try:
    from curl_cffi import CurlHttpVersion
except ImportError as exc:
    DependencyError.check("curl_cffi", exc)

_HTTP_VERSIONS: dict[Any, Any] = {
    "v1": CurlHttpVersion.V1_1,
    "v1.1": CurlHttpVersion.V1_1,
    "http1": CurlHttpVersion.V1_1,
    "http/1.1": CurlHttpVersion.V1_1,
    1: CurlHttpVersion.V1_1,
    "v2": CurlHttpVersion.V2_0,
    "v2.0": CurlHttpVersion.V2_0,
    "http2": CurlHttpVersion.V2_0,
    2: CurlHttpVersion.V2_0,
    "v3": CurlHttpVersion.V3,
    "v3.0": CurlHttpVersion.V3,
    "http3": CurlHttpVersion.V3,
    3: CurlHttpVersion.V3,
}


def default_http_version(*, http2: bool, http3: bool) -> Any:
    if http3:
        return CurlHttpVersion.V3
    if http2:
        return CurlHttpVersion.V2_0
    return CurlHttpVersion.V1_1


def resolve_http_version(value: Any) -> Any:
    if value is None:
        return None
    if value in _HTTP_VERSIONS:
        return _HTTP_VERSIONS[value]
    if isinstance(value, str) and value.lower() in _HTTP_VERSIONS:
        return _HTTP_VERSIONS[value.lower()]
    return value
