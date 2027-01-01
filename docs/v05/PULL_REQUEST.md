Adds the first playable edition of VITS: an English, mobile-first web game over the existing Python engine. The engine, its data and its historical reports are unchanged.

**For the player.** Thirty people, five houses, three ways to live a week, saved at every step. Each order ends in a visible answer. People know only what their character knows. The Family Story Bible is in the game: epithets, dossiers, mottos, open questions, the archive and a live ballot in the Author Lab.

**Player agency (V0.5.1).** Every profile has an “Interact” button. Requests in 13 categories with a reason for each closed one, ways to meet strangers, a city page and a queue. The other person always decides. In a measured sample the player can now act towards every stranger, against 1% before.

**For the research.** Two switchable political models, both off by default. Four industrial scenarios, a lease study with four signatures, 39 one-week runs on three paired seeds.

**For hosting.** Files for Railway and Render, prepared and not deployed.

## Checked

- Engine regression: 712 passed, 1 skipped, the same as before the work
- Product: 118 passed. Browser, at 375, 390 and 1280 points: 12 passed
- Saving and continuing gives an identical future on three seeds

## Not checked

- Docker build, `gunicorn`, Safari, a real iPhone, `tests/golden.py`

## The author decides

Six points of canon, in `reports/v05/VITS_V05_AUTHORIAL_REVIEW.html`. Please do not merge before that.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
