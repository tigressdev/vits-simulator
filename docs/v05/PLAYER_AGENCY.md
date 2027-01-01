# Player agency (V0.5.1)

Three things are kept apart:

| | Where | Who decides |
|---|---|---|
| What a character wants by themselves | `vits/behavior`, unchanged | the engine |
| What the player asks for | `product/agency` | the player; a low wish of the character never forbids it |
| How the other person answers | `encounters.respond`, `follow.willing` | the other person, with their own random stream |

Only hard limits stop a request: distance and time, closed doors, age, kinship, what the person knows, an earlier no or a request for space, and the orientation that the author wrote for the accompanied person.

## Files

| File | Holds |
|---|---|
| `agency/reach.py` | Who is known, which number or address was given, where somebody works, public events, the way there |
| `agency/catalogue.py` | The requests in 13 categories and the state of each one for two people |
| `agency/__init__.py` | The queue: start, travel, wait, interact, finish, interrupt, cancel |
| `agency/follow.py` | Answers, appointments, introductions, what was learned, the sentences |
| `frontend/js/agency.js` | The page of two people, the queue and the city |

The engine is not modified. `civic.run` accepts the loop that lets time pass, so that the queue is looked at after each event. With an empty queue the world is identical, digest by digest, to the one without it (`test_an_empty_queue_changes_nothing`).

## First contact

| Way | What happens |
|---|---|
| Introduce yourself | In the same room, or at a workplace that is open to the public, during the shift |
| Ask somebody in common | The friend agrees or not, then asks the other person, which takes about an hour. A yes passes on a number, or an address |
| Attend an event | Nobody promises that the other person will be there |
| Exchange contact details | In person, after having met |

A number, an address or the present whereabouts of somebody are shown only if the accompanied person could know them.

## States

Available now · Available after travelling · Requires an introduction · Requires contact information · Requires a closer relationship · Recipient unavailable · Temporarily unavailable · Blocked by a personal boundary. Each closed one carries its reason, and a way around it when there is one.

## Time

A request lasts as long as it lasts: a call of nine minutes moves the clock nine minutes. A night or a shift gives the word back as soon as it has begun. Putting something in the queue takes no time. Calls that nobody answers are repeated up to five times, 25 minutes apart.

## Romance

Compliments and a first sign of interest can be tried between any two adults who are not family. If the accompanied person feels nothing, an ordinary conversation carries the words, the other person answers honestly, and no attraction is written by the request. Flirting, dates, a kiss and what follows need the feeling in the person who asks, and the steps of the engine. Every one can be refused.

## Acceptance: the same patient player, two weeks

`python reports/v05/agency/play.py vit.beatriz vit.eva 1 2 3 4`. New game, hybrid, at most two requests a day, the same order for every pair. Feelings are written as first / second person at the end.

| Pair | Seed | Met | Done | Declined | Missed | Affection | Trust | Attraction | Resentment |
|---|---|---|---|---|---|---|---|---|---|
| Béatrice, Eva | 1 | Tuesday 15:11 | 17 | 11 | 3 | -0.72 / -0.32 | -0.39 / -0.21 | +0.00 / +0.00 | +0.68 / +0.47 |
| Béatrice, Eva | 2 | Thursday 11:44 | 20 | 7 | 2 | +0.23 / +0.52 | +0.29 / +0.46 | +0.00 / +0.00 | +0.17 / +0.08 |
| Béatrice, Eva | 3 | Tuesday 11:07 | 8 | 9 | 0 | -0.07 / +0.07 | +0.17 / +0.17 | +0.00 / +0.00 | +0.24 / +0.13 |
| Béatrice, Eva | 4 | Monday 15:38 | 23 | 6 | 4 | -0.87 / +0.01 | -0.41 / +0.22 | +0.00 / +0.00 | +0.81 / +0.44 |
| Béatrice, Eva | 5 | Wednesday 09:40 | 18 | 13 | 0 | -0.84 / -0.49 | -0.41 / -0.23 | +0.00 / +0.00 | +0.79 / +0.56 |
| Béatrice, Eva | 6 | Tuesday 11:00 | 4 | 7 | 3 | -0.16 / +0.02 | +0.01 / +0.08 | +0.00 / +0.00 | +0.14 / +0.05 |
| Béatrice, Eva | 7 | Tuesday 11:00 | 2 | 9 | 1 | -0.23 / -0.13 | -0.00 / -0.01 | +0.00 / +0.00 | +0.18 / +0.09 |
| Béatrice, Eva | 8 | Monday 15:14 | 9 | 17 | 3 | -0.60 / -0.26 | +0.01 / +0.13 | +0.00 / +0.00 | +0.53 / +0.34 |
| Nina, Tommaso | 1 | Thursday 15:38 | 24 | 5 | 3 | +0.64 / +0.65 | +0.50 / +0.53 | +0.26 / +0.06 | +0.03 / +0.03 |
| Nina, Tommaso | 2 | Monday 15:56 | 24 | 5 | 4 | +0.43 / +0.26 | +0.38 / +0.32 | +0.40 / +0.46 | +0.12 / +0.20 |
| Nina, Tommaso | 3 | Wednesday 09:42 | 23 | 2 | 8 | +0.16 / -0.03 | +0.24 / +0.19 | +0.05 / +0.03 | +0.22 / +0.31 |
| Noa, Teodoro | 1 | Tuesday 15:23 | 18 | 5 | 8 | -0.44 / +0.26 | -0.21 / +0.20 | +0.11 / +0.06 | +0.49 / +0.07 |
| Noa, Teodoro | 2 | Monday 16:00 | 14 | 4 | 11 | +0.23 / +0.45 | +0.25 / +0.38 | +0.08 / +0.20 | +0.11 / +0.03 |
| Noa, Teodoro | 3 | Tuesday 15:06 | 18 | 3 | 11 | -0.18 / +0.52 | -0.02 / +0.42 | +0.06 / +0.05 | +0.30 / +0.01 |

- Béatrice and Eva met in all eight runs, always in the first week.
- The endings differ: friendship, respect with friction, distance, open resentment.
- The resentment comes from the engine's own conversations between the two, which often go badly, and from the player's script, which keeps asking after a no. Calls that nobody answers cost nothing. Checked on seed 4: 0.75 of 0.81 came from conversations.
- No attraction between Béatrice and Eva appeared in two weeks. The author left that door open for both, and the engine opens it slowly with good private time: the highest value was 0.20 of the 0.50 that it takes (Eva, seed 2). The speed is a parameter of the engine (`openness_rate`) and was not touched.
- Strangers can be drawn to each other: Nina and Tommaso, seed 2.

These are demonstrations, not statistics: few seeds, one way of playing.
