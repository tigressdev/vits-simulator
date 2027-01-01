# Dossiê de Eva, episódios 1 a 8: requisito, mecanismo e lacuna

O dossiê entrou como intenção autoral e fonte de testes. Os episódios **não** foram escritos no jogo e nenhum resultado é forçado para repeti-los. Situação: **coberto**, **calibrar**, **novo** (código desta frente, desligado por padrão) ou **fora** (espera decisão).

## Primeiro, o que não bate com o cânone

Nada foi alterado. O laboratório usa as fichas do repositório.

| Dossiê | Repositório | Efeito |
|---|---|---|
| Parentesco entre Beatriz e Otávio não fixado | São irmãos, filhos de Amália | O motor já bloqueia romance entre os dois. A rivalidade "romântica" por Eva seria entre irmãos |
| Vera é artista, tem oficina e é mãe de Nina | Vera é caixa e analista de crédito do Banco da Lua. Nina é filha de Rosa e padeira | Muda profissão, renda e uma família inteira |
| Otávio é rico e influente | A casa Valença está hipotecada e só Beatriz sabe a soma. Otávio restaura móveis, "ninguém o leva a sério" | O prestígio dele no motor vem do sobrenome, não do dinheiro |
| Beatriz é atriz | Formada em Direito, leiloeira | Dá para somar as duas coisas, se a autora quiser |
| Cecília Amaral, cerca de 40 anos | Já existe Cecília, 50, mãe de Inês e Tomás, em ramo experimental | Dois nomes iguais na história de Otávio |
| Álvaro Ferraz, empresário | Já existe Álvaro, 54, armador, ligado a Vera em ramo experimental | Nome repetido |
| Eva ambiciosa, vaidosa, atenta a prestígio | Justiça 0,94, autonomia 0,78, reconhecimento 0,46, medo de ser comprada | As duas podem conviver. O peso é decisão da autora |
| Teatro Imperial, Fundação Marés, Porto Vivo | Não existem | Ficaram fora |

## Direções explícitas da autora

| Direção | Mecanismo atual | Lacuna | Risco | Teste | Aprovação |
|---|---|---|---|---|---|
| 1. Ambiciosa, e com interesse genuíno | motivações, ambição e afeto são contas separadas | Coberto. O perfil do dossiê entra só em `P4-PERFIL` | Reduzir Eva a interesse | laboratório, versões "Eva do dossiê" | Pesos da ficha |
| 2. Quem ela se torna perto deles, e quem eles são | confiança que fica (`V4-R`) de um lado, curiosidade e afeto do outro | Novo, em parte. O motor não guarda "a versão de mim perto dela" | Inventar uma medida sem necessidade | EVA-01 | Manter assim ou criar a dimensão |
| 4. Mentora com intimidade gradual | cada passo pede um novo acordo | Coberto. Conversa sobre sensações não existe como ação | Mentoria virar caminho para romance | EVA-06 | Escrever ou não essa cena |
| 5. Beijo e recuo consciente | pedir espaço depois de qualquer passo | Coberto | Punir quem recua | EVA-04 | |
| 6. Festa com repercussão | ocasiões, boatos e testemunhas | Coberto | | EVA-20 | |
| 7. Noa fora de cena | os cenários de Eva não a convidam | Noa mora com Eva e continua viva no mundo. "Fora de cena" vale para a história, não para a casa | Apagar uma personagem do mundo | convidados dos cenários | Confirmar esta leitura |
| 9. Sem monogamia, ciúme ou triângulo automáticos | interesses independentes; ciúme só nasce de um vínculo | Coberto | | EVA-05 | |
| 10. Os outros têm vida própria | todos decidem pelo mesmo motor | Coberto | Todos girarem em torno de Eva | EVA-18 e contagem de atraídos por Eva | |

## Psicologia que deve emergir (§5)

| Mecanismo | Situação | Observação |
|---|---|---|
| Prestígio não é atração | Calibrar | Em Otávio e em outros que valorizam reconhecimento e tradição, prestígio ainda pesa um pouco na atração. Vem da V0.3.1. A autora decide se esse peso deve ir a zero |
| Atração não é compromisso | Coberto | |
| Admiração e julgamento moral divergem | Novo | `carry.revise` |
| Mentoria não é propriedade | Coberto, em parte | Quem perde atenção pode sentir falta dela e não faz nada contra o outro. **Fora:** o motor não distingue "gostar de ser necessária" |
| Recusa não é reforço | Coberto | |
| Interpretação divergente | Coberto | Sete leituras gerais. "Ultrapassei uma fronteira" e "perdi controle" não têm nome próprio |
| Independência depende de oportunidade, recurso e habilidade | Novo | A oportunidade só vem de quem já respeita o trabalho. Dinheiro para tocar o projeto não é exigido |
| A vida dos outros continua | Coberto | |
| Caráter não se resolve em uma cena | Coberto | Uma descoberta desgasta a admiração aos poucos |

## Os vinte casos

| ID | Onde é testado | Como |
|---|---|---|
| EVA-01 | `test_being_heard_leaves_confidence_and_no_attraction` | isolado, com três pares diferentes |
| EVA-02 | laboratório, "afeto por Beatriz, sem desejo" | frequência |
| EVA-03 | `test_v04`: atenção e afeto não são a mesma ausência | isolado |
| EVA-04 | `test_a_step_back_after_closeness_is_no_punishment_and_no_promise` | isolado |
| EVA-05 | `test_two_interests_live_side_by_side` | isolado e frequência |
| EVA-06 | `test_after_a_limit_there_is_no_reason_to_insist` | isolado e frequência |
| EVA-07 | `test_v04`: uma ocasião pode ser recusada; `test_confidence_is_one_more_reason_for_ones_own_work` | isolado |
| EVA-08 | `test_v031`: quem foi usado passa a desconfiar | isolado. Vera e a oficina do dossiê não existem no jogo |
| EVA-09 | `test_charm_opens_no_door` | isolado. Cecília e o Teatro não existem |
| EVA-10 | `test_v04`: parar de procurar não cria atração em quem era procurado | isolado. O motor não tem ação de sabotagem |
| EVA-11 | `test_learning_of_a_harm_wears_admiration_and_leaves_attraction_alone` | isolado, com dano hipotético |
| EVA-12 | `test_v04`: um fato, um papel e uma leitura por pessoa | isolado |
| EVA-13 | `test_a_whole_life_in_the_lab_repeats_and_survives_saving` | oito dias, salvo no meio |
| EVA-14 | `test_v04`: assinaturas da V0.3 e da V0.3.1; `tests/golden.py`: V0.2 | exato |
| EVA-15 | laboratório | 16 sementes por versão |
| EVA-16 | `test_an_opportunity_is_never_a_reason_to_say_yes_to_love` | isolado |
| EVA-17 | `test_prestige_makes_nobody_attractive` | isolado. Mede o gosto individual, com o peso de prestígio de Eva em zero |
| EVA-18 | dentro do teste de EVA-13, e contagem no laboratório | |
| EVA-19 | `test_confidence_does_not_freeze`; `test_v04`: persistência com 60 dias de ausência | isolado |
| EVA-20 | dentro do teste de EVA-13 | |

## Os doze contrafactuais

| Nº | Situação | Neste laboratório |
|---|---|---|
| 1, 2, 3, 4, 5, 10, 11 | mentora sem atração; Otávio sem interesse; desejo com decepção; afeto sem desejo; só o projeto; outros círculos; os dois discordam | medidos como frequência nas vidas |
| 8, 9 | Beatriz ou Otávio se afastam | medidos como limite pedido por qualquer um |
| 7 | Eva não é contratada | aproximado por "o trabalho avança e ninguém se oferece" |
| 6 | Vera recusa e o projeto muda de bairro | **fora**: depende de Vera artista e de Porto Vivo |
| 12 | História do teatro sem escândalo | **fora**: depende do Teatro Imperial |

## Riscos

- As versões "Eva do dossiê" já começam com admiração escrita. O que acontece nelas não descreve a Eva do jogo.
- O laboratório aumenta as ocasiões com Beatriz e Otávio. Ele mostra o que pode acontecer quando há convivência, não o que é provável no jogo.
- A confiança que fica é uma dimensão nova. O dossiê pede revisão antes de mudar esquema ou pesos: ela existe só com a chave ligada.
- Aprovar a ficha do dossiê sem resolver Vera, Nina e as duas Cecílias criaria contradições em cenas já escritas.
