"""How like real lobbies the arena's are: the opponents of an exam beside those real games met, turn by turn.

    python -m tcai.lifelike NET [--kin] [--carry] [--human DIR]      DIR: a test set (tcai.testset) or samples (tcai.human)

tools/enginecheck.py, offercheck.py and optioncheck.py tell whether the cards do what they do in the game; this tells
whether the seven others behave as people do. Each line is one measure over some turns:
  left    players still in, as the turn begins;
  tier    their tavern tier;            health  their health and armor;
  hurt    how much of it a turn cost them;
  stats   the stats of a board added up, as a power of two (10 is 1024): boards differ by factors;
  foreign minions on a board of tribes that the lobby does not have;
  kept    share of a board's minions still there when the same opponent is next met;
  shrank  share of boards with fewer stats than when last met.
The arena's pairs for `kept` and `shrank` are as many turns apart as the real ones. Both sides end with the game of the
player who looks on: the recorder of a real game, seat 0 here. The standard errors go by games, for the boards of one are
alike. `own` is the same of the recorders' own boards, which are seen on every turn.
"""
from __future__ import annotations

import argparse
import json
import math
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple

import numpy as np

from . import games
from .human import left_alone, positions
from taverncompass import cards

SPANS = ((2, 4), (5, 7), (8, 10), (11, 14))
LAST = SPANS[-1][1]


class Lobby(NamedTuple):
    """What was seen of the others in one game."""
    tribes: frozenset
    seats: dict  # {turn: {seat: (tavern tier, health and armor; 0: out)}}, as the turn begins
    boards: dict  # {turn: {seat: ([normal cards], stats)}}, as they fought


@lru_cache(maxsize=1)
def _normal() -> dict[str, str]:
    table = json.loads((games.ROOT / "engine/data/cards.json").read_text(encoding="utf-8"))["cards"]
    return {c["id"]: c["normal"] for c in table if c["normal"]}


def _board(side: dict) -> tuple[list[str], int]:
    minions = side.get("minions", [])
    return [_normal().get(m["card"], m["card"]) for m in minions], sum(m["atk"] + m["hp"] for m in minions)


def of_trace(t: dict) -> tuple[Lobby, Lobby]:
    """What a real game's recorder saw of the others, and of themselves."""
    tribes, seats, boards, own = frozenset(t["tribes"]), {}, defaultdict(dict), {}
    for s in positions(t):
        seats[s["turn"]] = {o["seat"]: (o["tier"], 0 if o["dead"] else max(0, o["health"]) + o["armor"])
                            for o in s["opponents"] if o["health"] is not None}
    for c in t["combats"]:
        if len(c["sides"]) == 2:
            own[c["t"]] = {0: _board(c["sides"][0])}
            if not c["ghost"]:
                boards[c["t"]][c["seat"]] = _board(c["sides"][1])
    return Lobby(tribes, seats, dict(boards)), Lobby(tribes, {}, own)


def of_arena(marks: list, tribes: list[str], turns: list[int]) -> Lobby:
    """The same of seat 0's others in a game of the arena, whose boards of `turns` are `marks` (Arena.take_games): a
    turn begins with the boards that fought the turn before."""
    seats, boards = {}, {}
    for turn, now in zip(turns, marks):
        if not now[0][3]:
            break
        seats[turn] = {p: (x[0], x[3]) for p, x in enumerate(now) if p}
        boards[turn - 1] = {p: (x[1], x[2]) for p, x in enumerate(now) if p and x[3]}
    return Lobby(frozenset(tribes), seats, boards)


def met_again(lobby: Lobby, every: bool) -> list[tuple[int, int, tuple, tuple]]:
    """(turns between, the later turn, board, board) of one opponent: from one meeting to the next, or of `every` two turns."""
    of = defaultdict(list)
    for turn, seen in sorted(lobby.boards.items()):
        for seat, b in seen.items():
            of[seat].append((turn, b))
    return [(t - s, t, a, b) for x in of.values() for i, (s, a) in enumerate(x) for t, b in (x[i + 1:] if every else x[i + 1:i + 2]) if a[0]]


def foreign(board: list[str], tribes: frozenset) -> int:
    return sum(bool(r) and "ALL" not in r and not r & tribes for r in map(set, map(cards.races_of, board)))


def seen(lobby: Lobby, every=False) -> dict[tuple, list[tuple]]:
    """{(measure, span): [(value, turns between two boards or 0)]} of one game."""
    out = defaultdict(list)

    def put(name, turn, x, gap=0):
        for span in SPANS:
            if span[0] <= turn <= span[1]:
                out[name, span].append((float(x), gap))

    for turn, now in lobby.seats.items():
        put("left", turn, 1 + sum(h > 0 for _, h in now.values()))
        for seat, (tier, h) in now.items():
            if h:
                put("tier", turn, tier)
                put("health", turn, h)
            if (before := lobby.seats.get(turn - 1, {}).get(seat)) and before[1]:
                put("hurt", turn - 1, max(0, before[1] - h))
    for turn, now in lobby.boards.items():
        for board, stats in now.values():
            if board:
                put("stats", turn, math.log2(max(1, stats)))
                put("foreign", turn, foreign(board, lobby.tribes))
    for gap, turn, (a, x), (b, y) in met_again(lobby, every):
        put("kept", turn, (Counter(a) & Counter(b)).total() / len(a), gap)
        put("shrank", turn, y < x, gap)
    return out


def shares(found: list[dict], key: tuple) -> dict[int, float]:
    n = Counter(gap for g in found for _, gap in g.get(key, ()))
    return {gap: k / n.total() for gap, k in n.items()}


def mean(found: list[dict], key: tuple, like: dict[int, float] | None = None) -> tuple[float, float, int] | None:
    """(mean, its standard error by games, how many) of a measure; with `like`, the turns between two boards weighed to
    be spread like that."""
    weigh = {gap: like.get(gap, 0) / x for gap, x in shares(found, key).items()} if like else {}
    rows = [(x, weigh.get(gap, 0.0) if like else 1.0, i) for i, g in enumerate(found) for x, gap in g.get(key, ())]
    if not sum(w for _, w, _ in rows):
        return None
    x, w, of = map(np.array, zip(*rows))
    m = float((x * w).sum() / w.sum())
    off = np.bincount(of.astype(int), (x - m) * w)
    return m, float(np.sqrt((off ** 2).sum()) / w.sum()), int((w > 0).sum())


def report(real: list[Lobby], own: list[Lobby], arena: list[Lobby]) -> list[dict]:
    """A line of each measure and span of turns, and how many standard errors lie between real games and the arena."""
    sets = [list(map(seen, real)), list(map(seen, own)), [seen(x, every=True) for x in arena]]
    out = []
    for name in ("left", "tier", "health", "hurt", "stats", "foreign", "kept", "shrank"):
        for span in SPANS:
            key = (name, span)
            there = mean(sets[0], key)
            paired = name in ("kept", "shrank")
            here = mean(sets[2], key, shares(sets[0], key) if paired else None)
            if not there or not here:
                continue
            row = {"measure": name, "turns": list(span)}
            for who, x in (("real", there), ("arena", here), ("own", mean(sets[1], key))):
                if x:
                    row |= {who: round(x[0], 3), f"{who}_se": round(x[1], 3), f"{who}_n": x[2]}
            off = math.hypot(there[1], here[1])
            out.append(row | {"off": round(here[0] - there[0], 3), "off_se": round(off, 3)})
    return out


def main():
    import tcarena
    import torch

    from .exam import Exams, test_set
    from .lobbies import RULES
    from .model import net_of
    from .play import finish, player

    ap = argparse.ArgumentParser()
    ap.add_argument("net")
    ap.add_argument("--human", default=str(test_set()))
    ap.add_argument("--text", default="runs/cardtext.npy")
    ap.add_argument("--kind", default="fair", help="the exam whose opponents are looked at")
    ap.add_argument("--games", type=int, default=512)
    ap.add_argument("--seed", type=int, default=710)
    ap.add_argument("--kin", action="store_true", help="as tcai.exam has it")
    ap.add_argument("--carry", action="store_true", help="as tcai.exam has it")
    ap.add_argument("--gpu-mem", type=float, default=0.4)
    args = ap.parse_args()
    whole = [g.trace for g in games.load(rules=RULES) if g.whole and not left_alone(g.trace)]
    real, own = zip(*map(of_trace, whole))
    torch.cuda.set_per_process_memory_fraction(args.gpu_mem)
    L, turns = tcarena.layout(), list(range(2, LAST + 2))
    net = net_of(torch.load(args.net, map_location="cpu", weights_only=False)["net"], L, np.load(args.text)).cuda().eval()
    a = Exams(args.human, kin=args.kin, carry=args.carry).arena(args.kind, args.games, args.seed)
    a.set_marks(turns)
    (_, marks, about), = finish([(a, 0)], net, (player(net), None), L)
    arena = [of_arena(m, x[0], turns) for m, x in zip(marks, about)]
    print(json.dumps({"rules": RULES, "real games": len(real), "arena games": len(arena), "kind": args.kind, "kin": args.kin, "carry": args.carry, "human": Path(args.human).name}))
    for row in report(real, own, arena):
        print(json.dumps(row))


if __name__ == "__main__":
    main()
