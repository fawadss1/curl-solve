from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Mapping


class ChallengeKind(StrEnum):
    """Classified anti-bot challenge (or a clean page)."""

    NONE = "none"
    CLOUDFLARE_IUAM = "cloudflare_iuam"
    CLOUDFLARE_MANAGED = "cloudflare_managed"
    CLOUDFLARE_TURNSTILE = "cloudflare_turnstile"
    AKAMAI = "akamai"
    DATADOME = "datadome"
    PERIMETERX = "perimeterx"
    GENERIC_JS = "generic_js"
    BLOCKED = "blocked"


BROWSER_ONLY_KINDS: frozenset[ChallengeKind] = frozenset(
    {
        ChallengeKind.CLOUDFLARE_MANAGED,
        ChallengeKind.CLOUDFLARE_TURNSTILE,
        ChallengeKind.AKAMAI,
        ChallengeKind.DATADOME,
        ChallengeKind.PERIMETERX,
        ChallengeKind.GENERIC_JS,
    }
)

SOLVABLE_KINDS: frozenset[ChallengeKind] = frozenset(
    {
        ChallengeKind.CLOUDFLARE_IUAM,
    }
)


@dataclass(frozen=True)
class Detection:
    """Result of classifying a response as clean, blocked, or challenged."""

    kind: ChallengeKind


@dataclass(frozen=True)
class SolveOutcome:
    """Return value from :meth:`ChallengeSolver.solve`."""

    success: bool
    cookies: Mapping[str, str] | None = None
    reason: str = ""
    retry: bool = True

    @classmethod
    def ok(
        cls,
        cookies: Mapping[str, str] | None = None,
        *,
        reason: str = "",
        retry: bool = True,
    ) -> SolveOutcome:
        return cls(success=True, cookies=cookies, reason=reason, retry=retry)

    @classmethod
    def failed(cls, reason: str = "", *, retry: bool = False) -> SolveOutcome:
        return cls(success=False, reason=reason, retry=retry)
