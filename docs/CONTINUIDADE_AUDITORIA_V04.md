# Continuar a auditoria da V0.4 em outra máquina

Branch `audit/v04-eva-storyline-reachability`. Ela sai de `feature/v04-relational-freedom`, no commit `c739bf2`, e contém a V0.4 inteira. A `main` está em `8361f46`.

**A V0.4 altera o motor, sempre atrás de chaves desligadas. As sete mudanças da auditoria não estão no motor.** São arquivos `.patch` em `reports/v04/propostas/`, à espera da revisão de Helen.

## Preparar

```
git clone https://github.com/tigressdev/vits-simulator
cd vits-simulator
git switch audit/v04-eva-storyline-reachability
python -m venv .venv
python -m pip install -e ".[dev]"
```

Ative o ambiente antes do último comando. A simulação só usa a biblioteca padrão do Python 3.11 ou mais novo.

## Ler primeiro

1. `VITS_V04_EVA_STORYLINE_REACHABILITY_AUDIT.md`: a auditoria. As decisões da autora estão na seção 14.
2. `reports/v04/FINAL_REPORT.md`: o que a V0.4 entrega e o que não cumpre.
3. `reports/v04/AUTHOR_APPROVAL_QUEUE.md`: tudo o que espera aprovação.
4. `VITS_V04_EVA_REACHABILITY_LAB.html`: a página, que abre sem internet.
5. `VITS_V04_EVA_REACHABILITY_RESULTS.json`: os números, com a origem de cada um.

## Conferir

```
python -m pytest
python -m vits.experiments.reach_checks --days 60 --seeds 208 --jobs 4
```

O segundo comando aplica cada diff em uma cópia temporária e responde se ele está fora do motor, se dá o mundo medido no laboratório, se desligado não muda nada e se a vida continua a mesma depois de salva e reaberta. O resultado desta branch está em `reports/v04/REACH_CHECKS.json`, e o dos testes em `reports/v04/REGRESSION_AUDIT.md`.

Dos sete diffs, cinco ficam iguais ao motor quando desligados. O da pergunta pessoal (5) não tem chave, e o pacote (7) o inclui.

## O que não está no repositório

As vidas simuladas ficam em `.cache/reach_v04/`, fora do Git. Sem elas, `reach_report` e `reach_page` não conseguem refazer o JSON e a página. Os resultados já estão versionados. Para gerar as vidas de novo, use os comandos e as sementes de `reports/v04/RUN_LOG.md`. A mesma semente dá a mesma vida.

## Limites

- Não aplicar os diffs ao motor sem aprovação de Helen.
- Não mudar o cânone nem as fichas aprovadas.
- No máximo quatro processos de simulação ao mesmo tempo.
- As regras completas estão em `AGENTS.md`.
