#!/usr/bin/env python3
"""Check that the network sees everything the rules go by: what the overlay reads of a real position and gives the engine,
but not the network, is a difference the network can neither learn from nor play to.

  python3 tools/seencheck.py [FILE ...]     (default: the games of this computer, tcai/games.py)
Each number, mark and card of real positions is changed, one at a time: when the engine's state changes with it, what the
network sees has to change too, or `UNSEEN` has to say why not: it fails else.
Needs sim/ built (cargo build --release).
"""
from __future__ import annotations

import argparse
import copy
import random
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tools"), str(ROOT / "ai")]
from enginecheck import name  # noqa: E402
from taverncompass import trace  # noqa: E402
from taverncompass.sim import Simulator  # noqa: E402
from tcai import games  # noqa: E402

TRIES = 3  # of each thing and game
ENCH = ("ench", "ench_data", "ench_data2", "ench_n")  # of a minion, in step
UNSEEN = {
    "opponents.board.": "of a warband seen in a fight: its cards, stats, keywords, types and how many cards are attached",
    "opponents.board_turn": "told where there is a warband",
    "me.player.CARAPACE_": "what a Haunted Carapace gives: that it is on is told, and the minions there have it",
    "me.player.1853": "the damage taken: the log told it in a third of the positions where there was some (2026-12-25)",
    "me.minions.used": "whether it can be used again is told by what is legal",
    "me.extras TB_BaconShop_": "a Triple Reward or Prize was had this turn: what it gave is there",
    "me.loaded.": "of a minion a Hero Power holds: its stats",
    "me.quests.types": "the types a Quest was drawn with (1 of 578 games)",
    "choice.by.": "what was done to open a choice: which card it was is told",
    "hand.plays": "how many of a linked group can be played: that they are linked is told",
}


def things(x, path: tuple = (), of: str = ""):
    """(what it is, where it stands, a change of it) of everything in a state."""
    if isinstance(x, dict):
        of = x.get("card", of) if isinstance(x.get("card", of), str) else of
        for k, v in x.items():
            yield from things(v, (*path, k), of)
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from things(v, (*path, i), of)
            if isinstance(v, str) and path[-1] not in ("keywords", "kw"):
                yield path, i, None
    elif isinstance(x, bool):
        yield path[:-1], path[-1], not x
    elif isinstance(x, (int, float)):
        yield path[:-1], path[-1], x - 1 if x > 0 else x + 1
        yield path[:-1], path[-1], 2 * x + 3


def called(state: dict, where: tuple, key) -> str:
    """Its name: the way to it, and for what hangs on a card or an enchantment, which."""
    at, out, card = state, [], ""
    for k in (*where, key):
        if isinstance(at, dict):
            out.append(str(k))
            card = at.get("card", card) if isinstance(at.get("card", card), str) else card
        at = at[k]
    out = ".".join(out)
    if key in ("data", "counter") or where and where[-1] in ("parts",):
        return f"{out} {card}"
    if where and where[-1] in ENCH:
        m = state
        for k in where[:-1]:
            m = m[k]
        return f"{out} {m['ench'][key]}"
    return f"{out} {at}" if isinstance(key, int) and isinstance(at, str) else out


def changed(state: dict, where: tuple, key, to) -> dict:
    """The state with that changed, and nothing else copied."""
    out = copy.copy(state)
    at = out
    for k in where:
        at[k] = copy.copy(at[k])
        at = at[k]
    if to is None and where[-1] == "ench":  # its numbers go with it
        m = out
        for k in where[:-1]:
            m = m[k]
        m.update({k: m[k][:key] + m[k][key + 1:] for k in ENCH if k in m})
    elif to is None:
        del at[key]
    else:
        at[key] = to
    return out


def check(job: tuple[str, str, dict, set]) -> dict:
    """what -> [changes the engine noticed, of those the network did, the first it did not]."""
    lobby, rules, t, counters = job
    rng, out, n = random.Random(lobby), defaultdict(lambda: [0, 0, ""]), Counter()
    sim = Simulator(ROOT / "sim/target/release/bgsim", rules)
    sees = lambda s: sim.ask({"advise": s, "sees": True}) or {}  # noqa: E731
    states = list(enumerate(trace.states(t)))
    rng.shuffle(states)
    for i, s in states:
        s = {**s, "tribes": t["tribes"]}
        todo = [(called(s, w, k), w, k, to) for w, k, to in things({k: v for k, v in s.items() if k != "tribes"})]
        todo += [(f"me.player.{k}", ("me", "player"), k, 2) for k in counters - set(s["me"].get("player", {}))] if "player" in s["me"] else []
        rng.shuffle(todo)
        now = None
        for what, where, key, to in todo:
            if n[what] >= TRIES:
                continue
            now = now or sees(s)
            if "state" not in now:
                break
            n[what] += 1
            then = sees(changed(s, where, key, to))
            if "state" in then and then["state"] != now["state"]:
                row = out[what]
                row[0] += 1
                row[1] += then["net"] != now["net"]
                if then["net"] == now["net"] and not row[2]:
                    row[2] = f"{lobby[:8]} turn {s['turn']}, decision {i}, {key} -> {to}"
    sim.close()
    return dict(out)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sources", nargs="*", type=Path)
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--all", action="store_true", help="also what UNSEEN gives a reason for")
    args = ap.parse_args()
    found = [g for g in games.load(args.sources or None) if g.rules]
    counters = {k for g in found for s in trace.states(g.trace) for k in s["me"].get("player", {})}
    total = defaultdict(lambda: [0, 0, ""])
    with ProcessPoolExecutor(args.jobs) as pool:
        for part in pool.map(check, [(g.lobby, g.rules, g.trace, counters) for g in found]):
            for what, (a, b, first) in part.items():
                row = total[what]
                row[0], row[1], row[2] = row[0] + a, row[1] + b, row[2] or first
    told = {k for k in total if any(k.startswith(x) for x in UNSEEN)}
    # (A change can be of no account in one position, and another is none a game could show.)
    off = {k: v for k, v in total.items() if 2 * v[1] < v[0] and v[0] - v[1] > 2 and (args.all or k not in told)}
    print(f"{len(found)} games: {len(total)} things the engine goes by, {len(told)} of them not for the network, {len(off)} more it does not see")
    for what, (a, b, first) in sorted(off.items(), key=lambda x: -(x[1][0] - x[1][1])):
        print(f"  {what} {name(what.split()[-1]) if ' ' in what else ''}: not seen {a - b} of {a}; first {first}")
    return bool(off)


if __name__ == "__main__":
    sys.exit(main())
