"""Guides checked before players follow them: plain mistakes by rule, and whether real players ever came to have the core.

  python -m tcai.audit [--guides DIR] [--only NAME...]

- "bad": a mistake no comp can have (taverncompass.guides.review): under two core cards, half the core out of the pool.
- "check": worth a look, never blocked for it: most of the core of tribes the guide does not name, all of its core in other
  guides too, nobody of the real boards ever held half its core.
- "ok": the rest.

What its core is worth once held is for tools/complab.py."""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from taverncompass import cards  # noqa: E402
from taverncompass.guides import GuideBook, review  # noqa: E402


def held(comp, boards) -> int:
    """Real players who held half its core (two cards at least) from turn 9 on."""
    need = max(2, len(comp.core) / 2)
    return sum(any(len(set(comp.core) & b) >= need for b in v) for v in boards.values())


def main():
    from .lobbies import HUMAN, real_boards
    ap = argparse.ArgumentParser()
    ap.add_argument("--guides", default=str(ROOT / "guides"))
    ap.add_argument("--only", nargs="*", default=None, help="comp names or ids")
    ap.add_argument("--human", default=str(HUMAN))
    args = ap.parse_args()
    boards = defaultdict(list)
    for r in (json.loads(x) for part in real_boards(args.human) for x in part.splitlines()):
        if r["turn"] >= 9:
            boards[r["who"]].append({cards.name_of(m["card"]) for m in r["side"].get("minions", [])})
    book, tally = GuideBook(Path(args.guides), builtin=ROOT / "guides"), Counter()
    book.refresh()
    for c in book.everything:
        if args.only is not None and not {c.name, c.id} & set(args.only):
            continue
        (bad, look), n = review(c), held(c, boards)
        if c.core and set(c.core) <= {x for o in book.everything if o.name != c.name for x in o.core}:
            look.append("没有自己独有的核心")
        if not n:
            look.append("实战没人走成")
        verdict = "bad" if bad else "check" if look else "ok"
        tally[verdict] += 1
        print(f"{verdict:5s} {c.name}  实战 {n} 人  {'；'.join(bad + look)}", flush=True)
    print(dict(tally))


if __name__ == "__main__":
    main()
