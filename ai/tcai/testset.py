"""Test sets: what the exams are made of. Each is cleaned, frozen on a day, never trained on, and given away once a newer one is in use.

  PYTHONPATH=.:ai python3 -m tcai.testset OUT [--without SET ...]      from the real games here (tcai.games), of the version now played
  python3 -m tcai.calibrate NET --human OUT                           then: how strong its opponents must be drawn

OUT is DATA/tests/<rules>/<day>/; tcai.exam, tcai.ppo and tcai.top4 take the newest (lobbies.test_set). A game gets in if

- its lobby is one of the three in ten no training takes (human.held_out), and in none of the sets named by --without;
- its trace lacks nothing, and the player was there (human.left_alone). Who conceded gave boards like anybody, but no position
  to go on from, and no place: it says when they left;
- of its turns, for positions: not after LAST. What follows is mostly decided. Of 2010 positions played 48 times each by four
  networks (2027-01-02), those of turn 11 and later told a strong one from a weak one no better than chance, and were a fifth
  of them: without them the same certainty takes a quarter fewer games.

Players have names drawn anew here, so that a set can be given away as it was used, to the byte; which they are in the games it came
from is in OUT.players.json, which stays here. Nothing in a set says who anybody is, where or when they played.
"""
import argparse
import hashlib
import json
import random
import time
from collections import Counter
from pathlib import Path

from . import games
from .human import boards, held_out, left_alone, player, positions, strengths
from taverncompass.rules import current

LAST = 10
FILES = ("boards.jsonl", "positions.jsonl", "bend.json", "about.json")


def players_of(path: Path) -> set[str]:
    """Who is in a set made here, by the names of human.player."""
    return set(json.loads(path.with_name(path.name + ".players.json").read_text()))


def make(found: list[games.Game], rules: str, seed: int) -> tuple[dict[str, str], dict[str, str]]:
    """The files of a set of these games, and {player: their name in it}."""
    left = Counter(games=len(found))
    kept = []
    for g in sorted(found, key=lambda g: player(g.lobby, g.trace["hero"])):
        why = "lacking" if not g.whole else "left alone" if left_alone(g.trace) else None
        left[why] += 1
        if why is None:
            kept.append(g)
    lines, hard = {}, strengths(kept)
    for g in kept:
        for b in boards(g.trace):  # two players of one lobby both saw some of its boards: each once
            lines.setdefault((player(g.lobby, b["side"].get("hero")), b["turn"]), b)
    stand = [(player(g.lobby, g.trace["hero"]), g.trace["place"], s) for g in kept if not g.trace["conceded"] for s in positions(g.trace) if s["turn"] <= LAST]
    who = sorted({w for w, _ in lines} | {w for w, *_ in stand})
    random.Random(seed).shuffle(who)
    name = {w: f"p{i:04}" for i, w in enumerate(who)}
    rows = sorted(((name[w], t, b) for (w, t), b in lines.items()), key=lambda x: x[:2])
    there = sorted(((name[w], s["turn"], place, hard.get(w), s) for w, place, s in stand), key=lambda x: x[:2])
    about = {"rules": rules, "frozen": time.strftime("%Y-%m-%d"), "kin": True, "games": len(kept), "conceded": sum(g.trace["conceded"] for g in kept),
             "boards": len(rows), "positions": len(there), "left out": {k: n for k, n in left.items() if k and k != "games"}}
    text = lambda xs: "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in xs)  # noqa: E731
    return {"boards.jsonl": text({"who": w, "held": True, **b} for w, _, b in rows),
            "positions.jsonl": text({"who": w, "held": True, "turn": t, "place": p, "hard": h, "state": json.dumps(s)} for w, t, p, h, s in there),
            "about.json": json.dumps(about, indent=1) + "\n"}, name


def seal(path: Path) -> str:
    """One number for all of a set's files: said while it is in use, it shows later that what is given away is what was used."""
    return hashlib.sha256("".join(f"{hashlib.sha256((path / f).read_bytes()).hexdigest()}  {f}\n" for f in FILES).encode()).hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", type=Path)
    ap.add_argument("--without", type=Path, nargs="*", default=[], help="sets made before: none of their players")
    args = ap.parse_args()
    if args.out.exists():
        raise SystemExit(f"{args.out} is there already, and a set does not change")
    known, rules = set().union(*map(players_of, args.without)), current()
    found = [g for g in games.load() if g.rules == rules and held_out(g.lobby)]
    lobbies = {g.lobby for g in found if player(g.lobby, g.trace["hero"]) in known}
    files, names = make([g for g in found if g.lobby not in lobbies], rules, random.SystemRandom().randrange(1 << 62))
    args.out.mkdir(parents=True)
    for f, text in files.items():
        (args.out / f).write_text(text, encoding="utf-8")
    args.out.with_name(args.out.name + ".players.json").write_text(json.dumps(names))
    print(files["about.json"] + "next: tcai.calibrate NET --human " + str(args.out))


if __name__ == "__main__":
    main()
