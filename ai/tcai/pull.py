"""Bring the real games on this machine up to date: the kept logs, and the traces of the community nodes, as
files in ~/.local/share/taverncompass/traces/ (tcai.games reads them).

  python -m tcai.pull [NODE_URL ...]

The nodes they know of (peer exchange) are asked too, at public addresses only. Only traces in the logs of the nodes
given here, and of those they stand behind, become files: the network must not learn from what a stranger made up
(docs/protocol.md). A node keeps all traces or only the recent ones (it says which:
"traces"), so ask one that keeps them all. nodes.sqlite beside the folder holds what was fetched, so a run only fetches
what is new.
"""
import hashlib
import sys

from . import games
from taverncompass import trace
from taverncompass.commons import items as it
from taverncompass.commons import sync
from taverncompass.commons.store import ItemStore


def main():
    out, nodes = games.TRACES, sys.argv[1:]
    print(f"{games.collect()} logs read")
    store = ItemStore(games.DATA / "nodes.sqlite")
    if nodes:
        store.choose(nodes)
        for url in dict.fromkeys(nodes + [p["url"] for p in store.peers()]):
            peer = sync.Peer(url, guarded=url not in nodes)
            try:
                print(url, dict(sync.sync_with(store, peer, ("trace",))))
                sync.learn_peers(store, peer)  # asked the next time
            except Exception as e:  # an unreachable node: the others still count
                print(url, f"{type(e).__name__}: {e}")
    best, bad = {}, 0  # a trace sent anew after its log was read again by a newer program stands for the older one
    for line in store.lines("trace", vouched=True):
        try:  # a node may have taken anything into its log
            it.check("trace", line)
            item = it.read(line)
            lobby, t = item["lobby"], games.restated(item["trace"])
            if t["v"] <= trace.VERSION:
                games.rules_of(trace.states(t))
            name = f"{lobby}-{hashlib.sha256(t['hero'].encode()).hexdigest()[:8]}.json"
        except Exception:
            bad += 1
            continue
        if name not in best or t["v"] > best[name]:
            best[name] = t["v"]
            games.put(out / name, lobby, t)
    names = set(best)
    for p in out.glob("*.json") if names else ():  # none: no node has answered yet
        if p.name not in names and not p.name.endswith("-log.json"):
            p.unlink()
    print(f"{len(names)} traces of the nodes in {out}" + f"; {bad} that nobody can read" * bool(bad))
    games.load()


if __name__ == "__main__":
    main()
