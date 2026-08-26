# curl-solve — agent guide

Standalone challenge-aware HTTP sessions on `curl_cffi`. Python 3.11+.

Later integration target: scrapy-stealth middle tier
`turbo → curl-solve → browser`. This repo stays Scrapy-free.

## Layout

- `curl_solve/session.py` — `ChallengeSession` (curl_cffi wrapper, retry loop)
- `curl_solve/solvers/` — `ChallengeSolver` protocol / plugins
- `curl_solve/utils/detection/` — challenge classification (`detect`, `is_js_challenge`)
- `curl_solve/utils/network/` — DNS overrides and HTTP version helpers
- `curl_solve/utils/core/` — metadata, logging, `SolvedResponse`
- `tests/` — pytest suite

## Local checks

```bash
pip install -e ".[dev]"
python scripts/check.py
```

Individual: `python scripts/check.py ruff|format|mypy|pytest`

## Conventions

- Main API: `from curl_solve import ChallengeSession`
- Detection must stay usable without a live session (scrapy-stealth will import it)
- Do not add cloudscraper
- Do not treat Turnstile / managed CF / Akamai / DataDome / PerimeterX as solved here
- Do not promise a full Cloudflare bypass in docs
- Solvers use `client.http` for extra requests so they skip the solve loop
