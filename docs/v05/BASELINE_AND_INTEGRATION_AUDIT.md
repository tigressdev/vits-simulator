# V0.5 baseline and integration audit

Branch `feature/v05-first-republic-playable`, created from **`origin/main` at `31daacc`**
("Merge pull request #4 … audit/v04-eva-storyline-reachability").

## 1. Which version is the baseline

| Candidate | Position | Decision |
|---|---|---|
| `main` | `31daacc`. Contains V0.3, V0.3.1, V0.4 relational freedom and the reachability audit (pull requests 1 to 4, all merged). | **Baseline** |
| `develop` | 73 commits behind `main`, none ahead. | Nothing to integrate |
| `feature/v04-relational-freedom` (`c739bf2`) | Already contained in `main`. | Nothing to integrate |
| `experiment/v041-emergent-bonds` | Local, experimental, another working session is using it. | Not read into this branch, not modified |
| ZIP "VITS-First-Republic" | Engine, data and stories equal to `c739bf2`. | Source of the **product layer only** |

Branching from `main` therefore carries every completed mechanism. The engine directory `vits/`, `data/`, `stories/`
and `frontend/` are not changed by this branch; `git diff --stat origin/main -- vits data stories frontend legacy` must stay empty.

## 2. What is in the ZIP

Both attached archives are byte-identical (326 files). Compared with `main` by content hash:

| Class | Files | What was done |
|---|---|---|
| Existing simulation files, identical | 260 | Ignored; the repository version is used |
| Older copies | 3 (`.gitignore`, `README.md`, `vits/experiments/reach_findings.py`) | **Rejected**: the repository is newer |
| Only in the repository | `vits/experiments/reach_checks.py` | Kept. Copying the ZIP over the tree would have removed it |
| New product implementation | `app.py`, `game.py`, `local.py`, `preview.py`, `test_game.py`, `web/index.html`, `web/play.js`, `web/style.css` | Ideas and English copy reused; rewritten as `product/` (sessions, slots, revisions, knowledge boundaries) |
| Localisation and canon | `CAST-MAP.md`, `cast.txt`, `scenes.json`, `actions.json` | Integrated in `product/localisation/` |
| Experimental additions | `republic.py`, `MODEL.md`, `compare.py`, `demo.json` | Integrated in `product/civic/`; `demo.json` is kept as the reference the port must reproduce |
| Presentation assets | `atelier/*`, `features.json`, 30 portraits, `harbour.webp`, four font files, `licencas.txt` | Integrated in `product/heredity/` and `product/assets/` |
| Deployment configuration | `Dockerfile`, `.dockerignore`, `railway.toml`, `render.yaml` | Reviewed and rewritten for the new layout |
| Standalone presentation | `VITS-First-Republic.html` (1.1 MB) | Visual reference only; not committed |

Nothing in the ZIP is newer than `main`.

## 3. Two frontends

| | `frontend/` (React and Vite) | ZIP `web/` (plain JavaScript) |
|---|---|---|
| Purpose | Research laboratory | Player-facing edition |
| Language | Portuguese | English |
| Layout | Desktop | Phone first |
| Contract | `vits.api`, exposes hidden state by design | Small |

Decision: the laboratory stays exactly as it is, and the product interface evolves the ZIP's direction as plain ES modules with
no build step. That gives one container with no Node stage and no second copy of any simulation rule.

## 4. The seven V0.4 reachability proposals

They live in `reports/v04/propostas/*.patch`. `git apply --check` accepts all seven on `31daacc`; **none was applied**.

| Patch | What it changes | Off by default | Changes the historical signature when off | Needed by the playable | Recommendation |
|---|---|---|---|---|---|
| `1-laco` `friend_bonds` | After five good conversations two adults get attachment and disclosure records | yes | no behaviour expected; adds a parameter, so the content hash changes | no | Keep experimental; best first candidate for friendships |
| `2-limiar` `prospect_line` | Makes the 0.30 attraction line a parameter | yes (0.30) | same as above | no | Keep experimental; lowering it increases romance everywhere |
| `3-porta` `discovery_slow` | Lets low chemistry be discovered slowly | yes | same as above | no | Keep experimental; touches orientation discovery, needs the author |
| `4-admira` `admire_talk` | Conversation teaches admiration | yes | same as above | no | Keep experimental; promising for Eva and Béatrice |
| `5-pergunta` | Opens "ask about the past" to friends by editing `moves.toml` | **no switch** | **yes**, active as soon as applied | no | Do not merge before it has its own switch |
| `6-procura` `admire_pull` | Admiration counts in interest and in the wish to talk | yes | same as above | no | Keep experimental |
| `7-juntos` | 1 + 4 + 5 + 6 | partly | **yes**, through 5 | no | Do not merge as a bundle |

Compatibility: the product layer uses only public engine entry points (`build`, `engine.advance`, `control.command`,
`deciding.menu`, `snapshot`), so accepting any of them later needs no product change, only English text for the new reasons.
Old saves would still load, with the engine's own warning that the content changed.

**None is required for the playable prototype.** The choice belongs to the author.

## 5. What could break the research and how it is prevented

| Risk | Prevention |
|---|---|
| A product feature changes the baseline | Engine files untouched; the political layer is off by default and lives in `product/civic/` |
| Visual heredity consumes behavioural randomness | It uses its own generators, seeded by name, and never receives `world.rng` |
| Reading the world for the interface changes it | Test compares digests before and after every projection |
| Tracing for the Author Lab changes decisions | Test compares behaviour with tracing on and off |
| Pausing and resuming changes the future | Test compares a restored world with the original, day by day |

## 6. Regression evidence

See `PROGRESS.md` for the commands and results recorded while the branch was built.

## 7. Points for the author

1. The existing canon places the first republican flag and the last coronation **41 years ago**. The new opening says the queen left
   **last night**. No history was rewritten. English texts say "the night the first flag went up", which fits both readings.
   Helen decides which one is canon.
2. The reserved memory of Iris stays reserved: the interface acknowledges that it exists and never says what it contains.
