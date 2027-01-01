# V0.5 progress

| Stage | State |
|---|---|
| Audit, baseline and branch | done |
| Canon, localisation, visual heredity | done |
| Family Story Bible: dossiers, mottos, archive, live ballot | done |
| Political economy, two models | done |
| Persistent API | done |
| Mobile and desktop interface | done |
| Product, regression and browser tests | done, see below |
| Deployment files | done; image not built (no Docker daemon here) |
| Experiments EXP-P01 to P11 | done |
| Reports in Portuguese | done |
| Push and pull request | refused by GitHub (403): the connected account has read access only. See `SESSION_HANDOFF.md` |
| Package | `VITS_V05_PLAYABLE_COMPLETE.zip`, made from the committed files |

## Evidence

| What | Command | Result |
|---|---|---|
| Engine regression before the product existed | `python -m pytest -n 2 -m "not e2e"` | 712 passed, 1 skipped, 22 min 27 s |
| Engine regression on the final tree | same command | 712 passed, 1 skipped, 14 min 35 s |
| Product tests without a browser | `python -m pytest product/tests -m "not e2e"`, run in two halves | 85 passed |
| The game in Edge at 375, 390 and 1280 points | `python -m pytest product/tests/test_browser.py` | 8 passed |
| Files received by the container | `product/tests/test_image.py`, part of the 85 | 2 passed |
| One-week experiments | `python -m product.research.playable` | 39 runs, no accounting problem |
| `tests/golden.py` | | not run: it needs four processes |
| Docker build, `gunicorn`, real iPhone | | not run |
