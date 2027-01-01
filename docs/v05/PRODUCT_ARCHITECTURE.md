# Product architecture

```
phone ── HTTPS ── product/api/server.py        routes, session, limits, conflicts
                    │
                    ├─ product/api/game.py     commands, consequences, week
                    ├─ product/api/views.py    what the accompanied person may know
                    ├─ product/api/author.py   the Author Lab: everything
                    ├─ product/agency/         what the player asks for, and the queue
                    ├─ product/localisation/   English, built from structured facts
                    ├─ product/civic/          optional political economy
                    ├─ product/persistence/    SQLite: slots, revisions, daily copies
                    └─ vits/ + data/           the research engine, unchanged
```

| Folder | Holds |
|---|---|
| `product/frontend` | Plain ES modules, one stylesheet, no build step, no dependency |
| `product/api` | HTTP and the projections of the world |
| `product/agency` | Requests of the player, first contact, the queue, the city (`PLAYER_AGENCY.md`) |
| `product/localisation` | Names, cards, dossiers, scenes, sentences |
| `product/heredity` | Inheritance of appearance and the portrait generator |
| `product/archive` | Volumes II and III of the Family Story Bible, as data |
| `product/assets` | Portraits, harbour, fonts and their licences |
| `product/civic` | The optional political economy |
| `product/persistence` | Saved games and the backup command |
| `product/research` | EXP-P01 to EXP-P11 |
| `product/tests` | Product and browser tests |
| `deployment` | Start command and measuring script |

## Rules that hold everywhere

1. **The server calculates, the page draws.** No rule, score or chance is computed in JavaScript. Even the ballot sliders of the Author Lab ask the server.
2. **Nobody else's inner life leaves the server in normal play.** The filter is in `views.py`, not in the page. Author pages are separate routes and can be closed with `AUTHOR_LAB=off`.
3. **One command, one transaction.** A command names the revision it starts from. The world changes in memory, is saved, and only then answered. If anything fails, the world in memory is dropped and the last saved one is read again.
4. **Time never runs alone.** Playing is a sequence of bounded steps, one request every 3.6 seconds, stopped by a decision, a hidden tab or the end of the week. Nothing happens while the player is away.
5. **Reading never changes the world.** A test compares digests before and after every page.

## Contract

All answers are JSON; every error is `{"error": "a sentence for the player"}`. State-changing requests need a session, `application/json`, the same origin and the current `rev`.

| Method and path | Purpose |
|---|---|
| `GET /health` | For the hosting service |
| `GET POST DELETE /api/session` | State, enter with the key, leave |
| `GET /api/catalogue`, `GET /api/archive` | Characters and houses; the Bible's archive |
| `GET POST /api/saves` | Five places; begin a life |
| `GET DELETE /api/saves/N` | Life screen; delete |
| `POST /api/saves/N/commands` | `advance`, `intend`, `act`, `carry`, `cancel`, `reorder`, `answer`, `autonomy`, `switch`, `stop`, `onward` |
| `GET /api/saves/N/{people,houses,relationships,gazette,republic,memories,summary}` | Screens |
| `GET /api/saves/N/interact/ID`, `GET /api/saves/N/city` | Everything that can be asked of one person, with its state; places and events |
| `GET /api/saves/N/days`, `POST …/rewind` | Three rolling daily copies |
| `GET …/export`, `POST …/restore` | Backup file |
| `GET /api/author/N/{overview,person,pair,ballot,export}` | Author Lab |

`409` carries the revision now in force, and the page reloads it. A native application can use this contract as it is.

## Saved games

One SQLite file, WAL, full synchronisation. A save holds the engine's complete snapshot (random streams, agenda, pending decision, relationships, memories, politics), a SHA-256 checksum, a schema number and the game's own notes. Revisions never repeat, even after deleting a game. Imported files are treated as hostile: size limits, checksum, structural validation and the engine's own accounting check.

## Security

Access key from `GAME_KEY` (at least 12 characters; without it the game stays closed). Signed cookie, `HttpOnly`, `SameSite=Strict`, `Secure` behind HTTPS, 14 days. Eight wrong keys in ten minutes block that address. Strict content policy without inline scripts. Files are read into memory at start, so no address reaches the disk. There is no route for experiments, debugging or files.

## From one player to many

Move to user accounts and PostgreSQL when more than one household plays:

1. Table `player(id, email, created)`; `save` gains `player_id` and its key becomes `(player_id, slot)`.
2. Replace `Store` by a class with the same ten methods. Nothing else touches the database. `begin immediate` becomes `select … for update`.
3. Exchange the key for an identity provider; keep the cookie.
4. Replace the single lock of `Desk` by one lock per save, then run several workers. Worlds are already rebuilt from disk whenever the revision differs.
5. Import each old game with the existing export file.
