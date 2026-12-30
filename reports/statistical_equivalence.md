# Os cálculos em lote dizem o mesmo que a referência?

Em FP64, todos os cálculos coincidem com a referência. Tolerância: 1,0e-09. Placa: placa disponível. Data: 2026-12-29.

A referência é o código do motor, em Python puro, uma vida por vez. NumPy e CuPy recebem os mesmos números aleatórios, então qualquer diferença é de arredondamento, não de sorte.

**Valores discretos** (quem venceu, em que dia, quantas vezes) precisam ser iguais em todos os casos. **Valores contínuos** são comparados pela maior diferença encontrada.

| Cálculo | Onde | Precisão | Vidas | Discretos diferentes | Maior diferença contínua |
|---|---|---|---|---|---|
| Impulsos (riscos de Weibull) | numpy | FP64 | 24 | 0 de 7200 | 1,8e-15 |
| Impulsos (riscos de Weibull) | numpy | FP32 | 24 | 0 de 7200 | 9,5e-05 |
| Impulsos (riscos de Weibull) | cupy | FP64 | 24 | 0 de 7200 | 1,8e-15 |
| Impulsos (riscos de Weibull) | cupy | FP32 | 24 | 0 de 7200 | 9,5e-05 |
| Jogo do telhado | numpy | FP64 | 24 | 0 de 0 | 4,4e-16 |
| Jogo do telhado | numpy | FP32 | 24 | 0 de 0 | 1,1e-06 |
| Jogo do telhado | cupy | FP64 | 24 | 0 de 0 | 4,4e-16 |
| Jogo do telhado | cupy | FP32 | 24 | 0 de 0 | 1,1e-06 |
| Votação sorteada de novo | numpy | FP64 | 24 | 0 de 72 | 0 |
| Votação sorteada de novo | numpy | FP32 | 24 | 0 de 72 | 0 |
| Votação sorteada de novo | cupy | FP64 | 24 | 0 de 72 | 0 |
| Votação sorteada de novo | cupy | FP32 | 24 | 0 de 72 | 0 |
| Herança em muitas famílias | numpy | FP64 | 24 | 0 de 0 | 3,3e-16 |
| Herança em muitas famílias | numpy | FP32 | 24 | 0 de 0 | 3,9e-06 |
| Herança em muitas famílias | cupy | FP64 | 24 | 0 de 0 | 2,2e-16 |
| Herança em muitas famílias | cupy | FP32 | 24 | 0 de 0 | 3,9e-06 |
| Temperamentos correlacionados | numpy | FP64 | 24 | 0 de 0 | 9,6e-14 |
| Temperamentos correlacionados | numpy | FP32 | 24 | 0 de 0 | 8,4e-06 |
| Temperamentos correlacionados | cupy | FP64 | 24 | 0 de 0 | 9,6e-14 |
| Temperamentos correlacionados | cupy | FP32 | 24 | 0 de 0 | 8,4e-06 |
| Utilidade com outros pesos | numpy | FP64 | 24 | 0 de 0 | 7,8e-16 |
| Utilidade com outros pesos | numpy | FP32 | 24 | 0 de 0 | 4,7e-08 |
| Utilidade com outros pesos | cupy | FP64 | 24 | 0 de 0 | 1,3e-15 |
| Utilidade com outros pesos | cupy | FP32 | 24 | 0 de 0 | 4,7e-08 |
| A mesma situação, outra pessoa | numpy | FP64 | 24 | 0 de 0 | 3,1e-15 |
| A mesma situação, outra pessoa | numpy | FP32 | 24 | 0 de 0 | 1,7e-07 |
| A mesma situação, outra pessoa | cupy | FP64 | 24 | 0 de 0 | 3,0e-15 |
| A mesma situação, outra pessoa | cupy | FP32 | 24 | 0 de 0 | 1,7e-07 |
| Dias para pagar uma conta | numpy | FP64 | 24 | 0 de 720 | 0 |
| Dias para pagar uma conta | numpy | FP32 | 24 | 0 de 720 | 0 |
| Dias para pagar uma conta | cupy | FP64 | 24 | 0 de 720 | 0 |
| Dias para pagar uma conta | cupy | FP32 | 24 | 0 de 720 | 0 |

## Leitura

- FP32 aparece só para medir o erro. O laboratório calcula sempre em FP64.
- Coincidir com a referência não valida o modelo. Só diz que as contas são as mesmas.
- O motor de eventos não tem versão em lote. Ele roda sempre no processador.

Repetir: `python -m vits compute equivalence`.
