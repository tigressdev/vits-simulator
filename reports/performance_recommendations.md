# Desempenho: o que foi medido e o que fazer com isso

Medições de 29/12/2026 num Core i5-14600KF (6 núcleos rápidos e 8 econômicos) com uma RTX 4070 Ti. Os números completos estão em `cpu_profile.json`, `cpu_gpu_benchmark.json` e `resource_usage.csv`. Foram feitas com o motor 0.2; a camada de histórias da 0.3 deixa cada dia mais caro e tem medição própria em `reports/v03/performance_report.json`.

## Em resumo

- **O jogo e a simulação ficam no processador.** Uma vida é uma fila de acontecimentos que dependem uns dos outros. A placa não ajuda nisso.
- **A placa compensa em contas repetidas milhares de vezes.** Exemplo: 2.048 repetições de "a mesma situação, outra pessoa" caem de 25,7 s (quatro processos) para 0,32 s.
- **Em lotes pequenos, NumPy costuma bastar.** Abrir a placa leva cerca de 1,3 s, e a primeira compilação pode levar mais alguns segundos.
- **Tudo funciona sem placa.** O programa escolhe sozinho e registra o motivo.

## 2.048 repetições, em segundos

| Cálculo | Quatro processos | NumPy | Placa | Híbrido |
|---|---|---|---|---|
| Impulsos | 3,19 | 1,91 | 0,79 | **0,32** |
| Jogo do telhado | 0,89 | **0,06** | 0,11 | 0,61 |
| Votação sorteada de novo | 6,05 | 0,84 | 0,07 | **0,03** |
| Herança em muitas famílias | 5,41 | 0,88 | **0,03** | 0,11 |
| Temperamentos correlacionados | 31,95 | 3,50 | 0,46 | **0,21** |
| Utilidade com outros pesos | 6,23 | 0,96 | 0,03 | 0,03 |
| A mesma situação, outra pessoa | 25,70 | 9,52 | **0,32** | 0,33 |
| Dias para pagar uma conta | 0,06 | 0,03 | **0,02** | 0,11 |

Entrada e transferência estão incluídas. A placa já estava aquecida.

## Onde o motor gasta tempo

Montar as opções de cada decisão leva 33% do tempo, e dar nota a elas leva 23%. Se dar nota custasse zero, o motor ficaria no máximo 1,3 vez mais rápido. Por isso não há versão do motor para a placa.

## Um ganho que não dependia de mudar contas

O Windows trata um programa sem janela como trabalho de fundo e o deixa nos núcleos econômicos. Isso quase dobrava o tempo: 388 ms por dia de cidade, contra 214 ms. Cada processo de simulação agora avisa que não é trabalho de fundo, mas continua com prioridade abaixo do normal. O programa que você estiver usando passa na frente.

## Recomendações

1. Manter o perfil equilibrado: até quatro processos e nenhum trabalho novo acima de 65% de uso da máquina. Ele simula cerca de 15,5 dias de cidade por segundo no motor 0.2. Com 16 processos seriam 35,4, mas o computador fica por conta disso.
2. Usar `--profile eco` quando a rodada for longa e você estiver trabalhando.
3. Se o motor precisar ficar mais rápido, começar pela montagem das opções, não pela placa.
4. Calcular em FP64. O maior erro medido em FP32 foi 9,5e-05: pequeno, mas o ganho não paga a dúvida.

## O que não foi medido

- Outros computadores, notebooks ou celulares.
- Cidades de mil pessoas usando a placa.
- Consumo de energia por experimento; há só a potência instantânea da placa.
