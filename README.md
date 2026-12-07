# job-feed-starter (practice repo for a hiring task)

A small Python job feed. `jobfeed/feed.py` cleans `data/jobs.json` (325 fictional posts) into a fresher-only feed.
All tests pass now (the original three are unchanged). What broke and what changed: see `NOTES.md`.

**Live:** page: https://akhil-0911.github.io/job-feed-starter/ · API: not deployed (run locally, see below)

## Run it

```bash
python -m venv .venv && .venv/Scripts/activate      # Windows; on macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
pytest -q                                           # 15 tests

python -m jobfeed.server                            # API on http://127.0.0.1:8000
curl "http://127.0.0.1:8000/jobs?city=Pune&q=analyst"

python -m http.server 8080 --directory web          # page on http://127.0.0.1:8080
```

## What's here

| Path | What |
|---|---|
| `jobfeed/feed.py` | `load`, `normalize_city`, `min_years`, `is_fresher`, `dedupe`, `fresher_feed`, `search` |
| `jobfeed/server.py` | `GET /jobs?city=&q=&fresher=` → JSON list, newest first. Standard library only. |
| `web/` | Static mobile-first page (city filter + search). `feed.js` mirrors `feed.py`; `jobs.json` is a copy of `data/jobs.json`. |
| `tests/` | `test_feed.py` (original), `test_search.py` (search + HTTP), `test_web_parity.py` (JS output == Python output) |

## Deploy

- **Page:** deployed to GitHub Pages by `.github/workflows/pages.yml` on every push to `main`.
- **API:** any Python host. Start command `python -m jobfeed.server` with `HOST=0.0.0.0`; it reads `PORT` from the environment. No dependencies.
