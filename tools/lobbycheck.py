#!/usr/bin/env python3
"""Are a lobby's minion types and the heroes offered drawn as the engine draws them, each as likely as another?

  python3 tools/lobbycheck.py NODE_URL [--since 2026-12-01]

The engine draws both uniformly, because Blizzard publishes no odds (`Game::new` in engine/src/flow.rs). This counts the
public game records (docs/protocol.md) of a node, one of each lobby for the types, each player's offer once for the heroes,
and says how often a uniform draw would be as uneven. A hero counts only where it can come (`hero_fits`); where Aberrations
are in, those Y'Shaarj bans are left out, for a record does not name the deity. What is fetched stays in lobbies.sqlite beside
the traces.

The bar for changing the engine: p below 0.01 over all, and a type or hero that is off by a tenth or more of what it should
have with 3.5 standard deviations or more. Less than that is chance, or too little to matter in training.

2027-01-01, 788 lobbies since 2026-12-01: nothing to change. Types p 0.930, pairs of them 0.828, heroes 0.020; the most uneven heroes, both at
3.3 standard deviations: Eternus 49 times for 30.8, Kael'thas 13 for 30.8. Look at those two again with more games.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "ai")]
from taverncompass.cards import base_hero_id  # noqa: E402

EARLY = 5  # of a game left before this turn the program may have guessed a type from the Tavern's cards
FLOW = (ROOT / "engine/src/flow.rs").read_text(encoding="utf-8")


def uneven(seen: Counter, chance: list[dict], draw, tries=400, seed=1):
    """(p, [(standard deviations off, what, seen, expected)]), the largest first, of what was `seen` in as many draws as `chance`
    has entries, {what: its probability} each. `draw(rng)` makes as many anew: p is the share of them at least as uneven."""
    want, var = Counter(), Counter()
    for c in chance:
        for k, p in c.items():
            want[k] += p
            var[k] += p * (1 - p)
    off = lambda n: sum((n[k] - want[k]) ** 2 / var[k] for k in want if var[k])  # noqa: E731
    rng, real = random.Random(seed), off(seen)
    p = (1 + sum(off(draw(rng)) >= real for _ in range(tries))) / (tries + 1)
    rows = [((seen[k] - want[k]) / var[k] ** 0.5, k, seen[k], want[k]) for k in want if var[k]]
    return p, sorted(rows, key=lambda r: -abs(r[0]))


def types(lobbies: list[frozenset]):
    """`uneven` of the types, and of the pairs of them."""
    pool = sorted(set().union(*lobbies))
    k, n, size = len(pool), len(lobbies), 5
    draws = lambda rng: [rng.sample(pool, size) for _ in range(n)]  # noqa: E731
    one = uneven(Counter(t for x in lobbies for t in x), [{t: size / k for t in pool}] * n,
                 lambda rng: Counter(t for x in draws(rng) for t in x))
    both = size * (size - 1) / k / (k - 1)
    two = uneven(Counter(c for x in lobbies for c in combinations(sorted(x), 2)), [{c: both for c in combinations(pool, 2)}] * n,
                 lambda rng: Counter(c for x in draws(rng) for c in combinations(sorted(x), 2)))
    return one, two


def fits(hero: dict, lobby: frozenset) -> bool:
    """`hero_fits` of the engine, without the deity."""
    banned = {"elemental"} if hero["id"] == "TB_BaconShop_HERO_71" else {x.lower() for x in hero.get("banned_with", ())}
    of = [{x.lower() for x in hero.get(k) or ()} for k in ("assoc", "lobby_req")]
    return not banned & lobby and all(not x or x & lobby for x in of)


def heroes(offers: list[tuple[frozenset, frozenset]], pool: list[dict], unsure: set[str]):
    """`uneven` of the heroes offered, [(the lobby's types, the heroes)], and those offered where the engine has none."""
    seen, strange, chance, each, could = Counter(), Counter(), [], [], {}
    for lobby, got in offers:
        if lobby not in could:
            could[lobby] = sorted(h["id"] for h in pool if fits(h, lobby) and not ("aberration" in lobby and h["id"] in unsure))
        can = could[lobby]
        strange.update(h for h in got if h not in can and not ("aberration" in lobby and h in unsure))
        got = got & set(can)
        seen.update(got)
        chance.append({h: len(got) / len(can) for h in can})
        each.append((can, len(got)))
    return *uneven(seen, chance, lambda rng: Counter(h for can, k in each for h in rng.sample(can, k))), strange


def records(url: str, since: str) -> list[dict]:
    from tcai import games
    from taverncompass.commons import items, sync
    from taverncompass.commons.store import ItemStore
    store = ItemStore(games.DATA / "lobbies.sqlite")
    store.choose([url])
    print(url, dict(sync.sync_with(store, sync.Peer(url, guarded=False), ("game",))), file=sys.stderr)
    found = [items.read(line) for line in store.lines("game", vouched=True)]
    return [r for r in found if r["mode"] == "solo" and r["day"] >= since]


def say(title: str, found, names=lambda k: k, top=8):
    p, rows = found
    print(f"{title}: p {p:.3f}")
    for z, k, n, want in rows[:top]:
        print(f"  {z:+5.1f} sd  {n:4d} for {want:6.1f}  {names(k)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("url")
    ap.add_argument("--since", default="2026-12-01", help="first day of the games counted (the season's start)")
    a = ap.parse_args()
    rs = records(a.url, a.since)
    lobbies = {r["lobby"]: frozenset(t.lower() for t in r["tribes"]) for r in rs if len(r["tribes"]) == 5 and (r["turns"] or 0) >= EARLY}
    offers = {(r["lobby"], base_hero_id(r["hero"])): (lobbies[r["lobby"]], frozenset(map(base_hero_id, r["hero_options"])))
              for r in rs if r["hero_options"] and r["lobby"] in lobbies}
    print(f"{len(rs)} records since {a.since}, {len(lobbies)} lobbies, {len(offers)} offers of "
          + ", ".join(f"{k} heroes {n}" for k, n in sorted(Counter(len(g) for _, g in offers.values()).items())))
    one, two = types(list(lobbies.values()))
    say("types", one, top=12)
    say("pairs of types", two, " + ".join)
    cards = json.loads((ROOT / "engine/data/cards.json").read_text(encoding="utf-8"))["cards"]
    pool = [c for c in cards if c["kind"] == "hero" and "hero" in c["pools"]]
    bans = {c["id"] for c in pool if f'"{c["id"]}"' in FLOW.split("YSHAARJ_HERO_BANS", 1)[1].split("];", 1)[0]}
    *found, strange = heroes(list(offers.values()), pool, bans)
    name = {c["id"]: c["name"] for c in cards}
    say("heroes", found, lambda k: name.get(k, k), top=15)
    print("offered where the engine has none:", ", ".join(f"{name.get(k, k)} {n}" for k, n in strange.most_common()) or "none")


if __name__ == "__main__":
    main()
