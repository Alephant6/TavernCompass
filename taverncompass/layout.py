"""Where the game draws things, and where our windows can sit without covering them.

The game draws in a centred 4:3 play area whose size follows the window's height; on a wider
window the strips left and right of it are empty (HDT's model, from its MIT branch:
ScreenRatio r = (4/3) / (W/H), x of fraction f = W*r*f + W*(1-r)/2). At 1920x1080 the play
area is x 240-1680, the leaderboard portraits are at x 240-335 from y 162 (0.15 H) in squares
of 0.69 H / 8, the shop row is y 300-491 and our board y 508-678. Rectangles are
(left, top, width, height) on the screen; `rect` is the game's client area, `area` what we may use of
the screen it is on, as (left, top, right, bottom): more than the game when it plays in a window.
"""
from __future__ import annotations

GAP = 6  # pixels between our window and what it sits beside
DESIGN_HEIGHT, DESIGN_PPI = 1080, 120  # what the sizes are made for: a 1080-high game at 125% scaling
STRIP = 228 / 1080  # the widest our windows beside the game get, in heights of the game: they fit a 16:9 screen's strip
SHRINK = 0.75  # the least their text shrinks to where there is less room (a 16:10 screen)
NO_STRIP = 110 / 1080  # less room than this left of the leaderboard (3:2, 4:3) takes no window at all
MIDDLE = 129 / 1080  # the room between the leaderboard and a full board, where they go then
TILE = 0.69 / 8  # a leaderboard portrait
LEAST = 0.8  # text is never smaller than this much of its set size on the desktop: a small game window


def play_area(rect) -> tuple[float, float]:
    """(left, right) screen x of the area the game draws in."""
    left, top, w, h = rect
    ratio = min(1.0, (4 / 3) / (w / h)) if w and h else 1.0
    x0 = left + w * (1 - ratio) / 2
    return x0, x0 + w * ratio


def scales(rect, area, px_per_inch: float) -> dict[str, tuple[float, float]]:
    """(pixels to a point of text, the most pixels a title may take) for each of our windows: in proportion to the
    game, which draws by its window's height; less beside it when the screen has less room there than they need.
    `px_per_inch`: as the desktop is set, 96 at 100%."""
    x0, x1 = play_area(rect)
    h = rect[3]
    whole, least = DESIGN_PPI / 72 * h / DESIGN_HEIGHT, LEAST * px_per_inch / 72

    def fit(room: float) -> tuple[float, float]:
        room = min(STRIP * h, max(MIDDLE * h, room))
        return max(least, whole * max(SHRINK, room / (STRIP * h))), room
    left, right = fit(x0 - GAP - area[0]), fit(area[2] - x1 - GAP)
    return {"main": left, "lobby": left, "hover": left, "guide": right, "tiers": right, "banner": (max(least, whole), STRIP * h)}


def leaderboard_top(rect) -> float:
    return rect[1] + rect[3] * 0.15


def strip_bottom(key: str, rect) -> float:
    """Lowest y a window in a strip may reach: the left one to 1000 of 1080 and the right one to
    960 (the game's social button and menu gear sit in the corners below)."""
    return rect[1] + rect[3] * (1000 if key in ("main", "lobby") else 960) / 1080


def left_of_leaderboard(rect, area, width: float, close: bool = False) -> float:
    """Screen x of a window of this width beside the leaderboard: left of it, out of the game's window if need be.
    A screen with no room there has some between the leaderboard and the board. The windows line up by their left
    edges; `close`: right beside the portraits."""
    x0, _ = play_area(rect)
    if x0 - GAP - area[0] < NO_STRIP * rect[3]:
        return x0 + rect[3] * TILE * 1.15
    return max(area[0], x0 - GAP - width if close else min(x0 - GAP - width, x0 - rect[3] * 238 / 1080))


def spot(key: str, rect, area, size, below=None) -> tuple[int, int]:
    """Default top-left corner of one of our windows (size: its width and height) for a window the
    player has not dragged. Each sits where the game draws nothing:
    - main (the left block) left of the leaderboard, from its top down;
    - guide right of the play area, near the top;
    - banner (combat odds, a lethal warning) centred in the band above the tavern keeper;
    - lobby (every opponent) under the main window, tiers (the minion table) under the guide:
      `below` is the (left, top, width, height) of the window to go under, when it is shown."""
    left, top, w, h = rect
    ww, wh = size
    if key in ("main", "lobby"):
        x, y = left_of_leaderboard(rect, area, ww), leaderboard_top(rect)
    elif key in ("guide", "tiers"):
        x, y = min(play_area(rect)[1] + GAP, area[2] - ww), top + h * 0.06
    elif key == "banner":
        x, y = left + (w - ww) / 2, top + h * 0.005
    else:
        raise KeyError(key)
    if key in ("lobby", "tiers") and below is not None:
        y = below[1] + below[3] + GAP
    return int(x), int(y)


def beside_portrait(rect, area, y: float, size) -> tuple[int, int]:
    """Top-left corner of the card (size: its width and height) of the leaderboard portrait whose top is at `y`:
    the game opens its own (tier, tribe, streak) on the portrait's right."""
    return int(left_of_leaderboard(rect, area, size[0], close=True)), int(max(rect[1], min(y, strip_bottom("main", rect) - size[1])))


def pin(rect, x: float, y: float) -> list[float]:
    """A point on the screen as the game sees it, in heights from its play area's top left: it stays at the same part
    of the picture when the game's window moves, grows or gets another shape."""
    return [round((x - play_area(rect)[0]) / rect[3], 4), round((y - rect[1]) / rect[3], 4)]


def unpin(rect, at) -> tuple[int, int]:
    return round(play_area(rect)[0] + at[0] * rect[3]), round(rect[1] + at[1] * rect[3])


def shop_slot(rect, k: int, n: int) -> tuple[float, float]:
    """(centre x, top y) of the k-th of n cards in the shop row (HDT: 138 px slots centred on the
    window, the row from y 300 at 1080p; the Tavern spell takes the last slot). Checked on a 4K
    screenshot of six minions and a spell (2026-12-17)."""
    left, top, w, h = rect
    scale = h / 1080
    return left + w / 2 + (138 * k - 69 * n + 69) * scale, top + 300 * scale


def hero_option(rect, i: int) -> tuple[float, float]:
    """(centre x, top y) of the i-th hero offered (HDT's hero guide areas: x 322.8 + 338.4 i,
    237.6 wide, from y 227 at 1920x1080)."""
    x0, _ = play_area(rect)
    scale = rect[3] / 1080
    return x0 + (322.8 - 240 + 118.8 + 338.4 * i) * scale, rect[1] + 227 * scale
