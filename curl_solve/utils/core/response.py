from __future__ import annotations

from typing import Any

from ...types import Detection


class SolvedResponse:
    """curl_cffi response plus ``challenge`` classification."""

    def __init__(self, response: Any, detection: Detection) -> None:
        self.raw = response
        self.challenge = detection

    def __getattr__(self, name: str) -> Any:
        return getattr(self.raw, name)

    def __repr__(self) -> str:
        status = getattr(self.raw, "status_code", "?")
        return f"SolvedResponse(status={status!r}, kind={self.challenge.kind})"
