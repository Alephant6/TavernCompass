# How good the networks are, and how fast training is

Change this page after every new exam. The numbers of each experiment are under [experiments/](EXPERIMENTS.md).

## Scores

Arena `3673055`, 2026-12-30, 307 real games, exams from the 30% held out (`runs/human-zb`). Each cell is the mean place over 8192 games, standard error 0.014–0.024, seeds 32–35. `zero-b` at rounds 1440 and 1920 and `zero` at round 1920 were examined two days later with a newer arena; `long-b2` and `zero-b` at round 960, examined again on it, came out 0.00–0.01 apart.

| Network | `fair` | `hard` | `start` | `taken` |
| --- | --- | --- | --- | --- |
| `long-b2` round 2480 (384 wide, 8 layers; best of the old family) | 1.909 | 3.058 | 4.841 | 2.059 |
| `zero` round 960 (256 wide, 6 layers, from scratch) | 1.950 | 3.136 | 4.953 | 2.093 |
| `zero` round 1440 (256 wide, 6 layers, from scratch) | 1.836 | 3.012 | 4.865 | 2.053 |
| `zero` round 1920 | 1.784 | 2.927 | 4.831 | 2.005 |
| `zero-b` round 960 (384 wide, 8 layers, from scratch, never saw the exam's games) | 1.864 | 3.031 | 4.927 | 2.073 |
| `zero-b` round 1440 | 1.754 | 2.875 | 4.841 | 2.003 |
| **`zero-b` round 1920** (the best; in the overlay now) | **1.647** | **2.719** | **4.775** | **1.939** |
| `long-b` round 960 (in the overlay before) | 2.046 | 3.290 | 4.930 | 2.168 |
| `zero` round 160 (control of short trials from scratch) | 2.709 | 4.135 | 5.385 | 2.645 |

- **`zero-b` at round 1920** is better than `long-b2` at round 2480 by 0.25, 0.34, 0.08 and 0.12 (in the table's order), and under unused seeds (432–435) by 0.21, 0.39, 0.06 and 0.12, standard error 0.017–0.024; better than `long-b`, in the overlay before, by 0.40, 0.57, 0.16 and 0.23. It has been released with the overlay since 2027-01-02 (the user's decision, without waiting for a new line to beat it); `tools/followed.py` will tell how good it is.
- **All of them play only one way**: with Mechs in the lobby 92–97% of boards end as Mechs, 87–88% for `zero-b` at round 1920; at turn 14 they are on tier 4.3–4.8 on average.
- **Much steadier with cards it has not seen** (measured before the test set was made anew): with the numbers of 20% of the cards hidden in every game (`--strange 0.2`), `fair`, `hard` and `start` are worse than without by 0.055, 0.126 and 0.074 places for `long-b`, 0.185, 0.369 and 0.155 for `td9`, 0.215, 0.373 and 0.148 for win5.
- Real players average place 4.4 in real games, and the same boards put into `fair` get 5.3, so the exam is not too easy. What place the network itself would reach in real games is not known.
- **Real games** (to 2026-12-29): 20 games that followed the advice average 2.45 ± 0.36, top 4 in 90%, first in 30%; 160 games played without it 4.11 ± 0.20. This is only a correlation, and more games are needed. `fair` agrees with it; over 80% of the places lost are lost after turn 12 ([following the advice in real games](experiments/real-games.md)).
- **`long-b` in real positions** (the same 120 games, 2784 decisions drawn, 2026-12-27): no errors. Its estimates of the placement lie further apart: 0.59 on average in games that ended first and −0.27 in those that ended eighth (win5: 0.54 and 0.00; 1 means first). With three of one tribe (not Mechs) on the board it buys Mechs as often as the tavern has them (26% against 25%) and does not force a pivot; before it has committed, 67% of what it buys are Mechs (27% in the tavern; real players 22%). In the 79 positions where real players levelled up, it mostly buys or refreshes first.

## Speed

A round of 520 thousand decisions takes about 33 seconds (5070 Ti, 20 cores, 14 threads): 21 of playing, 11 of learning. Playing is bound by the processor, learning by the graphics card. No order of magnitude is to be had.

- **Playing**: about 250 µs on one core a decision, mostly trying out whom to give a buff (one decision in eight, about 1 ms each; the overlay tries more often and heeds it more, see `Tactics::LIVE`; training uses `lobbies.TACTICS`). The rest: observation 16, arranging the board 16, other bonuses 11, the engine 21 µs. The number of fights tried is already the least that does not choose wrong more often (`ORDER` in `tactics.rs`); teaching it to the network, or trying only a part, did not help ([experiments/tactics.md](experiments/tactics.md)). The network works in batches and groups of games take turns (`play.Turns`); the graphics card is half used.
- **Learning**: about 24,000 rows a second. The network computes only positions with something in them (median 23), in half precision. Compiling with variable shapes crashes now and then, so every shape is compiled on its own.
- **Memory**: 0.39 GB for every 100 thousand decisions (positions are kept compressed and unpacked when used); a process with 256 wide and 6 layers peaks at about 5.9 GB.
- **Recording games** (`tcai.aim`, a fixed network): 4.7 seconds for a batch of 130 thousand decisions on machine B. Two things are slow. Saving: 1.3 GB a batch as it is, on a disk that writes 130 MB a second; 86% is zeros, compressed it is 41 MB and reads back the same to the byte. And the number of tables at once: 21 thousand decisions a second with 288, 34 thousand with 1152, 40 thousand with 2304; going from 14 to 20 threads or from 2 to 4 groups was no faster. A round of training already has the equivalent of 1152 tables; more would be only 15% faster and have more games played by the last round's weights, so it stays.
- **Not done**: learning while playing would make a round about 1.6 times as fast, but play with the last round's weights.
