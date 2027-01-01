# Render

The alternative. `render.yaml` describes everything; nothing is created until the owner applies it. Prices were found in public sources on 1 January 2027; confirm them at render.com/pricing.

## Steps

1. Dashboard → **New → Blueprint**, choose the repository and the branch. Render reads `render.yaml` and shows one web service and one disk of 1 GB.
2. It asks for `GAME_KEY` (marked `sync: false`, so it is never in the file). Use at least 12 characters: `python -c "import secrets; print(secrets.token_urlsafe(24))"`.
3. Apply. Automatic deployment is off: use **Manual Deploy** for each new version.
4. Open `/health`, then the game, begin a life, restart the service and check that the life is still there.

Without the blueprint: **New → Web Service**, runtime Docker, health check path `/health`, a disk mounted at `/var/data`, and the variables `GAME_KEY`, `SAVE_DIR=/var/data`, `AUTHOR_LAB`.

## What it needs

| | |
|---|---|
| Instance | The smallest paid one (0.5 processor, 512 MB; the old name `starter` is still accepted). The free one cannot have a disk |
| Cost | About 7 dollars a month, plus 0.25 per GB of disk |
| Memory | 75 MB at the highest on the development machine |
| Start | The image is small; the process itself answers in about a second |

## Backups, restart and limits

- Render takes a daily snapshot of the disk. The game's own **Backup** button and `python -m product.persistence backup FILE` work the same way as on Railway.
- A service with a disk cannot be deployed without a pause: expect some seconds.
- One instance only. Files outside `/var/data` disappear at each deployment.
- The simulation's own `data/` folder is inside the image, at `/app/data`. The volume is mounted elsewhere and can never cover it.

## Railway or Render

Railway first: it charges for what is used, and a game for one household uses little. Choose Render for a fixed price and a blueprint that creates the disk by itself.
