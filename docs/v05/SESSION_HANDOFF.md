# Handoff

**Branch:** `feature/v05-first-republic-playable`, complete on this computer and **not on GitHub**. The push was refused with 403: the connected account can read `tigressdev/vits-simulator` but not write to it. So there is no pull request either.

## To publish the branch

Sign in with an account that can write, or give this one write access. Then, from this folder:

```powershell
git push -u origin feature/v05-first-republic-playable
```

```powershell
gh pr create --draft --base main --head feature/v05-first-republic-playable --title "VITS V0.5: The First Republic, playable prototype" --body-file docs/v05/PULL_REQUEST.md
```

Do not merge before the points of canon are decided.

## State

- Done: everything in `PROGRESS.md`, including player agency (V0.5.1, `PLAYER_AGENCY.md` and `ACTION_COVERAGE.md`).
- Not done: push, pull request, Docker build, real iPhone, any deployment.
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
