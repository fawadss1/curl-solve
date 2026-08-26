from curl_solve import ChallengeKind, ChallengeSolver, SolveOutcome, builtin_solvers
from curl_solve.types import Detection


class TestBuiltinSolvers:
    def test_phase1_has_no_builtin_solvers(self):
        assert builtin_solvers() == []


class TestSolveOutcome:
    def test_ok_defaults(self):
        outcome = SolveOutcome.ok(cookies={"a": "b"})
        assert outcome.success is True
        assert outcome.retry is True
        assert outcome.cookies == {"a": "b"}

    def test_failed_defaults(self):
        outcome = SolveOutcome.failed("nope")
        assert outcome.success is False
        assert outcome.retry is False
        assert outcome.reason == "nope"


class TestSolverProtocol:
    def test_subclass_must_implement(self):
        class Incomplete(ChallengeSolver):
            pass

        try:
            Incomplete()  # type: ignore[abstract]
        except TypeError:
            return
        raise AssertionError("ChallengeSolver should stay abstract")

    def test_can_handle_uses_detection(self):
        class KindSolver(ChallengeSolver):
            name = "kind"

            def can_handle(self, response, detection):
                return detection.kind in (ChallengeKind.CLOUDFLARE_IUAM,)

            def solve(self, client, response, detection):
                return SolveOutcome.ok()

        solver = KindSolver()
        assert solver.can_handle(None, Detection(kind=ChallengeKind.CLOUDFLARE_IUAM))
        assert not solver.can_handle(
            None, Detection(kind=ChallengeKind.CLOUDFLARE_TURNSTILE)
        )
