# Auditoria do registro de vínculos

Contagem no dia de abertura do cenário `v03`. Tudo aqui é **[medido]** por `python -m vits.experiments.registry_audit`.

| O que | Quantos |
|---|---|
| Adultos e menores | 25 e 5 |
| Direções entre adultos | 600 |
| Direções em que pode haver atração | 115 |
| Pares em que ela pode ser recíproca | 43 |
| Impedidas por idade | 270 |
| Impedidas por orientação declarada ou ausente | 119 |
| Impedidas por parentesco ou por morarem juntos | 96 |
| Possíveis e sem vínculo escrito | 72 |
| Possíveis com alguma atração inicial | 28 |
| Possíveis já acima de 0,30 | 20 |

## O que isso quer dizer

- **88 das 115 direções possíveis não têm registro de vínculo.** Para elas, a regra atual só conhece a química fixa. É onde um par novo pode aparecer.
- **Bia, Célia, Lídia e Rosa não têm orientação declarada.** Ninguém inventou uma. A consequência é que delas não parte romance, mas alguém pode se interessar por elas.
- **Uma atração forte e sem volta:** Tomás por Eva, 0,62 contra 0,14.
- **Treze vínculos foram escritos em um só sentido**, como o de Davi para Gael e o de Vera para Íris. Pode ser intenção ou esquecimento.

## Ações contadas como românticas (P5)

**[lido]** O estudo da V0.3 somava `mensagem`, `puxar_assunto` e `convidar_cafe` aos gestos de Raul para Íris. O texto dizia "procura", o que é correto, mas a lista se chamava `ROMANTIC`.

**Conclusão: P5 confirmado nas medidas, não no motor.** `vits/story/acts.py` tem agora uma tabela única:

- Romântico: flertar, convidar para jantar, sair juntos, declarar-se, beijar, passar a noite, combinar exclusividade, assumir em público, falar do que são.
- Ambíguo, contado como contato: mensagem, café, puxar assunto, elogio, relembrar, presente.
- Pedir espaço é limite. Terminar é término. Conversa franca e perdão são reparo.
