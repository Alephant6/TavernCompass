"""Is the past worth remembering? What real games foretell with and without it, before a network is given a memory.

  python -m tcai.pasts [TRACE.json ...]       (default: every whole game there is, tcai.games)

At the beginning of every turn from 5 on, three things are foretold from what the player can see: how strong the next opponent's board
is (its stats, in doublings), the damage taken, and the player's place in the end. Each from three sets of facts:
  now     what the network sees today (engine/src/obs.rs, sim/src/view.rs, sim/src/grown.rs): of the opponent health, tavern tier, triples, the
          health last lost, the last board seen and how many turns ago; the other seats; itself;
  facts   and what the log has besides, without any memory: that board's main tribe, and what came with it into the fight: the numbers the game
          keeps for that player, hand, quests, secrets, other effects;
  past    and what only a memory has: tiers, health and triples of the turns before, the board seen before the last, its own last fights.
Small boosted trees, each game foretold by trees that never saw it, `folds` ways; `less` is by how much the mean error shrinks beside the set
before, with its standard error over the games.
"""
from __future__ import annotations

import argparse
import json
import math
from collections import Counter
from pathlib import Path

import numpy as np

from taverncompass import cards, trace

FIRST, SETS, AIMS = 5, ("now", "facts", "past"), ("strength", "damage", "place")
BACK = 4  # so many turns back
NONE = -1.0  # not known


def stats(board) -> float:
    return math.log2(1 + sum(m["atk"] + m["hp"] for m in board))


def main_tribe(board) -> tuple[int, int]:
    """(how many of the board's main tribe, how many tribes), Amalgams left out."""
    n = Counter(t for m in board for t in set(cards.races_of(m["card"])) - {"ALL"})
    return (max(n.values()), len(n)) if n else (0, 0)


def life(x) -> float:
    return max(0, x.get("health") or 0) + (x.get("armor") or 0)


def rows(t: dict) -> tuple[list[dict], list[tuple]]:
    """Of each turn from FIRST on: {set: its facts alone}, and the three things to foretell."""
    first = {}
    for s in trace.states(t):
        first.setdefault(s["turn"], s)
    fights = {c["t"]: c for c in t["combats"]}
    hurt = {turn: taken for turn, _, taken in t["turns"]}
    won = {turn: r for turn, r, _ in t["turns"]}
    others = {turn: {o["seat"]: o for o in s["opponents"]} for turn, s in first.items()}
    out, aims = [], []
    for turn, s in sorted(first.items()):
        c, o = fights.get(turn), others[turn].get(s.get("next"))
        if turn < FIRST or not c or not o or c["ghost"] or c["seat"] != o["seat"] or c["result"] not in ("W", "L", "T"):
            continue
        rest = [x for x in others[turn].values() if not x["dead"]]
        me, seen = s["me"], o["board"] if o["board_turn"] else None
        hp, strong = sorted(map(life, rest)) + [NONE] * 7, sorted((stats(x["board"]) for x in rest if x["board_turn"]), reverse=True) + [NONE] * 7
        now = [turn, me["tier"], life(me), stats(me.get("minions", [])), len(me.get("minions", [])), s.get("gold", 0), o["tier"], life(o),
               NONE if seen is None else stats(seen), NONE if seen is None else len(seen), len(rest), np.mean([x["tier"] for x in rest]),
               *hp[:7], *strong[:3], turn - o["board_turn"] if seen is not None else NONE, o["triples"], o["lost"], np.mean([x["triples"] for x in rest])]
        last = fights.get(o["board_turn"]) if seen is not None else None
        side = last["sides"][1] if last and last["seat"] == o["seat"] else None
        if side:
            kept = [abs(v) for v in side["player"].values() if isinstance(v, (int, float))]
            facts = [*main_tribe(seen), len(kept), math.log2(1 + sum(kept)), math.log2(1 + max(kept, default=0)),
                     *(len(side[k]) for k in ("hand", "quests", "secrets", "extras", "powers"))]
        else:
            facts = [NONE] * 10
        past = []
        for k in range(1, BACK + 1):
            was, mine = others.get(turn - k, {}).get(o["seat"]), first.get(turn - k)
            past += [was["tier"] if was else NONE, life(was) - life(o) if was else NONE, o["triples"] - was["triples"] if was else NONE,
                     hurt.get(turn - k, NONE), {"W": 1, "T": 0, "L": -1}.get(won.get(turn - k), 0),
                     stats(me.get("minions", [])) - stats(mine["me"].get("minions", [])) if mine else NONE]
        met = sorted(k for k, x in fights.items() if k < turn and x["seat"] == o["seat"] and not x["ghost"])
        if len(met) > 1:
            (a, b), of = met[-2:], lambda k: fights[k]["sides"][1]["minions"]
            had, has = Counter(m["card"] for m in of(a)), Counter(m["card"] for m in of(b))
            past += [stats(of(a)), turn - a, (stats(of(b)) - stats(of(a))) / (b - a), sum((had & has).values()) / max(1, sum(had.values()))]
        else:
            past += [NONE] * 4
        out.append({"now": now, "facts": facts, "past": past})
        aims.append((stats(c["sides"][1]["minions"]), c["taken"], t["place"]))
    return out, aims


class Trees:
    """Boosted trees for the squared error: each splits what the ones before left over, a little at a time."""

    def __init__(self, x, y, trees=300, depth=3, rate=0.05, least=30, bins=32):
        self.cuts = [np.unique(np.quantile(c, np.linspace(0, 1, bins + 1)[1:-1])) for c in x.T]
        b, (n, d) = self.binned(x), x.shape
        self.base, self.trees, self.rate = y.mean(), [], rate
        left = y - self.base
        place = b + np.arange(d) * bins  # of each row and column in one long histogram
        for _ in range(trees):
            at, tree = np.zeros(n, int), []
            for level in range(depth):
                nodes = 1 << level
                where = (at[:, None] * d * bins + place).ravel()
                size = nodes * d * bins
                total = np.bincount(where, np.repeat(left, d), size).reshape(nodes, d, bins).cumsum(2)
                count = np.bincount(where, minlength=size).reshape(nodes, d, bins).cumsum(2)
                ts, cs = total[:, :, -1:], count[:, :, -1:]
                fits = (count >= least) & (cs - count >= least)
                gain = np.where(fits, total ** 2 / np.maximum(count, 1) + (ts - total) ** 2 / np.maximum(cs - count, 1) - ts ** 2 / np.maximum(cs, 1), 0)
                best = gain.reshape(nodes, -1).argmax(1)
                col, cut = best // bins, best % bins
                cut = np.where(gain.reshape(nodes, -1).max(1) > 1e-9, cut, bins)  # no split: all go left
                tree.append((col, cut))
                at = at * 2 + (b[np.arange(n), col[at]] > cut[at])
            leaf = np.bincount(at, left, 1 << depth) / np.maximum(np.bincount(at, minlength=1 << depth), 1)
            left = left - rate * leaf[at]
            self.trees.append((tree, leaf))

    def binned(self, x):
        return np.stack([np.searchsorted(c, v, "left") for c, v in zip(self.cuts, x.T)], 1)

    def __call__(self, x):
        b, out = self.binned(x), np.full(len(x), self.base)
        for tree, leaf in self.trees:
            at = np.zeros(len(x), int)
            for col, cut in tree:
                at = at * 2 + (b[np.arange(len(x)), col[at]] > cut[at])
            out += self.rate * leaf[at]
        return out


def errors(x, y, game, folds=5, seed=1):
    """How far off each row is, foretold by trees that saw no row of its game."""
    fold = np.random.default_rng(seed).permutation(game.max() + 1)[game] % folds
    out = np.empty(len(y))
    for k in range(folds):
        held = fold == k
        out[held] = np.abs(Trees(x[~held], y[~held])(x[held]) - y[held])
    return out


def less(before, after, game):
    """By what share the mean error shrinks, and the standard error of that over the games."""
    d, m = np.bincount(game, before - after), before.mean()
    n = np.bincount(game)
    share = (before - after).mean() / m
    return share, float(np.sqrt(((d - share * m * n) ** 2).sum()) / len(before) / m)


def compare(games: list[tuple[list[dict], list[tuple]]]) -> list[dict]:
    game = np.concatenate([np.full(len(r), i) for i, (r, _) in enumerate(games)])
    parts = {k: np.array([x[k] for r, _ in games for x in r], float) for k in SETS}
    aims = np.array([a for _, x in games for a in x], float)
    out = []
    for i, aim in enumerate(AIMS):
        before = None
        for k in range(len(SETS)):
            e = errors(np.concatenate([parts[s] for s in SETS[:k + 1]], 1), aims[:, i], game)
            row = {"aim": aim, "from": SETS[k], "error": round(float(e.mean()), 4)}
            if before is not None:
                share, se = less(before, e, game)
                row |= {"less": round(share, 4), "se": round(se, 4)}
            out.append(row)
            before = e
    return out


def main():
    from . import games
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("traces", nargs="*", type=Path)
    found = [r for g in games.load(ap.parse_args().traces or None) if g.whole for r in [rows(g.trace)] if r[0]]
    print(json.dumps({"games": len(found), "turns": sum(len(r) for r, _ in found)}))
    for row in compare(found):
        print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main()
