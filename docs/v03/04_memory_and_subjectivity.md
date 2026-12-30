# 04. Memória e subjetividade

## Dois lados

Cada lembrança tem um lado bom e um lado ruim. Eles não se cancelam. Quando os dois pesam ao mesmo tempo, a pessoa hesita, e essa hesitação aparece na decisão.

Além disso, uma lembrança guarda: quem estava, um objeto, temas, importância, certeza, fonte e se foi vivida ou contada.

## O mesmo gesto, leituras diferentes

Um *tema* é o assunto de um gesto: dinheiro, promessa, convite, segredo, ser mostrado em público. Uma *leitura* é o que aquele tema significa para uma pessoa, com a lembrança de onde vem.

Quando Raul oferece dinheiro, Beatriz ouve controle, Vera ouve uma promessa antiga, Tomás ouve alívio com um pouco de vergonha. O acontecimento é um. A experiência, não.

As leituras próprias estão em `data/story_v03/interpretations/readings.toml`. Quem não tem uma usa a leitura comum.

## Lembrar

Uma lembrança volta quando algo a chama: a pessoa, o assunto, um lugar, um objeto. Ao voltar, pesa na decisão do momento. O coeficiente `echo_weight` regula esse peso. Com zero, a lembrança existe e não pesa; é a comparação do experimento "sem memória".

## Lembrar errado, lembrar pouco

A certeza é separada da importância. Uma lembrança pode ser muito importante e pouco nítida.

Para acontecimentos que pedem cuidado, o motor guarda respostas separadas: o que houve, o que a pessoa lembra, o que ela conclui, quem confirma, o que ela não conta e o que sente. O narrador não preenche lacunas. Lembranças marcadas como reservadas não são citadas nem mostradas na interface.

## Limites

- A lembrança guardada não se deforma com o tempo. O que muda é a força dela. Quem muda de forma é a fofoca.
- O texto da lembrança é escrito pela autora ou pela equipe, ou montado de frases prontas. Não há geração de texto por modelo de linguagem.
