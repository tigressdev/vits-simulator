# V0.4: relatório final

30 de dezembro de 2026. Branch `feature/v04-relational-freedom`, base `8361f46` da `main`. O motor é o mesmo desde o commit `d786de2`. Os 713 testes rodaram no `ff51a6c`; o `9a68f38`, que veio depois, só muda o gerador do relatório e da página da auditoria. Nenhum PR foi aberto e nada foi integrado. A auditoria continua na branch `audit/v04-eva-storyline-reachability`; ver [CONTINUIDADE_AUDITORIA_V04.md](../../docs/CONTINUIDADE_AUDITORIA_V04.md) e [REGRESSION_AUDIT.md](REGRESSION_AUDIT.md).

Cada afirmação leva uma marca: **observado** (contado em vidas simuladas), **programado** (regra escrita no código), **inferido** (explicação provável) ou **proposto** (espera a autora).

## Resumo

- A V0.4 está implementada, desligada por padrão, com testes. A V0.2, a V0.3 e a V0.3.1 dão exatamente as mesmas vidas de antes. **[observado]**
- As pessoas convivem com mais gente, quem insiste sozinho acaba desistindo, e prestígio e favores deixaram de dominar as relações. **[observado]**
- **Dois critérios do kit não foram cumpridos por inteiro.** Íris e Ada ainda se beijam em 37 de 40 vidas, e Íris e Raul em nenhuma. Otávio, Beatriz e Vera nunca tomam iniciativa amorosa. **[observado]**
- Achei um defeito antigo: uma vida longa salva e reaberta mudava de rumo. Está corrigido só na V0.4. **[observado]**
- Nenhuma hipótese virou cânone.

## Antes e depois

40 vidas novas de 60 dias por versão, sementes 100 a 139. Entre parênteses, o intervalo de 95% da diferença.

A V0.4 da tabela é a versão final, com a correção de salvar e reabrir. A última coluna compara com a V0.4 de antes dessa correção.

| Medida | V0.4 corrigida | Menos V0.3.1 | Menos a V0.4 de antes |
|---|---|---|---|
| Pares de casas diferentes que conversaram, por vida | 231,93 | 50,90 (48,62 a 53,30) | -0,38 (-1,18 a 0,28) |
| Pares que chegaram ao beijo e não existiam no começo, por vida | 1,65 | 0,15 (-0,15 a 0,45) | 0,03 (0,00 a 0,07) |
| Vezes em que alguém parou de procurar, por vida | 2,65 | 2,65 (2,27 a 3,02) | -0,10 (-0,25 a 0,00) |
| Vezes em que quem era procurado veio por vontade própria | 0,68 | 0,68 (0,47 a 0,90) | -0,07 (-0,17 a 0,03) |
| Vezes em que alguém percebeu interesse por dinheiro ou nome | 6,30 | -34,88 (-37,25 a -32,52) | -0,25 (-0,55 a 0,07) |
| Dívidas de favor acima de 0,10 no último dia | 16,00 | -19,38 (-20,75 a -18,05) | 0,25 (-0,12 a 0,70) |
| Direções que passaram de 0,30 sem ter começado lá | 4,90 | 3,25 (2,70 a 3,83) | 0,05 (-0,10 a 0,23) |
| Quedas bruscas de atração por mágoa grave | 11,95 | 1,40 (0,03 a 2,77) | -0,23 (-0,65 a 0,07) |
| Casamentos que passaram por separação, por vida | 0,00 | 0,00 (0,00 a 0,00) | 0,00 (0,00 a 0,00) |

Todas as medidas estão em [EXPERIMENT_RESULTS.md](EXPERIMENT_RESULTS.md).

## Critérios do kit

| Nº | Critério | Situação | Evidência |
|---|---|---|---|
| 1 | Integridade | Cumprido | Zero problemas em todas as vidas da V0.4; ver [CONSENT_AND_AGE_GATES.md](CONSENT_AND_AGE_GATES.md) |
| 2 | Determinismo e versões antigas | Cumprido | 18 vidas de referência da V0.2, da V0.3 e da V0.3.1, idênticas às da `main` `8361f46` |
| 3 | Memórias e segredo de Íris | Cumprido | Testes de papel e de vazamento; zero vazamentos em 40 vidas; ver [MEMORY_PROVENANCE_AUDIT.md](MEMORY_PROVENANCE_AUDIT.md) |
| 4 | Persistência do afeto | Cumprido, com ressalva | O afeto dura, cai e volta sem retornar ao ponto de partida. `pull_reversal` quase não faz diferença; ver [PERSISTENCE_REPORT.md](PERSISTENCE_REPORT.md) |
| 5 | Dinheiro e prestígio | Cumprido, com ressalva | Presente e dinheiro não ensinam atração. Um efeito pequeno de prestígio na atração, herdado da V0.3.1, continua e espera decisão |
| 6 | Procura tem fim | Cumprido | Zero avanços depois de três recusas; 2,7 desistências por vida; a volta acontece em 0,7 caso por vida e não é garantida |
| 7 | Todos têm agência | **Em parte** | Noa, Nina, Eva, Ada e Yara agem. Luca quase não age. Otávio e Beatriz nunca; ver [CHARACTER_AGENCY.md](CHARACTER_AGENCY.md) |
| 8 | Íris livre | **Não cumprido** | Ada 37 de 40, Raul 0 de 40. Em 3 de 40 vidas ela não beija ninguém |
| 9 | Famílias | Cumprido | Lembranças diferentes não mudam o fato; menores fora de todos os sistemas novos |
| 10 | Tempo e arquivos salvos | Cumprido depois da correção | 4% mais lenta que a V0.3.1 em 180 dias; quatro de quatro vidas continuam iguais depois de salvas; ver [PERFORMANCE_AND_SAVES.md](PERFORMANCE_AND_SAVES.md) |

## Decisões do kit

A = aprovado na direção. P = proposta. ? = em aberto.

| Assunto | Marca | O que existe agora |
|---|---|---|
| Química física, ocasiões, cansaço de insistir, memória subjetiva | A | Programado, atrás de chaves |
| Sem teto de idade entre adultos | A | Programado; a diferença só pesa contra |
| Íris livre, Ada não é destino | A | Mecanismo programado; o resultado ainda não acompanha |
| Íris e Raul, jantar | P | Cenário `P4-JANTAR`, sem beijo garantido e sem beijo observado |
| Eva: prestígio, curiosidade, ambição | A | Presença e abertura na ficha; confiança que passa entre áreas da vida em `V4-R`, à parte |
| Eva e Beatriz | P | Cenários `P4-EVABEA`, `P4-MENTORIA`, `P4-MOSTRA`; nenhum desejo observado |
| Eva e Noa: rivalidade e lealdade | A | Duas lembranças do mesmo fato; os episódios E1 a E3 não foram escritos |
| Nilo pode desistir | A | Programado e testado, mas **não observado**: em 40 vidas Nilo nunca cansou de Eva. Em 33 vidas os dois se beijam. Nas outras 7 ele quase nem avança, então não chega a se cansar |
| Otávio conquista e falha | A | **Não entregue.** Sem bloqueio, mas sem iniciativa |
| Tomás com limites | A | Observado: ele para quando Eva pede distância |
| Luca com vida própria | A | Interesse por outras pessoas observado; quase não avança |
| Luca e homens | P | Cenário `P4-LUCA` |
| Raul e Yara, entendimento tácito | A | Programado e testado; nunca aconteceu, nem em 180 dias |
| Beatriz discreta, com descoberta possível | A | Observado em 6 de 40 vidas |
| Otávio e Vera no passado | P | Nada escrito |
| Beatriz e Lia | ? | Três opções na fila, nada escrito |
| Orientação de Bia, Célia, Lídia e Rosa | ? | Vazia |
| Situações com 16 e 17 anos | A, só narrativa crítica | Nada implementado |

## Eva

Sete versões, 16 vidas de 90 dias em cada uma. Ela não se torna irresistível. Partindo da admiração do dossiê, ganha uma mentora em metade das vidas, sem desejo. O desejo por Beatriz ou Otávio não se formou em nenhuma das 112 vidas, provavelmente por falta de convivência pessoal **[inferido]**. Ver [EVA_LAB_REPORT.md](EVA_LAB_REPORT.md).

## Auditoria de alcançabilidade

Pergunta: as histórias entre Eva, Beatriz e Otávio são possíveis, e o que as impede? São 23 condições em 432 vidas, mais testes com horas impostas. **O motor não foi alterado.**

- São possíveis pela regra e improváveis na cidade. Nenhum bloqueio é dirigido aos três. **[observado]**
- Conversar não cria laço: 1.587 lados sem registro ao fim de 24 vidas, nenhum com apego. **[observado]**
- Os casais nascem de amizades escritas na ficha. Entregues a pares sorteados, criaram 15 casais em 10 pares diferentes. **[observado em condição controlada]**
- Sete mudanças foram medidas e nenhuma foi aplicada. Uma está pronta para revisão. Nenhuma criou um par novo de casal. **[proposto]**

Ver [a auditoria](../../VITS_V04_EVA_STORYLINE_REACHABILITY_AUDIT.md), a página `VITS_V04_EVA_REACHABILITY_LAB.html` e os diffs em `propostas/`.

## Herdado da V0.3

- **As 23 condições que faltavam rodaram por inteiro**, com 30 vidas cada, sem problema de integridade. Ver [V03_PENDING_RESULTS.md](V03_PENDING_RESULTS.md). **[observado]**
- **EXP-11 a EXP-16 rodaram completos**, no motor de base. Eles não avaliam a V0.4. Ver [EXP_11_16.md](EXP_11_16.md). **[observado]**
- **Persistência:** uma quebra de confiança leva uma paixão de 80 a 40 na V0.4; na V0.3, terminava em 81. Uma das três constantes, `pull_reversal`, quase não tem efeito: menos de 1 ponto. **[observado em semanas impostas]**

## Testes

- **713 testes, 713 aprovados**, nenhum pulado. Rodados em quatro partes ao mesmo tempo. A `main` tinha 573.
- **Versões antigas:** 18 de 18 vidas idênticas às da `main`.
- **Salvar e reabrir:** com cada uma das sete mudanças propostas ligada, duas vidas de 60 dias reabertas a cada 15 dias terminam idênticas às que nunca foram salvas.
- **Sete diffs:** ligados, dão o mundo medido no laboratório. Desligados, cinco dão o motor de hoje. O da pergunta (5) não tem chave, e o pacote (7) a inclui, então esses dois mudam o jogo assim que entram.
- **Páginas:** a da auditoria foi aberta em tela larga e em 375 pixels, sem erro no console e sem texto cortado.

Reproduzir:

```
python -m pytest -q
python -m vits.experiments.reach_report
python -m vits.experiments.reach_page
```

Os dois últimos leem as vidas guardadas em `.cache/`, que não entra no repositório nem no pacote. Para refazê-las, os comandos e as sementes estão em [RUN_LOG.md](RUN_LOG.md).

## Riscos e limites

- Nenhum número daqui descreve pessoas reais. São consequências das regras do jogo.
- Os pesos novos são hipóteses de desenho, sem medida por trás.
- A matriz de 29 condições usa 12 vidas por condição. Serve para ver direção, não para afirmar efeito pequeno.
- Os casais novos são sempre os mesmos quatro: Ada e Íris, Eva e Nilo, Cauê e Nina, Davi e Eva. Todos começam amigos na ficha. Sem essa amizade escrita, nenhum casal nasce em 24 vidas de 60 dias.
- O defeito de salvar e reabrir continua na V0.3 e na V0.3.1.
- As tabelas de limites da V0.3.1, em `reports/v031/`, contam trocado quem pediu distância. O jogo não é afetado. Corrigi o registro na V0.4 e não alterei aquelas tabelas.
- Como desfazer está em [INTEGRATION_DIFF_AND_RISKS.md](INTEGRATION_DIFF_AND_RISKS.md).

## O que falta

1. Iniciativa para quem não tem atração escrita na ficha: Otávio, Beatriz, Vera e outros.
2. Íris e Ada: decidir se a atração inicial entre as duas diminui.
3. Crônicas, Revisão da Autora e páginas da V0.3: não gerei de novo. Elas pertencem à V0.3 e refletem a cidade sem a V0.4. Vale refazer depois das suas decisões.
4. Entendimento tácito: nunca aconteceu. Falta entender se o ritmo é lento demais.
5. Crônica: 14 tipos de acontecimento da V0.4 ainda não têm frase.
6. Registro de laço sem perda de admiração: precisa de um desenho novo antes de qualquer aprovação.
7. Vidas de um ano: todas as conclusões sobre casais e descoberta valem para 60 ou 90 dias.

## Perguntas para a autora

As que mais mudam a história, nesta ordem:

1. Otávio: escrever por quem ele já se interessa, ou permitir flerte leve sem paixão?
2. Íris e Ada: a atração começa mais baixa?
3. Eva e Otávio ou Beatriz: o desejo deve ser possível em 90 dias?
4. Vera é a bancária do jogo ou a artista da novela?
5. A correção de salvar e reabrir entra também na `main`?

A lista inteira está em [AUTHOR_APPROVAL_QUEUE.md](AUTHOR_APPROVAL_QUEUE.md).

## Onde está cada coisa

- Páginas, abrem sem internet: `VITS_V04_RELATIONAL_FREEDOM.html`, `VITS_V04_EVA_LAB.html` e `VITS_V04_EVA_REACHABILITY_LAB.html`, na raiz.
- Registro das rodadas, com comando, commit, sementes e duração: [RUN_LOG.md](RUN_LOG.md).
- Commits: `git log 8361f46..feature/v04-relational-freedom`.
