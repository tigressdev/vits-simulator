"""What a person wrote after reading reports/v031. Rewrite it whenever the runs change. Each entry: (label, title, text)."""
ANSWER = "Mudam, e nem sempre para mais perto. Com a regra nova, Noa às vezes deixa de se atrair por Tomás, e Davi às vezes repara em Ada. A atração se move por motivos que o registro mostra. Em trinta vidas mais longas, um par sem história escrita, Cauê e Marta, passou a se atrair. Aconteceu uma vez, e nenhum dos dois fez nada a respeito."
FOUND = [
    ("obs", "Agora a atração pode acabar", "Em dez vidas de sessenta dias, a regra atual não encerrou nenhum interesse. O modelo completo encerrou oito: seis vezes Noa por Tomás, uma vez Yara por Raul, uma vez Tomás por Eva."),
    ("obs", "Também pode nascer", "Davi passou a se interessar por Ada em cinco vidas de dez, contra uma. Téo por Lídia, em quatro contra duas. Nenhum dos dois foi correspondido."),
    ("obs", "A confirmação repetiu o resultado", "Em trinta vidas de noventa dias, a regra atual não encerrou nenhum interesse. A atração aprendida sozinha encerrou 41, e o modelo completo, 40. Noa deixou de se atrair por Tomás em 18 vidas do modelo completo."),
    ("obs", "Um par que ninguém escreveu", "Em sessenta dias, o único par novo e recíproco foi Nina e Cauê, que a regra atual também forma. Em noventa, em 1 de 30 vidas, Cauê e Marta passaram de zero a pouco mais de 30, por convivência. Marta é casada com Ivo. Nenhum gesto entre os dois foi registrado."),
    ("calc", "Recíproco ficou um pouco mais raro", "A parte dos interesses que tem volta caiu cerca de seis pontos. Mais gente gostando sozinha não é mais romance, e não contamos como melhora."),
]
SURPRISES = [
    ("obs", "Noa cansa de Tomás", "As causas registradas são quebra de confiança, mágoa e recusas, somadas ao longo de semanas. Não foi uma briga só. Na regra atual, a atração dela voltava ao lugar depois de cada uma."),
    ("obs", "Raul é recusado e recua um pouco", "Só com a atração aprendida, a dele por Íris desce de 88 para 79, em média. A dela fica perto de 20 em todas as versões. Dar elasticidade não aproximou os dois."),
    ("obs", "Todo mundo nota Tomás", "Foram 409 registros de interesse percebido em dez vidas, e 347 falam de renda. A maioria é sobre ele. Combina com a ficha, mas é demais: sete vezes por vida só para Noa."),
    ("obs", "Eva ambiciosa volta a criar, mas não protesta mais", "Com a regra atual, a ambição custa a ela vinte minutos por dia de criação. Sem a supressão, a criação volta. As horas cívicas não voltam. Tirar a supressão resolve uma parte, não tudo."),
]
EGGS = [
    ("obs", "Téo e o alfinete de Lídia", "Em quatro vidas, o homem que escreve cartas a Amália terminou também com atração por Lídia. Em uma delas, chegou a 82 em 100."),
    ("obs", "O maquinista errado", "Davi, que defende a estação, passou a reparar em quem dirige o trem das duas e quarenta. O motivo principal é convivência."),
    ("obs", "Eva lê o contrato", "Do pai, Eva recusou dinheiro em sete de dez vidas. Do edital da escola, aceitou em sete de dez. Do convite de Otávio, recusou cinco e pediu contrato em quatro."),
]
HYPOTHESES = [
    ("inf", "Davi, Inês e Ada", "Se Inês notar, a história de Vera e das promessas do pai pode se repetir ao contrário. Nenhuma vida mostrou isso."),
    ("inf", "Lídia responde?", "Lídia não tem orientação declarada, então dela não parte romance. Enquanto isso não for escrito, o interesse de Téo não pode ter resposta."),
]
DECISIONS = [
    ("prop", "Papéis nas lembranças: recomendo ligar", "Corrige um defeito que já existe no cânone e quase não mexeu no resto. Pede sua leitura dos papéis."),
    ("prop", "Atração aprendida: recomendo não ligar ainda", "Ela nasce e acaba com motivo, mas consolida pouco. A confirmação com trinta vidas mostrou os mesmos efeitos. Falta calibrar."),
    ("prop", "Ambição sem supressão: ligar inteira ou pela metade?", "Inteira, a pessoa ambiciosa não perde nada, mas ganha um terço a mais de vontade de agir. Pela metade, perde 14% e ganha 14%."),
    ("prop", "Dinheiro e prestígio: recomendo não ligar ainda", "Os limites funcionam, mas o motor nota interesse demais e abre obrigação por qualquer favor. Precisa de calibração."),
    ("prop", "Orientação de Bia, Célia, Lídia e Rosa", "Sem ela, essas quatro nunca começam um romance."),
]
LIMITS = [
    ("calc", "O sentimento novo guarda pouco", "No laboratório, um mês bom seguido de sessenta dias sem contato deixa 2 pontos de atração a mais. Na regra atual, deixa 6. A persistência pedida ainda não foi atingida."),
    ("calc", "Dez vidas são poucas", "Só três versões foram repetidas com trinta vidas: a atual, a atração aprendida e o modelo completo. Nas outras, diferença pequena não prova nada."),
    ("prog", "Os ritmos são desenho", "Quanto tempo leva para aprender ou esquecer foi escolhido por nós. Não vem de medida de pessoas reais."),
    ("obs", "As explicações são repetitivas", "Quando a atração sobe, a primeira causa é quase sempre a convivência. Admiração, respeito e confidências aparecem como segunda causa."),
    ("prog", "Ficou de fora", "Inveja social, patronagem no dia a dia e papéis para lembranças criadas durante o jogo."),
]
