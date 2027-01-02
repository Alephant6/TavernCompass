# Should the network get a new architecture?

Asked 2027-01-02: what should the next architecture look like, with more about the opponents and a memory of turns? Answer: **keep the trunk (384 x 8) and the weights; repair a fault, test five things cheaply, add only what passes.** From reading the code, the records here and papers; nothing below has been run. "Guess" and "computed" are marked.

## A fault in what training shows

An opponent's triples and the health it last lost (`theirs`, `sim/src/grown.rs`) are **always 0 for living opponents that follow a real player**: `put_real` (`ai/arena/src/lib.rs`) resets the seat's `stats` every turn, `advance` runs it before the network is asked, and the recorded boards (`SideIn`) hold neither number. That is every exam, and 576 of the 648 training tables. Only tables of networks alone have them. In real games the overlay fills in the true numbers (`sim/src/recruit.rs`), so the network meets there what it hardly trained on. Found by reading, not yet by running; what it costs is not measured.

- So "no benefit" for these two (`facts416`, [learning](learning.md)) was no real test of them.
- **Repair**: keep `last_damage` over the reset, and record the real player's triples with the boards. It waits until `carry-on` has ended: both its runs have the fault, so their comparison stays fair, and a new build between them would not.

## Where the network loses something

| What | Where | Expected, places (guess) | Answer |
| --- | --- | --- | --- |
| The two numbers above | above | 0 to 0.05 | Repair |
| Which enemy minion has which stats: seven are averaged into one vector | `ai/tcai/model.py`, `ob` | 0 to 0.04 | A1 |
| Which of my cards an option aims at | `engine/src/obs.rs`, `sim/src/view.rs` | 0 to 0.02 | A2 |
| A board's total stats: logarithms are taken before adding | `model.py` | 0 to 0.02 | A3 |
| Copies left of each card: computed, then only the overall odds are shown | `sim/src/view.rs` | 0 to 0.01 | Later |
| Opponents' hero powers, secrets, Deity, bonuses | `engine/src/obs.rs` | about 0: like facts did not help in `pasts` | No |
| Own trinkets, quests, rewards summed | `model.py`, `owned` | about 0 | No |

## The package, every new weight starting at zero

Zero at the start means that the network plays as before on the first round, so the released weights carry over (computed on a network with random weights: same outputs; repeat with the released ones).

| | What | Weights | Seconds a round (computed; 113 now) |
| --- | --- | --- | --- |
| A1 | Each enemy minion's stats and card pass a small layer together before the averaging | 295,296 | |
| A2 | An option gets the token of the card it aims at, and its score a term from that card's final state | 147,840 | |
| A3 | Attack and Health totals of that board and of mine, on the opponent's token | 1,536 | about 117 with A1 to A3 |
| B, only if test 3 asks for it | The 7 opponent tokens attend to the 49 minions | 590,656 | about 121 |

## Cheapest tests first

About 2.5 GPU hours in all (guess), after `carry-on`. Each with the result that ends it, written beforehand:

1. **The fault.** `tcai.pasts` with only triples and health lost as the new facts; round 1920 examined with and without `last_damage` kept. Strength error less than 3% smaller: repair all the same, expect nothing. Exam 0.03 or more worse with the true numbers: the overlay shows zeros until a network has trained with the repair.
2. **Do enemy boards matter now?** Shown, hidden, swapped, with `--carry`, for round 1920 and for the network `carry-on` gives. Hiding costs the new one less than 0.03 in `fair` and in `hard`: A1, B and every other idea about opponents are dropped.
3. **Is there more to read in them?** Network frozen, 2 million decisions, foretell the coming fight's damage with boards hidden, as now, A1, B. A1 less than 3% better than now: dropped. B has to bring another 3%.
4. **Are totals readable already?** Fit them from the frozen states on the real games. Within 0.1 doublings, and the strength error at most 0.777: A3 is dropped.
5. **Are targets chosen badly?** `tcai.truth` on close choices of a target. A perfect choice wins less than 0.02 places a game: A2 is dropped.

Then, if something passed: two runs of 160 rounds from the better network, both repaired, one with the package; bar: mean of `fair` and `hard` with `--carry` 0.06 better, old opponents at most 0.03 worse; from 0.03 to 0.06 a second seed, and the mean of both at least 0.05. Nothing passed: the hours go into more rounds.

## Not done, and why

- **A memory of turns**: 2.4% and 1.9% in `pasts`, the bar was 10%.
- **Each enemy minion a token of the trunk**: 2.1 to 3.1 times the trunk's work (computed), and the released weights do not carry over, as every average in attention changes.
- **512 x 12**: about 2.3 times the time for 0.05 to 0.10 places at equal rounds ([size](size.md)).
- **Attention bias for tribe, copies, neighbours**: attention can match cards already; in [Chessformer](https://arxiv.org/abs/2605.19091) a fixed bias helped in one task and not in another.
- **Separate value trunk, more value heads, foretelling later boards, looped layers**: refuted here, see [finished](finished.md) and [learning](learning.md).
- **New norms, gates, activations, experts**: no measured fault that they would cure.

## Against all of it

Nothing in the package touches the three measured bottlenecks (noisy update direction, the value's error within a turn, few decisions in total), and comparable agents have the same trunk: [AutoTavern](https://arxiv.org/abs/2610.33845) reached the server's top 100 with 384 x 8 and about 18M weights, and pools an opponent's board into one vector too. The hours for the whole plan (13.5 to 25, computed) buy 430 to 800 more rounds of plain training, where rounds 960 to 1920 gave 0.26 places. The chance that the package passes its bar: about one in five (guess).
