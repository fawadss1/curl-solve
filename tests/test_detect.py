from __future__ import annotations

from types import SimpleNamespace

from curl_solve import (
    ChallengeKind,
    detect,
    is_blocked,
    is_js_challenge,
    is_session_ban,
)


def _resp(status: int, body: str, headers: dict | None = None):
    return SimpleNamespace(
        status_code=status,
        text=body,
        content=body.encode(),
        headers=headers or {},
    )


class TestDetectKinds:
    def test_clean_page(self):
        result = detect(status=200, body="<h1>Product List</h1>")
        assert result.kind is ChallengeKind.NONE

    def test_turnstile(self):
        result = detect(status=403, body="<div class='cf-turnstile'></div>")
        assert result.kind is ChallengeKind.CLOUDFLARE_TURNSTILE

    def test_iuam_legacy(self):
        result = detect(status=503, body="<input name='jschl-answer'>")
        assert result.kind is ChallengeKind.CLOUDFLARE_IUAM

    def test_cf_browser_verification(self):
        result = detect(body="<div id='cf-browser-verification'></div>")
        assert result.kind is ChallengeKind.CLOUDFLARE_IUAM

    def test_just_a_moment(self):
        result = detect(status=403, body="<html>just a moment</html>")
        assert result.kind is ChallengeKind.CLOUDFLARE_MANAGED

    def test_cf_chl(self):
        result = detect(body="window.__cf_chl = {}")
        assert result.kind is ChallengeKind.CLOUDFLARE_MANAGED

    def test_akamai(self):
        result = detect(body="<div class='sec-if-cpt-container'></div>")
        assert result.kind is ChallengeKind.AKAMAI

    def test_perimeterx(self):
        result = detect(body="<div id='px-captcha'></div>")
        assert result.kind is ChallengeKind.PERIMETERX

    def test_datadome_short_body(self):
        result = detect(status=200, body="<html>datadome</html>")
        assert result.kind is ChallengeKind.DATADOME

    def test_datadome_large_product_page_ignored(self):
        body = "product " * 500 + "datadome"
        result = detect(status=200, body=body)
        assert result.kind is ChallengeKind.NONE

    def test_block_status(self):
        result = detect(status=403, body="ok")
        assert result.kind is ChallengeKind.BLOCKED

    def test_block_keyword_short_body(self):
        result = detect(status=200, body="Access Denied")
        assert result.kind is ChallengeKind.BLOCKED

    def test_cf_mitigated_header(self):
        result = detect(
            status=403,
            headers={"cf-mitigated": "challenge"},
            body="<html></html>",
        )
        assert result.kind is ChallengeKind.CLOUDFLARE_MANAGED

    def test_cf_mitigated_plus_turnstile_body(self):
        result = detect(
            status=403,
            headers={"CF-Mitigated": "challenge"},
            body="please complete turnstile",
        )
        assert result.kind is ChallengeKind.CLOUDFLARE_TURNSTILE

    def test_response_object(self):
        result = detect(_resp(503, "checking your browser"))
        assert result.kind is ChallengeKind.CLOUDFLARE_MANAGED

    def test_scrapy_style_response(self):
        resp = SimpleNamespace(status=403, body=b"just a moment", headers={})
        result = detect(resp)
        assert result.kind is ChallengeKind.CLOUDFLARE_MANAGED


class TestHelpers:
    def test_is_js_challenge_true(self):
        assert is_js_challenge("<html>just a moment</html>") is True

    def test_is_js_challenge_false_for_block_keyword(self):
        assert is_js_challenge("Access Denied") is False

    def test_is_blocked_status(self):
        assert is_blocked(status=429, body="x") is True

    def test_is_blocked_keyword_any_size(self):
        body = "product " * 500 + "captcha"
        assert is_blocked(status=200, body=body) is True

    def test_is_blocked_clean(self):
        assert is_blocked(status=200, body="<h1>Hello</h1>") is False

    def test_is_session_ban_block_status(self):
        assert is_session_ban(_resp(403, "x")) is True

    def test_is_session_ban_large_200_not_ban(self):
        body = "x" * 3000 + "datadome"
        assert is_session_ban(_resp(200, body)) is False

    def test_is_session_ban_short_challenge(self):
        assert is_session_ban(_resp(200, "<html>just a moment</html>")) is True
