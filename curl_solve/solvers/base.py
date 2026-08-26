from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any

from ..types import Detection, SolveOutcome

if TYPE_CHECKING:
    from ..session import ChallengeSession


class ChallengeSolver(ABC):
    """
    Plugin that may clear a classified challenge and supply cookies.

    Use ``client.http`` for extra HTTP calls so they skip the solve loop.
    """

    name: str = "solver"

    @abstractmethod
    def can_handle(self, response: Any, detection: Detection) -> bool:
        """Return True if this solver should attempt *detection*."""

    @abstractmethod
    def solve(
        self,
        client: ChallengeSession,
        response: Any,
        detection: Detection,
    ) -> SolveOutcome:
        """
        Attempt to clear the challenge.

        On success, return cookies to merge into the session cookie jar.
        The session then retries the original request when ``retry`` is True.
        """
