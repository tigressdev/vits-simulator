# Desempenho e arquivos salvos

Vidas de 180 dias, no commit `d786de2`, quatro processos ao mesmo tempo nesta máquina. Cada vida foi salva no dia 90, reaberta e levada até o dia 180, para comparar com a que seguiu sem salvar.

| Semente | Versão | 90 dias, em s | 180 dias, em s | Arquivo salvo, em MB | Problemas de integridade | Reaberta, continuou igual? |
|---|---|---|---|---|---|---|
| 150 | V0.3.1 | 72,9 | 153,2 | 2,9 | 0 | **não** |
| 150 | V0.4 | 73,9 | 155,8 | 3,2 | 0 | sim |
| 151 | V0.3.1 | 72,1 | 155,7 | 2,9 | 0 | sim |
| 151 | V0.4 | 73,6 | 162,0 | 2,9 | 0 | sim |
| 152 | V0.3.1 | 75,6 | 160,0 | 2,8 | 0 | **não** |
| 152 | V0.4 | 77,3 | 166,4 | 3,1 | 0 | sim |
| 153 | V0.3.1 | 72,7 | 156,1 | 2,9 | 0 | **não** |
| 153 | V0.4 | 78,5 | 167,9 | 3,1 | 0 | sim |

## Leitura

- **Tempo:** a V0.4 levou 4% a mais que a V0.3.1 em 180 dias, em média (de 2% a 8% nas quatro sementes). O kit citava cerca de 16%.
- **Arquivo:** cerca de 8% maior.
- **Integridade:** nenhum problema nas oito vidas.
- **Salvar e reabrir:** as quatro vidas da V0.4 continuaram iguais. Na V0.3.1, três de quatro mudaram. O defeito e a correção estão em [INTEGRATION_DIFF_AND_RISKS.md](INTEGRATION_DIFF_AND_RISKS.md).
- **Entendimento tácito:** não aconteceu em nenhuma vida, nem com 180 dias.

## Limites

São quatro sementes por versão. O tempo varia com o que mais estiver rodando na máquina.
