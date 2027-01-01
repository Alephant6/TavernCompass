# No telling good from bad within a turn, and luck

The value estimate cannot tell which of two steps in the same turn is better; where a game's luck comes from.

## No telling good from bad within a turn (2026-12-26)

With `next416` fixed, play 2.1 million decisions (`tcai.aim`) and look at how the value changes between neighboring steps (the surprise):

- **63% of the squared surprise is at turn boundaries, 18% in the last step, 19% within the turn**, and whether a step was good can only be seen within the turn. The surprise at the boundaries is real luck: it does not revert (reverts −1% ± 1%). The HP lost in that fight explains only 4–7% of it; the opponents' later boards explain 14%, which is the most a value network that sees the hidden cards can save.
- **77% ± 3% of the surprise within a turn is the value network's own error** (errors revert: twice the reverted share). On turns 1–2 it is all error; the value at hero selection is useless. Triples, freezing, and leveling before playing a Golden minion are not learned, probably for this reason (not confirmed yet): what those steps are worth is smaller than the value's error.
- The fault is in the learning target: the value mostly learns the final placement, which the hundred or more decisions of a game share, so it cannot learn the difference between two neighboring positions accurately. Short-sighted targets learn the "difference" specifically (Cheikhi, Russo, 2301.13289); DNA (2206.10027) measured the noise and then also used a separate λ for each side.

Continue learning from `next416` on the same data (1.57 million decisions, one pass), then measure on 520 thousand decisions it has not learned from:

| Value target (weights of placement, target) | Placement variance explained | Error share of the surprise within a turn | Real part (root mean square) |
| --- | --- | --- | --- |
| No learning, `next416` as it is | 0.248 | 0.77 ± 0.07 | 0.0101 |
| Current: λ 0.99 (0.5, 0.5) | 0.243 | 0.85 ± 0.05 | 0.0096 |
| λ 0.99 (0.1, 5) | 0.254 | 0.74 ± 0.06 | 0.0113 |
| 1 within a turn, 0 across turns (0.1, 5) | 0.249 | 0.66 ± 0.07 | 0.0114 |
| **λ 0.9 (0.1, 5)** | **0.254** | **0.40 ± 0.09** | **0.0138** |

This is only the result of one learning pass; 160 rounds of training with it (`td9`) did not learn a bias, and all four exams improve (see "Learning method"). By its own value, on games it played itself, error is 0.53 ± 0.05.

**Truth table** (`tcai.truth`, `td9`, 1200 uncertain decisions, the top two actions each played to the end in 150 games, the 1149 within a turn):

- Uncertain decisions are close to begin with: the real difference between the top two actions is about 0.012 ± 0.007 (utility, 1 to −1), and the first choice is on average no better than the second (0.001 ± 0.002 places).
- **The value difference at the next step is almost all wrong**: slope 0.08 ± 0.09 (against placement), 0.08 ± 0.03 (against the value at the start of the next turn); yet the size of the value difference is 0.016, larger than the real difference.
- **The value at the end of the turn can be trusted**: slope 0.62 ± 0.26 against placement, 0.87 ± 0.07 against the next turn's value, and it recognizes 0.50 ± 0.06 of the differences in the latter. The signal one game brings (real part divided by the whole spread): 1.6 looking up to the end of the turn, 1.0 looking up to the next turn, 0.15 looking at the placement directly (with the next turn's value as truth, in thousandths). Half the signal needs four times the games.
- With placement as truth, `seen` cannot be told apart (the real difference is too small, the error several times larger), so the planned "`seen` ≥ 0.5" cannot be judged; the two items above are used instead.
- **How much signal one game brings under each way of computing the advantage** (another batch of 1200 decisions; the next turn's value as truth, in thousandths, in brackets the paired comparison with `td9`'s way): λ 0.99 is 0.24 (−0.99 ± 0.19), **λ 0.9 is 1.23**, 0.9 plus truncation (`--beyond 0.1`) 1.70 (+0.47 ± 0.18), 0.8 plus truncation 1.97 (+0.73 ± 0.24), 1 plus truncation 0.76 (−0.47 ± 0.18), looking at placement directly 0.07. With placement as truth the order is the same, but the error is too large to separate anything except λ 0.99.
  - Changing λ 0.99 to 0.9 gives 5 times the signal, and `td9`'s progress in 160 rounds is about double what it was before. By that conversion, 40% more signal is worth only about 0.02 places, which one training run cannot show: from now on screen with this table first, train separately only what at least doubles the signal, and collect small things to apply together.
  - I guessed that λ 1 should be used within a turn, which was wrong: the luck grows with it.
- **Decisions at hard tables do not have smaller stakes**: at the same λ 0.9, the signal is 1.47 ± 0.31 for `hard`, 0.95 ± 0.36 for `fair`.

### Where the luck comes from (2026-12-28)

Play the same start of turn 16 times with `long-b` (`runs/siblings.py`, 500 positions from `fair`, 6 minutes on the T600):

- **85% of the surprise at the turn boundary is shared by the 16 plays, and with other opponents only 7% remains**: the value cannot see the opponents' boards, and how strong they happen to be is the same in every play, unrelated to how this turn is played. A value network that sees the hidden cards should have learned this, but learned only 14%; playing the same turn once more measures it directly.
- Use this surprise from another play as a baseline and subtract 0.8 times it (the best factor is 0.84 ± 0.02, 0.5–0.6 on turns 3–8):

| Turn | Spread of the advantage | Variance remaining | Signal becomes |
| --- | --- | --- | --- |
| 3–4 | 0.044 | 0.74 | 1.16x |
| 5–6 | 0.047 | 0.76 | 1.15 |
| 7–8 | 0.057 | 0.90 | 1.06 |
| 9–10 | 0.056 | 0.54 | 1.36 |
| 11–12 | 0.107 | 0.27 | 1.94 |
| 13 on | 0.189 | 0.24 | 2.04 |
| All | 0.105 | 0.32 | **1.77** |

- **Most of what is learned is from the turns with the most luck** (1.05 million decisions of `td9`): turns after 12 are 28% of the decisions and 43% of the quarter the policy learns from, their advantage spreads three times as much as early on, yet the real difference between the top two actions cannot be measured (0 ± 0.004; 0.024–0.039 on turns 3–8). Scaling every turn to the same loudness (`--even 1`), computed with the noise of the whole training, gives 1.6 times the signal (without picking samples). No paper found does this: the closest picks one of two baselines by explained variance (EVPO, 2604.19485).
- How it differs from `--critic` and `near`: it does not rely on a more accurate value, nor discount what happens after the turn; it only removes the part unrelated to oneself.
