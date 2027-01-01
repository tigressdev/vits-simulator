"""Closed vocabularies of the English edition: people, places, actions, feelings and everyday reasons."""
from __future__ import annotations

PEOPLE = {
    "vit.amalia": "Amélie", "vit.otavio": "Ottavio", "vit.beatriz": "Béatrice", "vit.ines": "Inès", "vit.tomas": "Tommaso", "vit.lia": "Léa",
    "vit.raul": "Rodolfo", "vit.yara": "Yvonne", "vit.noa": "Nora", "vit.caue": "Carlo", "vit.eva": "Eva", "vit.sol": "Soleil",
    "vit.lidia": "Lydia", "vit.rosa": "Rosalie", "vit.davi": "David", "vit.nina": "Nina", "vit.bento": "Benedetto", "vit.vera": "Vera",
    "vit.celia": "Céleste", "vit.ivo": "Yves", "vit.marta": "Marthe", "vit.nilo": "Niels", "vit.malu": "Louise", "vit.ada": "Ada",
    "vit.teo": "Teodoro", "vit.bia": "Bianca", "vit.gael": "Gaspard", "vit.iris": "Iris", "vit.luca": "Luca", "vit.lua": "Luna",
}
HOUSES = {"casa.valenca": "de Valence", "casa.varela": "Varelli", "casa.monteiro": "Montel", "casa.salles": "Sorel", "casa.prado": "Del Prato"}
ROLES = {
    "vit.amalia": "Matriarch", "vit.otavio": "Restorationist and furniture restorer", "vit.beatriz": "Auctioneer", "vit.ines": "Municipal archivist", "vit.tomas": "Speculator", "vit.lia": "Collector",
    "vit.raul": "Industrialist and developer", "vit.yara": "Chief engineer", "vit.noa": "Broker", "vit.caue": "Community kitchen chef", "vit.eva": "Campaigner and kitchen assistant", "vit.sol": "Inventor",
    "vit.lidia": "Seamstress", "vit.rosa": "School cook", "vit.davi": "Railway union secretary", "vit.nina": "Market baker", "vit.bento": "Piano student", "vit.vera": "Bank teller and credit officer",
    "vit.celia": "Typesetter", "vit.ivo": "Director of the north wing laboratory", "vit.marta": "Councillor", "vit.nilo": "Documentarian and print works editor", "vit.malu": "Radio host", "vit.ada": "Train driver",
    "vit.teo": "Retired railwayman", "vit.bia": "Keeper of the Bell", "vit.gael": "Liberal candidate", "vit.iris": "Clinic physician", "vit.luca": "Dance-band musician and teacher", "vit.lua": "Illustrator",
}
PLACES = {  # id: (name, after a verb)
    "casa.valenca": ("The de Valence mansion", "at the de Valence mansion"), "casa.varela": ("The Varelli penthouse", "at the Varelli penthouse"),
    "casa.monteiro": ("The Montel house", "at the Montel house"), "casa.salles": ("The Sorel townhouse", "at the Sorel townhouse"),
    "casa.prado": ("The Del Prato cottage", "at the Del Prato cottage"), "lugar.estacao": ("Royal Station", "at Royal Station"),
    "lugar.feira": ("The market", "at the market"), "lugar.ambulatorio": ("The clinic", "at the clinic"), "lugar.laboratorio": ("The north wing", "in the north wing"),
    "lugar.grafica": ("The print works", "at the print works"), "lugar.salao": ("Bell Hall", "in Bell Hall"), "lugar.escola": ("Quayside School", "at Quayside School"),
    "lugar.camara": ("The Council", "at the Council"), "lugar.banco": ("The Bank of Port-Lune", "at the Bank of Port-Lune"), "lugar.varela": ("The Varelli offices", "at the Varelli offices"),
    "lugar.cozinha": ("The community kitchen", "at the community kitchen"), "lugar.orla": ("The promenade", "on the promenade"), "lugar.cafe": ("The Café of Two Clocks", "at the Café of Two Clocks"),
    "lugar.pensao": ("Guesthouse Miramar", "in a room at Guesthouse Miramar"), "casa.pensao": ("Guesthouse Miramar", "at Guesthouse Miramar"),
}
INSTITUTIONS = {
    "inst.camara": "the City Council", "inst.estacao": "the Station Administration", "inst.fundo": "the Volunteer Fund", "inst.escola": "Quayside School", "inst.ambulatorio": "the clinic",
    "inst.laboratorio": "the north wing laboratory", "inst.banco": "the Bank of Port-Lune", "inst.grafica": "the Sorel print works", "inst.varela": "the Varelli company", "inst.sindicato": "the Railway Union",
    "inst.feira": "the Platform Market", "inst.cozinha": "the community kitchen", "inst.campanha": "Gaspard’s campaign", "inst.bolsa": "the Port-Lune Exchange", "inst.sino": "the Community of the Bell",
    "inst.mare": "the Community of the Tide", "inst.farol": "the Lighthouse Association",
}
RITES = {"inst.sino": "The vigil of the Bell", "inst.mare": "The promises of the ebb tide", "inst.farol": "The Lighthouse circle"}
OBJECTS = {
    "cama_basica": "a plain bed", "cama_premium": "a sprung bed with a canopy", "cama_casal": "a double bed with a canopy", "geladeira": "a fridge", "fogao": "a stove", "vaso": "a toilet", "chuveiro": "a shower",
    "sofa": "a sofa", "televisao": "a television", "estante": "a bookcase", "mesa_jantar": "a dining table", "smartphone": "a smartphone", "piano": "a piano", "bancada": "a workbench", "violao": "a guitar",
}
DISHES = {
    "feijao_tropeiro": "bean and herb stew", "moqueca": "Adriatic vegetable stew", "peixe_assado": "roast fish", "macarrao": "pasta with tomato sauce", "sopa_legumes": "vegetable soup", "arroz_camarao": "prawn risotto",
    "torta_queijo": "cheese tart", "baiao": "rice and beans", "cuscuz": "polenta with eggs", "vatapa_vegano": "almond and bread stew",
}
OCCASIONS = {
    "orla.fim_de_tarde": "Late afternoon on the promenade", "cafe.depois_do_plantao": "Coffee after a hard day at the clinic", "salao.show": "Luca in concert at Bell Hall", "salao.noite_cultural": "An evening of culture at Bell Hall",
    "cozinha.panela_grande": "The big pot at the community kitchen", "valenca.leilao": "Auction at the de Valence mansion", "cafe.convite_de_otavio": "Ottavio’s table at the Café of Two Clocks",
    "estacao.chuva": "Rain and a late train at the station", "camara.reuniao": "Open conversation at the Council", "varela.mesa": "A long lunch at the Varelli penthouse", "p4.catalogo": "Checking the auction catalogue",
}
VOTES = {"cooperativa": "Cooperative", "concessao": "Private concession", "adiamento": "Postponement", "abstencao": "Abstain"}

# id: (button label, while it happens, once it is done). {b}: the other person.
ACTIONS = {
    "dormir": ("Sleep", "sleeping", "slept"), "cochilar": ("Take a nap", "napping", "took a nap"), "usar_banheiro": ("Use the bathroom", "in the bathroom", "used the bathroom"),
    "tomar_banho": ("Take a shower", "in the shower", "took a shower"), "cozinhar": ("Cook", "cooking", "cooked"), "comer_em_casa": ("Eat at home", "eating at home", "ate at home"),
    "lanchar": ("Have a snack", "having a snack", "had a snack"), "comer_fora": ("Eat out", "eating out", "ate out"), "almoco_no_trabalho": ("Lunch at work", "having lunch at work", "had lunch at work"),
    "refeicao_comunitaria": ("Join the communal meal", "at the communal meal", "joined the communal meal"), "ver_tv": ("Watch television", "watching television", "watched television"), "ler": ("Read", "reading", "read"),
    "descansar": ("Rest", "resting", "rested"), "navegar": ("Browse online", "browsing online", "browsed online"), "caminhar": ("Take a walk", "out walking", "took a walk"), "explorar": ("Explore the city", "exploring", "went exploring"),
    "musica": ("Play music", "playing music", "played music"), "projeto": ("Work on your project", "working on a project", "worked on a project"), "estudar": ("Study", "studying", "studied"),
    "recolher_se": ("Find some solitude", "somewhere quiet, alone", "spent time alone"), "trabalhar": ("Go to work", "at work", "worked"), "escola": ("Go to school", "at school", "went to school"),
    "bico": ("Take a side job", "on a side job", "took a side job"), "fazer_compras": ("Go shopping", "shopping", "went shopping"), "comprar_objeto": ("Buy something for the house", "buying something for the house", "bought something for the house"),
    "consertar": ("Repair something", "repairing something", "repaired something"), "vitcoin": ("Trade Vitcoin", "watching the Vitcoin price", "traded Vitcoin"), "pagar_contas": ("Pay the bills", "paying bills", "paid the bills"),
    "cuidar_da_casa": ("Do some housework", "doing housework", "did some housework"), "mutirao": ("Volunteer", "volunteering", "volunteered"), "campanha": ("Campaign", "campaigning", "campaigned"),
    "protestar": ("Protest", "protesting", "protested"), "esperar": ("Wait", "waiting", "waited"), "a_toa": ("Do nothing in particular", "doing nothing in particular", "did nothing in particular"),
    "ritual": ("Attend the rite", "at a community rite", "attended a community rite"), "assembleia": ("Join the assembly", "at the assembly", "joined the assembly"), "votar": ("Vote", "voting", "voted"),
    "cena": ("Be present", "in the middle of something", "was there"), "turno_estacao": ("Work a station shift", "on a station shift", "worked a station shift"), "refeicao_em_familia": ("Eat with the family", "at the family table", "ate with the family"),
    "insone": ("Lie awake", "lying awake", "lay awake"), "encontro": ("Keep an appointment", "out with {b}", "kept an appointment with {b}"), "verificar": ("Look for an answer", "looking for an answer", "went looking for an answer"),
    "rever_lembranca": ("Look back", "going through old memories", "went through old memories"), "escolher_a_si": ("Choose yourself", "taking time alone", "chose some time alone"), "carta": ("Write a letter to {b}", "writing a letter to {b}", "wrote a letter to {b}"),
    "convivio": ("Spend time with others", "spending time with others", "spent time with others"),
    "conversar": ("Talk to {b}", "talking with {b}", "talked with {b}"), "telefonar": ("Call {b}", "on the phone with {b}", "called {b}"), "desabafar": ("Confide in {b}", "confiding in {b}", "confided in {b}"),
    "brincar": ("Play with {b}", "playing with {b}", "played with {b}"), "ajudar": ("Help {b}", "helping {b}", "helped {b}"), "ensinar": ("Teach {b} something", "teaching {b}", "taught {b} something"),
    "fofocar": ("Share news with {b}", "sharing news with {b}", "shared some news with {b}"), "debater": ("Debate the station with {b}", "debating the station with {b}", "debated the station with {b}"),
    "discutir": ("Argue with {b}", "arguing with {b}", "argued with {b}"), "confrontar": ("Confront {b}", "confronting {b}", "confronted {b}"), "pedir_desculpas": ("Apologise to {b}", "apologising to {b}", "apologised to {b}"),
    "presentear": ("Give {b} a gift", "giving {b} a gift", "gave {b} a gift"), "pedir_emprestimo": ("Ask {b} for a loan", "asking {b} for a loan", "asked {b} for a loan"), "cobrar": ("Ask {b} to repay you", "asking {b} for the money", "asked {b} to repay a debt"),
    "flertar": ("Flirt with {b}", "flirting with {b}", "flirted with {b}"), "sair_juntos": ("Go out with {b}", "out with {b}", "went out with {b}"), "propor_acordo": ("Give it a name with {b}", "talking about the two of them with {b}", "talked about the two of them with {b}"),
    "puxar_assunto": ("Start a conversation with {b}", "deep in conversation with {b}", "struck up a conversation with {b}"), "relembrar": ("Remember old times with {b}", "remembering old times with {b}", "remembered old times with {b}"),
    "elogiar": ("Pay {b} a compliment", "paying {b} a compliment", "paid {b} a compliment"), "mensagem": ("Send {b} a message", "writing to {b}", "sent {b} a message"),
    "convidar_cafe": ("Invite {b} for coffee", "inviting {b} for coffee", "invited {b} for coffee"), "convidar_jantar": ("Invite {b} to dinner", "inviting {b} to dinner", "invited {b} to dinner"),
    "oferecer_presente": ("Give {b} a present", "giving {b} a present", "gave {b} a present"), "dar_dinheiro": ("Help {b} with money", "helping {b} with money", "helped {b} with money"),
    "perguntar_passado": ("Ask {b} about the past", "asking {b} about the past", "asked {b} about the past"), "declarar_se": ("Tell {b} how you feel", "telling {b} something important", "told {b} how they felt"),
    "falar_do_que_somos": ("Ask {b} what you two are", "talking with {b} about what they are", "asked {b} what the two of them are"), "combinar_exclusividade": ("Agree on terms with {b}", "coming to an agreement with {b}", "came to an agreement with {b}"),
    "assumir_em_publico": ("Introduce {b} as your partner", "introducing {b}", "introduced {b} as a partner"), "beijar": ("Kiss {b}", "kissing {b}", "kissed {b}"), "noite_juntos": ("Spend the night with {b}", "spending the night with {b}", "spent the night with {b}"),
    "cuidar_do_outro": ("Do something kind for {b}", "doing something kind for {b}", "did something kind for {b}"), "conversa_franca": ("Have an honest talk with {b}", "having an honest talk with {b}", "had an honest talk with {b}"),
    "interrogar": ("Ask {b} what is going on", "asking {b} what is going on", "asked {b} what was going on"), "contar_a_verdade": ("Tell {b} the truth", "telling {b} the truth", "told {b} the truth"),
    "confidenciar": ("Trust {b} with a secret", "trusting {b} with a secret", "trusted {b} with a secret"), "contar_boato": ("Pass a story on to {b}", "passing a story on to {b}", "passed a story on to {b}"),
    "pedir_espaco": ("Ask {b} for some space", "asking {b} for some space", "asked {b} for some space"), "terminar": ("Break up with {b}", "breaking up with {b}", "broke up with {b}"),
    "separar_se": ("Ask {b} for a separation", "asking {b} for a separation", "asked {b} for a separation"), "encerrar_uniao": ("End the marriage with {b}", "ending the marriage with {b}", "ended the marriage with {b}"),
    "tentar_reconciliacao": ("Try again with {b}", "asking {b} to try again", "asked {b} to try again"), "perdoar": ("Forgive {b}", "forgiving {b}", "forgave {b}"),
}
NEEDS = {"hunger": "Food", "energy": "Energy", "hygiene": "Hygiene", "bladder": "Comfort break", "social": "Company", "fun": "Fun"}
DRIVES = {
    "security": "Security", "wealth": "Wealth", "recognition": "Recognition", "power": "Power", "autonomy": "Independence", "affection": "Affection", "belonging": "Belonging", "romance": "Romance", "knowledge": "Knowledge",
    "competence": "Mastery", "family": "Family", "justice": "Justice", "tradition": "Tradition", "spirituality": "Spirituality", "adventure": "Adventure", "comfort": "Comfort", "creativity": "Creativity",
}
TRAITS = {
    "openness": "Openness", "conscientiousness": "Conscientiousness", "extraversion": "Extraversion", "agreeableness": "Agreeableness", "emotionality": "Emotionality", "honesty": "Honesty", "impulsivity": "Impulsiveness",
    "risk_tolerance": "Risk tolerance", "assertiveness": "Assertiveness",
}
BODY = {"noise_sensitivity": "Sensitivity to noise", "sleep_recovery": "Sleep recovery", "appetite": "Appetite", "satiety": "Satiety", "metabolism": "Metabolism", "activity": "Activity", "stress_sensitivity": "Sensitivity to stress"}
RELATION = {"affection": "Affection", "trust": "Trust", "attraction": "Attraction", "admiration": "Admiration", "respect": "Respect", "resentment": "Resentment", "familiarity": "Familiarity"}
EMOTIONS = {
    "satisfaction": "Contentment", "frustration": "Frustration", "loneliness": "Loneliness", "stress": "Stress", "confidence": "Confidence", "jealousy": "Jealousy", "hope": "Hope", "boredom": "Boredom", "rejection": "Rejection", "safety": "Ease",
}
BONDS = {
    "attachment": "Attachment", "commitment": "Commitment", "novelty": "Novelty", "desire": "Desire", "hope": "Hope for the bond", "jealousy": "Jealousy", "scar": "Scar", "disclosure": "Openness with each other", "love": "Love",
    "satisfaction": "Satisfaction", "fear_of_loss": "Fear of loss", "emotional_dependency": "Emotional dependence", "financial_dependency": "Financial dependence", "power_gap": "Power gap", "vulnerability": "Vulnerability",
    "shared_identity": "Shared history", "wish_to_reconcile": "Wish to reconcile", "forgiveness": "Forgiveness",
}
TIES = {"casamento": "Marriage", "namoro": "Partners", "caso": "A secret affair", "aproximacao": "Getting closer", "passado": "A past love", "": "No romantic tie"}
CLIMATES = {
    "parceria": "Steady", "desgaste": "Worn", "suspeita": "Suspicion", "distancia": "Distance", "conflito": "Conflict", "separacao": "Apart for now", "reaproximacao": "Thawing", "reconciliacao": "Reconciled", "equilibrio_inquieto": "Uneasy balance", "fim": "Over",
}
RUNGS = ("Acquaintances", "One has noticed the other", "Personal conversation", "Flirting", "A date", "A kiss", "Intimacy", "An open relationship")
CLOCKS = {"corte": "Seeking someone attractive", "vinculo": "Caring for someone close", "saudade": "Missing someone", "ciume": "A doubt to settle", "segredo": "Something to confess", "decisao": "Deciding what the two of them are"}
KIN = {  # filled by relation, neutral when the exact word is unknown
    "parent": ("mother", "father"), "child": ("daughter", "son"), "sibling": ("sister", "brother"), "grandparent": ("grandmother", "grandfather"), "grandchild": ("granddaughter", "grandson"),
    "pibling": ("aunt", "uncle"), "nibling": ("niece", "nephew"), "cousin": ("cousin", "cousin"), "spouse": ("wife", "husband"),
}
# Portuguese reason in the engine -> what the player reads. The left side never leaves the server.
REASONS = {
    "fez há pouco": "You did this a short while ago.", "sem dinheiro": "You cannot afford it right now.", "tarde demais": "It is too late in the day.", "cedo demais": "It is too early in the day.", "fechado": "Everything is closed.",
    "sem sono": "You are not tired enough to sleep.", "não é hora": "This is not the right time of day.", "despensa vazia": "The pantry is empty.", "já tem comida pronta": "There is food ready already.",
    "alguém já está cozinhando": "Somebody is already cooking.", "não sobrou comida": "There is no food left.", "fora do horário": "It is outside opening hours.", "ainda não começou": "It has not started yet.", "o turno acabou": "The shift is over.",
    "não precisa": "There is no need for it now.", "despensa cheia": "The pantry is full.", "sem dinheiro para a feira": "There is no money for the market.", "nada que caiba no bolso": "Nothing for sale fits your budget.",
    "sem dinheiro para as peças": "You cannot afford the parts.", "sem celular": "You need a phone for this.", "nada a fazer na bolsa": "There is nothing to do on the exchange.", "sem dinheiro para pagar": "There is not enough money to pay.",
    "não precisa agora": "There is no need for it now.", "não é possível agora": "This is not possible right now.",
    "a casa está em ordem": "The house is already in order.", "ninguém veria": "Nobody would be there to see it.", "ocupado": "Somebody is using it.", "quebrado": "It is broken.", "não tem": "Your house does not have one.",
}
LABELS = {
    "Alguém dorme no sofá": "Somebody is sleeping on the sofa", "disposição geral": "General disposition", "vontade de companhia": "Wish for company", "temperamento": "Temperament", "affection": "Affection", "humor": "Mood", "resentment": "Resentment", "lembranças": "Memories", "Turno de trabalho": "A shift at work", "trust": "Trust", "Pagamento do turno": "Pay for the shift", "Cansaço de esperar pelos outros": "Tired of waiting for others", "respect": "Respect", "A ala norte precisa de gente": "The north wing needs hands", "familiarity": "Familiarity", "O que quer construir": "What they want to build", "está trabalhando": "They are at work", "Aula": "A class", "Depois vai ter comida pronta": "There will be food ready afterwards", "A casa pede arrumação": "The house needs tidying", "Dinheiro no fim do dia": "Money at the end of the day", "Despensa quase vazia": "The larder is almost empty", "attraction": "Attraction", "admiration": "Admiration", "lembranças boas": "Good memories", "lembranças ruins": "Bad memories", "um elogio": "A compliment", "isso são horas": "The late hour", "Quase ninguém próximo foi": "Hardly anybody close went", "Gente próxima também foi": "People close to them went too", "desejo": "Desire", "novidade": "Novelty", "cicatriz": "An old scar", "Hora de pôr a mesa": "Time to lay the table", "tem compromisso": "They have an appointment", "esperança no vínculo": "Hope for the bond",
    # fixed reasons of the decision record, for the Author Lab
    "Lembranças ligadas ao tema": "Memories about this", "Costuma valer a pena": "It usually pays off", "Não costuma dar certo": "It does not usually work", "Hora de dormir": "Time to sleep", "O corpo pede outra hora": "The body wants another hour",
    "Custa tomar a iniciativa": "Taking the initiative is hard", "Sem energia para muito mais": "Little energy left", "Melhor passar no banheiro antes": "Better to visit the bathroom first", "Já teve bastante companhia hoje": "Enough company for today",
    "Sente falta de companhia": "Misses company", "Cansaço": "Tiredness", "Fez isso há pouco": "Did this a short while ago", "Atropela o próximo compromisso": "Clashes with the next appointment", "Detalhes pequenos somados": "Small details together",
    "Sente duas coisas ao mesmo tempo": "Feels two things at once", "O que ainda funciona entre os dois": "What still works between them", "O motivo do fim": "The reason it ended", "Quanto de si quer entregar": "How much of oneself to give",
    "O que vão dizer em casa": "What they will say at home", "Cansaço de procurar em vão": "Tired of seeking in vain", "Uma história que pede para ser contada": "A story that asks to be told",
}
FEARS = {"rejeicao": "hearing a no", "exposicao": "being exposed", "ruina": "losing everything", "divida": "being in debt", "abandono": "losing somebody", "conflito_familiar": "a family quarrel", "fracasso": "failing",
         "irrelevancia": "not mattering", "dependencia": "depending on others", "esquecimento": "being forgotten", "perda_de_poder": "losing ground", "traicao": "betraying or being betrayed", "injustica": "being unfair",
         "palco": "speaking in public", "conflito": "picking a fight", "pena": "being pitied"}
COLLATERAL = {"family": "family", "autonomy": "independence"}
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
