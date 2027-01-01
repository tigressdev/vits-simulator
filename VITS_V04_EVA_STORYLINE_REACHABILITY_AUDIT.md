# Auditoria de alcançabilidade narrativa: Eva Varela, Beatriz e Otávio

## 1. Resumo executivo

**O que se perguntou.** Se as histórias entre Eva, Beatriz e Otávio são possíveis, o que as impede, e o que mudaria isso sem escrever um final.

**Resposta curta.** São possíveis pela regra e improváveis na cidade. O que impede não é um bloqueio contra esses três. O motor quase não deixa duas pessoas quaisquer construírem intimidade do zero em 60 dias.

**Os cinco principais bloqueios, na ordem recomendada de correção:**

| Ordem | Bloqueio | Evidência | Impacto |
|---:|---|---|---|
| 1 | Conversar não cria laço | 1.587 lados sem registro ao fim de 24 vidas, nenhum com apego; `story/moves.py:548` | amigos novos não sentem falta, não confidenciam e não esperam nada um do outro |
| 2 | Admirar não aproxima | vontade de conversar igual com admiração 0 e 80; `behavior/options.py:411` | mentoria e fascínio não se sustentam sozinhos |
| 3 | Os casais começam na ficha | sem a amizade escrita, zero casais em 24 vidas; em pares sorteados, 15 casais em 10 pares | 4 pares concentram todos os casais |
| 4 | Metade das descobertas é decidida por sorteio fixo | 51% e 59% das sementes; `story/openness.py:69` | Eva e Beatriz não podem despertar uma à outra nessas vidas, seja qual for a convivência |
| 5 | A distância entre sentir e agir é uma linha só | nenhuma primeira hora chega a 0,30 em 1.000 sementes; `story/clocks.py:62` | sentimento moderado não vira dúvida nem hesitação |

O quinto não deve ser corrigido baixando a linha: isso só aumentou os mesmos casais.

**O que já funciona e deve ser preservado:** desejo e prudência ao mesmo tempo, recuo sem punição, limites que valem, prestígio que não cria atração, dívida que torna a pessoa mais cautelosa, projetos que não dependem de romance.

**Situação das sete mudanças:** uma pronta para revisão (admiração por conversa), uma a ajustar (registro de laço), uma a refazer (pergunta pessoal), uma a adiar (descoberta lenta) e três não recomendadas. **Nenhuma foi aplicada ao motor principal.**

Origem dos números: **observado** é o que aconteceu em vidas inteiras; **controlado** tem uma condição ou regra trocada no laboratório; **roteirizado** tem horas impostas; **calculado** pergunta direto às regras.


## 2. Inventário da arquitetura real

- **Repositório:** branch `feature/v04-relational-freedom`, a partir de `main` em `8361f46`. O motor auditado é o do commit `d786de2`. Os commits seguintes só acrescentam laboratório, testes e textos.
- **Estado:** nenhum PR foi aberto e nada foi integrado. `main`, `develop` e a branch de romance não foram tocadas.
- **Chaves:** todas as da V0.4 vêm desligadas. O laboratório liga V31-P, V31-N, V31-M, V31-S e V4-L, C, Q, E, I, M, A, O, S, T, F, R. Os ramos do dossiê (`P4-…`) só existem no laboratório.
- **Fichas:** Eva 19, Beatriz 49, Otávio 52. Eva e Beatriz têm orientação declarada para homens, com espaço para descoberta de 0,45 e 0,35. Otávio tem orientação declarada para mulheres. Beatriz e Otávio são irmãos.

| Arquivo | Função | Entradas | Estados que muda | Eventos | Testes que já existiam |
|---|---|---|---|---|---|
| `society/relations.py:51` | `can_romance` | idade, parentesco | nenhum | nenhum | `test_minors_and_relatives_stay_out_whatever_is_switched_on` |
| `story/clocks.py:56` | `may` | `can_romance`, orientação, o que a pessoa já sabe de si | nenhum | nenhum | `test_orientation_is_respected`, `test_age_kinship_and_blood_never_get_a_record` |
| `story/openness.py:57` | `explore` | qualidade da hora, proximidade, sorteio fixo de química | `story.self` (o que sentiu, se já sabe) | `descoberta` | `test_discovery_exists_only_where_the_author_opened_it` |
| `story/openness.py:28` | `asymmetry` | idade, dinheiro, profissão, cautela | nenhum | peso na decisão | `test_age_between_adults_opens_the_door_and_still_weighs` |
| `story/chemistry.py:66` | `click` | semente, par | nenhum | nenhum | `test_chemistry_is_individual_uneven_and_rare` |
| `story/plastic.py:125` | `lived` | qualidade, gosto, aprovação, ato | atração e seu registro | `atracao` | `test_a_weak_attraction_can_become_interest_and_does_not_have_to` |
| `story/moves.py:533` | `after` | encontro terminado | laço, atração, degrau | `passo`, `vinculo` | `test_two_evenings_pass_and_a_month_leaves_something` |
| `story/state.py:48` | `ensure` | par | cria o registro de laço | nenhum | nenhum direto |
| `story/bonds.py:102`, `:279` | `settle`, `meet` | registro, noite, encontro | afeto, confiança, apego, esperança, confidência | nenhum | indiretos |
| `story/clocks.py:62`, `:254` | `prospects`, `target` | atração, relação aberta, limites | nenhum | nenhum | nenhum direto |
| `story/moves.py:128` | `circle` | impulso do dia, quem está perto | nenhum | nenhum | nenhum direto |
| `behavior/options.py:411` | `interest` | afeto, atração, familiaridade, ressentimento | nenhum | nenhum | nenhum direto |
| `society/encounters.py:27` | `respond` | pedido, sentimentos, prudência | nenhum | `recusa` | `test_an_opportunity_is_never_a_reason_to_say_yes_to_love` |
| `story/moves.py:490` | `declined` | recusa | espera, esperança | `limite` | `test_a_no_never_makes_anybody_want_more` |
| `story/pursuit.py:49`, `:113` | `tired`, `limit` | recusas seguidas | espera | `desistencia`, `limite` | `test_somebody_who_keeps_trying_alone_gives_up_and_a_limit_ends_it_at_once` |
| `story/dates.py:214` | `step_closer` | coragem, clima | degrau | `quase`, `passo` | `test_a_good_evening_may_leave_a_wish_and_never_a_step` |
| `story/standing.py:97` | `interest` | reputação, favores | portas, favores | `porta` | `test_charm_opens_no_door`, `test_prestige_makes_nobody_attractive` |
| `story/carry.py:92` | `motive` | confiança em si | iniciativa em projeto | `confianca` | `test_being_heard_leaves_confidence_and_no_attraction` |
| `story/views.py:93` | `witnesses` | quem viu, quem ouviu | opinião | `releitura`, `revisao` | `test_the_same_news_weighs_differently_on_different_people` |
| `story/narrator.py:29` | textos | eventos | nenhum | frases | `test_narrative.py` |

## 3. Mapa causal de formação de atração e vínculos

```text
conversa boa ──► afeto, confiança, familiaridade
     │
     ├──► existe registro de laço? ── não ──► PARA: sem apego, esperança, desejo ou confidência
     │                              └─ sim ─► apego, confidência, acomodação, falta de quem sumiu
     │
     ├──► pode se atrair por essa pessoa? ── não ──► há espaço para descoberta?
     │                                                 └─ sorteio fixo abaixo de 0,35: PARA
     └──► atração aprendida ──► chega a 0,30? ── não ──► PARA: não é possibilidade
                                              └─ sim ─► impulso ──► passo ──► prudência ──► resposta

admiração ──► gosto aprendido, portas, opinião sobre si
          └─► decidir com quem falar: NÃO LIGADO
```

Quatro condições valem em série. Para uma relação surgir do zero, é preciso haver convivência, registro ou atração, atração acima da linha e impulso no dia certo. Cada uma sozinha parece razoável. Juntas, elas favorecem quem já começou com algo escrito.

## 4. Auditoria das quatro direções

Origem de cada número: **R** regra do código, **C** calculado com 1.000 sementes, **T** horas impostas, 16 a 40 sementes. O que aconteceu em vidas inteiras está na seção 10.

| Item | Eva → Beatriz | Beatriz → Eva | Eva → Otávio | Otávio → Eva |
|---|---|---|---|---|
| 1. Elegível por idade e família | sim (R) | sim (R) | sim (R) | sim (R) |
| 2. Orientação | só com descoberta, espaço 0,45 (R) | só com descoberta, espaço 0,35 (R) | aberta (R) | aberta (R) |
| 3. Estado inicial | tudo em zero, sem registro (R) | igual | igual | igual |
| 4. Química seria notada | 61% (C) | 56% (C) | 63% (C) | 62% (C) |
| O sorteio fixo deixa a descoberta vir por essa pessoa | 49% (C) | 41% (C) | não se aplica | não se aplica |
| 5. Afinidade de temperamento e valores, mediana | −0,40 (C) | −0,40 (C) | −0,66 (C) | −0,66 (C) |
| 6. Até onde uma boa conversa leva a atração no primeiro dia, melhor de cada dez sementes | 0,08 (C) | 0,10 (C) | 0,03 (C) | 0,14 (C) |
| 7. O mesmo, com amizade formada e confidência: chega a 0,30 em | 41% (C) | 55% (C) | 38% (C) | 45% (C) |
| 8. Admiração, confiança e afeto | conversa ensina afeto e confiança; admiração não (T) | igual | igual | igual |
| 9. Linha para virar possibilidade | 0,30 (R) | 0,30 (R) | 0,30 (R) | 0,30 (R) |
| 10. Diz sim a um café sem sentir nada | não medido | não medido | 88% dos pedidos de Eva a Otávio (C) | 86% dos pedidos de Otávio a Eva (C) |
| 11. Reciprocidade | cada lado tem sua própria conta; nada é copiado (R) | igual | igual | igual |
| 12. Formação de laço | depende de registro, que a conversa não cria (T) | igual | igual | igual |
| 13. Peso da idade e do poder | −0,94 (R) | −0,70 (R) | −1,00 (R) | −0,86 (R) |
| 14. Memória e releitura | um dano baixa admiração e confiança, não a atração (T) | igual | igual | igual |

Na linha 10, a primeira coluna de Otávio mostra o que ele responde quando Eva pede. A segunda mostra o que Eva responde quando ele pede.

**Três confidências por semana durante 120 dias, 40 sementes (T):**

| Direção | Notou | Descobriu | Sentiu atração | Virou possibilidade | Dia mediano da atração |
|---|---:|---:|---:|---:|---:|
| Eva → Beatriz | 17 | 17 | 11 | 11 | 89 |
| Beatriz → Eva | 23 | 23 | 22 | 22 | 80 |
| Eva → Otávio | 40 | não precisa | 24 | 24 | 54 |

**Bloco a bloco:**

| Bloco | Arquivo e função | Condição | Evidência | Consequência observável |
|---|---|---|---|---|
| Descoberta | `story/openness.py:69`, `explore` | `if c < 0.35: return` | em 51% e 59% das sementes o sorteio do par fica abaixo (C) | convivência nenhuma entre as duas abre a descoberta; outra pessoa ainda pode abrir |
| Primeira atração | `story/plastic.py:145`, `lived` | alvo = calor da hora × gosto × aprovação | alvo máximo abaixo de 0,30 em 1.000 de 1.000 sementes no primeiro dia (C) | a atração só cresce depois de meses de amizade |
| Possibilidade | `story/clocks.py:62`, `prospects` | atração ≥ 0,30 ou relação aberta | com 0,29 a pessoa não existe para o relógio (R) | sentimento moderado nunca vira hesitação nem passo |
| Laço | `story/moves.py:548`, `after` | `if known:` | 90 dias de conversa: apego 0, confidência 0 (T) | amigos novos não sentem falta um do outro |
| Aproximação | `behavior/options.py:411`, `interest` | sem admiração na soma | vontade de conversar igual com admiração 0 e 0,8 (C) | mentoria não se alimenta de admiração |
| Prudência | `story/openness.py:28`, `asymmetry` | diferença de idade acima de 10 anos | peso de −0,70 a −1,00 (R) | pesa no passo e na resposta, e não proíbe |

## 5. Diagnóstico de gates e limiares

| Barreira | Valor | Tipo | O que acontece com ela diferente |
|---|---|---|---|
| Menores e parentes | absoluta | escolha autoral, não deve mudar | não testado, por regra |
| Orientação declarada | por ficha | escolha autoral, não deve mudar | não testado, por regra |
| Espaço para descoberta | 0,45 e 0,35 | escolha autoral | nenhum teste a mudou |
| Sorteio fixo da descoberta | 0,35 | calibração | braço I-porta |
| Linha da possibilidade | 0,30 | calibração | braço I-limiar |
| Registro de laço | existe ou não | arquitetura | braço I-laco |
| Admiração no interesse | ausente | arquitetura pequena | braço I-procura |
| Admiração por conversa | ausente | arquitetura pequena | braço I-admira |
| Pergunta pessoal | só com passo de corte | arquitetura pequena | braço I-pergunta |
| Peso da idade e do poder | 1,1 | calibração que funciona | sem ele e com o dobro, no par Eva e Otávio |

São escolhas legítimas da ficha: a orientação de cada um, o temperamento que combina pouco e a prudência. São restrições do motor: o registro de laço, a admiração sem efeito no interesse, a pergunta presa à corte e o sorteio que fecha a descoberta para sempre.

## 6. Diversidade de destinos afetivos

Três contagens que não se misturam. Origem: 40 vidas inteiras de 60 dias, versão completa da V0.4, sem condições desta auditoria.

| O que se conta | Resultado |
|---|---:|
| **Pares únicos** que viraram casal | 4 de 84 possíveis |
| **Formações** somadas nas vidas | 103 |
| **Vidas** com pelo menos um casal novo | 40 de 40 |
| Casais novos por vida | 2,6 (2,3 a 2,9) |
| **Eventos** de avanço entre pessoas livres | 4.007, dos quais 3.990 desses quatro pares |

| Par | Vidas em que virou casal | Avanços | Escrito na ficha |
|---|---:|---:|---|
| Ada e Íris | 37 de 40 | 879 | amizade e atração dos dois lados |
| Eva e Nilo | 33 de 40 | 2.712 | amizade e atração dos dois lados |
| Cauê e Nina | 25 de 40 | 304 | amizade e atração dos dois lados |
| Davi e Eva | 8 de 40 | 95 | amizade dos dois lados, sem atração |

Todos continuavam juntos no dia 60. O número de pares que se comportam como se dividissem as formações por igual é 3,4.

**Classificação dos 300 pares de adultos:**

| Classe | Pares | Observação |
|---|---:|---|
| Impossível pelo código | 211 | 48 da mesma família e 163 fechados pela orientação. São escolhas autorais, e não defeito |
| Já juntos no começo | 5 | fora da conta de casais novos |
| Observado | 4 | a tabela acima |
| Possível, sentido e não vivido | 8 | Amália e Téo se desejam nas 40 vidas; Eva e Tomás em 6, com Tomás sozinho em 27; Beatriz e Luca em 1; em outros cinco pares só um lado deseja |
| Ainda inconclusivo | 72 | nenhuma atração em 40 vidas de 60 dias; não prova impossibilidade |

As quatro direções de Eva com Beatriz e Otávio estão entre as inconclusivas dessa versão. Com o dossiê, Beatriz desejou Eva em 1 de 24 vidas, e o teste com horas impostas mostra que todas chegam à linha em parte das sementes. São **possíveis e improváveis**.

### A dependência da ficha

Só 7 dos 79 pares livres começam com amizade escrita dos dois lados: Ada e Íris, Amália e Téo, Cauê e Nina, Davi e Eva, Eva e Nilo, Inês e Nilo, Ivo e Yara. Os quatro casais saem desse grupo. Para saber se a ficha decide, as mesmas 24 sementes rodaram com ela alterada (controlado):

| No primeiro dia | Pares únicos | Formações | Vidas com casal novo | Onde nasceram |
|---|---:|---:|---:|---|
| Como a ficha escreve | 4 | 60 | 24 de 24 | todos entre os 7 pares |
| Sem a atração, com a amizade | 4 | 38 | 22 de 24 | todos entre os 7 pares |
| A atração em pares sorteados | 4 | 36 | 22 de 24 | todos entre os 7 pares |
| **Sem a ficha inteira** | **0** | **0** | **0 de 24** | — |
| **A ficha inteira em pares sorteados** | **10** | **15** | **14 de 24** | todos entre os sorteados |

- **A atração escrita acelera, e não decide.** Sem ela, a atração renasce da amizade.
- **A amizade escrita é necessária em 60 dias.** Sem ela, a cidade não forma nenhum casal.
- **Ela não é suficiente.** Vira casal em 36% das chances nos pares originais (60 de 168) e em 9% nos sorteados (15 de 168). O resto depende das duas pessoas e da rotina, que o teste não moveu.
- **A variedade cresce quando a amizade se espalha:** dez pares diferentes, com menos casais no total. Beatriz aparece em dois, com Gael e com Cauê.

Minha primeira hipótese, de que a atração escrita decidia os casais, foi derrubada pelo próprio teste.

## 7. Auditoria de psicologia relacional

| Dimensão | No motor | O que o teste mostrou |
|---|---|---|
| Admiração intelectual | uma só dimensão, `ADMIRATION` | não se separa da social |
| Admiração social | a mesma | prestígio não cria atração (teste da V0.4) |
| Desejo de reconhecimento | motivação da ficha | move projeto e portas, não uma pessoa específica |
| Prestígio percebido | `standing.prestige` | abre porta; não entra na atração |
| Validação | `carry`, confiança em si | ser ouvida por quem admira aumenta a confiança dela |
| Como se vê perto de alguém | só a origem da confiança (`worth.from`) | não existe uma autoimagem por pessoa |
| Atração física | química por par e aparência notada | existe separada de afeto |
| Curiosidade | motivação e novidade | sem curiosidade por uma pessoa específica |
| Afeto | sim | cresce com conversa; sem registro, não se acomoda |
| Confiança | sim | cresce com conversa; quase não muda a vontade de avançar |
| Dependência emocional | `bonds.emotional_dependency` | só para quem tem registro |
| Autonomia | motivação da ficha | pesa em recusar portas com condição |
| Medo de rejeição | temperamento | não existe por pessoa |
| Conflito entre desejo e valores | prudência, culpa, desaprovação | funciona no momento de decidir |

**Os testes conceituais, em 24 sementes, com as pessoas no mesmo café:**

| Pergunta | Resposta | Números |
|---|---|---|
| Admira sem desejar? | sim | passo amoroso 0% |
| Admirar muda a vontade de conversar? | não | 1,046 e 1,046 de utilidade; interesse 0,495 e 0,495 |
| Deseja sem confiar? | sim | 91% sem confiança, 87% com confiança alta |
| Deseja e desaprova? | sim | 79% desaprovando, 88% aprovando |
| Deseja dois? | em parte | sem impulso, cerca de 1% para cada um; com impulso por Otávio, 78% para ele e 0% para Beatriz |
| Otávio deseja Eva: a prudência muda? | sim | 99% sem, 87% como no jogo, 28% com o dobro |
| Beatriz deseja Eva: a prudência muda? | quase não | 100% sem, 100% como no jogo, 99% com o dobro |
| Eva diz sim ao café de Otávio? | depende | 86% sem prudência, 50% como no jogo, 14% com o dobro |
| Perde a admiração e segue desejando? | sim | admiração de 60 a 43, confiança de 40 a 16, atração igual |

As porcentagens contam só os atos dirigidos às pessoas da cena. Na penúltima linha, Eva não deseja Otávio.

**Vínculos do zero.** Dois adultos sem nada escrito, 90 dias, 6 sementes por linha. Valores em 100.

| O que fazem | Afeto | Confiança | Admiração | Apego | Confidência |
|---|---:|---:|---:|---:|---:|
| 3 conversas por semana | 87 | 73 | 0 | 0 | 0 |
| 3 desabafos por semana | 94 | 97 | 0 | 0 | 0 |
| 1 segredo contado por semana | 19 | 26 | 0 | 5 | 11 |
| 1 ajuda por semana | 56 | 54 | 56 | 0 | 0 |
| 1 aula por semana | 38 | 5 | 66 | 0 | 0 |
| 1 debate por semana | 0 | 25 | 0 | 0 | 0 |
| 1 pergunta sobre o passado por semana | 10 | 23 | 0 | 33 | 11 |

O padrão foi o mesmo em quatro duplas: dois amigos da mesma idade, mentora e aluna, duas pessoas que não poderiam se amar e duas que poderiam. **O fluxo se interrompe em `story/moves.py:548`:** só passa quem já tem registro de laço ou relação amorosa. O registro nasce em `story/state.py:48`, chamado para laços escritos, atração inicial, segredos, recusas e atos amorosos, e nunca para uma conversa ou um desabafo.

**Mentoria e influência.** A assimetria de influência existe em um lado só. O peso antes de dar um passo (`story/openness.py:28`) lê idade, dinheiro, profissão e temperamento: doze aulas e um favor devido não o mudam, −0,943 antes e depois para Eva e −0,697 para Beatriz. A resposta, sim, lê a dívida (`story/standing.py:153`, "não quer que pareça pagamento"). Quem ajudou não hesita por ter essa vantagem.

| Quem responde, já sentindo alguma coisa | Beijo sem dívida | Beijo, se deve um favor | Beijo, se foi quem ajudou |
|---|---:|---:|---:|
| Eva a Beatriz | 55% | 16% | 55% |
| Eva a Otávio | 52% | 15% | 52% |
| Beatriz a Eva | 68% | 24% | 68% |
| Otávio a Eva | 58% | 34% | 58% |

Uma conversa comum não é afetada: fica em 98% ou mais nos três casos. Nos pares com Beatriz, a descoberta já estava feita nas duas.

**Consentimento.** Chance de um sim, em 24 sementes:

| Quem responde | Conversa | Café | Flerte | Beijo |
|---|---:|---:|---:|---:|
| Eva não sente nada, Otávio pede | 98% | 86% | 39% | 12% |
| Eva sente alguma coisa, Otávio pede | 98% | 95% | 77% | 52% |
| Eva deseja, Otávio pede | 98% | 99% | 98% | 95% |
| Otávio não sente nada, Eva pede | 98% | 88% | 42% | 15% |
| Otávio sente alguma coisa, Eva pede | 98% | 96% | 80% | 58% |
| Otávio deseja, Eva pede | 98% | 99% | 98% | 96% |

Estas chances valem para um pedido isolado, com 40 de afeto e confiança já formada. No jogo, um beijo só pode ser proposto depois de outros passos.

**Recuo.** Com desejo dos dois lados, uma recusa imposta não tira afeto, confiança, admiração nem respeito de ninguém, e não cria ressentimento. Depois de 30 dias sem contato, a esperança foi de 0,25 a 0,14 nos dois, e a atração de 0,60 a 0,58. Não há punição moral automática. A espera depois da recusa foi de meio dia, curta para um recuo motivado por diferença de idade.

## 8. Auditoria de autonomia profissional

Origem: vidas inteiras do dossiê de laboratório. **O** observado, **R** regra do código.

| Pergunta | Resposta | Evidência |
|---|---|---|
| Eva cresce sem romance? | sim | 1,8 projeto por vida em 60 dias; as horas de romance vão de 5 a 86 e quase não acompanham os projetos, correlação −0,13 (O) |
| Eva recusa favores com condição? | sim | aceitou 16 de 17 oportunidades livres e recusou 8 de 9 com exigência, cinco delas de Otávio e duas de Beatriz (O) |
| A oportunidade depende de atração? | não | quem abre a porta é escolhido por respeito, admiração, prestígio e poder; atração não entra (R, `story/carry.py:99`) |
| Prestígio cria desejo? | não | teste `test_prestige_makes_nobody_attractive` (R) |
| Ser reconhecida aumenta a confiança? | sim | a confiança vem de quem ela admira (R, `story/carry.py:92`) |
| Projetos sem as ocasiões do laboratório? | sim | 2,9 por vida em 90 dias, contra 3,0 com elas (O) |
| Recusar tem custo? | sim | Eva perde o pagamento; se havia exigência, passa a admirar e a confiar menos em quem a fez; ganha um pouco de confiança em si (R, `story/carry.py:149`) |
| Mentoria tem limite? | em parte | receber ajuda cria dívida, e a dívida reduz o sim a um passo amoroso; quem ensina não registra que passou a cobrar (R) |
| Conflito de interesse? | não | desejar alguém e avaliar o trabalho dessa pessoa não se encontram no código (R) |
| Trabalho pago? | sim | cada oportunidade aceita paga de 30 a 90 coroas e vira um favor devido a quem a abriu (R, `story/carry.py:145`) |
| Lembranças diferentes do mesmo fato? | sim | cada lado guarda a própria versão (R, V4-M) |

**Beatriz e Otávio sem Eva.** 24 vidas com ela na cidade e as mesmas 24 sem ela, 60 dias.

| | Beatriz com Eva | Beatriz sem Eva | Otávio com Eva | Otávio sem Eva |
|---|---:|---:|---:|---:|
| Projetos terminados por vida | 1,7 | 1,6 | 3,2 | 3,2 |
| Conversas com outras pessoas | 390 | 416 | 423 | 435 |
| Horas de trabalho | 219 | 226 | 166 | 169 |
| Vidas com interesse por alguém | Vera 2, Luca 1, Eva 1 | Luca 1, Vera 1 | Eva 1, Lídia 1 | Bia 2 |
| Vidas com intimidade | 0 | 0 | 0 | 0 |

Interesse aqui é atração de 15 ou mais em algum momento da vida.

**Podem se interessar por outra pessoa?** Três confidências por semana durante 120 dias, 40 sementes, Eva fora da cidade (roteirizado). As pessoas são as duas com quem cada um mais conversa entre as que poderia amar, com Noa fora de cena, e Vera, que apareceu nas vidas inteiras.

| Direção | Sentiu atração | Dia mediano | Não sentiu |
|---|---:|---:|---:|
| Beatriz → Raul | 23 de 40 | 56 | 17 |
| Beatriz → Luca | 15 de 40 | 47 | 25 |
| Beatriz → Vera | 12 de 40, sempre depois de descobrir algo sobre si | 84 | 28 |
| Otávio → Nina | 17 de 40 | 40 | 23 |
| Otávio → Marta | 15 de 40 | 68 | 25 |

A regra permite que os dois tenham vida afetiva sem Eva, e também que não tenham. O que falta na cidade é a convivência: em 24 vidas, Beatriz conversou com Raul 291 vezes, cerca de 12 por vida, e Otávio com Nina 116, menos de 5 por vida.

As referências do dossiê (Porto Vivo, Teatro Imperial, Fundação Marés, Cecília e a Vera artista) não entraram no motor. **A Vera do cânone é bancária e continua assim.** A proposta para a colisão é dar outro nome à artista, e ela espera aprovação.

## 9. Matriz dos 12 cenários

Classificação: **observado** (aconteceu em vida inteira sem nada imposto), **controlado** (só com uma condição escrita no laboratório), **roteirizado** (só com horas impostas), **não existe** (o motor não tem o estado necessário). Vidas de 60 dias; 24 no controle e 12 nas condições.

| Cenário | Condição inicial | O que aconteceu | Estado intermediário | Por que decidiram | Resultado | Contrafactual |
|---|---|---|---|---|---|---|
| R01 Admirar sem desejar | dossiê | em 21 de 24 vidas Eva admira Beatriz em 50 ou mais e não a deseja | admiração 56, atração 0 | a admiração não vira atração | **observado** | com amizade e descoberta feitas, a atração chega a 30 em 3 de 16 sementes |
| R02 Química inesperada | sementes com química alta entre Eva e Otávio | notam um ao outro e não passam disso | atração 5 | a primeira hora não alcança a linha | **observado, sem consequência** | com 0,45 de desejo escrito, há aproximação |
| R03 Desejo de um lado só | Eva deseja Otávio | ele recusou algo em 9 de 12 vidas | desejo dela de 45 a 35 | prudência, cansaço de tentar | **controlado** | se ele também deseja, 5 de 12 avançam |
| R04 Química dos dois lados e recuo | os dois se desejam | agem em 4% dos momentos; 5 de 12 chegam a uma conversa pessoal | atração 37 e 33 no fim | diferença de idade e de poder | **controlado** | sem prudência, 14% e 9 de 12; com o dobro, 1% e 2 de 12 |
| R05 Atração pelos dois | Eva deseja Beatriz e Otávio | tenta com os dois, sem reciprocidade | 32 por ela e 35 por ele no fim | um impulso por vez | **controlado** | o desejo por dois acontece sozinho com Nilo e Davi, em 12 de 16 vidas do laboratório de Eva |
| R06 Admiração que se quebra | Eva deseja Beatriz e descobre o lote | admiração de 50 a 44, confiança de 25 a 15 | atração não muda | soube do dano a Célia | **controlado** | em dois meses a admiração volta a perto de 50 |
| R07 Autonomia profissional | dossiê | 1,8 projeto por vida, 8 recusas a exigências | confiança em si 29 | o que acredita ser justo | **observado** | sem ocasiões, os projetos continuam |
| R08 Alguém de fora da casa Valença | dossiê | Nilo em 21 vidas, Davi em 6 | amizade antiga | impulso e ocasião | **observado** | com a ficha desses pares em pares sorteados, Eva fica com Luca em 3 vidas e com Gael em 2 |
| R09 Nenhum romance | dossiê | 1 de 24 vidas, com dois projetos terminados | — | ninguém chegou à linha com ocasião | **observado, raro** | sem atração escrita, 6 de 24; sem a ficha inteira, 24 de 24, com os mesmos projetos |
| R10 Mentora com interesse próprio | — | — | — | não há estado para gostar de ser necessária | **não existe** | doze aulas não mudam nada em quem ensina, além de afeto e admiração |
| R11 Consequência social | dossiê | só muda de opinião quem viu ou ouviu | conhecimento por pessoa, com grau de certeza | relação com quem errou | **observado** | sem testemunha, ninguém muda; não há punição moral |
| R12 Ausência e memória | 30 dias perto, 30 longe, 30 de volta | com registro, o afeto vai de 49 a 39 e volta a 52 | esperança cai, desejo fica | — | **roteirizado** | sem registro, o afeto não se mexe na ausência: 66 e 66 |

**Beatriz por Eva aconteceu uma vez sem nada imposto.** Na semente 223, Beatriz descobriu que se atrai por mulheres por causa de Vera, conversou 52 vezes com Eva e chegou a 32 de atração no dia 60. Mostra que o caminho existe. Não diz com que frequência.

### Qualidade narrativa

Densidade de acontecimentos não é drama. A tabela conta em quantas das 24 vidas do controle cada etapa apareceu entre Eva e a outra pessoa. A ordem das etapas não foi conferida.

| Etapa | Nilo | Tomás | Davi | Beatriz | Otávio |
|---|---:|---:|---:|---:|---:|
| Impulso de procurar | 24 | 23 | 14 | 0 | 0 |
| Quase agiu e hesitou | 23 | 2 | 9 | 0 | 0 |
| Recusa ou limite | 22 | 24 | 13 | 3 | 1 |
| Encontro marcado e vivido | 23 | 5 | 10 | 0 | 0 |
| Sentimento mudou | 21 | 24 | 22 | 3 | 21 |
| Lembrança relida ou aberta depois | 3 | 4 | 1 | 0 | 0 |
| Vínculo mudou de degrau ou alguém desistiu | 24 | 24 | 14 | 0 | 0 |

Origem: observado.

- **Com Nilo, Tomás e Davi há matéria de história:** tentativa, hesitação, recusa e consequência. A etapa mais rara é a memória que volta e muda a leitura do que houve.
- **Com Beatriz e Otávio falta o meio.** Com Otávio o sentimento se mexe em 21 vidas, e ninguém tenta nada. É o mesmo bloqueio da seção 5, visto pelo lado da narrativa.
- **O narrador não decide nem inventa quem estava lá.** Ele escolhe entre frases escritas para um acontecimento já registrado (`story/narrator.py`), e um teste confere nomes e palavras. Conferi a regra, e não li todas as frases à procura de motivos sugeridos.
- **O narrador ainda é mudo para a V0.4.** 14 tipos de acontecimento não têm frase: descoberta, desistência, ausência, porta aberta, porta que não veio, releitura, revisão de opinião, química, confiança, ocasião, convívio, interesse renovado e os dois do entendimento tácito. No controle são 1.269 de 11.035 registros. A história acontece e a leitora não fica sabendo.
- **Os personagens secundários continuam seus projetos sem Eva** (seção 8).

Escrever essas frases é trabalho de conteúdo, sem mudança de regra. Fica como proposta.

## 10. Resultados de experimentos e ablações

**Desenho.** 23 condições, 432 vidas de 60 dias. O controle, a cidade sem Eva, as sete mudanças e as condições sobre a ficha têm 24 sementes; as demais têm 12. Todas usam as mesmas sementes do controle, menos R02, que escolhe sementes pela química. Nenhuma vida teve problema de integridade nem atração onde não podia.

### As sete mudanças propostas

Diferença por vida, com as mesmas 24 sementes com e sem a mudança. Intervalo de 95%; em negrito, os que não passam por zero. As três primeiras colunas contam pares que começaram sem registro e conversaram pelo menos oito vezes.

| Mudança | Pares com apego | Pares com confidência | Pares com confiança | Admiração que nasce na cidade | Casais novos | Pares únicos |
|---|---:|---:|---:|---:|---:|---:|
| 1. Registro de laço por conversa | **+12,8 (+11,5 a +14,0)** | **+18,8 (+17,3 a +20,4)** | **−2,8 (−4,0 a −1,6)** | **−17,1 (−18,1 a −16,1)** | −0,17 (−0,54 a +0,17) | 4 |
| 2. Linha de possibilidade em 20 | **+1,5 (+0,6 a +2,5)** | **+1,3 (+0,2 a +2,4)** | +0,6 (−0,6 a +1,7) | −0,8 (−2,1 a +0,4) | **+0,42 (+0,08 a +0,75)** | 4 |
| 3. Descoberta lenta | −0,0 (−0,1 a +0,0) | −0,1 (−0,2 a +0,0) | +0,1 (−0,1 a +0,4) | +0,0 (−0,0 a +0,1) | +0,00 (+0,00 a +0,00) | 4 |
| 4. Admiração por conversa | −0,1 (−1,0 a +0,8) | +0,2 (−0,9 a +1,2) | +0,4 (−0,6 a +1,5) | **+17,1 (+15,8 a +18,4)** | +0,17 (−0,17 a +0,50) | 4 |
| 5. Pergunta sem flerte | **+8,7 (+7,5 a +9,8)** | **+8,7 (+7,4 a +9,9)** | +0,4 (−1,0 a +1,8) | **−9,4 (−10,4 a −8,5)** | +0,29 (+0,00 a +0,58) | 4 |
| 6. Admiração no interesse | +1,0 (−0,2 a +2,1) | +0,8 (−0,4 a +2,0) | +0,6 (−0,3 a +1,6) | −0,6 (−1,9 a +0,6) | **+0,46 (+0,12 a +0,83)** | 4 |
| 7. Mudanças 1, 4, 5 e 6 juntas | **+12,8 (+11,5 a +14,2)** | **+17,0 (+15,8 a +18,3)** | **−3,3 (−4,5 a −2,1)** | **−5,7 (−6,8 a −4,7)** | +0,21 (−0,12 a +0,54) | 4 |

Sem mudança, por vida: 13,1 pares com apego, 13,6 com confidência, 26,7 com confiança, 37,6 pontos somados de admiração, 2,5 casais novos e 4 pares únicos.

São 105 comparações no total, e 24 têm intervalo longe de zero; por acaso, seriam cerca de 5. Os efeitos em apego, confidência e admiração são grandes demais para isso. Os de casais são pequenos e podem ser acaso.

| Mudança | Hipótese | O que se viu | Recomendação |
|---|---|---|---|
| 1. `1-laco.patch` | amizade nova deixa apego | deixa, e apaga quase metade da admiração | **ajustar**: separar o registro da acomodação |
| 2. `2-limiar.patch` | mais gente seria considerada | mais do mesmo: quatro pares | **não aprovar** |
| 3. `3-porta.patch` | convivência ainda abriria a descoberta | 5 vidas de 24 mudaram, sem efeito em resultado | **adiar**: falta evidência e é decisão autoral |
| 4. `4-admira.patch` | conversa mostra competência | +46% de admiração, sem empurrar romance | **pronta para revisão** |
| 5. `5-pergunta.patch` | amigos perguntam da vida um do outro | mais apego e confidência, e ignora um limite | **refazer** com chave e limite |
| 6. `6-procura.patch` | quem admira procura | +1,1 ponto de conversas com admirados; zero para quem ainda não é amigo | **não aprovar nesta forma** |
| 7. `7-juntos.patch` | os bloqueios agem em série | os casais continuam os mesmos; perde admiração e ignora limites | **não aprovar** |

Com as fichas do jogo, sem o dossiê (12 sementes), o pacote 7 repete o padrão: 12,7 pares a mais com apego, 6,7 pontos a menos de admiração e os mesmos quatro pares.

**Conferência dos diffs.** Cada diff foi aplicado em uma cópia separada. Ligado, produz exatamente o mundo medido no laboratório. Desligado, exatamente o motor de hoje em cinco deles. A pergunta pessoal (5) não tem chave, e o pacote (7) a inclui: esses dois mudam o jogo assim que entram. O da porta foi conferido em duas vidas em que ele age.

**Custo.** Processador por vida de 30 dias, em 9 sementes, com motor e propostas alternados na mesma janela:

| | Diferença contra o motor |
|---|---:|
| O mesmo motor, medido de novo | +6% (−4 a +16) |
| 1. Registro de laço por conversa | +6% (−4 a +19) |
| 2. Linha de possibilidade em 20 | −1% (−11 a +8) |
| 3. Descoberta lenta | −5% (−14 a +6) |
| 4. Admiração por conversa | −5% (−11 a +2) |
| 5. Pergunta sem flerte | −2% (−13 a +8) |
| 6. Admiração no interesse | −8% (−18 a +0) |
| 7. Mudanças 1, 4, 5 e 6 juntas | −3% (−10 a +5) |

Nenhuma mudança se distingue da variação do próprio motor. Uma diferença menor que cerca de 15% não apareceria aqui. Os tempos da rodada de vidas inteiras não servem para custo, porque o computador estava ocupado com outras coisas.

### Condições sobre Eva, Beatriz e Otávio

| Condição | Momentos em que podia agir | Agiu | Chegaram a uma conversa pessoal ou mais | Beijo |
|---|---:|---:|---:|---:|
| Só Eva deseja Otávio | 743 | 5% | 1 de 12 | 0 |
| Eva e Otávio se desejam | 1.946 | 4% | 5 de 12 | 0 |
| O mesmo, sem prudência | 1.305 | 14% | 9 de 12 | 0 |
| O mesmo, com o dobro | 1.828 | 1% | 2 de 12 | 0 |
| Eva e Beatriz se desejam e sabem | 2.971 | 4% | 8 de 12 | 0 |
| Eva deseja os dois | 1.347 | 4% | 0 de 12 | 0 |

Na quinta linha, cinco vidas tiveram ao menos um encontro marcado. Zero beijos em 12 vidas de 60 dias não prova que seja impossível.

## 11. Evidências de código

| Afirmação | Onde |
|---|---|
| Sem registro, a conversa não ensina apego nem confidência | `vits/story/moves.py:548` |
| Só `ensure` cria o registro | `vits/story/state.py:48` |
| Sem registro, afeto e confiança não se acomodam | `vits/story/bonds.py:102` |
| Admiração não entra no interesse por alguém | `vits/behavior/options.py:411` |
| Conversar não ensina admiração | `data/world/interactions.toml`, `conversar` |
| A linha da possibilidade é 0,30 | `vits/story/clocks.py:62` |
| Um relógio de corte por pessoa, um alvo por vez | `vits/story/clocks.py:254` |
| Sorteio fixo abaixo de 0,35 encerra a descoberta por aquela pessoa | `vits/story/openness.py:69` |
| Perguntar do passado é ato amoroso | `data/story_v03/relationships/moves.toml`, `perguntar_passado` |
| Confidenciar exige impulso de confessar, segredo próprio e confiança de 0,42 | `vits/story/moves.py:244` |
| Antes de um passo, a diferença lê idade, dinheiro e profissão, não mentoria | `vits/story/openness.py:28`, `vits/story/bonds.py:207` |
| Dever um favor reduz o sim a um passo amoroso | `vits/story/standing.py`, `answer` |
| 14 tipos de acontecimento da V0.4 não têm frase na crônica | `vits/story/narrator.py:29` |

## 12. Riscos de regressão

| Mudança | Quem mais é afetado | Risco | Como perceber |
|---|---|---|---|
| Registro de laço por conversa | toda a cidade: 112 registros a mais por vida | a admiração que nasce cai 45%; menos pares novos confiam | teste de admiração antes e depois; arquivos salvos maiores |
| Linha de possibilidade em 20 | os quatro pares que já formam casal | mais do mesmo | pares únicos, e não formações |
| Descoberta lenta | Eva, Beatriz e quem mais tem espaço para descoberta | muda uma decisão de personagem sem parecer | teste de orientação inalterada |
| Admiração por conversa | toda a cidade: +46% de admiração que nasce | admiração comum demais; elogios mais frequentes | contagem de elogios e de portas abertas |
| Pergunta sem flerte | amigos e quem recebeu um limite | ignora um limite pedido | teste de limite, que hoje falha com esta mudança |
| Admiração no interesse | amizades antigas | reforça quem já é próximo | conversas entre quem admira e não é amigo |
| As quatro juntas | toda a cidade | soma a perda de admiração e a falha com limites | os testes acima |

- **Versões antigas:** com as chaves desligadas, cinco dos sete diffs deixam o mundo idêntico ao de hoje. O da pergunta (5) não tem chave, e o pacote (7) a inclui.
- **Arquivos salvos:** nenhum diff muda o formato. Com cada mudança ligada, uma vida salva e reaberta a cada 15 dias termina idêntica à que nunca foi salva, em duas sementes de 60 dias.
- **Menores, parentes e orientação:** nenhum diff toca essas regras. Em todas as condições, nenhuma vida teve atração onde não podia.


## 13. Recomendações priorizadas

### Achados confirmados

1. A conversa cria afeto e confiança, e não cria apego nem confidência. O fluxo para em `story/moves.py:548`.
2. A admiração não entra na decisão de com quem falar.
3. Nenhuma das sete mudanças criou um par novo de casal.
4. Desejo e prudência convivem, e a prudência muda o comportamento sem apagar o desejo.
5. A dívida reduz o sim de quem deve. Quem ajudou não hesita por isso.
6. Beatriz e Otávio têm projetos e amizades próprios, com ou sem Eva.
7. Em 60 dias, os casais nascem de amizades já escritas. Sem elas, nenhum em 24 vidas.

### Hipóteses ainda abertas

1. Desconhecidos virariam casal em um ano de jogo.
2. Um registro de laço separado da acomodação guardaria apego sem apagar a admiração.
3. Um peso maior da admiração, só para quem ainda não tem intimidade, alimentaria a mentoria.
4. A descoberta lenta importaria em um ano de jogo.
5. A prudência quase nula de Beatriz vem da ficha, e não do cálculo.
6. Gostar de ser necessária e temer perder uma pessoa específica mudariam R10 e o recuo.

### Ordem recomendada

| Ordem | O que fazer | Tipo | Por quê |
|---:|---|---|---|
| 1 | Redesenhar o registro de laço sem ligar a acomodação da admiração | arquitetura pequena | é o bloqueio que afeta a cidade inteira |
| 2 | Revisar o diff da admiração por conversa | pronto para revisão | causa nova, sem efeito em romance |
| 3 | Refazer a pergunta pessoal, com chave e com limites respeitados | conteúdo e regra | abre confidência entre amigos |
| 4 | Fazer a admiração aproximar quem ainda não é amigo | arquitetura pequena | é o que falta para a mentoria |
| 5 | Fazer quem tem influência hesitar por tê-la | calibração | hoje a assimetria protege só um lado |
| 6 | Escrever as frases que faltam ao narrador | conteúdo | 14 tipos de acontecimento passam em silêncio |
| 7 | Decidir o sorteio da descoberta | decisão autoral | não é um ajuste técnico |
| — | Não baixar a linha de 30 | — | só aumenta os mesmos casais |

As correções 1 a 5 cabem na arquitetura atual, atrás de chaves. Separar as duas admirações, guardar como alguém se vê perto de cada pessoa e registrar o gosto de ser necessária exigem estados novos e dependem da sua decisão.

### Respostas aos critérios de aceite

| Pergunta | Resposta |
|---|---|
| 1. Por que Eva não desenvolve atração por Beatriz ou Otávio? | Por Beatriz, falta a descoberta e muita convivência. Por Otávio, falta convivência: conversam 10 vezes em 60 dias, e a primeira hora não chega à linha. |
| 2. É escolha ou restrição? | As duas. Orientação, temperamento e prudência são escolhas da ficha. O registro de laço, a admiração sem efeito e o sorteio fixo são restrições do motor. |
| 3. O que permitiria aproximação sem garantir? | Convivência que se sustente sozinha e uma amizade que deixe marca. Com horas impostas, a atração chega à linha em 11 a 24 de 40 sementes, conforme a direção, e não nas outras. |
| 4. Por que alguns casais se formam em quase todas as vidas? | Porque quatro pares já começam amigos na ficha. Apagar essa amizade zera os casais; dá-la a pares sorteados cria outros dez. |
| 5. Desejo e prudência ao mesmo tempo? | Sim. Otávio deseja Eva e avança em 99% das ocasiões sem prudência, 87% como no jogo e 28% com o dobro. |
| 6. Resultados contraditórios e coerentes? | Em parte. Deseja sem confiar e perde a admiração sem perder o desejo. Não distingue admirar a inteligência de admirar a posição. |
| 7. Crescimento profissional sem depender de romance? | Sim. Projetos e romance quase não se relacionam, e ela recusa exigências. |
| 8. O que é calibração e o que é arquitetura? | Calibração: linha de 30, sorteio de 35, peso da idade, peso da influência. Arquitetura pequena: registro de laço, admiração no interesse, pergunta pessoal. Arquitetura nova: duas admirações, autoimagem por pessoa, ser necessária. |
| 9. O que melhora sem destruir a V0.3.1? | A admiração por conversa, com chave desligada. As outras precisam de ajuste antes. |
| 10. O que só a autora decide? | A seção 14. |

## 14. Decisões reservadas à autora

1. Beatriz deve sentir o peso da diferença de idade como Otávio sente, ou a segurança dela é parte da personagem?
2. Uma descoberta sobre si pode ser impossível com certa pessoa por sorte, ou deve ser só mais lenta?
3. Duas pessoas que conversam há meses devem sentir falta uma da outra, mesmo sem confidência?
4. Admirar a inteligência e admirar a posição devem ser sentimentos separados?
5. Quem ensina, emprega ou abre portas deve hesitar mais antes de um passo amoroso?
6. Só sete pares livres começam com amizade escrita, e os casais saem deles. Outras pessoas também devem começar com alguma amizade?
7. Beatriz e Otávio são irmãos no cânone. O dossiê não menciona isso. Qual versão vale?
8. A Vera do cânone é bancária. A Vera artista ganha outro nome ou fica de fora?
9. Porto Vivo, Teatro Imperial, Fundação Marés, Helena e Álvaro entram na história?
10. O dossiê de Eva vira ficha do jogo ou continua como hipótese?

**Nenhuma correção foi aplicada ao motor principal.** Os sete diffs estão em `reports/v04/propostas/` e esperam sua revisão.

