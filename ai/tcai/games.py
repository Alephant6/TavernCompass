"""The real games on this machine, as decision traces (taverncompass/trace.py), each with the version of the
rules it was played by.

`collect` turns the kept logs (DATA/games) into trace files, one a player and game, in DATA/traces, where
tcai.pull puts those of the community nodes too: a log is read once for each trace format. `load` reads the
folder: what tcai.human, tools/enginecheck.py and tools/offercheck.py work on.

The version is told by the game itself (taverncompass/rules.py). A game that fits no version the engine knows was
played after a patch it has not followed yet (tools/patch.py).
"""
from __future__ import annotations

import json
import os
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from taverncompass import cards, trace  # noqa: E402
from taverncompass.game import HUM  # noqa: E402
from taverncompass.rules import current, rules_of  # noqa: E402

DATA = Path.home() / ".local/share/taverncompass"
LOG = (".log", ".log.gz", ".log.xz")
TRACES = DATA / "traces"


class Game(NamedTuple):
    lobby: str
    rules: str | None  # the engine's name of the version; None: none it knows
    trace: dict
    path: Path

    @property
    def today(self) -> bool:
        """Its states hold all that is read now (19: all but how many Magnetic minions, buffed before, one enchantment
        stands for). Only these check the rules: what others' older traces differ in and was looked at came from what
        their format did not hold yet (2026-12-25)."""
        return self.rules is not None and self.trace["v"] >= 19


def human() -> Path:
    """Where tcai.human puts the samples of the version now played."""
    return DATA / "human" / current()


def read(path: Path) -> list[tuple[str, dict]]:
    """(lobby, trace) of a log or of a trace file."""
    if path.name.endswith(LOG):
        return trace.from_log(path)
    x = json.loads(path.read_text(encoding="utf-8"))
    return [(x["lobby"], x["trace"])]


def restated(t: dict) -> dict:
    """A trace as today's format writes it. What the nodes keep stays as it was sent:
    before 18, `power_games` was the first power's number alone and the Fodders to come had a place of their own;
    before 20, a minion that was sold stood on the board while the Discover of its sale was open, and a Humming
    Bird's Attack was still on during a visit to the Timewarp; some have a sixth tribe, of a minion from another lobby."""
    if len(t["tribes"]) > 5:
        t = {**t, "tribes": _five(t)}
    if t["v"] >= 20:
        return t
    was, now, out, last = {}, {}, [], None
    for d in t["decisions"]:
        was = trace.patch(was, d["s"])
        new = {k: v for k, v in was.items() if k != "fodder"}
        if "power_games" in was and t["v"] < 18:
            new["power_games"] = [was["power_games"]]
        if was.get("fodder"):
            new["me"] = {**was["me"], "player": {**was["me"].get("player", {}), "FODDER": was["fodder"]}}
        board = was.get("me", {}).get("minions", [])
        sale = (was.get("choice") or {}).get("by", {}).get("k") == "sell" and last is not None and last[0]["k"] == "sell"
        if sale and last[1] == len(board):
            new["me"] = {**new["me"], "minions": [m for i, m in enumerate(board) if i != last[0]["i"]]}
        if any(HUM in m.get("ench", ()) for m in board):
            new["me"] = {**new["me"], "minions": [_after_combat(m) for m in new["me"]["minions"]]}
        out.append({**d, "s": trace.delta(now, new)})
        now, last = new, (d["a"], len(board))
    return {**t, "decisions": out}


def _five(t: dict) -> list[str]:
    """The tribes the Tavern sold most different minions of."""
    sold = {x["card"] for s in trace.states(t) for x in s["shop"]}
    seen = Counter(r[0] for r in (cards.races_of(c) for c in sold) if len(r) == 1)
    return sorted(sorted(t["tribes"], key=lambda r: -seen[r])[:5])


def _after_combat(m: dict) -> dict:
    """`m` without what the last combat gave it for its own time."""
    ench = m.get("ench", [])
    hum = sum(n for e, n in zip(ench, m.get("ench_data", [])) if e == HUM)
    m = {**m, "atk": m["atk"] - hum}
    for k in ("ench_data2", "ench_data", "ench"):
        if k in m:
            m[k] = [x for e, x in zip(ench, m[k]) if e != HUM]
            if not any(m[k]):
                del m[k]
    return m


def logs(folder: Path = DATA / "games") -> list[Path]:
    """The kept logs."""
    return sorted(p for p in folder.rglob("*") if p.name.endswith(LOG))


def put(path: Path, lobby: str, t: dict) -> None:
    """Write a trace file, unless it says the same already."""
    text = json.dumps({"lobby": lobby, "trace": t}, separators=(",", ":"))
    if not path.exists() or path.read_text(encoding="utf-8") != text:
        tmp = path.with_suffix(".tmp")
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, path)


def collect(folder: Path = DATA / "games", out: Path = TRACES) -> int:
    """The kept logs as trace files `<lobby>-log.json`; how many logs were read anew."""
    out.mkdir(parents=True, exist_ok=True)
    index = out / "logs.index"
    had = json.loads(index.read_text()) if index.exists() else {}
    now, todo = {}, []
    for p in logs(folder):
        key = str(p.relative_to(folder))
        was = had.get(key)
        if was and was[:2] == [p.stat().st_size, trace.VERSION]:
            now[key] = was
        else:
            todo.append((key, p))
    with ProcessPoolExecutor(8) as pool:
        for (key, p), found in zip(todo, pool.map(read, [p for _, p in todo])):
            names = []
            for lobby, t in found:
                names.append(f"{lobby}-log.json")
                put(out / names[-1], lobby, t)
            now[key] = [p.stat().st_size, trace.VERSION, names]
    keep = {n for v in now.values() for n in v[2]}
    for p in out.glob("*-log.json"):
        if p.name not in keep:
            p.unlink()
    index.write_text(json.dumps(now))
    return len(todo)


def _load(path: Path) -> list[Game]:
    out = []
    for lobby, t in read(path):
        if t["v"] <= trace.VERSION:  # one of a newer overlay: this trace.py may not read it right
            out.append(Game(lobby, rules_of(trace.states(t)), t, path))
    return out


def load(sources: list[Path] | None = None, rules: str | None = None) -> list[Game]:
    """Each game once (a player's own log and a node's copy of it are one: the newer format), those of `rules`
    only when given; of the collected ones, or of these files."""
    if sources is None:
        collect()
        sources = sorted(TRACES.glob("*.json"))
    with ProcessPoolExecutor(8) as pool:
        found = [g for part in pool.map(_load, sources, chunksize=4) for g in part]
    best: dict[tuple, Game] = {}
    for g in found:
        key = (g.lobby, g.trace["hero"])
        if key not in best or g.trace["v"] > best[key].trace["v"]:
            best[key] = g
    games = [g for g in best.values() if rules in (None, g.rules)]
    say = Counter(g.rules or "a version the engine does not know" for g in best.values())
    print(f"{len(games)} games" + (f" of {rules}" if rules else "") + "; all by version of the rules: "
          + ", ".join(f"{k} {n}" for k, n in say.most_common()), file=sys.stderr)
    return games
