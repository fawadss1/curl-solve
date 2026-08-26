from __future__ import annotations

from typing import Any, NoReturn, TypeVar

_T = TypeVar("_T", bound="CurlSolveError")


class CurlSolveError(Exception):
    """Base exception for curl-solve."""


class ChallengeUnsolved(CurlSolveError):
    """Raised when a challenge is detected and no solver cleared it."""

    def __init__(self, detection: Any, response: Any) -> None:
        kind = getattr(detection, "kind", None)
        super().__init__(f"Unsolved challenge: {kind}")
        self.detection = detection
        self.response = response


class CurlSolveTimeoutError(CurlSolveError, TimeoutError):
    """Raised when a curl_cffi request times out."""


class CurlSolveConnectionError(CurlSolveError, ConnectionError):
    """Raised when a curl_cffi request fails to connect (DNS, network, proxy)."""


class DependencyError(CurlSolveError, ImportError):
    """Raised when a compiled dependency fails to import."""

    _WINDOWS_HINT = (
        "On Windows this is almost always caused by a missing Visual C++ Runtime.\n"
        "Install BOTH redistributables below and restart your terminal:\n"
        "  x64 → https://aka.ms/vs/17/release/vc_redist.x64.exe\n"
        "  x86 → https://aka.ms/vs/17/release/vc_redist.x86.exe"
    )

    _LINUX_HINT = (
        "On Linux, ensure the required system libraries are installed.\n"
        "Try: sudo apt-get install libssl-dev libcurl4-openssl-dev  (Debian/Ubuntu)\n"
        "  or: sudo yum install openssl-devel libcurl-devel          (RHEL/CentOS)"
    )

    def __init__(self, package: str, cause: BaseException) -> None:
        import sys

        platform_hint = (
            self._WINDOWS_HINT if sys.platform == "win32" else self._LINUX_HINT
        )
        message = (
            f"\n\n[curl-solve] Failed to import '{package}' — a compiled dependency.\n"
            f"{platform_hint}\n"
            f"Original error: {cause}"
        )
        super().__init__(message)
        self.package = package
        self.cause = cause

    @classmethod
    def check(cls, package: str, exc: BaseException) -> None:
        """Re-raise *exc* as a :class:`DependencyError`."""
        raise cls(package, exc) from exc


def raise_solve(exc_type: type[_T], message: str) -> NoReturn:
    """Raise a curl-solve exception without chaining backend library tracebacks."""
    raise exc_type(message) from None
