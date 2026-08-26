# Changelog

All notable changes to this project will be documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

### Added

* **`persist_cookies`**
  Session and per-request flag (default `True` = send the jar again). When
  `False`, the jar is cleared before the request so old cookies are not
  sent; this response's `Set-Cookie` still lands on `session.cookies`.
  Solver cookies are not merged. A per-request `False` on a persisting
  session restores the previous jar afterward.

---

## [0.1.0] - 2026-08-26

Initial release: challenge-aware HTTP sessions on `curl_cffi`.

### Added

* **`ChallengeSession`**
  Impersonated TLS session (`curl_cffi>=0.16.1`) with cookie jar, HTTP/2
  (optional HTTP/3), proxy, DNS overrides (`CURLOPT_RESOLVE`), and
  detect → solver → retry. Methods: `get`, `post`, `put`, `patch`,
  `delete`, `head`, `options`, `request`.

* **Challenge detection**
  `detect()` classifies responses as `none`, `cloudflare_iuam`,
  `cloudflare_managed`, `cloudflare_turnstile`, `akamai`, `datadome`,
  `perimeterx`, `generic_js`, or `blocked`. Helpers: `is_js_challenge`,
  `is_blocked`, `is_session_ban`. `BROWSER_ONLY_KINDS` / `SOLVABLE_KINDS`
  mark which kinds belong in a browser vs a future plugin.

* **Pluggable solvers**
  `ChallengeSolver` protocol and `SolveOutcome`. Phase 1 ships no built-in
  JS solvers. Turnstile / managed Cloudflare stay on a real browser.

* **Layout**
  `utils/detection`, `utils/network`, `utils/core` (same idea as
  scrapy-stealth). Public API: `from curl_solve import ChallengeSession`.

[Unreleased]: https://github.com/fawadss1/curl-solve/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/fawadss1/curl-solve/releases/tag/v0.1.0
