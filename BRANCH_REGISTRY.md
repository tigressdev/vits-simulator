# Registro de branches

Atualize ao abrir, pausar ou encerrar uma frente. Situação em 31 de dezembro de 2026.

| Branch | Papel | Estado |
|---|---|---|
| `main` | Linha de base. Desde o commit `8361f46` contém a V0.3 e a V0.3.1 | Muda só por pull request |
| `develop` | Integração | Aberta para novas frentes |
| `feature/v03-romance-story-lab` | Romance, relações, memória e histórias | Integrada na `main` |
| `experiment/v031-human-relationships` | Revisão V0.3.1: atração, dinheiro, prestígio e memória. Contém a branch acima | Integrada na `main` |
| `feature/v04-relational-freedom` | V0.4: química, ocasiões, iniciativa, memória subjetiva, idade adulta, status | Linha de base da auditoria, parada em `c739bf2`. Saiu da `main` |
| `audit/v04-eva-storyline-reachability` | Auditoria de alcançabilidade de Eva e sete propostas, sem mudar o motor. Contém a branch acima | Ativa. Ver `docs/CONTINUIDADE_AUDITORIA_V04.md` |

## Reservado por `feature/v03-romance-story-lab`

Assuntos: comportamento romântico, novas dimensões de relação, camadas e ramos de história, passado das relações, experimentos EXP-R01 a EXP-R15, cenas românticas e seus relatórios.

Pastas e arquivos exclusivos:

- `vits/story/`, `data/story_v03/`, `reports/v03/`, `docs/v03/`, `stories/v03/`
- `vits/experiments/romance.py`
- `VITS_CRONICAS_*.html`, `VITS_ROMANCE_*.html`, `VITS_STORY_*.html`

Arquivos compartilhados que esta branch já alterou. Mexer neles em outra frente tende a gerar conflito:

- `vits/content.py`
- `vits/simulation/`: `control.py`, `engine.py`, `scenario.py`, `world.py`
- `vits/behavior/`: `activities.py`, `options.py`, `utility.py`
- `vits/society/`: `encounters.py`, `institutions.py`, `relations.py`
- `vits/narrative/director.py`, `vits/compute/profiles.py`
- `data/families/families.toml`
- `tests/golden.py`, `tests/data/engine_digests.json`, `tests/test_narrative.py`

Ainda serão alterados por ela: `vits/__main__.py`, `vits/api/` e o laboratório em `frontend/src/pages/`.

## Reservado por `feature/v04-relational-freedom` e `audit/v04-eva-storyline-reachability`

Pastas e arquivos exclusivos: `vits/story/{carry,chances,chemistry,openness,pursuit,tacit,views}.py`, `vits/experiments/{v04,eva,reach}_*.py`, `vits/experiments/{v04,eva_v04,persistence_v04,pending_v03}.py`, `data/story_v03/**/v04*.toml`, `reports/v04/`, `tests/test_v04*.py`, `VITS_V04_*`, `tests/data/story_digests.json`.

Compartilhados que esta branch alterou, sempre atrás de chaves desligadas: `vits/story/{clocks,dates,echo,hooks,moves,overlay,plastic,roles,secrets,standing}.py`, `vits/society/{institutions,relations}.py`, `vits/behavior/{activities,options}.py`, `data/story_v03/parameters.toml`, `data/story_v03/relationships/moves.toml`.

## Modelo para uma frente nova

Informe branch, objetivo, pastas reservadas, arquivos compartilhados que pretende tocar e estado.

## Reservado por `feature/v05-first-republic-playable`

Objetivo: primeira versão jogável internacional, em inglês, para celular. Saiu da `main` em `31daacc`. Estado: ativa.

Pastas e arquivos exclusivos: `product/`, `docs/v05/`, `reports/v05/`, `VITS_V05_*`, `deployment/`, `.railway/`, `Dockerfile`, `.dockerignore`, `railway.toml`, `render.yaml`, `.env.example`.

Compartilhados que toca: `BRANCH_REGISTRY.md` e `pyproject.toml` (dependências do servidor e pasta de testes). Não altera `vits/`, `data/`, `stories/` nem `frontend/`.
