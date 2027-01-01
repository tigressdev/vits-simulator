# Railway

Recommended for the first deployment. Nothing in this repository deploys by itself: each step below is taken by the owner. Prices and rules were read in Railway's documentation on 1 January 2027; check them before paying.

> **`railway.toml` has expired.** Railway ended that format for new services and set 1 January 2027 as the last day for existing ones. `.railway/railway.ts` is the current format. `railway.toml` stays in the repository as a list of the same settings. The dashboard steps below need neither file.

## From the dashboard

1. Create a project, **Deploy from GitHub repo**, choose the repository and the branch. Railway finds the `Dockerfile`.
2. Before the first start, open **Variables**:

   | Name | Value |
   |---|---|
   | `GAME_KEY` | At least 12 characters. Create it with the command below and seal it |
   | `SAVE_DIR` | `/var/data` |
   | `AUTHOR_LAB` | `on`, or `off` to close the Lab for everybody |

   ```
   python -c "import secrets; print(secrets.token_urlsafe(24))"
   ```

   `PORT` comes from Railway.
3. Attach a **volume** at `/var/data`, 1 GB. Without it every deployment erases the saved games.
4. Settings: health check `/health`, timeout 60 seconds, **one** replica, restart on failure. Leave automatic deployments off until you trust the branch.
5. **Networking → Generate domain**. Open `https://…/health`: it must say `{"status":"ok"…}`. `"no key"` means that `GAME_KEY` is missing or short.
6. Open the game on the phone, enter the key, begin a life, restart the service and check that the life is still there.

## From the file

With Railway's own tools installed: `railway config plan` shows what would be created, `railway config apply` creates it. This file was written from the documentation and has not been applied. Check the region first.

## What it needs

| | Measured or documented |
|---|---|
| Memory | 75 MB at the highest, on the development machine (`deployment/measure.py`). Plan for 256 MB |
| Processor | Almost nothing at rest; about 0.14 s for each step of 30 simulated minutes |
| Disk | About 0.5 MB for each game, plus three daily copies |
| Cost | Hobby plan: 5 dollars a month, with 5 dollars of use included. Memory 10 dollars per GB a month, processor 20 per vCPU, volume 0.15 per GB. At 150 MB and little processor use, this game should stay inside what is included. That is an estimate, not a quotation |

## Backups and restart

- Turn on the daily volume backup in the volume's settings (kept for six days).
- From the game: **Saved games → Backup** downloads one life. **Restore** brings it back.
- From a console in the container: `python -m product.persistence backup /var/data/copy.sqlite3`, and `python -m product.persistence check` reads every game and verifies it.
- A service with a volume stops for a few seconds on each deployment. The page says there is no connection and loses nothing: each step is saved before it is answered.

## Limits

One replica only: a Railway volume belongs to one service, and the worlds live in the memory of one process. The container runs as root because Railway mounts volumes as root.
