# VITS

Motor de simulação de vida guiado por personalidade. Trinta pessoas de cinco famílias vivem em Porto da Lua, uma cidade fictícia, e decidem sozinhas o que fazer. O projeto combina modelagem baseada em agentes, processos estocásticos, psicologia computacional e narrativa emergente.

O jogo, a simulação e os textos não usam modelo de linguagem durante a execução. A mesma semente produz a mesma história.

**Autoria:** Helen Borges. **Direitos:** todos reservados. O código está visível, mas não há licença de uso, cópia ou distribuição.

## Visão

Um simulador de vida pensado para celular, em que se descobrem famílias que já tinham história antes de o jogador chegar. O tom é de comédia inteligente, às vezes sombria, sobre comportamento e convenções sociais.

## Situação

| Linha | Conteúdo | Estado |
|---|---|---|
| `v0.2.0` (`main`) | Simulação, laboratório web, experimentos | Congelada |
| `develop` | v0.2.0 com documentação e uma correção de teste | Base para trabalho novo |
| `feature/v03-romance-story-lab` | Relações, memória, segredos e histórias | Em desenvolvimento |
| `experiment/v031-human-relationships` | Revisão das relações, desligada por padrão | Em revisão |

## Instalar e abrir

É preciso Python 3.11 ou mais novo. O jogo só usa a biblioteca padrão, e a interface já vem compilada.

```powershell
python -m vits serve
```

Abre em `http://127.0.0.1:8350`, acessível só neste computador.

Para desenvolver:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

A interface fica em `frontend/`. Só é preciso Node para alterá-la: `npm ci` e `npm run build`.

## Comandos

```powershell
python -m vits run --seed 0 --days 7      # simula sem interface
python -m vits experiment EXP-01 --quick  # versão curta, sem gravar
python -m vits benchmark --quick          # tempo e memória
python -m vits check                      # confere a instalação
python -m pytest -n 4 -m "not e2e"        # testes
```

## Documentos

- [Relatório geral](docs/RELATORIO_GERAL_2026-12-30.md): o que foi feito, constatado e o que decidir
- `VITS_LABORATORIO_COMPLETO.html`: as páginas do laboratório em abas; baixe e abra no navegador
- [ARCHITECTURE.md](ARCHITECTURE.md): partes do sistema e princípios do modelo
- [PROJECT_STATE.md](PROJECT_STATE.md): o que está pronto, o que falta e limitações
- [CONTRIBUTING.md](CONTRIBUTING.md): branches, commits, testes e worktrees
- [BRANCH_REGISTRY.md](BRANCH_REGISTRY.md): quem está mexendo em quê
- [docs/DEVELOPMENT_HANDOFF.md](docs/DEVELOPMENT_HANDOFF.md): ponto de partida para outra sessão
- [AGENTS.md](AGENTS.md): regras para agentes de código

O simulador não tem validação psicológica nem clínica. Vitcoin é uma moeda fictícia, sem ligação com ativos reais.
