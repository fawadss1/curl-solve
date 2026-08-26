"""
curl-solve: challenge-aware HTTP sessions on curl_cffi.

    from curl_solve import ChallengeSession

    session = ChallengeSession(impersonate="chrome")
    response = session.get("https://example.com")
"""

from .exceptions import (
    ChallengeUnsolved,
    CurlSolveConnectionError,
    CurlSolveError,
    CurlSolveTimeoutError,
    DependencyError,
)
from .session import BrowserTypeLiteral, ChallengeSession
from .solvers import ChallengeSolver, builtin_solvers
from .types import (
    BROWSER_ONLY_KINDS,
    SOLVABLE_KINDS,
    ChallengeKind,
    Detection,
    SolveOutcome,
)
from .utils.core.meta_info import _pkg_meta
from .utils.core.response import SolvedResponse
from .utils.detection.antibot import detect, is_blocked, is_js_challenge, is_session_ban

__version__: str = _pkg_meta.version
__author__: str = _pkg_meta.author
__license__: str = _pkg_meta.license

__all__ = [
    "ChallengeSession",
    "BrowserTypeLiteral",
    "SolvedResponse",
    "ChallengeSolver",
    "ChallengeKind",
    "Detection",
    "SolveOutcome",
    "BROWSER_ONLY_KINDS",
    "SOLVABLE_KINDS",
    "builtin_solvers",
    "detect",
    "is_blocked",
    "is_js_challenge",
    "is_session_ban",
    "CurlSolveError",
    "ChallengeUnsolved",
    "CurlSolveTimeoutError",
    "CurlSolveConnectionError",
    "DependencyError",
    "__version__",
    "__author__",
    "__license__",
]
