"""What the reachability audit concludes, in words. The numbers of the page come from ``reach_report``; these sentences were
written after reading them. PENDING marks a sentence that waits for a run: the page refuses to be built while one is left."""
from __future__ import annotations

PENDING = "PENDENTE"

KEY = [("obs", "Vidas inteiras simuladas, com as regras da V0.4 e sem nada imposto além do cenário."), ("ctl", "Uma condição escrita no primeiro dia, uma regra trocada ou horas impostas entre duas pessoas. Só existe no laboratório."),
       ("calc", "As regras do jogo perguntadas direto, sem rodar a cidade."), ("prog", "O que está escrito no código ou nas fichas."), ("hip", "Uma leitura ou proposta que ainda não foi testada, ou que depende de Helen.")]

NAMES = {"C0": "Controle", "R02": "Química alta com Otávio", "R03": "Só Eva deseja Otávio", "R04": "Eva e Otávio se desejam", "R04-sem-prudencia": "Os dois se desejam, sem prudência", "R04-mais-prudencia": "Os dois se desejam, o dobro de prudência",
         "R04B": "Eva e Beatriz se desejam", "R05": "Eva deseja os dois", "R06": "Eva deseja Beatriz e descobre o caso do lote", "SEM-EVA": "A cidade sem Eva", "SEM-ESCRITO": "Sem atração escrita na ficha", "ESCRITO-SORTEADO": "Atração escrita em pares sorteados", "SEM-FICHA": "Sete pares começam como desconhecidos", "FICHA-SORTEADA": "A ficha desses pares em pares sorteados",
         "I-laco": "Amizades também deixam laço", "I-limiar": "Pouca atração já conta", "I-porta": "Descoberta mais lenta em vez de fechada", "I-admira": "Conversa também mostra competência", "I-pergunta": "Perguntar da vida de alguém sem flerte", "I-procura": "Admirar também aproxima", "I-juntos": "Quatro mudanças juntas",
         "J0": "Controle, com as fichas do jogo", "J-juntos": "Quatro mudanças juntas, com as fichas do jogo"}

FIVE = [
    ("Conversar não cria apego nem confidência", "ctl", "Dois adultos sem nada escrito sobre o outro podem conversar três vezes por semana durante 90 dias. O afeto chega a 87 e a confiança a 73, em 100. Apego, esperança e confidência ficam em zero, porque o motor só guarda esses sentimentos para quem já tem um registro de laço."),
    ("Admirar não aproxima", "calc", "Com admiração zero ou 80, a vontade de Eva de conversar com Beatriz é a mesma. A admiração não entra em nenhuma das duas contas que decidem com quem alguém fala."),
    ("Os casais da cidade começam na ficha", "ctl", "Entre 84 pares possíveis, só quatro viraram casal em 40 vidas. Os quatro já começam com amizade escrita dos dois lados. Quando essa amizade é apagada, não nasce nenhum casal em 24 vidas de 60 dias."),
    ("Metade das descobertas é decidida por um sorteio fixo", "calc", "Eva e Beatriz só podem se atrair se descobrirem algo sobre si. Um sorteio feito uma vez por semente impede que a descoberta de Eva venha por Beatriz em 51% das vidas, e a de Beatriz por Eva em 59%, seja qual for a convivência. Outra pessoa ainda poderia despertá-la."),
    ("A distância entre sentir e agir é uma linha só", "prog", "Atração abaixo de 30 não existe para o relógio que leva alguém a dar um passo. No primeiro dia, nenhuma conversa, confidência ou encontro leva Eva, Beatriz ou Otávio até essa linha, em nenhuma de 1.000 sementes."),
]

ZERO = [
    ("ctl", "Afeto, confiança e familiaridade nascem de qualquer boa conversa. Admiração não nasce de conversa nem de desabafo: só de ajuda, aula ou outro ato específico."),
    ("ctl", "Apego e confidência só nasceram com dois atos: contar um segredo e perguntar do passado. Os dois criam o registro de laço. O primeiro exige ter um segredo próprio e um impulso de confessar. O segundo é tratado como passo de corte."),
    ("ctl", "Desabafar três vezes por semana durante 90 dias deixa confidência zero. É a incoerência mais clara encontrada nesta parte."),
    ("ctl", "Sem registro, o afeto também não se acomoda. Passa de 87 em três meses e não cai com o silêncio. Com registro, fica em 46 e se comporta como uma amizade comum."),
    ("obs", "Na cidade acontece igual. Em 24 vidas, 1.180 pares começaram sem registro e conversaram pelo menos oito vezes. Contando cada lado, 1.587 terminaram sem registro e nenhum desses tem apego. Entre os 773 que ganharam registro, 76% têm."),
    ("obs", "Conviver não garante gostar. Nesses mesmos lados, 57% chegam a um afeto de 30, 49% a uma confiança de 30 e 33% a uma admiração de 20. Em 11% não fica quase nada, e em outros 11% o afeto termina negativo."),
    ("ctl", "O resultado foi o mesmo para uma dupla da mesma idade, para mentora e aluna, para duas pessoas que não poderiam se amar e para duas que poderiam. A limitação é do motor, não de Eva."),
]

BREAKS = [
    ("Conversam", "Afeto, confiança e familiaridade sobem. O caminho funciona.", "data/world/interactions.toml, conversar"),
    ("O encontro termina", "O motor pergunta se já existe um registro de laço ou uma relação amorosa. Se não existe, pula apego, esperança, desejo e confidência.", "vits/story/moves.py:548"),
    ("Falta o registro", "Só o criam atração inicial de 20 ou mais, laço escrito, segredo, recusa ou ato amoroso. Conversa e desabafo não estão na lista.", "vits/story/state.py:48"),
    ("A noite passa", "Sem registro, os sentimentos não se acomodam e a ausência não pesa.", "vits/story/bonds.py:102"),
    ("Decidem com quem falar", "Contam afeto, atração, familiaridade e até ressentimento. Admiração não conta.", "vits/behavior/options.py:411"),
    ("Querem se conhecer melhor", "Perguntar do passado está na lista de atos amorosos. Entre amigos, a opção não aparece.", "data/story_v03/relationships/moves.toml, perguntar_passado"),
]

COUPLES = [
    ("obs", "São três contagens diferentes. Pares únicos: 4 de 84 possíveis. Formações somadas: 103 em 40 vidas. Vidas com pelo menos um casal novo: todas as 40."),
    ("obs", "Os avanços também se concentram. Dos 4.007 avanços entre pessoas livres, 3.990 foram desses quatro pares. Só Eva e Nilo somam 2.712."),
    ("obs", "Ter atração escrita dos dois lados não garante o casal. Amália e Téo se desejam até o fim nas 40 vidas e nunca se aproximam. Gael e Nina também não."),
    ("obs", "Davi e Eva começam sem atração escrita e viram casal em 8 vidas. Mas não começam do zero: a ficha já dá aos dois um afeto de 48 e 44 e uma confiança de 60 e 56."),
    ("obs", "O caminho para na vontade, e não no sentimento. Cauê passa a desejar Rosa em 26 vidas, Davi passa a desejar Eva em 26 e Téo passa a desejar Lídia em 16."),
]

START = [
    ("ctl", "Apagar só a atração escrita não muda quem forma casal. As formações caem de 60 para 38, sempre nos mesmos quatro pares. A atração renasce da amizade, que continuava escrita."),
    ("ctl", "Dar só atração a pares sorteados quase não cria casais: 3 em 168 chances, todos Davi e Eva, que já eram amigos na ficha."),
    ("ctl", "Apagar a ficha inteira de sete pares, com afeto e confiança, acaba com os casais novos: zero em 24 vidas. A diferença é de 2,5 casais por vida."),
    ("ctl", "Dar essa ficha inteira a pares sorteados cria 15 casais em 10 pares diferentes. Todos estavam entre os sorteados. Beatriz aparece em dois deles, com Gael e com Cauê."),
    ("ctl", "A ficha é necessária em 60 dias, e não garante nada. Nos pares originais, ela vira casal em 36% das chances. Nos sorteados, em 9%. O resto depende de quem são as duas pessoas e da rotina delas."),
    ("ctl", "Sem a ficha desses pares, Eva fica sem romance nas 24 vidas e termina praticamente os mesmos projetos."),
]

LAYERS = [
    ("prog", "O motor guarda quatro coisas separadas: por quem alguém poderia se atrair, o que já sabe sobre si, o quanto uma pessoa específica o atrai e a vontade de agir. Nenhum teste mudou a primeira."),
    ("ctl", "Eva soube que poderia se atrair por mulheres em 17 de 40 sementes. Em 6 dessas, soube e não se atraiu por Beatriz. Descobrir não obriga a desejar."),
    ("ctl", "Nas outras 23 sementes, nada do que Eva e Beatriz vivam entre si muda isso. O sorteio fixo já tinha fechado essa porta."),
    ("ctl", "Assim que a atração passa da linha, a pessoa vira possibilidade no mesmo dia. O motor não tem um tempo de dúvida entre sentir e considerar."),
    ("calc", "Considerar ainda não é agir. Com atração 60 e sem o impulso do dia, a chance de um passo é de cerca de 1%."),
]

CARE = [
    ("calc", "Desejo e prudência existem ao mesmo tempo. Com o mesmo desejo, Otávio avança em 99% das ocasiões sem prudência, em 87% como no jogo e em 28% com o dobro dela."),
    ("calc", "Em Beatriz a prudência quase não freia o avanço: 100% como no jogo e 99% com o dobro. É uma diferença entre as fichas dos dois, e merece revisão."),
    ("calc", "Aceitar um café não é aceitar um beijo. Quem não sente nada aceita o café em cerca de 9 de cada 10 convites e o beijo em pouco mais de 1 de cada 10."),
    ("ctl", "Recuar não é punido. No dia da recusa, nenhum dos dois perde afeto, confiança, admiração ou respeito, e ninguém ganha ressentimento. Depois de um mês sem contato, a esperança dos dois tinha caído quase pela metade, e o desejo continuava ali."),
    ("ctl", "Um limite fecha todos os passos amorosos por um tempo. Isso continuou valendo em cinco das seis mudanças testadas uma a uma. A exceção é a pergunta sem flerte."),
    ("calc", "Dever um favor protege quem deve. Quando Eva sente alguma coisa por Otávio e deve algo a ele, a chance de aceitar um beijo cai de 52% para 15%, com o motivo “não quer que pareça pagamento”. Com Beatriz, cai de 55% para 16%."),
    ("calc", "Quem ajudou não hesita por isso. A chance de um sim de quem fez o favor é a mesma com e sem a dívida, e doze aulas não mudam a hesitação de Beatriz antes de um passo."),
]

ALONE = [
    ("ctl", "Beatriz termina 1,7 projeto em 60 dias com Eva na cidade e 1,6 sem ela. Otávio termina 3,2 nos dois casos. As horas de trabalho e de criação dos dois quase não mudam."),
    ("ctl", "Sem Eva, os dois conversam um pouco mais com os outros: Beatriz passa de 390 para 416 conversas, e Otávio de 423 para 435. Nenhum dos dois fica parado à espera dela."),
    ("obs", "Beatriz soube que poderia se atrair por mulheres em 4 de 24 vidas. Em 3 delas, foi por causa de Vera, e não de Eva."),
    ("ctl", "Os sentimentos deles também vão para outras pessoas, mas raramente. Beatriz se interessou por Vera em 2 vidas e por Luca em 1. Otávio se interessou por Lídia em 1 e, sem Eva na cidade, por Bia em 2."),
    ("ctl", "Nenhum dos dois teve intimidade com alguém em 48 vidas, com ou sem Eva. A autonomia de projetos e amizades está demonstrada. A autonomia amorosa existe na regra, como mostra o teste logo abaixo, e não apareceu na cidade."),
    ("obs", "Romance e trabalho não competem em Eva. As horas de romance vão de 5 a 86 por vida, e o número de projetos quase não acompanha essa variação (correlação de −0,13)."),
    ("obs", "Eva recusa favores com condição. Aceitou 16 das 17 oportunidades livres e recusou 8 das 9 que vinham com alguma exigência, cinco delas de Otávio."),
    ("obs", "Uma vida sem romance é possível e rara: 1 em 24. Nela, Eva terminou dois projetos."),
]
CONFIRMED = [
    ("ctl", "Uma relação que não existia pode ganhar afeto, confiança e familiaridade só com conversa. Apego e confidência não: param em vits/story/moves.py:548, porque falta o registro de laço."),
    ("obs", "Em 24 vidas da cidade, nenhum lado sem registro terminou com apego. Eram 1.587."),
    ("calc", "Admirar alguém não aumenta a vontade de conversar com essa pessoa. A admiração não está na conta."),
    ("obs", "Os casais novos vieram sempre dos mesmos quatro pares, inclusive com as sete mudanças."),
    ("ctl", "Em 60 dias, nenhum casal nasce de duas pessoas que começam como desconhecidas. Sem a amizade escrita, foram zero em 24 vidas. Com ela em pares sorteados, foram 15 casais em 10 pares."),
    ("ctl", "Desejo e prudência existem juntos. Quando Eva e Otávio já se desejam, ele e ela agem em 4% dos momentos em que poderiam. Sem o peso da diferença, em 14%. Com o dobro, em 1%."),
    ("ctl", "Desejar não basta. Em sete condições com desejo escrito no primeiro dia, de um lado ou dos dois, ninguém chegou a um beijo com Beatriz ou Otávio em 60 dias."),
    ("ctl", "Recuar não traz punição automática, e um limite fecha os passos amorosos."),
    ("calc", "A assimetria de influência existe só de um lado. Quem deve um favor aceita menos um passo amoroso. Quem ensinou ou ajudou não hesita mais por ter essa vantagem."),
    ("obs", "Beatriz e Otávio têm projetos e amizades que não dependem de Eva."),
    ("prog", "Nenhum teste mudou a orientação de ninguém. Desligados, cinco dos sete diffs propostos deixam o mundo idêntico ao de hoje. O da pergunta não tem chave, e o pacote com quatro mudanças a inclui: esses dois mudam o jogo assim que entram."),
]
OPEN = [
    "Desconhecidos talvez virem casal em um ano de jogo. As vidas testadas têm 60 dias.",
    "Um laço que guarde apego sem apagar a admiração resolveria o primeiro bloqueio sem a perda vista no teste. Esse desenho ainda não foi escrito nem medido.",
    "Se a admiração pesasse mais, a mentoria se alimentaria sozinha. O peso testado foi pequeno demais para responder.",
    "Trocar a porta fechada da descoberta por uma descoberta lenta pode importar em um ano de jogo. Em 60 dias, mudou 5 vidas de 24 e nenhum resultado.",
    "A prudência quase nula de Beatriz pode ser da ficha ou do cálculo. Só foi medida com ela já desejando Eva.",
    "Beatriz desejou Eva em 1 de 24 vidas sem nada imposto. Uma vida só não diz com que frequência isso acontece.",
    "Gostar de ser necessária e temer perder uma pessoa específica não existem no motor. Não se sabe se fariam diferença.",
]
CHANGES = {
    "I-laco": {"patch": "1-laco.patch", "mark": "ajuste", "verdict": "Ajustar antes de aprovar", "why": "Se cinco boas conversas criassem um registro de laço, amizades novas poderiam deixar apego e confidência.",
               "saw": "Funciona para o que promete. Por vida, 13 pares a mais ganham apego e 19 a mais ganham confidência. Some a incoerência do afeto acima de 80 sem nenhum apego, que hoje acontece 11 vezes por vida.",
               "city": "Os casais não mudam. A admiração que nasce na cidade cai de 37,6 para 20,6 pontos somados, quase metade, e menos pares novos chegam a confiar.",
               "risk": "Criar o registro também liga a acomodação de toda noite, que puxa admiração, afeto e confiança de volta ao começo. São dois efeitos em uma mudança só.",
               "advice": "É a correção mais importante, mas não nesta forma. Separar o registro da acomodação, para que a amizade guarde apego sem apagar a admiração, e medir de novo."},
    "I-limiar": {"patch": "2-limiar.patch", "mark": "nao", "verdict": "Não aprovar", "why": "Se a possibilidade começasse em 20, e não em 30, mais pessoas seriam consideradas.",
                 "saw": "Sobe o número de casais, 0,42 por vida, e todos são dos mesmos quatro pares. Nenhum caminho novo apareceu.",
                 "city": "Quase nada além disso. A concentração continua a mesma.",
                 "risk": "Aumenta a frequência sem aumentar a variedade, que é o que você pediu para não contar como melhora.",
                 "advice": "Manter a linha em 30. O problema não está nela."},
    "I-porta": {"patch": "3-porta.patch", "mark": "nao", "verdict": "Adiar", "why": "Se pouca química tornasse a descoberta lenta, e não impossível, a convivência ainda teria algo a dizer.",
                "saw": "Só 5 das 24 vidas mudaram em alguma coisa. Os casais foram exatamente os mesmos.",
                "city": "Nenhum efeito mensurável em 60 dias.",
                "risk": "Mexe em como alguém descobre algo sobre si. É uma escolha de autora antes de ser um ajuste.",
                "advice": "Não aprovar agora. Falta evidência, e a decisão depende do que uma descoberta deve significar na história."},
    "I-admira": {"patch": "4-admira.patch", "mark": "sim", "verdict": "Pronta para sua revisão", "why": "Se uma boa conversa mostrasse que alguém é competente, a admiração poderia nascer sem aula nem ajuda.",
                 "saw": "Por vida, 8 pares novos a mais chegam a se admirar. Romances, conversas e projetos ficam como estavam.",
                 "city": "A admiração que nasce na cidade sobe de 37,6 para 54,7 pontos somados. Beatriz passa a admirar Eva um pouco mais.",
                 "risk": "A confiança de Eva em si cai 0,014, uma diferença pequena. Se a admiração ficar comum demais, pode valer menos na história.",
                 "advice": "É a mudança mais limpa das sete: uma causa nova, sem empurrar romance. Sozinha, não aproxima ninguém."},
    "I-pergunta": {"patch": "5-pergunta.patch", "mark": "nao", "verdict": "Refazer", "why": "Perguntar da vida de alguém é um gesto de amizade, e não deveria exigir flerte.",
                   "saw": "Por vida, 9 pares novos a mais ganham apego e 9 ganham confidência.",
                   "city": "A admiração que nasce na cidade cai de 37,6 para 28,2 pontos, pelo mesmo motivo da primeira mudança.",
                   "risk": "Como está escrita, a pergunta continua disponível depois que alguém pôs um limite. Também é a única sem uma chave para desligar.",
                   "advice": "A ideia é boa e o diff não. Refazer com chave própria e com o limite respeitado."},
    "I-procura": {"patch": "6-procura.patch", "mark": "nao", "verdict": "Não aprovar nesta forma", "why": "Se a admiração contasse no interesse, quem admira procuraria mais a pessoa admirada.",
                  "saw": "Quase não faz o que promete. As conversas com pessoas admiradas vão de 52,4% para 53,5% do total. Entre quem admira e ainda não é amigo, que é o caso da mentoria, não há diferença.",
                  "city": "Sobe o número de casais, 0,46 por vida, nos mesmos quatro pares.",
                  "risk": "Reforça amizades que já existem, em vez de abrir uma aproximação nova.",
                  "advice": "A lacuna é real, e este peso não a resolve. Redesenhar para agir em quem admira e ainda não tem intimidade."},
    "I-juntos": {"patch": "7-juntos.patch", "mark": "nao", "verdict": "Não aprovar o pacote", "why": "Se os bloqueios agem em série, só resolver vários ao mesmo tempo abriria caminhos novos.",
                 "saw": "Os vínculos novos crescem, com 13 pares a mais com apego. Os casais continuam sendo os mesmos quatro pares.",
                 "city": "O ganho de admiração da quarta mudança desaparece: a cidade fica em 31,9 pontos, abaixo dos 37,6 de hoje. Com as fichas do jogo, sem o dossiê, o padrão se repete.",
                 "risk": "Herda a perda de admiração da primeira e a falha com limites da quinta.",
                 "advice": "Não juntar antes de corrigir as partes. Resolver esses bloqueios não bastou para criar casais novos em 60 dias."},
}
EFFECTS = [
    ("ctl", "Nenhuma das sete mudanças criou um par novo. O que elas mudam é a amizade: apego, confidência e admiração."),
    ("ctl", "São 105 comparações, e 24 têm diferença clara. Só por acaso, seriam esperadas cerca de 5. Os efeitos em apego, confidência e admiração são grandes demais para serem acaso. Os de casais são pequenos e podem ser."),
    ("ctl", "Nenhuma vida teve problema de integridade nem atração onde a orientação, a idade ou o parentesco não permitem."),
]
SCENES = [
    ("ctl", "Eva e Otávio já se desejam: em 5 de 12 vidas chegaram a uma conversa pessoal. Sem o peso da diferença, foram 9 de 12, e uma delas teve um encontro. Com o dobro, 2 de 12 deram algum passo."),
    ("ctl", "Eva e Beatriz já se desejam e sabem disso: 8 de 12 vidas avançaram, e 5 tiveram pelo menos um encontro. Ninguém beijou ninguém."),
    ("ctl", "Só Eva deseja Otávio: ele recusou alguma coisa em 9 de 12 vidas, e o desejo dela caiu de 45 para 35 em média. Ele não passou a desejá-la."),
    ("ctl", "Eva deseja os dois: tentou se aproximar de ambos, sem reciprocidade nem passo. O motor sustenta os dois desejos sem escolher por ela."),
    ("ctl", "Eva deseja Beatriz e descobre o caso do lote: na maioria das vidas, a admiração cai de 50 para 44 em poucos dias e a confiança de 25 para 15, e o desejo não muda. Depois de dois meses, a admiração já tinha voltado."),
]

NEEDS = [
    ("Amizade", "prog", "Boas conversas. Afeto, confiança e familiaridade nascem sozinhos.", "Apego e confidência não nascem de conversa, porque falta o registro de laço."),
    ("Mentoria", "ctl", "Aulas, ajuda ou trabalho juntos. Doze aulas em 90 dias levam a admiração a 66.", "Admirar não faz ninguém procurar a mentora. A mentoria só continua se a rotina juntar as duas."),
    ("Descoberta", "prog", "Uma ficha com espaço para isso, muitas horas boas e química de 35 ou mais no sorteio.", "O sorteio fixo fecha a porta entre Eva e Beatriz em metade das sementes."),
    ("Atração", "calc", "Orientação aberta, convivência e uma amizade já formada.", "No primeiro dia, nenhuma hora leva Eva, Beatriz ou Otávio à linha de 30."),
    ("Um passo", "prog", "Atração de 30 ou mais, o impulso do dia e uma ocasião.", "Diferença de idade e de poder, cansaço de tentar, gente olhando e compromisso com outra pessoa."),
    ("Reciprocidade", "prog", "A conta própria da outra pessoa. Nada é copiado de quem deseja.", "Quem não sente nada aceita o café e recusa o beijo."),
    ("Recuo", "ctl", "Uma recusa ou um limite.", "Nada impede. Ninguém perde afeto nem respeito por recuar."),
]

DECISIONS = [
    "Beatriz deve sentir o peso da diferença de idade como Otávio sente, ou a segurança dela é parte da personagem?",
    "Uma descoberta sobre si pode ser impossível com certa pessoa por sorte, ou deve ser só mais lenta?",
    "Duas pessoas que conversam há meses devem sentir falta uma da outra, mesmo sem confidência?",
    "Admirar a inteligência de alguém e admirar a posição de alguém devem ser sentimentos separados?",
    "Quem ensina, emprega ou abre portas deve hesitar mais antes de um passo amoroso? Hoje só hesita quem recebeu o favor.",
    "Só sete pares livres começam com amizade escrita dos dois lados, e os casais saem deles. Outras pessoas também devem começar com alguma amizade?",
    "Beatriz e Otávio são irmãos no cânone. O dossiê os trata como dois amores possíveis de Eva sem mencionar isso. Qual versão vale?",
    "A Vera do cânone é bancária. A Vera artista precisa de outro nome, ou fica de fora?",
    "Porto Vivo, Teatro Imperial, Fundação Marés, Helena e Álvaro entram na história? Até aqui, são referência de laboratório.",
    "O dossiê de Eva deve virar ficha do jogo ou continuar como hipótese?",
]

WAYS = {
    "vit.eva>vit.beatriz": "Eva pode admirar Beatriz desde o começo, mas isso não a leva até ela. Para haver desejo, faltam a descoberta, que metade das sementes fecha, e muito mais convivência do que a cidade oferece.",
    "vit.beatriz>vit.eva": "É a direção que responde melhor à convivência. Com três confidências por semana, Beatriz chega a desejar Eva em 22 de 40 sementes, perto do dia 80. A cidade não oferece essa convivência.",
    "vit.eva>vit.otavio": "Nada na orientação impede. O que falta é um começo: sem atração escrita, nenhuma primeira hora chega à linha, e o temperamento e o gosto dos dois combinam pouco.",
    "vit.otavio>vit.eva": "Otávio nota Eva com facilidade e não passa disso. A prudência dele funciona, mas quase nunca é testada, porque a atração não chega à linha.",
}

MINDS = [
    ("Admirar alguém sem desejar", "sim", "Admiração e atração são guardadas separadas, e uma não vira a outra sozinha.", "vits/story/plastic.py:125"),
    ("Desejar alguém sem confiar", "sim", "Com desconfiança, a chance de um passo é de 91%. Com confiança alta, é de 87%. A confiança quase não muda a vontade de avançar.", "vits/story/moves.py:128"),
    ("Desejar e desaprovar ao mesmo tempo", "sim", "Com ressentimento e sem respeito, a chance de um passo cai de 88% para 79%.", "vits/story/moves.py:128"),
    ("Desejar duas pessoas", "parte", "Os dois desejos convivem. O impulso do dia aponta para uma pessoa só, e a outra some das opções enquanto ele dura.", "vits/story/clocks.py:254"),
    ("Querer e não dizer nada", "sim", "O motor registra o passo que não foi dado.", "vits/story/dates.py:214"),
    ("Perder a admiração e continuar desejando", "sim", "Depois de um dano, a admiração cai de 60 para 43 e a confiança de 40 para 16. A atração não se mexe.", "vits/story/views.py:70"),
    ("Sentir falta de quem sumiu", "parte", "Só quem tem registro de laço sente a ausência.", "vits/story/bonds.py:102"),
    ("Gostar de quem se é perto de alguém", "parte", "A confiança em si guarda de quem veio, mas não como Eva se vê diante de cada pessoa.", "vits/story/carry.py:56"),
    ("Admirar a inteligência ou admirar a posição", "nao", "Existe uma admiração só. Admirar o que alguém pensa e admirar o que alguém tem são a mesma coisa para o motor.", "vits/vocab.py"),
    ("Gostar de ser necessária", "nao", "Ensinar cansa e aproxima, mas nada registra o prazer de ser procurada nem o medo de perder isso.", "vits/story/standing.py:138"),
]

LIMITS = [
    "O arquivo VITS_V031_HUMAN_RELATIONSHIPS_LAB(1).html não estava na pasta indicada. Foi usada a cópia do repositório, idêntica à do kit.",
    "Uma primeira versão das cenas do café deixava as pessoas dormindo e fora da lista de presença. As chances foram refeitas com todos acordados e no mesmo lugar. As conclusões não mudaram, e os números antigos foram descartados.",
    "Os testes com horas impostas mostram o que a regra permite. Eles não dizem com que frequência isso aconteceria na cidade.",
    "Zero vezes em poucas vidas não prova impossibilidade. Só é chamado de impossível o que o código impede.",
    "As vidas duram 60 dias. Um caminho que precise de um ano não aparece aqui.",
    "O custo foi medido com nove sementes em um computador em uso. Uma diferença menor que cerca de 15% não apareceria.",
    "A crônica do jogo ainda não tem frase para 14 tipos de acontecimento da V0.4, entre eles descoberta, desistência e oportunidade aberta.",
    "O dossiê de Eva é uma hipótese de laboratório e não faz parte do cânone.",
    "Porto Vivo, Teatro Imperial, Fundação Marés, Helena, Álvaro e a Vera artista não existem no cânone. Beatriz e Otávio são irmãos na ficha atual.",
]


def waiting() -> list[str]:
    """Names of what still waits for a run."""
    return sorted(k for k, v in globals().items() if k.isupper() and k != "PENDING" and v == PENDING)
