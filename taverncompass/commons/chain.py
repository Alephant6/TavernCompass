"""A node's log: what it took in itself, in order, as a chain of hashes it signs (docs/protocol.md).

Every node keeps one, of three streams (items.TILE). A stream is cut into tiles of a fixed number of items; as blocks
of a blockchain do, each full tile binds everything before it:

    tip(-1) = SHA-256("<key>/<stream>")
    tip(i)  = SHA-256(tip(i-1) + day of its last item + hash of tile i)       hash of a tile = SHA-256(its items' ids)

The head is what the node signs: of each stream how many items there are, the tip of its full tiles, and the day and
the hash of the tile still open. Whoever holds a signed head can take the log from anyone: what does not hash to the tip
is not the log. A node that signs two histories is found out by the first store that meets both (Forked): there is no
way to make a tip fit another past. Nothing here needs the nodes to agree on an order among themselves, which is what a
blockchain spends its work on: items never conflict (docs/decentralization.md).
"""
from __future__ import annotations

import hashlib
import struct
import time
from datetime import date, timedelta

from . import ed25519
from .items import FIRST_DAY, TILE, Identity, Rejected, canonical, is_day, is_hex

PAGE = 256  # tiles of a page of the chain (Peer.chain)
LINK = struct.Struct(">H32s")  # a tile in a page: days since FIRST_DAY, hash
SIGNED = b"taverncompass-log:"  # before the head's bytes: a signature under a head is no signature under a post
AHEAD = 86400  # seconds a head may be ahead of this machine's clock


class Forked(Exception):
    """A log's node signed two histories."""


def genesis(key: str, stream: str) -> bytes:
    return hashlib.sha256(f"{key}/{stream}".encode()).digest()


def tile_hash(ids) -> bytes:
    return hashlib.sha256(b"".join(ids)).digest()


def link(tip: bytes, day: str, tile: bytes) -> bytes:
    return hashlib.sha256(tip + day.encode() + tile).digest()


def fold(tip: bytes, tiles) -> list[bytes]:
    """The tips after each of `tiles`, (day, hash) in order, starting from `tip`."""
    out = []
    for day, h in tiles:
        tip = link(tip, day, h)
        out.append(tip)
    return out


def page_bytes(base: bytes, tiles) -> bytes:
    """A page of the chain: the tip before it, then each tile."""
    return base + b"".join(LINK.pack((date.fromisoformat(day) - FIRST_DAY).days, h) for day, h in tiles)


def read_page(data: bytes, count: int) -> tuple[bytes, list[tuple[str, bytes]]]:
    if len(data) != 32 + count * LINK.size:
        raise ValueError("bad page of a log")
    return data[:32], [((FIRST_DAY + timedelta(days=d)).isoformat(), h) for d, h in LINK.iter_unpack(data[32:])]


def sign_head(ident: Identity, streams: dict[str, list]) -> dict:
    """`streams`: {stream: [items, tip of the full tiles, day of the last item, hash of the open tile]}, hashes in hex."""
    head = {"key": ident.public, "time": int(time.time()), **streams}
    return head | {"sig": ed25519.sign(ident.secret, SIGNED + canonical(head)).hex()}


def length(head: dict) -> tuple[int, int]:
    """What orders the heads of one log: how much is in it, and when it was signed."""
    return sum(head[stream][0] for stream in TILE), head["time"]


def check_head(head) -> dict:
    """A head as it should be, signed by its log's node; else Rejected."""
    if not isinstance(head, dict) or set(head) != {"key", "time", "sig", *TILE} or not is_hex(head["key"], 64) \
            or not is_hex(head["sig"], 128) or type(head["time"]) is not int:
        raise Rejected("bad head")
    for stream in TILE:
        x = head[stream]
        if not isinstance(x, list) or len(x) != 4 or type(x[0]) is not int or not 0 <= x[0] < 1 << 40 \
                or not is_hex(x[1], 64) or not (is_day(x[2]) or x[0] == 0 and x[2] == "") or not is_hex(x[3], 64):
            raise Rejected("bad head")
    if head["time"] > time.time() + AHEAD:
        raise Rejected("a head of the future")
    if not ed25519.verify(bytes.fromhex(head["key"]), SIGNED + canonical({k: v for k, v in head.items() if k != "sig"}),
                          bytes.fromhex(head["sig"])):
        raise Rejected("bad signature")
    return head
