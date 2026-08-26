from __future__ import annotations

from ..types import SolveOutcome
from .base import ChallengeSolver


def builtin_solvers() -> list[ChallengeSolver]:
    """Default solver plugins. Phase 1 ships none — detection + hook only."""
    return []


__all__ = [
    "ChallengeSolver",
    "SolveOutcome",
    "builtin_solvers",
]
