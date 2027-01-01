# Pretraining plus post-training: what to prepare now, and when to do it

Asked for by the user, 2027-01-02: once the community has gathered a few thousand games, and complete games by strong players can be picked out, pretrain first and then do reinforcement learning; perhaps learn the rules first, and train after thoroughly mastering how each keyword is played.

## Conclusions

1. **A few thousand games are not enough of a base for "learn from real players first", but enough for four other things**. Others who start from human data have hundreds of thousands of games; our 486 usable games give 107 thousand decisions, 5000 games about 1.1 million, and the arena plays that many in a minute. The current network does better than the players when it takes over from most positions, so having it learn from players is teaching it downward.
2. **"Learn rules and keywords first" has been done and was useless**; do not redo it as it was. It can be taught what each card does, and plays no better ([learn the cards first](cards-first.md)). What is missing is not "what does this card do" but "holding it, what happens five turns later". The next pretraining should teach the latter.
3. **Prepare the data now**, which costs almost nothing; train when the thresholds are met, which are written down below in advance.

## What was read

| Who | Data | What it shows |
| --- | --- | --- |
| AlphaStar (StarCraft 2) | 970 thousand human replays (number from a survey) | Learn from humans first, then reinforcement learning, held close the whole way: 149 points against 1020 and 1400. See [learn the cards first](cards-first.md) |
| VPT (Minecraft, 2206.11795) | Large amounts of video | In post-training the policy must be held near the pretrained one, or it forgets |
| Metamon (Pokémon battles, 2504.04395) | 475 thousand real player games, filled up to 5 million with self-play | 200 million parameters; imitate first, then offline reinforcement, and finally get strong from self-played data. Human data is only the seed |
| World model pretraining (Rubik's cube, EMNLP 2026 Findings 1012) | Synthetic, no humans | Learn "what happens if I do this" first, then reinforcement learning, which does better; with long training, about one eighth of the total compute is best, with short training more is needed |
| Filtering human data (2406.04208), a few demonstrations plus reinforcement learning (2603.27400) | Small | Human data of mixed quality is useful only after filtering |
| Us: `cards-first`, `keeps` | 220 million steps of random play | The effect of a step can be taught (0.29 → 0.88), half is forgotten by rounds 20–40; while remembered, no better either |

Two differences from us: the Rubik's cube has no luck and no opponents; Pokémon has no card pool that changes every turn.

## What a few thousand games can do

| Use | How many needed | Now |
| --- | --- | --- |
| Exams: test sets can be changed often, with smaller error | Each set holds out 80 games, that is a change every 270 games or so | Enough, already rotating |
| Opponents: more varied boards seen on each turn | The more the better; most lacking from turn 13 | In use |
| Starts: play on from real players' complete positions | Tried, drawing them uniformly brings no benefit | Set aside |
| **See how real players get to places it cannot**: games won without Mechs, holding cards, or leveling early | Only a few hundred games of each kind can tell playing well from luck | Only 201 first-two games in all, fewer in each kind |

## How to pick strong players' games

- **Cannot pick by placement**: a game's placement is mostly luck, and the choices of the first two are only 0.010 ± 0.048 better than those of the last four ([compared with real games](real-games.md)).
- **Cannot pick by person**: the records deliberately hold nothing that links one person's games, and this does not change.
- What can be picked is **whether the opponents are strong** (reliability 0.72) and **whether the game is complete**: opponent strength in the top half, top four, not conceded, not left. When the thresholds are met add one more gate: at a few key steps, play both sides a few hundred times with the strongest network of the time, and keep the steps where the player really is better, not whole games.

## When, and what

**Thresholds** (written 2027-01-02, start only when all are met):

1. 5000 or more complete games, of which 1000 or more with opponent strength in the top half and in the top four.
2. The new main line has stopped improving: doubling the training time improves the big exam by less than 0.05 on average. Now doubling still gains 0.26, and pretraining cannot be cheaper than that.
3. The learning curve says the data helps: with the existing games, learn from real players with a half and a quarter of them, and see how much accuracy on held-out games rises. **If doubling the games raises it by less than 1 point, wait for more games**.

**Once they are met**, first a kill test of under a day, then the long run:

1. Pretraining learns three things: its own board, tier and remaining HP a few turns later (learned from games the arena plays itself, no shortage of data); real players' choices at steps proven better (small weight); placement.
2. About one eighth of the total compute; first train a small network for 320 rounds and compare with the control.
3. Hold it during post-training and withdraw the strength slowly; every 40 rounds measure how much it still remembers; if it has forgotten to below half, it does not count as tried.
4. **Bar**: judged as a big change in the [process](../process.md#big-changes).

## Preparations made now

- Every step's position and action in the trajectories are kept whole, and filled in automatically on format upgrades ([docs/protocol.md](../../docs/protocol.md)). **Do not delete them to save space**.
- The cleaning rules (nobody playing, conceded, decided) are already written into `tcai.human` and `tcai.testset`, and will be used again when picking strong players' games.
- The held-out 30% of lobbies never enters pretraining, or all exams are void.
