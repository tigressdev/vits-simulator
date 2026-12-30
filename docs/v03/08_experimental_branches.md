# 08. Ramos experimentais

Um ramo é um "e se". Nenhum deles é cânone, e o programa nunca promove um ramo sozinho: isso depende da decisão de Helen, na página de revisão.

**Ramo** é uma alternativa de história. **Contrafactual** contraria algo já decidido, para medir quanto aquilo pesa. **Controle** desliga ou volta uma coisa, para comparar.

Rodar um deles: `python -m vits story comparar --line A --days 30 --b CT-A2`. Eles se combinam com `+`, quando não se contradizem.

Lista gerada de `data/story_v03` por `python -m vits.experiments.story_docs`. Para mudar o texto, mude os dados.

## A. Trinta e quatro anos

| Código | Tipo | Pergunta | O que muda | Não combina com |
|---|---|---|---|---|
| `CT-A1` Apego forte | controle | Quanto do retorno de Raul e Yara vem do apego? | Apego e compromisso dos dois no topo da faixa sugerida por Helen. | CT-A2 |
| `CT-A2` Apego fraco | controle | O casamento resiste quando a história em comum pesa menos? | Apego e compromisso cortados pela metade, e a história em comum sustenta só parte deles. | CT-A1 |
| `CT-A3` Casamento preservado por decisão autoral | controle | O que se perde e o que se ganha quando a autora proíbe o fim? | Raul e Yara podem brigar, separar-se por um tempo e trair, mas a união não se encerra. Toda vez que alguém tenta encerrar, o registro diz que foi a regra que impediu. | — |
| `CF-A0` E se o caso nunca tivesse existido | contrafactual | Quanto do casamento de Raul e Yara é resposta ao que houve na passarela? | Yara e Ivo trabalharam juntos na passarela e mais nada. As lembranças do caso, o segredo e as marcas somem. O cansaço de um casamento longo continua. | YI-A, YI-B, YI-C, YI-D, YI-E, YI-F, YI-G |

## B. A obra da passarela

| Código | Tipo | Pergunta | O que muda | Não combina com |
|---|---|---|---|---|
| `YI-A` Raul sabe há muito tempo | ramo | Como vive um casamento em que o segredo já foi contado e nunca mais mencionado? | Yara contou a Raul meses depois do fim. Ele fez uma pergunta e nunca voltou ao assunto. Aparece nas flores, nas concorrências que ele ganhou de Ivo e no jeito como corta o assunto. | YI-B, YI-C |
| `YI-B` Raul desconfia | ramo | O que uma dúvida de quinze anos faz com quem tem vergonha de perguntar? | Raul refez os horários daquela obra e a soma sobrou. Nunca disse nada. Continua sem certeza. | YI-A, YI-C |
| `YI-C` Raul descobre durante o jogo | ramo | O que acontece quando quinze anos chegam numa tarde só? | Há uma folha de anotações de Ivo dentro da caixa de plantas da passarela, no armário da cobertura. Quem abrir a caixa entende. Quando Raul abre, ninguém decidiu antes. | YI-A, YI-B |
| `YI-D` Marta sabe e escolheu calar | ramo | O que uma vereadora faz com uma informação que não quer usar? | Marta achou um canhoto de almoço para dois no bolso do paletó. Guardou a data, mandou o paletó para a lavanderia e votou pelo silêncio. Ivo não sabe que ela sabe. | YI-E |
| `YI-E` Marta não faz ideia | ramo | O que a confiança de um faz com a culpa do outro? | Marta confia em Ivo e já agradeceu a ele por aquela época. A frase ficou com ele. | YI-D |
| `YI-F` Para Yara não terminou de todo | ramo | O que uma admiração antiga ainda consegue mover? | Yara ainda sente por Ivo algo que não cabe em saudade de trabalho. Não pretende fazer nada com isso. | YI-G |
| `YI-G` Acabou, mas serve de alavanca | ramo | Um caso encerrado ainda pode assinar um documento? | Nada resta entre os dois além do que um poderia contar do outro. O silêncio sobre a estação deixa de ser só prudência técnica. | YI-F |

## D. Saída dupla

| Código | Tipo | Pergunta | O que muda | Não combina com |
|---|---|---|---|---|
| `IR-A` Mais controle | ramo | Quanto custa a uma pessoa não derramar nada? | Íris aperta as rotinas. Fala menos de si, recusa convites, organiza armários por validade. | IR-B |
| `IR-B` Risco e validação | ramo | E se a pessoa mais prudente da cidade quisesse, por uma vez, ser imprudente? | Íris busca novidade, gosta de ser olhada e aceita correr riscos calculados. Continua boa médica. Nada disto é apresentado como consequência obrigatória do que viveu. | IR-A, IR-F |
| `IR-C` Apego crescente a Raul | ramo | O que ela procura nele que não é dinheiro? | Já houve conversas longas depois das reuniões. Íris sabe que ele é casado, sabe a idade dele e sabe o que a cidade diria. Continua atendendo o telefone. Ela tem salário e não precisa dele para viver. | IR-E |
| `IR-E` Recolhimento | ramo | E se, por enquanto, a resposta dela a todo mundo for não? | Íris se recolhe. Não procura romance. Trabalha, dorme mal, devolve ligações dois dias depois. | IR-C, IR-D |
| `IR-F` Limites e recuperação | ramo | Como se comporta quem voltou a escolher onde sentar? | Íris fala, uma vez por semana, com uma colega de outra cidade que não pergunta mais do que ela quer dizer. Contou uma parte a Luca. Diz não sem explicar e sim sem conferir a porta. Isto não é cura nem prazo: é uma fase com apoio. | IR-B |
| `IR-H` Quando a lembrança acorda a pressa | ramo | E se, só para esta pessoa, lembrar aumentasse a vontade de novidade e de ser olhada? | Hipótese da autora para Íris, sem valor de regra: com as lembranças pesando, ela passa mais vezes pela vontade de novidade e pela vontade de ser vista, e um arrependimento não a afasta delas. Fora deste ramo, as lembranças não têm esse efeito. | IR-F |
| `CF-IR0` Íris antes da correção | controle | O que mudou, em números, quando a autora corrigiu a personagem? | A ficha volta aos valores anteriores, sem estados, sem a lembrança da noite e sem atração que cresce. Serve para comparar e para repetir os experimentos feitos antes. | IR-H, CT-IR1, CT-IR2 |
| `CT-IR1` A mesma Íris, sem estados | controle | A ficha nova sozinha basta, ou são os dias que fazem a diferença? | Fica a ficha corrigida. Some a passagem de um estado a outro. | IR-H, CT-IR2 |
| `CT-IR2` A mesma Íris, sem aquelas lembranças | controle | Quanto do que ela faz depende do que ela lembra? | Some o peso do atendimento, da noite e do hábito da cadeira perto da porta. Ficha, orientação e estados continuam iguais. | — |

## E. Duas da manhã

| Código | Tipo | Pergunta | O que muda | Não combina com |
|---|---|---|---|---|
| `IR-D` Íris e Ada | ramo | O que muda quando alguém segura a lanterna do outro? | Depois da primeira conversa houve outras. As duas já saíram para caminhar e nenhuma chamou aquilo de encontro. | IR-E |

## F. A oitava ponta

| Código | Tipo | Pergunta | O que muda | Não combina com |
|---|---|---|---|---|
| `NG-A` Havia outra pessoa | ramo | O que Noa sente quando entende que a promessa tinha concorrência? | Enquanto prometia assumir Noa, Gael mantinha outra relação, sem nome nesta história. Noa desconfiou tarde. | NG-B |
| `NG-B` Ele já tinha dado a palavra à mãe de Lua | ramo | O que Gael deve a cada uma das filhas, e a cada uma das mães? | Gael já estava comprometido com a mãe de Lua quando se envolveu com Noa. Noa soube quando Lua já andava. | NG-A |
| `NG-C` Raul sabe tudo | ramo | Por que um homem que sabe financia a campanha do pai da neta? | Noa contou ao pai quem era. Raul escolheu a reputação da família e, anos depois, o candidato. | NG-D |
| `NG-D` Raul sabe uma parte | ramo | O que um homem acostumado a comprar respostas faz com meia resposta? | Raul sabe que o pai de Sol é da cidade e desconfia de quem seja. Nunca pediu confirmação. | NG-C |
| `NG-E` Vera viu nos registros | ramo | O que uma bancária faz com o que o sigilo a proíbe de dizer? | No arquivo morto do banco há um depósito de Gael para Noa, de dez anos atrás, com a palavra enxoval. Vera leu porque era o trabalho dela. O sigilo também é. | — |
| `NG-F` O depósito do dia cinco | ramo | Ajuda sem assinatura é cuidado ou covardia? | Todo mês Gael tenta decidir se deixa dinheiro para Sol sem dizer que foi ele. Noa sabe de onde vem e nunca agradeceu. | — |
| `CF-NG0` E se Noa e Gael nunca tivessem se envolvido | contrafactual | Quanto da desconfiança de Noa por Tomás foi escrita por outra pessoa? | Sol tem outro pai, que Noa nomeia sem baixar a voz. Não houve promessa quebrada, linha em branco nem silêncio na família. Sol e Lua deixam de ser irmãs só neste cenário. | NG-A, NG-B, NG-C, NG-D, NG-E, NG-F |

## G. A contadora

| Código | Tipo | Pergunta | O que muda | Não combina com |
|---|---|---|---|---|
| `CF-G1` E se não houvesse dívida | contrafactual | Sem o dinheiro, sobra um casal ou some o assunto? | A primeira Vitcoin foi comprada com dinheiro de Tomás. Não há recibo. A atração, a falta de nome e o resto continuam. | — |
| `CT-G3` Apresentada pelo nome | controle | O que muda em Noa quando ninguém mais precisa adivinhar? | No domingo anterior ao primeiro dia, Tomás apresentou Noa à avó como namorada. Usou a palavra. Errou o sobrenome e corrigiu. | — |
| `CT-R1` Inês e Davi às claras | controle | Um casal que se dá bem também rende história? | Inês e Davi assumiram o namoro na semana seguinte à greve. As duas famílias já disseram tudo o que tinham para dizer. A mão que ela soltou foi conversada. | — |

## H. Dom Otário

| Código | Tipo | Pergunta | O que muda | Não combina com |
|---|---|---|---|---|
| `T-A` Dora volta | ramo | O que ele faz diante de alguém que já conhece o truque? | Dora, 25 anos, ex-namorada de Tomás, passa pela cidade para assinar um documento. Existe só neste cenário. | — |
| `T-B` Sílvia e o elevador | ramo | Quem conquista quem, quando ela paga a conta? | Sílvia, 42 anos, divorciada, vem do meio em que Tomás gostaria de ter nascido. Convida, escolhe a mesa e vai embora cedo. Existe só neste cenário. | — |
| `T-C` Olga diz não | ramo | O que acontece com o conquistador quando nada do que ele sabe fazer funciona? | Olga, 29 anos, engenheira em vistoria, responde o que lhe perguntam e nada além. Mantém limites, não se ofende e não acha graça por educação. Existe só neste cenário. | — |
| `CF-T1` E se ele admirasse mais e procurasse menos | contrafactual | Menos fome de novidade basta, ou é a admiração que segura? | Tomás começa com mais admiração e respeito por Noa e com menos busca de novidade. O resto da ficha não muda. | — |

## I. Conselho Fiscal

| Código | Tipo | Pergunta | O que muda | Não combina com |
|---|---|---|---|---|
| `N-A` Gael veio antes do não | ramo | O não a Luca foi só por causa de Luca? | Nina já tinha reparado em Gael quando Luca ajoelhou na feira. Não fez nada com isso. Sabe que reparou. | N-B |
| `N-B` Gael veio depois | ramo | O que cresce primeiro: a atração ou a oportunidade? | Nina não pensava em Gael. Depois da conversa no coreto passou a reparar quando ele chega, e não gosta de reparar. | N-A |
| `N-C` Cauê, aos poucos | ramo | Compatibilidade também é romance? | Nina e Cauê já trabalham juntos de madrugada, duas vezes por semana. Ela começou a chegar antes da hora. | N-E |
| `N-D` Luca aprende a perguntar | ramo | Alguém muda por causa de um não? | Luca entendeu que pediu diante de todo mundo porque tinha medo de perguntar em particular. Pediu desculpa sem pedir nada junto. | N-E |
| `N-E` Nenhum dos três | ramo | E se a proposta mais interessante for o aluguel da loja? | Nina decide que a próxima assinatura dela é num alvará. Não está triste nem à espera. | N-C, N-D |
| `N-F` O dinheiro chega antes | ramo | Quem ela escolhe quando não precisa de ninguém para pagar o forno? | Um pedido grande de um hotel rendeu a Nina o valor de seis meses de feira. Quem a ajudava com a conta deixou de ser necessário para a conta. | — |
| `N-G` Nina e Íris | ramo | O que acontece quando a quarta possibilidade não estava na lista? | Nina também se interessa por mulheres e começou a levar pão ao ambulatório no fim do turno de Íris. Continua hipótese: não apaga nem substitui Luca, Cauê e Gael. | — |
| `CF-N0` E se ela já tivesse a loja | contrafactual | O não era para Luca ou para a vida que vinha com o sim? | Nina já era financeiramente independente quando Luca pediu. Ela disse que a resposta também teria prazo. O medo de se perder no projeto do outro pesa menos. | N-F |

## J. Ida e volta

| Código | Tipo | Pergunta | O que muda | Não combina com |
|---|---|---|---|---|
| `AT-A` Presos um ao outro, cada um na sua calçada | ramo | O que mantém separadas duas pessoas que já não têm quem as separe? | O afeto é grande e o hábito da distância é maior. Os dois acham que já é tarde para dar trabalho. | AT-E, AT-F |
| `AT-B` Cartas durante décadas | ramo | Pode existir um casamento inteiro dentro de envelopes? | Eles nunca pararam de escrever. Uma carta por estação do ano, entregue em mãos por ninguém. Ninguém da família sabe, e as cartas existem. | — |
| `AT-C` Alguém de casa sabia | ramo | O que se deve a quem soube e não disse? | O marido de Amália sabia. Deixava a janela da frente aberta às terças e nunca explicou. Ela só entendeu depois do enterro. | — |
| `AT-D` A chave foi guardada de propósito | ramo | Proteger alguém sem contar é proteger ou mandar? | Naquela noite Amália tirou a chave do bolso de Téo e a escondeu no piano, para que os papéis dos ferroviários não caíssem na mão errada. Nunca contou a ele. Ele se culpa há quarenta e um anos. | — |
| `AT-E` Uma segunda estação | ramo | Como se começa de novo aos setenta e seis? | Os dois já voltaram a conversar na orla, às claras, e nenhum tem pressa nem plano de fingir que não quer. | AT-A, AT-F |
| `AT-F` Amigos, enfim | ramo | Um grande amor pode terminar em amizade sem virar derrota? | O romance acabou no lugar certo. O que os dois querem agora é companhia e a versão um do outro. | AT-A, AT-E |
| `AT-G` Um dos dois não chega a contar | ramo | O que fica de uma pergunta quando a única pessoa que sabia a resposta morre? | No quadragésimo dia Téo morre dormindo. O que ele e Amália não tiverem dito até lá não será dito. | — |
| `CF-AT0` E se Téo achasse as cartas dela | contrafactual | O que muda quando o silêncio do outro vem com data? | Há vinte dias Lia pediu a Téo que consertasse a tampa do banco do piano. Dentro havia sete cartas para ele, escritas por Amália e nunca enviadas. Ele leu, fechou e consertou a tampa. | — |

## K. A terceira gaveta

| Código | Tipo | Pergunta | O que muda | Não combina com |
|---|---|---|---|---|
| `K1` A reserva secreta | ramo | Guardar uma saída é egoísmo quando a casa toda está no vermelho? | Beatriz separou comissões durante oito anos. O dinheiro resolveria o telhado. Ela não conta porque aquele dinheiro não é dinheiro, é uma porta. | — |
| `K2` O homem que ela não escolheu | ramo | O que se sente por alguém que ficou bem sem nós? | Jonas, afinador de pianos, volta para um trabalho de algumas semanas. Está casado e é feliz. Beatriz o deixou por um casamento respeitável. Ele existe só neste cenário. | — |
| `K3` Orgulho e coisa mais feia | ramo | Como se dá a uma filha a liberdade que não se teve, sem mandar na liberdade? | Beatriz ama Lia e entra em conflito quando a vê livre. Alterna incentivo e controle, percebe, pede desculpa e repete menos. Lia tem onze anos: o ramo trata de limites, escuta e autorização de passeio. | — |

## L. O terceiro lugar

| Código | Tipo | Pergunta | O que muda | Não combina com |
|---|---|---|---|---|
| `L1` Era Otávio | ramo | O que Vera faz quando o sobrenome daquele homem entra em casa pela mão do sobrinho? | O homem que prometeu era Otávio Valença. Ele dizia que o casamento estava no fim. Inês tinha três anos e Tomás ia nascer. Vera nunca contou. Hoje o sobrinho dela ama a filha dele. | L2 |
| `L2` Era alguém de fora | ramo | A história de Vera precisa de um rosto conhecido para importar? | O homem se chamava Álvaro, armador, hoje com 54 anos. Volta à cidade por causa de um cais. Existe só neste cenário. | L1 |
| `L3` Uma das certezas está errada | ramo | O que fazer com uma carta que chega vinte e quatro anos depois? | Vera acredita que ele nunca escreveu. Escreveu uma vez. Lídia recebeu, leu o remetente e guardou para poupar a filha. A promessa continua quebrada. Só o silêncio não era dele. | — |

## M. Sem aspas

| Código | Tipo | Pergunta | O que muda | Não combina com |
|---|---|---|---|---|
| `O-A` Ela descobriu a história com Vera | ramo | Quem saiu de casa e quem foi posto para fora da história? | Doze anos atrás a mulher de Otávio achou a prova de uma promessa que ele tinha feito a outra. Pediu a verdade. Ele deu uma versão, e deu a mesma versão à praça. | O-B |
| `O-B` A assinatura dela | ramo | Uma traição sem amante é mais fácil de contar? | Otávio usou a assinatura da mulher para hipotecar a prancheta e a parte dela da casa, e chamou de gestão. Quando ela descobriu, ele falou de nervos. | O-A |
| `O-C` Cecília volta | ramo | O que dois filhos adultos fazem com a mãe que lhes contaram? | A mãe de Inês e Tomás se chama Cecília neste cenário. Volta com cópias, em papel carbono, de tudo o que escreveu. Existe só aqui. | — |
| `O-D` O professor de cadeiras | ramo | O que ele condena em Tomás que não reconhece em si? | Ao longo dos anos Otávio se aproximou de mulheres adultas bem mais novas do que ele, sempre como mestre de alguma coisa. Ele chama isso de formação. | — |
| `O-E` O verniz e a outra garrafa | ramo | Quem protege um segredo que todos já sentiram pelo cheiro? | Otávio bebe escondido na oficina. O problema é tratado como saúde e como segredo de família, com vergonha, tentativas e recaídas. Não explica o caráter dele nem as mentiras. | — |
| `O-F` Um amigo de ateliê | ramo | O que ele perdeu quando decidiu quem era? | Na juventude Otávio e Renato viveram uma relação importante, que Otávio chama de amizade. Renato, 53 anos, passa pela cidade para montar um cenário. A orientação de Otávio não tem relação com mentira, álcool ou vaidade: é outra coisa que ele nunca disse em voz alta. | — |
