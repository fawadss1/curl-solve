from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from curl_solve import (
    ChallengeKind,
    ChallengeSession,
    ChallengeSolver,
    ChallengeUnsolved,
    SolveOutcome,
)


class FakeResponse:
    def __init__(self, status_code: int, text: str, url: str = "https://example.com"):
        self.status_code = status_code
        self.text = text
        self.content = text.encode()
        self.headers = {}
        self.cookies = {}
        self.url = url


class RecordingJar(dict):
    def set(self, name: str, value: str) -> None:
        self[name] = value

    def clear(self, *args: object, **kwargs: object) -> None:
        dict.clear(self)


class CookieSolver(ChallengeSolver):
    name = "cookie"

    def can_handle(self, response, detection):
        return detection.kind is ChallengeKind.CLOUDFLARE_IUAM

    def solve(self, client, response, detection):
        return SolveOutcome.ok(cookies={"cf_clearance": "abc"})


@pytest.fixture
def inner():
    session = MagicMock()
    session.cookies = RecordingJar()
    session.headers = {}
    return session


@pytest.fixture
def session(inner):
    with patch("curl_solve.session.Session", return_value=inner):
        yield ChallengeSession(solvers=[CookieSolver()])


class TestChallengeSession:
    def test_clean_get(self, session, inner):
        inner.request.return_value = FakeResponse(200, "<h1>ok</h1>")
        resp = session.get("https://example.com")
        assert resp.status_code == 200
        assert resp.challenge.kind is ChallengeKind.NONE
        inner.request.assert_called_once()

    def test_solver_retries_and_clears(self, session, inner):
        inner.request.side_effect = [
            FakeResponse(503, "<input name='jschl-answer'>"),
            FakeResponse(200, "welcome"),
        ]
        resp = session.get("https://example.com/shop")
        assert resp.status_code == 200
        assert resp.challenge.kind is ChallengeKind.NONE
        assert session.cookies["cf_clearance"] == "abc"
        assert inner.request.call_count == 2

    def test_turnstile_not_handled_by_iuam_solver(self, session, inner):
        inner.request.return_value = FakeResponse(403, "<div class='cf-turnstile'>")
        resp = session.get("https://example.com")
        assert resp.challenge.kind is ChallengeKind.CLOUDFLARE_TURNSTILE
        inner.request.assert_called_once()

    def test_raise_on_unsolved(self, inner):
        inner.request.return_value = FakeResponse(403, "<div class='cf-turnstile'>")
        with patch("curl_solve.session.Session", return_value=inner):
            client = ChallengeSession(raise_on_unsolved=True)
        with pytest.raises(ChallengeUnsolved):
            client.get("https://example.com")

    def test_solve_false_skips_loop(self, session, inner):
        inner.request.return_value = FakeResponse(503, "<input name='jschl-answer'>")
        resp = session.get("https://example.com", solve=False)
        assert resp.challenge.kind is ChallengeKind.CLOUDFLARE_IUAM
        inner.request.assert_called_once()

    def test_inspect(self, session):
        result = session.inspect(FakeResponse(403, "just a moment"))
        assert result.kind is ChallengeKind.CLOUDFLARE_MANAGED

    def test_context_manager_closes(self, inner):
        with patch("curl_solve.session.Session", return_value=inner):
            with ChallengeSession() as client:
                assert client.http is inner
        inner.close.assert_called_once()

    def test_failed_solver_does_not_retry(self, inner):
        class FailSolver(ChallengeSolver):
            name = "fail"

            def can_handle(self, response, detection):
                return True

            def solve(self, client, response, detection):
                return SolveOutcome.failed("nope")

        inner.request.return_value = FakeResponse(503, "<input name='jschl-answer'>")
        with patch("curl_solve.session.Session", return_value=inner):
            client = ChallengeSession(solvers=[FailSolver()])
        resp = client.get("https://example.com")
        assert resp.challenge.kind is ChallengeKind.CLOUDFLARE_IUAM
        inner.request.assert_called_once()

    def test_dns_overrides_passed_to_session(self, inner):
        with patch("curl_solve.session.Session", return_value=inner) as ctor:
            ChallengeSession(dns_overrides={"example.com": "203.0.113.10"})
        kwargs = ctor.call_args.kwargs
        assert "curl_options" in kwargs

    def test_impersonate_passed_to_session(self, inner):
        with patch("curl_solve.session.Session", return_value=inner) as ctor:
            client = ChallengeSession(impersonate="chrome150")
        assert client.impersonate == "chrome150"
        assert ctor.call_args.kwargs["impersonate"] == "chrome150"

    def test_invalid_dns_raises(self):
        with pytest.raises(ValueError):
            ChallengeSession(dns_overrides={"example.com": "nope"})

    def test_persist_cookies_default_keeps_jar(self, inner):
        with patch("curl_solve.session.Session", return_value=inner):
            client = ChallengeSession()
        assert client.persist_cookies is True

    def test_persist_cookies_false_keeps_this_request_cookies(self, inner):
        def request(*_a, **_k):
            inner.cookies["fresh"] = str(inner.request.call_count)
            return FakeResponse(200, "<h1>ok</h1>")

        inner.request.side_effect = request
        with patch("curl_solve.session.Session", return_value=inner):
            client = ChallengeSession(persist_cookies=False, solvers=[CookieSolver()])
        assert client.persist_cookies is False
        client.cookies["old"] = "1"
        client.get("https://example.com")
        assert "old" not in client.cookies
        assert client.cookies["fresh"] == "1"
        client.get("https://example.com")
        assert client.cookies["fresh"] == "2"
        assert "cf_clearance" not in client.cookies

    def test_per_request_persist_cookies_false(self, session, inner):
        def request(*_a, **_k):
            inner.cookies["fresh"] = "1"
            return FakeResponse(200, "<h1>ok</h1>")

        inner.request.side_effect = request
        session.cookies["keep"] = "yes"
        session.get("https://example.com", persist_cookies=False)
        assert session.cookies["keep"] == "yes"
        assert "fresh" not in session.cookies


class TestSolvedResponse:
    def test_delegates_attrs(self):
        from curl_solve.types import Detection
        from curl_solve.utils.core.response import SolvedResponse

        raw = SimpleNamespace(status_code=200, text="hi", extra="yes")
        wrapped = SolvedResponse(raw, Detection(kind=ChallengeKind.NONE))
        assert wrapped.status_code == 200
        assert wrapped.text == "hi"
        assert wrapped.extra == "yes"
        assert "NONE" in repr(wrapped) or "none" in repr(wrapped)
