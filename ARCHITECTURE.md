# Arquitetura

## Tecnologias

- Núcleo, API e laboratório: Python 3.11+, só biblioteca padrão.
- Interface: React 19, TypeScript 7, Vite 8 e Lucide, com `frontend/dist` versionado.
- Desenvolvimento: pytest, hypothesis, NumPy, SciPy.
- Opcional: CuPy e uma placa NVIDIA para cálculos em lote. O jogo nunca depende disso.

## Partes

| Pasta | Papel |
|---|---|
| `vits/simulation` | Relógio, agenda de eventos, sorteios, riscos de Weibull, mundo, snapshot e comandos |
| `vits/behavior` | Opções possíveis, utilidade, escolha e atividades |
| `vits/psychology` | Traços, motivações, emoções, memória, autoimagem e impulsos |
| `vits/biology` | Corpo, sono e predisposições fictícias |
| `vits/society` | Vínculos dirigidos, encontros, instituições, política e cooperação |
| `vits/economy` | Livro-razão de partidas dobradas, casa e mercado fictício |
| `vits/narrative` | Cenas, condições, efeitos, projetos e marcos de vida |
| `vits/api` | Servidor local e leituras do mundo para a interface |
| `vits/experiments` | Catálogo, execução paralela, estatística e relatórios |
| `vits/compute` | Perfis de recursos e cálculos em lote |
| `vits/story` | Só na branch da 0.3: relações, segredos, ramos e narrador |
| `data` | Conteúdo autoral em TOML: personagens, famílias, mundo, cenas e parâmetros |
| `legacy/v0.1` | Originais da primeira versão. Não alterar |

## Decisões que sustentam o projeto

1. O tempo é um número inteiro de minutos, e a simulação avança por eventos.
2. Cada sorteio vem de um contador por semente, assunto, pessoa e dia. Acrescentar um sorteio num assunto não muda os outros.
3. O estado contínuo é integrado em forma fechada. Ler o estado nunca o altera.
4. Lite e Deep usam o mesmo estado. Cada efeito do Deep é uma chave em `FEATURES`.
5. A interface só mostra e envia comandos. A verdade fica no mundo simulado.
6. Os IDs (`vit.*`, `casa.*`, `lugar.*`) nunca mudam. O nome é só um rótulo.
7. Dinheiro é guardado em centavos inteiros e sempre sai de uma conta para outra.

## Princípios científicos

- Separar referência publicada, suposição do modelo, escolha da autora e resultado de simulação.
- Comparar condições com sementes pareadas e informar tamanho da amostra e incerteza.
- A implementação em Python puro em FP64 é a referência. Versões rápidas têm de ser comparadas com ela.
- Traços são dimensões, nunca diagnósticos. Orientação sexual, religião e ideologia não causam disfunção no modelo.
- Romance é só entre adultos, com resposta independente de quem recebe a iniciativa.
- Resultado negativo ou inexplicado também é registrado.

## Cânone e hipóteses (0.3)

Há três camadas: cânone original, expansão aprovada por Helen e ramos provisórios. Um cenário como `v03:YI-B` aplica um ramo sem alterar o cânone. Só Helen promove uma hipótese a cânone.
