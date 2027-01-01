# Handoff

**Branch:** `feature/v05-first-republic-playable`, on GitHub since 2027-01-01. Its pull request to `main` is a draft, with the text of `PULL_REQUEST.md`.

Do not merge before the points of canon are decided.

## State

- Done: everything in `PROGRESS.md`, including player agency (V0.5.1, `PLAYER_AGENCY.md` and `ACTION_COVERAGE.md`).
- Not done: merge, Docker build, real iPhone, any deployment.
- Known issues: `KNOWN_LIMITATIONS.md`. What comes next: `NEXT_STEPS.md`.

## To resume

```powershell
.venv\Scripts\python.exe -m product
```

```powershell
.venv\Scripts\python.exe -m pytest product/tests -m "not e2e"
```

```powershell
.venv\Scripts\python.exe -m product.research.reports
```
