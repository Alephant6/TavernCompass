"""Makes a database of the present format from one of the format before (3): node/run.py calls it once, when a node first
runs this program. The old file is only read. Goes when every node has changed over (docs/release.md).

Format 3 kept every item under a signature of its own. What this node took in itself goes into its log, in the order of the
days; what it had copied from the nodes it follows comes again from their logs. Guides are signed anew with this node's
owner key: their old signatures were over the old form. An item the rules of now do not take is left out.
"""
from __future__ import annotations

import json
import lzma
import sqlite3
import struct
import zlib
from pathlib import Path

from taverncompass.commons import items as it

from .db import Db

HEAD = struct.Struct(">BHQ32s64s")
WORDS = (Path(__file__).parent / "words.bin").read_bytes()
LZMA = [{"id": lzma.FILTER_LZMA2, "preset": 6, "dict_size": 1 << 20, "pb": 0, "nice_len": 273}]


def body_of(kind: str, data: bytes) -> dict:
    raw = data[HEAD.size:]
    return json.loads(lzma.decompress(raw, lzma.FORMAT_RAW, filters=LZMA) if kind == "trace"
                      else zlib.decompressobj(-15, zdict=WORDS).decompress(raw))


def convert(old: Path, new: Path) -> dict[str, int]:
    """Write `new` from `old`; returns how many of each kind went over."""
    src = sqlite3.connect(f"file:{old}?mode=ro", uri=True)
    db, n = Db(new), dict.fromkeys(("game", "trace", "guide", "elsewhere", "left out"), 0)
    for key, value in src.execute("SELECT key, value FROM meta WHERE key = 'owner_secret'"):
        db.meta(key, lambda: value)
    for (url, auto) in src.execute("SELECT url, auto FROM peers"):
        db.add_peer(url, bool(auto))
    for (reason,) in src.execute("SELECT DISTINCT reason FROM refused WHERE reason LIKE 'hidden:%'"):
        db.hide_guide(reason.removeprefix("hidden:"))
    db.db.executemany("INSERT INTO version_checks VALUES (?, ?, ?)", src.execute("SELECT day, version, n FROM version_checks"))
    db.db.commit()
    followed = {n for (n,) in src.execute("SELECT n FROM peers")}
    with db.write():
        for kind, stream in (("game", "game"), ("trace", "trace"), ("guide", "post")):
            for origin, day, data in src.execute("SELECT origin, day, data FROM items WHERE kind = ? ORDER BY day, n", (kind,)):
                if origin in followed:
                    n["elsewhere"] += 1
                    continue
                try:
                    body = body_of(kind, data)
                    line = it.make_post(db.owner(), "guide", body["text"], day) if kind == "guide" else it.canonical(body)
                    became, = db.append(stream, [line], day)
                    n[kind] += became == "new"
                    n["left out"] += became not in ("new", "known")
                except (ValueError, KeyError, TypeError, zlib.error, lzma.LZMAError):
                    n["left out"] += 1
    src.close()
    db.close()
    return n
