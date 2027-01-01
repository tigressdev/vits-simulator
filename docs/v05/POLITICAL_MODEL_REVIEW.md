# Political model review

The political economy is optional, lives in `product/civic/`, and with it off the simulation is exactly the historical one (tested). Two models exist. **`reference`** is the first version, reproduced bit for bit. **`balanced`** changes one assumption at a time. Neither describes a real society.

Four things are kept apart: a person's **values** (the engine's, never rewritten here), the movement they **sympathise** with, the ground on which they **accept authority**, and the **vote**, which is cast in the engine's own referendum.

## The questions

| Suspicion | What was found | `balanced` |
|---|---|---|
| Too many Communist sympathies | **Mostly the cast, then the network.** By values alone, 14 of 25 adults are closest to the Circle, 9 to the Liberals, 2 to the League. Under the charter, `balanced` ends with 16, 13 and 15 people in the Circle; without the influence of trusted people, with 13, 11 and 11. Gains and leaders add about one person each | Unchanged. Correcting it would mean rewriting people |
| Rules dominate authority (18 of 25) | **An artefact.** Three scores on different scales were compared directly | Compared with the city's own spread: about 9, 7, 9 |
| Each movement has its vote | True in `reference`: League → postponement, Liberals → concession, Circle → cooperative | The movement only strengthens an option the person's values could support |
| A strike starts at three people | True: below three never, from three always | The chance grows with numbers |
| The charter cannot be struck | True by construction: 0 stoppages in 21 days | Less likely, not impossible: 4 in 21 |
| Income buys support, support moves income | Exists, through household pressure and through stoppages | Gains weigh less for those who do not earn |
| Everybody at home gets the whole gain | True: a household of six counted the same rent six times | Members share it; earners feel it more |
| The Sunday opinion may come after the vote | True: the order is settled at 18:00 and the polls close at 17:00 | Both models leave alone whoever has voted. The last opinion must not be read as an explanation of the vote |
| The winner of the route is favoured | A bonus of .18 for whichever route is in force: between half a person and two and a half | .06 |

## Does it change the vote?

Hardly. In nine pairs of weeks with the same seed and route, `reference` and `balanced` gave the same ballot in eight. Persuasion moves a preference by .045 a day, against voting noise of .30. Most differences between routes come from ordinary life going another way after money arrives, not from persuasion.

## The same lease, another signature

The Bible's suggested next trial. Same rent, same order, seed by seed:

| Condition, `balanced` | Votes (seeds 42, 7, 2026) | Circle on Sunday |
|---|---|---|
| Ottavio signs | 7/10/1, 10/7/1, 9/7/2 | 16, 12, 15 |
| David signs | 7/10/1, 10/7/1, 9/7/2 | 16, 15, 16 |
| Nobody signs | 7/10/1, 10/7/1, 9/7/2 | 16, 12, 15 |
| Ottavio signs, the rent never arrives | 9/6/2, 10/7/1, 9/7/2 | 15, 12, 15 |

Votes are cooperative/concession/postponement. Within a seed the signature never changed a ballot. Withholding the rent changed one week in three. In these weeks the money mattered more than the name. The rent hardly shows in the de Valence cash, because it is eaten and paid to the roofer. Three seeds cannot carry a conclusion.

## Recommendation

Keep `reference` as the default until the author decides, and use `balanced` for new studies. Do not tune either towards a result. Next: one hundred seeds for network against conviction, and a slower daily nudge that stops on Saturday.

Data: [experiments.json](../../reports/v05/experiments.json), [network_probe.json](../../reports/v05/network_probe.json). Reproduce with `python -m product.research.playable`, `.network` and `.sympathy`.
