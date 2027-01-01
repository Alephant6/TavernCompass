# A denser pool, and opponents of the lobby's tribes

Real-player seats get only boards of this table's tribes (`--kin`), and tables with few tribes.

## A denser pool, and opponents of the lobby's tribes (2027-01-01)

Aimed at "leaning to Mechs" and "short-sightedness"; neither had been tried.

**The boards real-player seats get do not match the tribes of the table** (`runs/contest.py`, 334 games; `lobbies.met` draws boards each turn by strength only, ignoring which tribes the table has). Turns 8–12:

| | Real games | Arena |
| --- | --- | --- |
| Minions on opponents' boards of tribes this table lacks (out of about 6.7) | 0.01–0.05 | 2.7–2.9 |
| At tables with Mechs, Mechs held by each opponent (a golden one counts as 3) | 1.2–1.7 | 0.6–1.1 |

So at tables with Mechs, those competing with the network for Mechs are only about half as many as in real games, while tables without Mechs have opponents carrying Mechs. Whether this makes it lean more to Mechs and lose more without them has not been measured. The change is `--kin` below (`kin` of `Arena.set_real_seats`), off by default, and with it off games are byte-identical.

**`--kin` does not tie a board to one tribe** (the user's reminder, 2027-01-01: some boards mix several tribes). It checks minion by minion whether the tribe is at this table, and a board may mix any number. But picking only "matching" ones would squeeze out mixed boards: the more mixed, the fewer lobbies it fits (252 in total; a 3-tribe one fits at most 21, a 4-tribe one 6). So after strength decides how strong this turn should be, it draws with weights from the nearest quarter in strength, the weights solved beforehand so that each real board is used as many times as before over all lobbies (`Kin::weights`). Measure: the minimum number of tribes needed to cover its minions; turns 4, 6, 8, 10, 12:

| Boards | Ignoring tribes (now) | Only nearest matching ones | Weighted draw (`--kin`) |
| --- | --- | --- | --- |
| Need 3 or more tribes | 31, 37, 21, 21, 24% | 11, 11, 4, 4, 7% | 29, 32, 15, 12, 15% |
| Of which exactly 3 | 25, 24, 12, 8, 11% | Not measured separately | 25, 26, 13, 7, 11% |
| Minions of other tribes per board, average | 2.4 | 0.03 | 0.03 |

What is still short is only those with 4 or more tribes (9–13% down to 3–5%): they fit too few lobbies to fill up. The 10%, 50%, 90% quantiles of stats are as before.

**Between 20% and 50% of how easy Mechs are to play comes from opponents of the wrong tribes** (`runs/kin_beside.py`, `zero-b` round 1920, paired on the same 4096 tables, on the T600):

| | Opponents ignore tribes (current exam setting) | Opponents of this table's tribes | Difference |
| --- | --- | --- | --- |
| `fair` all | 1.649 | 1.649 | 0.000 ± 0.024 |
| `fair` with / without Mechs | 1.481 / 1.824 | 1.517 / 1.787 | 0.036 ± 0.030 / −0.037 ± 0.037 |
| `hard` all | 2.731 | 2.767 | 0.036 ± 0.036 |
| `hard` with / without Mechs | 2.418 / 3.056 | 2.561 / 2.981 | 0.143 ± 0.048 / −0.076 ± 0.053 |

The places lost without Mechs shrink from 0.64 to 0.42 in `hard` (change 0.22 ± 0.07) and from 0.34 to 0.27 in `fair` (0.07 ± 0.05). Overall placement is unchanged. The network still ends on Mechs 87% of the time: it was trained on the old tables, and changing the exam setting does not change its play; whether training on the new tables does, see `kin-1`, `kin-2`.

Three controls (`control-1..3` at round 160, paired the same way, 8192 tables each, seeds 32–35) show it more clearly, all three in the same direction:

| Average of the three | Current exam setting | Tribes matched | Worse by, tables with Mechs | Worse by, without Mechs |
| --- | --- | --- | --- | --- |
| `fair` placement | 2.798 | 2.872 | 0.126, 0.180, 0.174 (± 0.028) | −0.000, −0.021, −0.024 (± 0.027) |
| `hard` placement | 4.194 | 4.302 | 0.183, 0.181, 0.186 (± 0.032) | 0.021, 0.036, 0.034 (± 0.031) |
| How much worse without Mechs, `fair` / `hard` | 0.34 / 0.30 | 0.16 / 0.15 | | |

- For a network not trained long, half the gap without Mechs is false; for the mature `zero-b`, a third in `hard` and 20% in `fair` are false, and the rest has another cause.
- **Changing the exam setting changes the differences between networks**: the controls are worse by 0.07, 0.11, `zero-b` by 0.00, 0.04. So results from the two kinds of exam setting cannot be mixed, and a switch means re-examining everything together.
- What `kin-2` is compared with is the `fair` 2.872, `hard` 4.302 here (from 2.829 to 2.936 and 4.252 to 4.368 across the three); with Mechs these three end on Mechs 0.75, 0.83, 0.93 of the time.

**The remaining gap is mainly Divine Shield, not other tribes being unlearned** (2027-01-01, recorded by `runs/boards.py`, computed by `runs/made_of.py`; `zero-b` round 1920, `hard`, opponents of this table's tribes, 2048 games, seed 640). Without Mechs boards are bigger yet placement is 0.46 worse, so check what besides stats is on the board. **The bar** (written before seeing results): if, with stats and keywords both evened out, the remaining gap on turns 10 and 12 is less than half of that with only stats evened out, keywords count as explaining it.

| Turn | Median stats, with Mechs / without | Divine Shield | Reborn | Poisonous and Venomous | Gap: stats only evened | Keywords also evened (95% interval) |
| --- | --- | --- | --- | --- | --- | --- |
| 8 | 177 / 259 | 3.9 / 0.8 | 0.9 / 0.3 | 0.1 / 0.3 | 0.61 | 0.08 (−0.18 to 0.35) |
| 10 | 754 / 1052 | 5.3 / 1.3 | 1.9 / 0.8 | 0.2 / 0.9 | 0.67 | 0.10 (−0.14 to 0.37) |
| 12 | 1810 / 2378 | 5.9 / 1.7 | 2.8 / 1.2 | 0.3 / 1.5 | 0.40 | 0.14 (−0.08 to 0.35) |

- **Passes the bar**, but the intervals are wide: Divine Shield appears almost only with Mechs, and evening it out relies on extrapolation; the upper end on turn 12 is still outside the bar. Only a correlation, not taken apart experimentally.
- **It is not that the network fails to take them** (`runs/made_by_people.py`, real players in lobbies likewise without Mechs, turns 9–11): real players have Divine Shield 0.7, Reborn 0.8, Poisonous and Venomous 0.3, the network 1.3, 0.8, 0.9, none fewer than real players. Without Mechs, nobody can assemble that much Divine Shield.
- **So**: what "how much worse without Mechs" measures is mostly how strong the tool of Divine Shield is; it can no longer serve as the yardstick for leaning to Mechs, and no new training is started for it. Whether it leans is seen from the share of games ending on Mechs when Mechs are present, and how much not playing Mechs then costs.

**Tables with few tribes** (`--tribes 5:0.5 3:0.5`). With only 2 tribes in the pool, each tribe's share of the shop rises from 17% to 34%, a specified high-tier card is also seen twice as often, and triples are roughly four times as frequent. A set of cards (one tribe, or spanning two or three) is assembled within a few turns, the gain of buying falls within the distance credit can travel, and there is no waiting on luck. Tables of 2 tribes are not used for training: 10–30% of real boards need 3 or more tribes, which cannot be learned there; 2 tribes are used only for measuring.

- **Difference from before**: `practise` forced buying and forbade selling without the network knowing, skewing the value estimate; `school` gives free cards once a game; `shade`, `nomech` only remove Mechs, still 5 tribes, just as sparse; `worlds` changes the numbers in card text. Here nothing is forced, given or hidden, every step learns as usual, only things can be assembled.
- **Originals**: for a robot dog crossing obstacles, first letting the obstacles be passed through to learn the motion, then making them solid, climbing succeeds 95% of the time, and 0 without the soft stage (2309.05665, Table 2); there is hardly any luck there. In card games someone planned to widen the number of decks step by step by win rate and did not do it (2404.16689). Nobody has shown that synergies learned in a small pool survive in a large one.
- **Kill test** (`runs/dense.py`, `zero-b` round 1920 without further training, put on tables of 5, 3, 2 tribes). **The bar** (looking only at tables without Mechs; written before seeing the 2- and 3-tribe results): train if with 2 tribes the doublings per turn over turns 9–13 are 0.10 or more above that with 5; if not, assembling them does not let it use them, so do not train. "With two of a tribe, is buying a third worthwhile" is measured too, for reference only, not deciding whether to train: it treats a board as a tribe, while without Mechs 69% of the network's games have no main tribe (before changing the bar one trial run of it had been seen: 2 tribes, 101 positions, better by 0.12 ± 0.11; removing it only makes the bar harder to pass).
- **Result: not trained** (2027-01-01, on the T600, 1280 games per cell; tables without Mechs):

  | Tribes | Doublings above 5 tribes (95% interval) | Placement better than 5 tribes | Games without a main tribe | Minions of the main tribe |
  | --- | --- | --- | --- | --- |
  | 3, `fair` / `hard` | 0.03 (−0.01 to 0.06) / 0.04 (−0.00 to 0.08) | 0.07 ± 0.06 / 0.40 ± 0.10 | 69% / 66% | 2.2 / 2.3 |
  | 2, `fair` / `hard` | 0.05 (0.02 to 0.08) / 0.08 (0.03 to 0.11) | 0.15 ± 0.06 / 0.60 ± 0.09 | 69% / 69% | 2.1 / 2.1 |

  Both settings together, 2 tribes give 0.062 more (0.036 to 0.086), short of 0.10. With the pool twice as dense its play does not change at all: games without a main tribe are still 69%, the main tribe still 2 minions (with 5 tribes 69%, 66%, 2.2, 2.3). Placement improves, but the opponents are as strong as before and only the network's own shop got denser, which does not show it can use it.
- **The bar was badly set**: taking late doublings as the bar goes against the old conclusion "late growth is for reference only, not a bar" (`swell` doubled the board's growth and placement got worse). The case is not reopened for that: the unchanged play is separate evidence. To reopen it there must first be a reason to believe that training from scratch would change the play; measuring this network again will not do.
- **Seen along the way**: without Mechs boards are bigger yet placement worse (`hard` turn 14 median 3238 against 2505, placement 3.16 against 2.54); the tavern tier on turn 10 is 4.8 without Mechs and 3.9 with them. So the gap without Mechs seems to lie neither in stats nor in tier (only a comparison, not taken apart experimentally).
- The "two of a tribe, buy a third" half did not finish for lack of GPU memory; it is for reference only and is not made up.
- **The bar for `kin`**: it is about being correct, not about getting stronger. If after switching to the tribe-matched exam setting (`--kin`) `kin-1` is not 0.05 worse than the controls, the next new line takes it, the exam setting switches too and the baselines are re-examined together. Also look at the share ending on Mechs when Mechs are present.
- **Result of `kin`** (2027-01-01, passed): in the tribe-matched exam setting, `kin-1` is better than the three controls by 0.057 in `fair` and 0.015 in `hard` (`start` 0.046, `taken` 0.037), `kin-2` by 0.180, 0.145; not worse in the old exam setting either (the four controls average 3.472, the two are 3.454, 3.368). With Mechs it ends on Mechs 0.74, 0.94 of the time, controls 0.75 to 0.93: **with the opponents changed, the leaning to Mechs is no less**, so leaning to Mechs is not caused by the opponents' tribes.
