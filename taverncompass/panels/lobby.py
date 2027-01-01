"""Every opponent (the second window) and the card shown when a leaderboard portrait is hovered."""
from __future__ import annotations

from .. import cards
from ..events import BgGame
from ..i18n import t
from .base import Cell, Panel, SEP, TIER_MARK, ago_text, board_lines, board_summary, wrap

CARD_CHARS = 14  # Chinese characters a line of the hover card: the strip at 1080p, about 210 pixels


def lobby(game: BgGame, shown: int | None = None) -> Panel | None:
    """Every opponent in leaderboard order, with the board seen at the last combat against
    them (the leaderboard shows their health and tier already). The next opponent is marked; the
    dead are greyed with their turn. One seat's board is spelled out minion by minion: `shown`,
    else the next opponent's (a click on a row switches it, see Session.action; 0 shows none).
    Narrow on purpose: it sits in the strip left of the leaderboard (about 225 pixels at 1080p)."""
    if not game.opponents or not game.hero_card or game.finished:
        return None
    rows = []
    ops = sorted(game.opponents.values(), key=lambda o: (o.dead_turn is not None, o.drawn or o.place or 9, o.player_id))
    shown = game.next_opponent if shown is None else shown
    upcoming = game.next_opponents  # in Duos two
    for o in ops:
        dead = o.dead_turn is not None
        nxt = o in upcoming
        act = f"seat:{o.player_id}"
        when = t("第 {n} 回合出局|narrow", n=o.dead_turn) if dead \
            else ago_text(game.turn - o.board_turn, narrow=True) if o.board else ""
        # in leaderboard order already: no place column
        rows.append([Cell(("▶ " if nxt else "") + cards.short(o.hero_name or "?"), "dim" if dead else "bold" if nxt else "", act),
                     Cell(when, "dim", act)])
        if o.board and not dead:
            rows.append([Cell("  " + board_summary(o.board, 2), "dim", act)])
        if o.player_id == shown and o.board:
            rows += [[Cell("  " + line, "", act)] for line in board_lines(o.board, per_row=1)]
    return Panel("lobby", t("对手|title"), rows=rows, compact=True)


def leaderboard_slot(width: int, height: int, x: float, y: float) -> int | None:
    """Which leaderboard portrait (0 = the top, first place) the game draws at (x, y) of a
    width x height client area, or None. The game draws in a 4:3 area centred in the window;
    the portraits are squares of 0.69/8 of the height from 0.15 of it down, at its left edge
    (HDT's mouse-over regions, from its MIT branch)."""
    if width <= 0 or height <= 0:
        return None
    tile = height * 0.69 / 8
    i = int((y - height * 0.15) // tile)
    if not 0 <= i < 8:
        return None
    ratio = (4 / 3) / (width / height)
    left = width * ratio * 0.001 * (7 - i) + width * (1 - ratio) / 2
    return i if left <= x < left + tile else None


def slot_top(height: int, slot: int) -> float:
    return height * 0.15 + height * 0.69 / 8 * slot


def seat_at(game: BgGame, slot: int) -> int | None:
    """The opponent seat the game draws in a leaderboard slot (slots go by place); None for ours or unknown."""
    for o in sorted(game.opponents.values(), key=lambda o: o.player_id):
        if (o.drawn or o.place) == slot + 1:
            return o.player_id
    return None


def seat_card(game: BgGame, seat: int) -> Panel | None:
    """A hovered leaderboard portrait: that player's last board against us, and when they levelled and tripled. Their health, tier
    and streak are in the game's own card on the other side of the portrait. Narrow: it goes in the strip left of it."""
    o = game.opponents.get(seat)
    if o is None or game.finished or not game.hero_card:
        return None
    rows = []
    if o.dead_turn is not None:
        rows.append([Cell(t("第 {n} 回合出局", n=o.dead_turn), "dim")])
    if o.board:
        tribes, _, total = board_summary(o.board).rpartition(SEP)
        if tribes:
            rows += [[Cell(line, "bold")] for line in wrap(tribes, CARD_CHARS)]
        rows.append([Cell(f"{ago_text(game.turn - o.board_turn)}{SEP}{total}", "dim")])
        rows += [[Cell(("  " if i else "") + part)] for line in board_lines(o.board, per_row=1)
                 for i, part in enumerate(wrap(line, CARD_CHARS))]
    else:
        rows.append([Cell(t("未交手"), "dim")])
    past = [(t("升本|times"), "  ".join(f"{TIER_MARK[k - 1]}{turn}" for k, turn in sorted(o.tier_turns.items()) if 2 <= k <= 7)),
            (t("三连"), "  ".join(f"{TIER_MARK[k - 1]}×{n}" for k, n in sorted(o.triples_by_tier.items())))]
    if any(text for _, text in past):
        rows.append([])
    rows += [[Cell(line, "dim")] for label, text in past if text for line in wrap(f"{label} {text}", CARD_CHARS)]
    return Panel("seat", o.hero_name or "?", rows=rows, compact=True)
