# Como trabalhar neste repositório

## Branches

- `main`: última linha de base estável. Só muda por decisão de Helen.
- `develop`: integração. Trabalho novo parte daqui.
- `feature/<assunto>`: uma frente por branch, registrada em [BRANCH_REGISTRY.md](BRANCH_REGISTRY.md).

Não reescreva histórico publicado, não use `push --force` e não envie direto para `main`. Pull requests nascem como rascunho e só são integrados com autorização de Helen.

## Commits

Pequenos, com um assunto cada, no formato `tipo: descrição em português`. Tipos: `feat`, `fix`, `test`, `docs`, `refactor`, `perf`, `research`, `chore`. Adicione arquivos pelo caminho; evite `git add -A`.

## Uma pasta por sessão

Duas sessões nunca devem usar a mesma pasta de trabalho. A partir da pasta principal:

```powershell
git fetch origin
git worktree add ../VITS-worktrees/minha-frente -b feature/minha-frente origin/develop
```

Crie um `.venv` dentro da nova pasta. Os testes e experimentos usam o código da pasta em que são executados.

## Testes

```powershell
python -m pytest -n 4 -m "not e2e"
```

Mudou o motor? Rode também `tests/golden.py`, com `PYTHONPATH` apontando para a pasta do projeto. Ele compara assinaturas de simulações inteiras. Só regrave com `--write "motivo"` quando a mudança de comportamento for intencional. As assinaturas valem para a plataforma que as gravou.

## Experimentos sem atrapalhar os outros

- Rode num worktree próprio. Editar o código durante uma rodada mistura versões nos processos.
- Some no máximo 4 processos de simulação no computador inteiro, contando todas as sessões.
- Só um processo usa a GPU por vez. A trava fica em `.cache/` de cada worktree e não enxerga os outros: combine antes.
- Grave em outra pasta com `--out` para não sobrescrever `reports/`.
- Para abrir dois jogos, use portas diferentes: `python -m vits serve --port 8351`.

## Código e texto

Identificadores e comentários em inglês. Documentação e texto para o usuário em português do Brasil. Nada de credenciais, caminhos pessoais ou dados de empresas: o repositório é público.
