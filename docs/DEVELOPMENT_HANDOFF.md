# Roteiro para uma sessão independente

Situação em 29 de dezembro de 2026. Repositório: https://github.com/tigressdev/vits-simulator (público, por decisão de Helen; sem licença de uso).

## Pontos de partida

| Referência | Commit |
|---|---|
| `main` e tag `v0.2.0` (linha de base) | `2fcdd62066036187a9c6052c5f1bc0d0c39483e8` |
| `develop`, antes de entrar este documento | `59c5c82a7815c47a2979cd71adda5501d9836c60` |
| `feature/v03-romance-story-lab`, no momento da escrita | `6d57bd2b21818d38b03604c8309023f5c20e56a1` |

Tags: `v0.2.0` e `v0.2-baseline`, as duas no mesmo commit. As branches andam; confira o valor atual:

```powershell
git ls-remote https://github.com/tigressdev/vits-simulator
```

## Começar

Num clone novo:

```powershell
git clone https://github.com/tigressdev/vits-simulator.git VITS-minha-frente
```

Dentro dele:

```powershell
git switch -c feature/minha-frente origin/develop
```

No mesmo computador da sessão de romance, prefira um worktree ao lado da pasta principal, em `../VITS-worktrees/<frente>`. Nunca troque a branch da pasta principal: ela está em uso.

```powershell
git worktree add ../VITS-worktrees/minha-frente -b feature/minha-frente origin/develop
```

Crie o ambiente dentro da nova pasta:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[dev]"
.venv\Scripts\python.exe -m pytest -n 4 -m "not e2e"
```

Depois, registre a frente em [BRANCH_REGISTRY.md](../BRANCH_REGISTRY.md) e leia [AGENTS.md](../AGENTS.md).

## Versões em uso

| Componente | Versão |
|---|---|
| Python | 3.14.6 (mínimo 3.11) |
| pytest, pytest-xdist, hypothesis | 9.2.0, 3.9.0, 6.179.0 |
| NumPy, SciPy | 2.6.0, 1.18.1 |
| CuPy, cuda-toolkit (opcionais) | cupy-cuda13x 14.3.0, 13.4.3 |
| Node | 24.18.0 |
| React, Vite, TypeScript, Lucide | 19.3.1, 8.4.6, 7.1.2, 1.96.0 |

As opcionais de GPU ainda não estão declaradas em `pyproject.toml`.

## Testes

| Referência | Resultado |
|---|---|
| `v0.2.0` | 331 passaram, 1 falhou: `test_catalogue_covers_the_ten_questions` espera 10 experimentos num catálogo de 16 |
| `develop` | O teste acima foi corrigido; `test_experiments.py` e `test_content.py` passaram (48). O restante do código é igual ao de `v0.2.0` |
| `feature/v03-romance-story-lab` | 334 passaram e 10 de 10 assinaturas do motor iguais |

Os testes com navegador não entram nesses números.

## Em desenvolvimento agora

A lista de pastas reservadas e de arquivos compartilhados já alterados está em [BRANCH_REGISTRY.md](../BRANCH_REGISTRY.md). O que falta na 0.3 está em [PROJECT_STATE.md](../PROJECT_STATE.md).

## Riscos de integração

- **Motor:** a 0.3 altera `engine.py`, `world.py`, `options.py`, `utility.py` e `director.py`. Outra frente que mexa neles vai conflitar.
- **Assinaturas:** `tests/data/engine_digests.json` já difere entre `develop` e a 0.3. Não junte as duas versões à mão: integre o código e regrave com o motivo.
- **Resultados antigos:** a correção da duração dos casamentos pode mudar os números de EXP-01 a EXP-10. Eles ainda não foram repetidos na 0.3.
- **Interface:** `frontend/dist` é gerado e versionado. Em conflito, recompile em vez de escolher linhas.
- **Recursos:** o limite de 4 processos e de um processo na GPU vale para o computador inteiro, mas nada o impõe entre worktrees.

Áreas com menos risco para uma segunda frente: `frontend/` fora do laboratório, `vits/biology`, `vits/economy` e `legacy` somente para leitura.
