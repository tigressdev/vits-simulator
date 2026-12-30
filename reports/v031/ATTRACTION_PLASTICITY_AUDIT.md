# Auditoria da atração (P1)

Rótulos: **[lido]** está no código; **[medido]** saiu de execução; **[proposto]** é desenho novo, sem aprovação.

## A pergunta

Quem sente pouca atração pode passar a sentir, ou é excluído antes de viver qualquer coisa?

## O que a regra atual faz

- **[lido]** `bonds.settle()` puxa afeto, confiança, atração, admiração e respeito de volta para um nível habitual, com um quatorze avos da distância por dia. O nível habitual só anda um cento e cinquenta avos da distância por dia. Na prática, uma semana marcante quase some em um mês.
- **[lido]** Isso vale só para pares que têm registro de vínculo. Os outros seguem `relations.drift`, que aproxima a atração da química fixa do par.
- **[lido]** Há portas antes da experiência. Flertar e beijar pedem atração de 0,30. Sair juntos pede 0,20. Os encontros por acaso e os impulsos só consideram quem já está em 0,30 ou tem laço próximo.
- **[lido]** Porém conversar, ajudar e confidenciar não têm essa porta. Quem sente pouco convive; o que falta é a convivência ensinar alguma coisa.

## Reprodução no laboratório

Roteiro imposto, sem cidade. Mediana no dia 90 com 30 sementes; os números da regra nova são os da versão final e estão em `EXPERIMENT_RESULTS.json`, campo `laboratorio`.

@@LAB@@

A regra atual tem dois limites claros **[medido]**: só cresce com encontros românticos frequentes e nunca chega ao desinteresse, nem com noventa dias de experiências ruins.

## Reprodução na cidade

- **[medido]** Em 100 vidas de 90 dias da V0.3, a atração de Íris por Raul fica perto de 0,21 na mediana. O máximo observado foi 0,32.
- **[medido, provisório]** Triplicar o ritmo com que lembranças despertam não resolve: mediana de 0,236 contra 0,209 no dia 60. O freio é o nível habitual, não a falta de acontecimentos.

**Conclusão: P1 confirmado.**

## O desenho novo [proposto]

Chave `plastic_attraction`, desligada por padrão. Três camadas:

| Camada | O que é | Ritmo |
|---|---|---|
| Predisposição | Química fixa do par e o que a autora escreveu. Diz até onde uma boa experiência pode levar | não muda |
| Aprendida | O que uma pessoa aprendeu a sentir pela outra. Só anda com evidência acumulada | semanas |
| Passageira | A noite, o elogio, a novidade | cerca de 6 dias |

Cada contato é avaliado por quem viveu, com pesos que saem das próprias motivações e traços. A avaliação é comparada com o que a pessoa já esperava. Inverter a direção exige mais evidência que continuar nela.

Dinheiro, empréstimo e presente não ensinam atração. Podem afastar, se a pessoa se sente comprada.

## Defeitos meus, achados e corrigidos nesta revisão

1. Só a amizade virava paixão: mediana de 0,36 partindo de 0,10. O convívio amigável passou a depender da química.
2. Uma mágoa antiga contava como decepção nova todo dia. Em duas sementes, a atração de Noa por Tomás caiu de 0,70 para perto de zero em 45 dias. Agora só pesa o que é pior que o esperado.
3. Muitas conversas boas se somavam sem limite. A evidência agora não passa do que falta aprender.
4. Dinheiro aceito contava como uma boa hora: 0,10 virava 0,23. O teste antigo não pegava, porque examinava outra função. Há teste novo, e a rodada foi refeita.
5. O prestígio era somado em ordem diferente depois de carregar um jogo salvo, o que mudava a última casa decimal.

## Limites

- Ritmos e limiares são hipóteses de desenho, não medidas de pessoas reais.
- O laboratório diz o que a regra consegue fazer. O que acontece na cidade está em `EXPERIMENT_RESULTS.json`.
