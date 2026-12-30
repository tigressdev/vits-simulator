"""What the reachability audit concludes, in words. The numbers of the page come from ``reach_report``; these sentences were
written after reading them. PENDING marks a sentence that waits for a run: the page refuses to be built while one is left."""
from __future__ import annotations

PENDING = "PENDENTE"

KEY = [("obs", "Vidas inteiras simuladas, com as regras da V0.4 e sem nada imposto além do cenário."), ("ctl", "Uma condição escrita no primeiro dia, uma regra trocada ou horas impostas entre duas pessoas. Só existe no laboratório."),
       ("calc", "As regras do jogo perguntadas direto, sem rodar a cidade."), ("prog", "O que está escrito no código ou nas fichas."), ("hip", "Uma leitura ou proposta que ainda não foi testada, ou que depende de Helen.")]

NAMES = {"C0": "Controle", "R02": "Química alta com Otávio", "R03": "Só Eva deseja Otávio", "R04": "Eva e Otávio se desejam", "R04-sem-prudencia": "Os dois se desejam, sem prudência", "R04-mais-prudencia": "Os dois se desejam, o dobro de prudência",
         "R04B": "Eva e Beatriz se desejam", "R05": "Eva deseja os dois", "R06": "Eva deseja Beatriz e descobre o caso do lote", "SEM-EVA": "A cidade sem Eva", "SEM-ESCRITO": "Sem atração escrita na ficha", "ESCRITO-SORTEADO": "Atração escrita em pares sorteados",
         "I-laco": "Amizades também deixam laço", "I-limiar": "Pouca atração já conta", "I-porta": "Descoberta mais lenta em vez de fechada", "I-admira": "Conversa também mostra competência", "I-pergunta": "Perguntar da vida de alguém sem flerte", "I-procura": "Admirar também aproxima", "I-juntos": "Quatro mudanças juntas",
         "J0": "Controle, com as fichas do jogo", "J-juntos": "Quatro mudanças juntas, com as fichas do jogo"}

FIVE = [
    ("Conversar não cria vínculo", "ctl", "Dois adultos sem nada escrito sobre o outro podem conversar três vezes por semana durante 90 dias. O afeto chega a 87 e a confiança a 73, em 100. Apego, esperança e confidência ficam em zero, porque o motor só guarda esses sentimentos para quem já tem um registro de laço."),
    ("Admirar não aproxima", "calc", "Com admiração zero ou 80, a vontade de Eva de conversar com Beatriz é a mesma. A admiração não entra em nenhuma das duas contas que decidem com quem alguém fala."),
    ("A distância entre sentir e agir é uma linha só", "prog", "Atração abaixo de 30 não existe para o relógio que leva alguém a dar um passo. No primeiro dia, nenhuma conversa, confidência ou encontro leva Eva, Beatriz ou Otávio até essa linha, em nenhuma de 1.000 sementes."),
    ("Metade das descobertas é decidida por um sorteio fixo", "calc", "Eva e Beatriz só podem se atrair se descobrirem algo sobre si. Um sorteio feito uma vez por semente impede que a descoberta de Eva venha por Beatriz em 51% das vidas, e a de Beatriz por Eva em 59%, seja qual for a convivência. Outra pessoa ainda poderia despertá-la."),
    ("Os casais da cidade começam na ficha", "obs", "Entre 84 pares possíveis, quatro viraram casal em 40 vidas. Três deles já começavam com atração escrita dos dois lados."),
]

ZERO = [
    ("ctl", "Afeto, confiança e familiaridade nascem de qualquer boa conversa. Admiração não nasce de conversa nem de desabafo: só de ajuda, aula ou outro ato específico."),
    ("ctl", "Apego e confidência só nasceram com dois atos: contar um segredo e perguntar do passado. Os dois criam o registro de laço. O primeiro exige ter um segredo próprio e um impulso de confessar. O segundo é tratado como passo de corte."),
    ("ctl", "Desabafar três vezes por semana durante 90 dias deixa confidência zero. É a incoerência mais clara encontrada nesta parte."),
    ("ctl", "Sem registro, o afeto também não se acomoda. Passa de 87 em três meses e não cai com o silêncio. Com registro, fica em 46 e se comporta como uma amizade comum."),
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
    ("obs", "Davi e Eva são a exceção: começam do zero e viram casal em 8 vidas."),
    ("obs", "O caminho para na vontade, e não no sentimento. Cauê passa a desejar Rosa em 26 vidas, Davi passa a desejar Eva em 26 e Téo passa a desejar Lídia em 16."),
]

START = PENDING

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
    ("ctl", "Um limite fecha todos os passos amorosos por um tempo. Isso continuou valendo em cinco das seis mudanças testadas uma a uma."),
    ("calc", "O peso da diferença lê idade, dinheiro, profissão e temperamento. Não lê mentoria nem favores. Doze aulas e um favor devido não mudam nada na hesitação de Eva ou de Beatriz."),
]

ALONE = PENDING
CONFIRMED = PENDING
OPEN = PENDING
CHANGES = PENDING
EFFECTS = PENDING
SCENES = PENDING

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
    "O dossiê de Eva é uma hipótese de laboratório e não faz parte do cânone.",
    "Porto Vivo, Teatro Imperial, Fundação Marés, Helena, Álvaro e a Vera artista não existem no cânone. Beatriz e Otávio são irmãos na ficha atual.",
]


def waiting() -> list[str]:
    """Names of what still waits for a run."""
    return sorted(k for k, v in globals().items() if k.isupper() and k != "PENDING" and v == PENDING)
