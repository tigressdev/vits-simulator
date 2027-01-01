# Known limitations

## Not verified

- The container image was never built: the Docker service was not running. A test plays the game from exactly the files the image receives, on a bare Python. `gunicorn` itself was not started, because it does not run on Windows.
- No deployment was made. `.railway/railway.ts` was written from the documentation and never applied.
- Telephones were emulated in Edge at 375 and 390 points. No real iPhone, no Safari, no screen reader.
- `tests/golden.py` was not run on this branch: it uses four processes while another study was running. The engine's files are identical to `main`.

## The game

- Ordinary meetings repeat their sentences after a few days. The 48 authored situations belong to the first week, so later weeks are quieter.
- A request may wait: for the end of a shift, for a free moment of the other person (45 minutes at most), for somebody to answer the telephone.
- Twelve people have no telephone. They are reached at home, at work or at events.
- Not offered as requests yet: letters, friendly text messages, groups of more than two, asking somebody to leave.
- Ordinary requests (interests, ambitions, advice) are carried by the same conversation of the engine. They differ in what is learned and in small documented changes, not in the rules of acceptance.
- The engine's own replay of commands does not know these requests. Saved games do: they hold the whole world and the queue.
- The summary lists what happened near a person's open question. It does not interpret.
- There are no births, deaths or new arrivals.
- Changing the person accompanied shows their biography and secrets at once. That is a choice of the player, not a discovery in the story.
- The Author Lab shows a few composite reasons without naming their parts.

## The simulation

- Three seeds in each condition show what can happen, never how often.
- The political economy is an illustration. `POLITICAL_MODEL_REVIEW.md` lists its built-in assumptions.
- The random "player" of the hybrid experiments answers by chance and does not resemble a person.
- The auction option only opens an invitation. In two of three seeds it changed nothing.

## The service

- One household, one key, one process. Two people playing the same life see each other's changes as conflicts.
- Old snapshots open only while the engine's content is compatible. Keep the version that wrote them.
- The container runs as root, because hosting volumes are mounted as root.
- The harbour picture has 608 KB and is the heaviest download.
