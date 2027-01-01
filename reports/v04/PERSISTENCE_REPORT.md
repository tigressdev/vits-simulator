# Persistência: quanto um sentimento dura e o que o faz virar

Duas pessoas (Eva e Nilo), semanas impostas, sem a cidade, 30 sementes por linha. Mostra o que a regra pode fazer, e não o que acontece em Porto da Lua. Valores de atração, de 0 a 100.

Reproduzir: `python -m vits.experiments.persistence_v04 --jobs 4 --seeds 30`. Dados: `PERSISTENCE_RESULTS.json`.

## O que mudou da V0.3 para a V0.4

| Situação | V0.3 | V0.3.1 | V0.4 |
|---|---:|---:|---:|
| Um mês bom e depois sessenta dias sem contato | 26 | 24 | 30 |
| Um mês bom, um mês ruim e outro mês bom | 48 | 39 | 44 |
| Paixão de 0,80, um mês péssimo e um mês bom | 80 | 50 | 51 |
| Um mês bom com alguém desconhecido, um mês péssimo e um mês bom | 39 | 34 | 37 |
| Um mês bom, uma quebra de confiança e dois meses bons | 55 | 43 | 52 |
| Paixão de 0,80, uma quebra de confiança e dois meses sem contato | 81 | 39 | 40 |

É a atração média no dia 90.

- **Uma quebra de confiança agora pesa.** Na V0.3, uma paixão de 80 passava por ela e terminava em 81. Na V0.4, termina em 40.
- **A V0.4 guarda mais que a V0.3.1.** Depois de um mês bom e 60 dias sem contato, sobram 30 pontos, e não 24. É o papel de `pull_consolidation` em 0,03.
- **Um mês péssimo não apaga a paixão para sempre.** Ela cai de 84 a perto de 4 e volta a 51 com um mês bom. A volta não chega ao ponto de partida.

## As três constantes, uma de cada vez

| Constante | O que foi testado | Efeito no dia 90 |
|---|---|---|
| `pull_consolidation` (0,03) | 0,08 | entre 1 e 11 pontos a mais, conforme a situação |
| `pull_reversal` | 0 e 2,0 | nenhuma diferença acima de 1 ponto, em nenhuma das seis situações |
| `pull_shock` | 0 e 1,0 | na paixão com quebra, termina em 64 sem o peso e em 19 com o peso máximo, contra 40 |

## Conclusão

`pull_shock` e `pull_consolidation` fazem diferença mensurável. **`pull_reversal` está ligada e não muda quase nada** nas situações testadas. Ela só aparece, de leve, quando alguém desconhecido passa por um mês péssimo. Ou a constante sai, ou precisa de outra regra. A decisão fica para a revisão, e nenhum valor foi alterado.

## Limites

- Um único par de pessoas. Outros temperamentos podem reagir de outro jeito.
- A quebra foi imposta uma vez, com intensidade 0,6.
- Os intervalos de 95% estão no arquivo de dados.
