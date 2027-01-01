# Compared with real games

Games played following the advice, taking over from real positions, filtering step by step, branching off.

## Following the advice in real games (2026-12-29)

The user asks to start from the goal and from what people need. The goal is the placement in real games when a person plays by the advice, and the exam setting is only a stand-in, so ask first: how much do people listen, where are the games played by the advice lost, and does the exam setting deceive us.

- **People almost always follow** (`runs/heard.py`, `runs/heard_report.py`: the overlay's own record of "when which advice was shown", matched in time with each step in the log; 14 games on this machine, 2362 steps where new advice was visible): two games were not followed (20%, 30%), the other 12 followed 73–98%, median 93%. From seeing advice to acting, median 1.1 seconds. Followed least are "play" (72%, mostly another card played first), "use" (68%) and turn 13 onward (63%).
- **It is not lack of time**: after finishing a turn 30–80 seconds remain on average; from turn 9, time ran out with advice still not done in 2 of 54 turns.
- **So do not train for "people follow only half"**: in theory, whether advice will be taken should be written into the environment and the optimum then sought (2209.01874), but when the share taken is close to 1 it equals the strongest policy (proposition 4.4 of the same paper); a chess engine trained specifically for weak partners wins 55% when teamed against a strong engine, and drops to 37–44% as soon as the partner model is wrong (2405.05066). Look again later when others use it more and the follow rate is low.
- **The 20 games played by the advice average 2.45 ± 0.36 places, 90% top four, 30% first** (`runs/realfights.py`; 12 games in the overlay's records with 70% or more followed, plus 8 that agree 55% or more with the network of that time, using several networks from b1 to `long-b`). The 160 games it played itself on the same batch of samples are 4.11 ± 0.20. With few games and old networks, how far the share of firsts is from the exam setting cannot be told now.
- **Lost late to opponents that double past us**. Total Attack and Health of both sides in each fight (median, games played by the advice):

  | Turn | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 |
  | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
  | Us | 125 | 221 | 502 | 742 | 902 | 1166 | 1479 | 1697 | 2150 |
  | Opponent | 97 | 143 | 286 | 361 | 469 | 848 | 3091 | 1591 | 7756 |

  On turns 9–13 we double 0.40 times per turn, the people it played itself 0.71. In 86% of the 21 fights lost from turn 11 on, the board was smaller than the opponent's; in games that ended after turn 12 without first place, the last opponent was nearly 2 doublings (four times) larger than us. Those opponents were complete boards with amplifiers (Brann Bronzebeard, Titus Rivendare, Tichondrius, with Demons, Dragons, Undead, Quilboar, Murlocs). In the 38 games it played itself to first, the final boards were Aberrations 7, Demons 6, Dragons 5, Pirates, Quilboar and Mechs 4 each; 10 of the 20 games played by the advice were Mechs.
- **The exam setting is accurate** (`runs/fairfights.py`, 2048 games per cell, seed 610). Opponents still alive in `fair` on turns 12, 13, 14 have a median of 1525, 2549, 2870; those seen in real games are 1537, 2638, 3205; how many opponents remain and how large our own board is are also close to the real games played by the advice. In real games, playing by the advice gives 2.45 ± 0.36 places and 30% ± 10% firsts, `win5` in `fair` gives 1.92 places and 45%: within the error, so the exam setting is not changed. **To see how strong the generated opponents are, count only those still alive**: counting the eliminated ones too, the median on turn 12 is only 526, and the exam would seem too lenient.
- **Over 80% of the places lost in `fair` are lost after turn 12** (placement minus 1, divided by the turn of our last fight; doublings behind: in games without first place, how much larger than us the largest opponent still there in the last fight was):

  | `fair` | Placement, firsts | Lost after turn 12 | Doublings behind in losses after turns 12, 13, 14 | `hard` placement, lost after turn 12 |
  | --- | --- | --- | --- | --- |
  | win5 | 1.92, 45% | 85% | 1.7, 2.4, 1.7 | 3.05, 69% |
  | `long-b` | 1.72, 58% | 83% | 1.6, 2.3, 1.6 | 2.80, 67% |
  | `long-b2` round 2480 | 1.58, 65% | 82% | 1.6, 2.0, 1.6 | 2.54, 70% |
  | `zero` round 960 | 1.60, 64% | 80% | 1.4, 1.9, 1.6 | 2.60, 66% |

  The early game is already won to the limit, and most of the places still to gain are here.
- **Being behind late cannot be measured by stats alone** (`runs/sizewins.py`, every fight of the 160 games it played itself; how much the log odds of winning rise when stats double):

  | Turn | Fights | Larger side wins | Added by one doubling | Side more than twice as large wins |
  | --- | --- | --- | --- | --- |
  | 3–5 | 446 | 83% | 3.09 ± 0.32 | 98% |
  | 6–8 | 450 | 85% | 2.41 ± 0.23 | 94% |
  | 9–10 | 255 | 77% | 1.10 ± 0.15 | 88% |
  | 11–12 | 191 | 78% | 0.86 ± 0.14 | 85% |
  | 13 on | 168 | 78% | 0.59 ± 0.11 | 82% |

  The larger side still usually wins, but one doubling weighs only a fifth of what it does early: late boards differ hugely from each other, and what stats do not contain (Divine Shield, Reborn, Venomous, positioning) matters more too. This is also why `swell`, which doubles board size in training, gets a worse placement. To judge whether the late game improved, look at `fair` and `hard` placement and how much is lost after turn 12; "late growth" is only for reference, not a bar, and not a reward either.
- **Real players lose more HP and level up more early, and grow faster late, but neither can yet be called the cause** (`runs/blood.py`, `runs/tier.py`, the 160 games it played itself; late growth is how many doublings per turn from turn 8 to 12, only in the 88 games still alive on turn 12):
  - The third with the fastest late growth lost a median of 20 HP before turn 8 and had a turn-8 board of 116; the slowest third lost 15.5, with a board of 199. Each extra 10 HP lost gives 0.070 ± 0.035 more late growth; with equal turn-8 boards only 0.044 ± 0.038.
  - One tier more on turn 8 gives 0.117 ± 0.055 more late growth; 0.075 ± 0.059 with HP lost and board both equal.
  - Placement (148 games still alive on turn 8, all three fitted together): one tier more is 0.47 ± 0.27 places better, 10 more HP lost is 0.86 ± 0.15 places worse. HP is a cost and does not turn into late growth by itself.
  - The clearest difference is tier: on turns 8, 10, 12 its own games are at 4.57, 5.43, 5.75, games played by the advice 3.85, 4.25, 4.19; all 38 first-place games reached tier 5, only half of the 20 games played by the advice did, two and a half turns later. Of the 14 advice games without first place, 3 still had 30 or more HP unused at the start of the last turn.
- **A real player's strength is not constant within a game** (`runs/persist.py`): for the same player 1, 3, 6 turns apart, the correlation of the board's rank within the turn is 0.84, 0.59, 0.26 (from turn 8); generated opponents are 0.87, 0.67, 0.46, drifting about as fast. Only one thing differs: 28% of generated ones shrink each turn, real players 4%.

## Taking over from real games (asked for by the user, 2026-12-28, measured, not trained yet)

The user's idea: take strong, hard real games and let the network take over at various turns; where it does worse than the original game, train on that.

**How real players' games were used before**: opponents follow real players' boards; half the seats took over real players' positions on turns 5–10. But only the board, tier and HP at fight time were taken over, **no hand, shop or Gold**; the half with the largest stats was picked, whose correlation with final placement is only 0.2, and 40% of the first-two positions are not in it. So what strong players were holding and what they planned next never appeared in training. The arena can now play on from a complete position (`Arena.resume`).

**What was read** (all read in the original except where noted):

- **The closest is RGSC** (2602.20809, ICLR 2026, Go, Othello, Hex): half of self-play starts from positions where "value and outcome differ most", swapped out once learned. Over the three games it averages 77 Elo above AlphaZero. The item most relevant to us: continuing from an already strong network, its win rate against KataGo goes 69.3% → 78.2%, training as before gives 70.2%, and **picking positions at random gives 69.2%, a lower Elo than training as before**. We are picking at random right now, and are also in the late stage.
- **DAGS** (2605.14379): adversarial games with incomplete information; starting midway from real players' games makes a big difference when exploration is hard. Tried only on small card games and artificial data. It points out that midway starts bias the judgment of hidden information, and a "where it started" marker is enough; the only thing we cannot see is the opponent's board, so the effect should be small.
- **Use real players as starting points, not as answers** (Backplay 1807.06919): use only their positions, not learn their actions, so it can surpass them. This also gets around "learning by following real players is useless" (see "Imitating real players").
- **Filtering by level**: AlphaStar keeps only replays above 3500 points, then fine-tunes on won games above 6200, but it had 970 thousand games (number from a survey, original not read). We have no rating (whether to have one: see "How to pick hard, good games"). **Filtering by placement only, what gets picked is mostly luck** (2205.15967: in environments with randomness, learning from trajectories with good results learns a bias).
- **Against**: RGSC's games have no luck, and the paper leaves random environments for later. With luck, "the gap between value and outcome" is mostly luck, not something unlearned. 2408.15099 also measures that the usual regret estimates follow the success rate, not the true regret; it changed to having the network play the same position several more times and then picking. So **a single game doing worse than the original does not count as worse**; play it several times, or pool by kind of position.

**What was measured** (`long-b`, 166 games, 2010 turn starts; all bars written down beforehand):

1. **Taking over at each turn: in no kind of position is the network worse than the player** (`runs/takeover.py`, 6 plays each, error by game). The bar is worse by more than 2.5 standard errors.

   | Turn taken over | 1–2 | 3–4 | 5–6 | 7–8 | 9–10 | 11–12 | 13 on |
   | --- | --- | --- | --- | --- | --- | --- | --- |
   | Player's original placement | 3.75 | 3.75 | 3.75 | 3.70 | 3.27 | 2.39 | 1.70 |
   | Network playing from there | 1.76 | 1.79 | 1.82 | 2.34 | 2.48 | 2.08 | 1.33 |
   | Network better by (± 0.1–0.2) | 1.99 | 1.97 | 1.93 | 1.36 | 0.79 | 0.31 | 0.36 |

   - The lead is smallest in positions about to come together (turns 6–12): with two or more of a guide's core cards, better by 0.29 ± 0.18, with none 1.56 ± 0.19; at tier 6 better by 0.38 ± 0.16, at tiers 3 and 4 by 1.5. By tribe, Aberrations, Dragons and Demons are better by least (0.37–0.56), with error 0.4, indistinguishable.
   - **Good, hard games did not point out weaknesses either**: in the third with the strongest opponents (55 games), the network is better by 2.02 ± 0.26. In the 69 first-two games the players' original is 1.36, the network 1.73, which looks like the players are better, but it is selection: they were chosen because the result is known to be good, and good luck was chosen along with it. After balancing the luck (item 2 below), the choices of the first two are no better. Games both hard and first two are only 14, too few to train on alone.
   - Do not take the absolute placement differences seriously: the network meets drawn opponents, not those of that table. Only differences between kinds can be trusted.
2. **Players' steps are no better than the network's** (`runs/players.py`, 1986 places where they chose differently, 4 pairs each, with the same new luck). The first two's choices differ by 0.030 ± 0.024 places, everyone's by 0.041 ± 0.020; no kind of action is better by 0.05.
   - **Filtering by placement does not separate good from bad**: the first two are only 0.010 ± 0.048 better than the last four. One step differs by only a few hundredths of a place, and placement is mostly luck.
   - So do not learn real players' actions, not strong players' either; the same conclusion as "Imitating real players".
3. **There are positions the network itself misjudges** (`runs/ownerror.py`, `runs/calibrated.py`, take over again with other opponents; only what is there in both runs counts as its error):
   - Predicted placement is off by 0.50 places on average, 0.44 after calibrating by turn. **Concentrated on turns 9–10 (0.76), 7–8 (0.48), 11–12 (0.46)**, 0.3 on other turns. These are the times of pivoting and coming together, and also where it leads players by the least.
   - **Only 16% of a single game's surprise is misjudgment, 84% is luck and opponents**. For the fifth misjudged most, half remains with other opponents. So one cannot pick by one game's result; it has to be accumulated by position: with 12 plays of every position, 70% of the difference is real.
   - Misjudging does not mean it can play better; whether it can is only known by training.

**Conclusion**: real players' games cannot serve as answers, but can serve as starting points. In "train on what is worse than the original game", replace "worse than the original game" with "what the network itself misjudges".

**How to pick hard, good games** (asked for by the user):

- **Difficulty can be measured accurately**: where each turn's opponent boards rank within the turn, averaged (`hard` in `tcai.human`). Its correlation with the player's placement is 0.27, and 0.1 stronger is about half a place worse.
- **The player's rating is not needed** (asked by the user, 2026-12-30; 51 games whose `game` record still keeps the thousand bracket, brackets 0 to 5000; 328 games in all have trajectories):
  - The rating bracket says nothing about difficulty: within the same day, its correlation with opponent strength is −0.02, with placement −0.02. Not split by date it is −0.37, which comes from the dates (accounts were changed, and opponents also got stronger day by day). Blizzard states it: [matching uses only the hidden internal rating, and the visible one climbs from 0 every season](https://hearthstone.blizzard.com/en-us/news/23523064) (a 2020 explanation, no newer one found); only the latter can be read from memory.
  - The game's content says the difficulty itself: splitting a game's opponent strength on alternate turns into halves gives correlation 0.56, reliability of the whole game 0.72.
  - The bracket could only tell us "how well this player does in the long run", which one game cannot show (see the next item). But there is no place to use it now: players' actions are not learned, and the network takes over from every kind of position better than players; `whole-good` filtered by difficulty and placement, and training on it brought no benefit either. So it is not restored. **When to think again**: when learning from players' actions, or when games above 10 thousand points are numerous enough to train on alone (now 1 game). Then, before uploading the thousand bracket, first think through whether it identifies people: players in high brackets are few.
- **For the time being only placement is available for "good"** (step-by-step filtering below): another whole-game ruler does not work, "how much better than the network itself the player's turns were in this game", with no association between turns one apart in the same game (−0.015 ± 0.008); good and bad jumps from turn to turn.
- So take **opponent strength in the top half and top four: 36 games, 497 positions** (of 147 games, 1774, the held-out ones not counted). The luck in placement does not get in the way here: only start from those positions, do not learn that game's actions.

**How to train** (`tcai.positions`, the arena's `set_positions`): in games seated with real players half start from complete real positions, opponents drawn separately; each round they are reordered by error (predicted placement calibrated by turn, compared with that position's accumulated outcomes, minus the share due to luck), a quarter is still drawn uniformly, and what is learned appears less. The reward is still only placement.

From `long-s` round 960, train 160 rounds each, all other parameters the same:

| | Positions | How drawn | Opponents |
| --- | --- | --- | --- |
| `whole-good` | Hard and good | By error | One notch stronger (`--whole-hard 0.6`) |
| `whole-even` | All | Uniform | As usual |
| `whole-none` | None, as before (`--starts`, boards only) | | |

- **Bar** (written beforehand): on the new exam `taken` (19 held-out games, 236 positions, complete takeover), if `whole-good` is more than 0.05 places better than both others, and `fair` and `hard` are not 0.03 worse, continue with a long run and use it on the large network. If indistinguishable from `whole-even`, filtering and picking are useless, look only at the complete-position item: keep it only if `whole-even` is 0.05 better than `whole-none`. First give `taken` to `long-s` and `long-l`, trained twice with the same parameters; if they differ by over 0.05, raise the bar to that number.
- **Result: did not pass the bar, not adopted** (2026-12-28, 4 batches of 8192 games in all per cell, paired, standard error 0.012–0.021).

  | | `taken` | `fair` | `hard` | `unseen` | `start` |
  | --- | --- | --- | --- | --- | --- |
  | `long-s` round 960 (starting point) | 1.895 | 1.715 | 2.723 | 1.525 | 4.306 |
  | `whole-none` | 1.867 | 1.712 | 2.698 | 1.502 | 4.306 |
  | `whole-good` | 1.858 | 1.692 | 2.667 | 1.506 | 4.295 |
  | `whole-even` | 1.884 | 1.714 | 2.744 | 1.498 | 4.293 |

  `whole-good` is better than `whole-none` by 0.009 ± 0.015, 0.020, 0.031, −0.004, 0.011, all within the difference between two training runs (0.03); on `taken` two runs differ by only 0.008, so the bar was not set strictly. Training by taking over real positions did not even play the real positions themselves better: what is missing is not having seen them. The parameter `--whole` stays, to be used once the way of learning can change how it plays. `whole-none` is also only 0–0.03 better than the starting point: `long-s` had already flattened at round 960, and another 160 rounds of the same training from this start barely rise, so if `both` or `growth` have a benefit, it is easier to see.
- **Kill test before training: cannot be measured, does not count** (`runs/room.py`, `runs/room_power.py`). Have `long-l`, `td9`, `win5` take over the same positions twice too; in the first run pick the best-playing network for each position, in the second compare with `long-b`. The difference is 0.021 ± 0.013 in hard, good positions, 0.020 ± 0.008 in all positions, short of the "0.05 better" set beforehand, so by the bar it should not be trained.
  - **But this ruler cannot see room known to exist**: measuring `td9` with `win5` also finds none (−0.000 ± 0.007), yet `td9` later improved by another 0.10–0.13 places. Predecessors and siblings are blind in the same places, so from now on they are not used to judge "no room".
  - `long-b` and `long-l` are indistinguishable in every kind of position (better by 0.007 ± 0.007), once again showing that size does not help.
  - **The progress from long training is all on turns 1–11** (taking over from there, 0.14–0.16 places better), none from turn 12 (0.012 ± 0.013): by then the outcome is settled, and little can be learned starting there.
- Where it may fail: each position gets several hundred games in 160 rounds and may be memorized (so judge on held-out games); with more midway starts, turns 1–6 are trained less (watch `fair`); with opponents one notch stronger, `fair` may get worse.

### Filtering step by step: which of the player's steps really beat the network's

Placement, rating bracket and whole games are all too coarse: half the steps in a game say nothing about the other half (correlation 0.04); good or bad is a matter of one step. But one step's worth is not large either: with opponents redrawn each time, the real difference between steps is only 0.10–0.15 places, while one play's luck is 1.4 places.

**How to filter** (`runs/steps.py`, `short` of `Arena.branch`): for every step where the player and network chose differently, play each of the two choices once under the same luck and opponents, with the network playing on afterwards. Three rounds: a quick look at all with 8 pairs, played only to the start of the next turn and scored with the network's estimate at that time; the best 600 steps plus 300 random ones, 16 pairs each played to the end; the best 200 steps with entirely new games, 48 pairs each. **Only the third round counts**: picking in the first two rounds picks luck in too. The method is like PROVER (2609.36178), propose, verify by replaying, learn only what verified as good, with one more round, because it itself notes that with few plays, keeping only the good ones keeps luck.

- **Bar** (written before seeing results, 9601 steps from hard games): if the 200 steps of the third round are 0.10 places or more better on average, use them to teach; 0.05–0.10, add plays and ordinary games and look again; under 0.05, nothing can be learned from players' single steps, keep only the positions. With 48 pairs for a single step the error is still 0.2 places, so look at the mean of the whole group, do not count "how many steps are significant".
- **Result** (12-28, `long-b`): the third round's 200 steps are better by **0.069 ± 0.019** on average, randomly drawn ones differ by 0.034: better steps exist, but not up to 0.10, so by the bar add plays. All 9601 steps differ by 0.015 ± 0.004 on average; no kind of action is one where players are better, leveling differs most (−0.150), card choice next (−0.082).
  - The 8-pair quick look picked out nothing (0.658 better at picking time, −0.040 ± 0.016 played to the end). The quick look itself is not wrong: within a game its correlation with the end is 0.62, slope 0.92, only the differences between steps are much smaller than luck, and 8 pairs are not enough.
  - The plays of one step use the same batch of opponents, which counts "this batch of opponents happens to be vulnerable to this" as the step's merit: in hard games the computed variance is 0.267 ± 0.077, with redrawn opponents only 0.022 ± 0.013.
- **Adding plays** (`runs/steps_half.py`, written before seeing results): after the 8-pair quick look halve round by round, each round keeping the better half and doubling the plays; after four rounds the best 300 steps get entirely new games, 48 pairs each played to the end. If 0.10 places or more better on average, use them to teach; if not, the road of single steps ends here, keep only the positions.
  - **Result**: 200 steps were taken (the script's default, not the 300 written), better by **0.118 ± 0.027** on average; taking 300 would be about 0.09–0.10, right on the bar. The 600 steps kept midway, computed with a new 128 pairs, are 0.067 better. Good steps can be filtered out, at the cost of 800 thousand games.
  - 134 of these 200 steps come from games placing 5th–8th, and are just as really good (0.114 ± 0.037, steps from top-four games 0.127 ± 0.032): **filtering by placement would lose two thirds**. In lost games both the good and the bad are large; 80% of the worst 200 steps also come from there, and on average they are worse (−0.031, top-four games about −0.005).
- **The test before teaching: it teaches nothing usable in other games, do not teach** (`runs/steps_teach.py`, added only after seeing the results above). Split into five parts by game, teach the policy's last layer with the merits measured on four parts, and see whether it recognizes them in the remaining one.
  - It recognizes which are worse (one standard deviation is worth 0.026 ± 0.004 places; the network's own confidence, predicted placement, turn and action kind combined also give 0.026), **but cannot recognize which are better**: the 480 steps it likes best, computed with the quick look that took no part in picking, are 0.004 ± 0.012 better.
  - The same procedure can see things that can be learned: taking instead what another 256 rounds of training changed in `long-b2`, shrunk to equally small and with equally large noise added, the 480 steps it likes best are 0.062 better.
  - So these good steps are each one of a kind, and teaching by them would only memorize them. Only the last layer was tried; teaching the whole network together needs several times as many steps to be worth trying again.

### Branching off from a dream game (asked for by the user, 2026-12-28)

The user's idea: the early game sets the floor and the late game the ceiling, the network is too greedy for the present and has no setup or trade-offs; the earlier stats get high, the stronger. Take real dream games, change strategy at various stages, and see whether larger stats and better placement can branch off.

**Method** (`runs/forks.py`, `long-b`): the 40 games whose board stats ranked highest within the turn on turns 8–13, plus 40 random ones, played on from complete positions of turns 4, 6, 8, 10, with opponents `hard`. Ten strategies, 64 games each, with the same starting point of luck and opponents within a run: as before; level up three turns in a row; level up two turns first then refresh two more; no level-up for three turns; more refreshing; no selling for three turns; level up in a row and no selling; follow the original player's final board (`goal`); follow it and level up in a row; follow the guide whose board is most alike. For each position, pick the best strategy on half the games and compute how much better it is on the other half.

**Bars** (written before seeing results):

1. If the picked strategy is 0.10 places or more better on average in dream games: the ceiling is there, and the next step is a search that "tries several strategies at the start of each turn and then chooses", and teaching the network with it. 0.05–0.10: add plays and look again. Under 0.05: what it lacks is not among these strategies; the fault is in the usage, not the choice.
2. Whether stats are worth placement: in the same position, how much more stats (logarithm) on turns 10 and 12 a strategy gives, and how much better placement (stats on half the games, placement on the other, to avoid shared luck). Only if doubling stats is worth 0.3 places or more, use stats as an intermediate target.
3. Whether it grows slowly late: where the original player's stats on turns 9–13 rank among the 64 games the network played from the same position. If in the random 40 games it ranks above 60% on average, the network grows more slowly than real players; dream games were picked by result, so ranking high there does not count.

**Results** (306 positions, opponents `hard`; `runs/forks-hard.npz`):

1. **Changing the broad direction does not branch off to better placement.** The picked strategy, computed on the other half of the games, is −0.007 ± 0.017 places in dream games, −0.033 ± 0.013 in random games, the same at all four turns; the picking half looks 0.24 better, all luck. Nudged leveling (8 added to the score, only 0.1–0.5 tiers higher on turn 10), not leveling and more refreshing all differ by 0–0.08 places. **Pushing all the way loses much more** (same 306 positions, 32 games each, `runs/forks-right.npz`): leveling three turns in a row reaches tier 5.15 on turn 10 (4.11 as before), worse by 0.41 ± 0.05, 0.51 ± 0.06 places, with only 0.84x the stats; only starting to level on turn 10 neither gains nor loses (−0.05, −0.15); not selling for three turns is 1.2 places worse. Following the original player's final board (`goal`) is 1.3 places worse, with turn-12 stats only 0.55x of as before; following a guide is 0.97 places worse. So the fault is in the usage, not the broad direction; "try several broad strategies each turn then choose" is not done.
2. **Stats are worth placement, more the later.** Same position, same way of playing, how much better placement is when luck doubles stats: turns 6–8 0.15–0.27, turn 9 0.52 ± 0.06, turn 10 0.65 ± 0.05, turn 11 0.79 ± 0.06, turn 12 0.87 ± 0.05, turn 13 1.07 ± 0.08. This is the difference between good and bad luck within one way of playing, and **cannot be used as an intermediate target**: growing stats on purpose gets a worse placement (see `growth` below). Between strategies it comes out larger (1.36 on turn 12), stretched apart by ones like `goal`.
3. **Its ceiling is lower than real players', its median is not.** In random games, real players' stats rank only at 0.22–0.29 of its plays, short of 60%. But the later, the higher: after taking over for 2–5 turns, turn 7 ranks 0.23, turn 10 0.35, turn 12 0.41, turn 13 0.52 (eliminated ones on both sides count as 0, not only the living); those beating its best tenth are 3% on turn 7 and 21–27% on turns 12–14 (if equal it should be 10%).

**Real players grow exponentially late, it does not** (pointed out by the user). Playing on from the same batch of positions, how many times total Attack and Health doubles from the start of one turn to the start of the next (base-2 logarithm, median):

| Turn | 6→7 | 7→8 | 8→9 | 9→10 | 10→11 | 11→12 | 12→13 | 13→14 | 14→15 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Real players | 0.77 | 0.66 | 0.76 | 1.31 | 0.83 | 0.79 | 0.86 | 0.67 | 0.42 |
| `long-b` | 0.87 | 0.67 | 0.69 | 1.06 | 0.59 | 0.45 | 0.30 | 0.19 | 0.10 |

Real players grow steadily to 1.6–1.8x each turn, it slows all the way from turn 10 (error 0.04–0.15; this table counts only those still there at both ends, and more real players are out, so it will be somewhat high).

**It cashes in its late growth early** (what the user calls "too greedy for what it has", holds):

- **Within the turn it grows more than real players** (`runs/oneturn.py`, 1135 positions each played one turn, not played on, without the "only the living remain" bias). Doublings more than real players: turns 5–6 0.48 ± 0.05, turns 7 to 12 0.26, 0.41, 0.54, 0.28, 0.19, 0.13 (± 0.05–0.09), the same from turn 13. In real positions its number of steps per turn and cards turned over are about the same as real players', it is not unwilling to sell; where it differs is which ones it sells (below).
- **It leaves less for later than real players do**. Same game, same turn, same network, how much it grows standing on the board a real player left and on the board it built up itself: turn 8→9 1.14 against 0.72–0.84, turn 10→11 1.07 against 0.60–0.63 (70 paired games, difference 0.44–0.48 ± 0.07, the same after removing board size).
- In the first turn after taking over it grows more than real players, from the second turn less, worse turn by turn (taking over on turn 8: +0.27, −0.11, −0.30, −0.41, −0.51). In the later numbers only living real players remain, so they are biased upward; the previous item does not have this fault.

**It sells the amplifiers real players keep, yet selling them is right for its way of playing** (`runs/oneturn.py`, turns 9–14, same positions, the share of minions on board at the start of the turn still there at the end; real players / `long-b2` round 1580). First, four games were looked at side by side where real players grew far faster than it after turn 10: in three it sold Balinda Stonehearth, Young Murk-Eye and two Drakkari Enchanters, which the real players kept, or they even deliberately played a 1/5 Drakkari. Counted card by card, it is general:

| Card | Real players | Network | Games |
| --- | --- | --- | --- |
| Titus Rivendare (Deathrattles trigger one extra time) | 0.93 | 0.33 | 22 |
| Young Murk-Eye (at end of turn triggers adjacent minions' Battlecries) | 0.93 | 0.21 | 6 |
| Brann Bronzebeard (Battlecries trigger twice) | 0.81 | 0.37 | 18 |
| Balinda Stonehearth (spells targeting minions cast twice) | 0.96 | 0.64 | 16 |

By stats: for those under a quarter of the lobby average, real players keep 0.61–0.68, it keeps 0.41–0.46; above average the two are the same (0.85–0.88 against 0.82–0.88).

**Forced to keep them, placement is worse** (`runs/forks.py --holding`, 231 positions on turns 8–13 with an amplifier on board, 48 games each, `hard`, `long-b`): never selling from then on is 0.130 ± 0.023 places worse, keeping only for three turns 0.103 ± 0.022 worse; the same for every turn and every card, Brann worst (−0.254 ± 0.056), and stats did not grow faster either (0.07 ± 0.03 doublings fewer after four turns). So selling it is not a misjudgment: it does not know how to use it, and keeping it just takes up a slot for nothing. Amplifiers, the cards that trigger them and the Gold saved for them are only worth something together; changing only one step always loses. This is the local optimum it cannot leave, the same thing seen with leveling and following guides. **More HP does not make it pay either**: giving the same positions 40 more Armor (`both` round 160, 186 positions, 32 games each), not selling is 0.192 ± 0.028 places worse, against 0.118 ± 0.030 without the Armor, and stats again did not grow faster. So "in training make games longer and HP higher, and the style that sets up first and grows later will pay" has no slope to climb, do not train it. **Do not try again rewarding or forcing one step alone (keeping cards, leveling, buying one tribe)**; either change the whole set together, or let it see how much the set will be worth later.

**What is worse is the tribes other than Mechs**:

- Doublings per turn on turns 9–13, by the final main tribe (real players are the 846 seen): **Mechs the same, network 0.44, real players 0.46 ± 0.06**; Dragons 0.50 against 0.95, Demons 0.38 against 0.82, Undead 0.32 against 1.04, Pirates 0.34 against 0.74, Elementals 0.33 against 0.75, Aberrations 0.34 against 0.67, Quilboar 0.54 against 0.67, Murlocs 0.35 against 0.52 (real players ± 0.07–0.18). Mechs being the same shows that the bias from "only living real players remain" is small.
- **Tables without Mechs are 0.4–0.5 places worse** (big exam of three round-960 networks, split by the tribes at the table): `fair` 1.50 against 1.92 (difference 0.420 ± 0.015, firsts 68% against 46%), `hard` 2.47 against 2.99 (0.522 ± 0.024, 32% against 18%). Half the tables have no Mechs. Tables with Undead, Quilboar, Demons or Elementals are worse still (0.08–0.20). Real players' mean placement is always 4.5, so this difference is its skill, not the strength of tribes. Recent changes are worth only 0.03–0.06 places each; the room here is much larger.
- **Training more from complete real positions does not help**: `whole-good` and `whole-even` taking over from turns 8 and 10 have the same late per-turn growth and placement as `whole-none` (148 positions, better by 0.013 ± 0.037, −0.018 ± 0.036; turn 10 −0.05, −0.06 ± 0.03). What is missing is not having seen enough.

**Scoring stats specifically teaches wide low-tier boards, not exponential growth** (`growth`: each doubling of the board scores 1 point, 160 rounds; `runs/relay.py`, play the first turns as `whole-none` and switch to it from some turn, 4 batches of 4096 games in all per cell, paired by table):

| Switch to it from turn | 1 | 4 | 6 | 8 | 10 | 12 |
| --- | --- | --- | --- | --- | --- | --- |
| Places worse in `fair` | 0.225 | 0.200 | 0.183 | 0.126 | 0.037 | 0.013 |
| Places worse in `hard` | 0.344 | 0.259 | 0.240 | 0.161 | 0.088 | 0.017 |

(Standard error 0.01–0.03; equally worse with or without Mechs.)

- From turn 8 its board is always 0.45–0.6 doublings larger than `whole-none`'s, reaching the top within the first 100 rounds. Yet the per-turn growth on turns 10–13 did not change: tables without Mechs 0.51 → 0.52 (`fair`), 0.46 → 0.48 (`hard`), the bar being 0.55.
- The extra stats were bought with tavern tier (same 96 `hard` tables): on turns 8, 10, 12 tiers 3.00, 3.12, 3.15, `whole-none` 3.62, 3.96, 3.99; minions on board average 0.2–0.35 tiers lower. The main tribes are still the same few (Mechs 40%, Dragons under 30%).
- So even when it only wants stats, what PPO finds from this starting point is an even slightly lower tier and an earlier full board, not the high-tier set. That set is not nearby: changing the reward (`growth`), pushing only one step, and more HP all have no slope leading there.
- **Larger stats do not mean stronger**: within one way of playing, when luck doubles stats, placement is much better; when the way of playing changes for the sake of stats, stats are 40–50% larger and placement 0.2–0.3 places worse. Using stats to score training, pick games or pick samples will all go astray.

**The value cannot see late growth** (`runs/foretell.py`, 556 positions on turns 7–10; late growth: how many doublings the network can give it this turn in separate games, correlation 0.79 between two runs):

- With the same predicted placement and the same stats, one more doubling of late growth does **0.18–0.21 ± 0.04 places** better than predicted in fact; stats twice as large do **0.25–0.31 ± 0.05 places** better than predicted. After removing HP, players alive and tier, doubled late growth is actually worth 0.31 ± 0.06 places and the value recognizes only 0.08; doubled stats are worth 0.48, of which 0.36 is recognized. Replacing it with a curve of predicted placement, or splitting by turn, gives the same; turns 5–6 and 11–12 do not have it.
- **The same for five networks** (`long-b`, `long-b2`, `whole-none`, `whole-even`, `whole-good`). For the two trained from complete real positions, the value's own error is 14% smaller (0.247 → 0.212), and this bias did not change.
- **It is not in the network at all**: turn, stats, hand count, tier and predicted placement can tell 0.51 of late growth (at most 0.89); adding all 1152 numbers after the network reads the position gives only 0.55; what little can be read out the value already uses (remainder −0.01 ± 0.08).
- The advantage uses λ 0.9, looking only some ten steps ahead, and anything farther relies entirely on the next turn's value; the value cannot see late growth, so keeping late growth gets no benefit.

**On positions it played itself, the value is not wrong** (`runs/ownturns.py`, `whole-none` round 160, `hard`, 900 positions, 16 games each): on turns 7–10, one more doubling of late growth is actually worth 0.04 ± 0.07 places, and it estimates 0.06; the bias for stats is also 0 (0.02 ± 0.05). The bias above exists only on real players' positions. So the fault is not in the value, λ or samples, but in its having stopped in a self-consistent way of playing: by its way of playing, late growth is simply not worth placement. Changing how it learns will only get it to the same place faster.

**Next: have the network also predict how much its own board will still grow** (`--ahead`, the arena attaches to each sample the board at the start of the next three turns; the method follows KataGo's auxiliary targets, 1902.10565: such a target is dense and does not depend on luck, and it says it saves a good deal of compute). Unlike "late stats count as reward" (`--late`): it does not change the reward, only teaches the network to see. **First an offline kill test** (`runs/looks.py`, no training): `long-s` plays 10 rounds, three copies each learn from the same games (weights 0, 0.3, 1), with the policy tied where it was. **Bar** (written before seeing results): compared with weight 0, if the late growth bias on turns 7–10 shrinks by more than a third, or the value's own error is more than 5% smaller, and by more than 2.5 standard errors (paired by game), take it into training; if neither, do not train.

**Result: not trained** (seed 5, `whole-none` round 160, 10 rounds of 260 thousand rows each). Late growth can be learned, error 0.41 → 0.056, 0.046; but the value hardly moves: late growth bias −0.201 → −0.210, −0.212, its own error only 1.9%, 2.8% smaller (± 0.9%, 1.5%), and the error of estimating placement at training tables is the same (1.3629, 1.3634, 1.3645). So "cannot see" is not the cause, and the value could not use it even if it saw it. The code is in Git history (`751fc15`). The bias itself is the same computed with the score the value learns (doubled late growth, the actual score is 0.065–0.078 ± 0.021 above the value; doubled stats, 0.09–0.10 ± 0.02 above), so it is not caused by converting scores to placement. Next measure whether it exists on positions the network played itself (`runs/ownturns.py`).

**Its advantage is all on turns 5–10** (takeover trial recomputed, the same for `long-b` and `long-l`): one turn played by a real player compared with the network playing from there: turns 1–4 the same (0.005 ± 0.022 places), turns 5–6 each lose 0.25 ± 0.04, turns 7 to 10 lose 0.22, 0.44, 0.33, 0.33 (± 0.08–0.13), turns 11 and 12 even (0.08 ± 0.10, −0.01 ± 0.11), from turn 13 lose 0.15–0.20. These real players average 4.4th place, and in the two turns where they are best at growing, the network only equals them.

### What placement in real games follows (2026-12-28)

166 games with complete records, plus 846 players seen at the same tables. All correlations, not causation; a lower placement number is better.

- **The earlier the stats are large, the better the placement** (the user's view, correct). For players with complete records, removing opponent strength and tavern tier, how many places better a doubled total Attack and Health is: turn 6 1.36 ± 0.26, turn 7 0.92 ± 0.23, turn 8 1.07 ± 0.20, turn 9 0.75 ± 0.16, turn 10 0.57 ± 0.15, turn 11 0.42 ± 0.10, turn 13 0.09 ± 0.09. Removing boards with many Mechs and Divine Shields, the association is as large. Those in the top tenth of turn-9 stats average 2.70th, of turn 10 2.30th with 45% first. It was said before that "the correlation with placement is only 0.2"; the number is not wrong (now 0.23–0.28), but the difference from doubling is large, so that number cannot be used to say stats do not matter. A single game still cannot show whether one played well: the top tenth also has 7th places.
- **With the same stats, those who leveled early do worse**: one tier higher on turns 4, 5 is 1.34 ± 0.43, 0.77 ± 0.38 places worse, on turns 7–12 0.2–0.5 places worse. The same direction as pushing it to level bringing no benefit, in "Leveling up and the late game".
- **The network grows faster than real players early, slower late** (28 games each, `long-l`): median stats on turns 5–9 are 46–546, real players 34–292; from turn 10 to 13 real players grow 3.6x, it 1.9–2.0x. It stays at tier 4, real players at 5.4. For a comparison starting from the same batch of positions and not counting only the living, see "Branching off from a dream game".
- **Mechs are also the strongest in real games, it is not just an arena fault**: boards seen from turn 8 on, Mechs place 3.65 ± 0.23, others at the same table 4.54.
- **The more one follows the network's first choice, the better the placement** (from turn 3, partial correlation −0.25 ± 0.06). This kind of curve also appears with a random policy (sepsis treatment data, 1805.12298), so compare with three placebos: random choice among legal actions, following the most common action kind of the same turn, and steps per turn; their correlations with placement are larger (0.54, −0.39, −0.44); with all three removed, the network's still leaves −0.32 ± 0.06. Strong networks are slightly larger (`long-b`, `long-b2` −0.32, −0.33, win5, `td9` −0.30, −0.29), indistinguishable, and cannot be used to rank networks.
- **On turns 1–5 predicted placement has no relation to real placement** (slope −0.24 ± 0.20, −0.08 ± 0.18, 0.16 ± 0.16), on turns 7, 9, 11 0.66, 0.68, 0.91 (± 0.11–0.12). Partly because real players do not play on the way it does.

### What stats and tier are each worth (2026-12-31, fitted on the branched games)

In `forks-hard` the same position is played 64 times by the same network, differing only in luck; there are also several forced ways of playing (stay at this tier, level once, level twice, refresh more, keep more). Two computations, both on how the stats and tier at the start of turn t relate to final placement:

- **Stats are worth more the later** (the games differing only in luck, played from positions of turns 4, 6, 8): doubled stats are only 0.2–0.4 places better on turns 6–9, 0.5–0.7 on turn 10, 0.6–0.9 on turn 12, 0.6–1.1 on turn 13. Up to turn 9, stats and tier together explain under 3% of the luck, on turn 12 8–27%, on turn 14 27–38%. So the network grabbing stats early gains very little placement.
- **One tier more looks worth half a place, and is mostly an illusion**: differing only in luck, games one tier higher on turn 9 are 0.45–0.6 places better, as much as doubling stats one to two times and more; but with **forced** leveling, with the change in stats removed, on turn 9 it is from 0.26 better (leveling from turn 6 or 8) to 0.16 worse (from turn 4), and from turn 10 from 0.06 better to 0.06 worse, indistinguishable from 0. Only when things go smoothly is there spare money to level. Setting the leveling pace by "how much better one tier more is" from real games or self-play games makes this mistake.
- Measured only with `hard` opponents and these forced ways; the forcing is small in size (under half a tier on average), and the interval for the stats term is wide (−0.5 to −1.6).

### Writing a strong heuristic as a teacher (asked for by the user, measured 2026-12-31)

**Verdict: useless, no more coefficients.** The idea is that a script does not get stuck in "earn a bit more at every step", can reach ways of playing the network cannot, and can then teach the network. The script actually plays each action in a copy of the engine (the copy gets new random numbers, no peeking), scores the position and picks the best. Three ways to define the scoring (code and coefficients in `runs/script/`, not in the repository):

| Where the scoring comes from | `fair` | `hard` | Tier |
| --- | --- | --- | --- |
| The engine's own, only buys the largest stats | 5.52 | 6.93 | |
| Some forty coefficients, tuned by evolution directly on whole-game placement (23 generations) | 4.69 | 5.99 | tier 1 all game |
| As above, pinned to reach tier 6 by leveling on turns 2, 5, 7, 9, 11, other coefficients retuned (24 generations) | 4.80 | 6.30 | turn 14 5.3, 4.7 |
| As above, leveling only to tier 4 | 4.79 | 6.32 | 4 |
| A small value network, plays itself and learns itself (TD, later values teach earlier ones) | 5.3–5.7 | 6.6–6.8 | 1–2 |

The middle three rows are 8192 games per cell, standard error 0.015; the last row 1024 games each time.

- **It cannot be a starting teacher**: the bar is `fair` 2.7, far off; `zero-b` trained from scratch for 0.6 hours reaches 4.2.
- **Nor does any stage play better than the network**: play the start as `zero` round 1440, switch to the script from turns 4, 6, 8, 10, 12, paired by table, 512 games per cell: `fair` is worse by 3.27, 2.56, 1.72, 0.60, 0.32 places, `hard` by 3.46, 2.85, 1.97, 0.75, 0.29 (± 0.04–0.09). Split by whether the table has Mechs and by the network's final tribe, no kind comes out ahead.
- **Not leveling is not only a PPO fault**: evolution looks only at whole-game placement and assigns no credit per step, and still tunes "level up" to negative; pinning leveling is instead 0.21 places worse (mean of the two, the bar set beforehand was 0.15). Before one can use high-tier cards, leveling just does not pay; what is missing is the usage. "Lock early leveling" and "free tavern tiers" on the network say the same ("Leveling up and the late game").
- **"Hand-written scripts far exceed models"**: no public example found for Battlegrounds. Other games have them: in Tetris, methods with hand-made features clear 51 million lines on average, deep networks looking straight at the screen at most a few hundred (1905.01652); table-lookup value for 2048 (1604.05085). In all of them the result of an action can be computed exactly and quality is visible from a few local features. Quality in Battlegrounds depends on how dozens of cards combine and how things grow over the next turns; a few dozen coefficients cannot express it.
- Condition for retrying: there is a scoring that is more accurate than the network's value in positions "after leveling to a high tier".
