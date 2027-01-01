"""ai/tcai/lifelike.py: what it reads out of a trace and out of the arena's boards, and how the two are weighed."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ai"))
from taverncompass import trace  # noqa: E402
from tcai import lifelike  # noqa: E402

DEMON, BEAST, NONE = "BGS_004", "BG19_010", "BG23_318"


def mark(*seats):
    """A turn of the arena: each seat's (tier, board, stats, health and armor)."""
    return [(t, b, s, h) for t, b, s, h in seats]


class Lifelike(unittest.TestCase):
    def test_a_real_game_is_read(self):
        (_, t), = (x for x in trace.from_log(ROOT / "tests/fixtures/bg_last_leaves.Power.log.gz"))
        others, own = lifelike.of_trace(t)
        self.assertEqual(sorted(own.boards), list(range(1, 16)))
        self.assertEqual(len(others.seats[1]), 7)
        self.assertEqual(sum(h > 0 for _, h in others.seats[1].values()), 7)
        self.assertLess(sum(h > 0 for _, h in others.seats[15].values()), 3)
        got = lifelike.seen(others)
        self.assertLess(max(x for span in lifelike.SPANS for x, _ in got.get(("foreign", span), [(0, 0)])), 2)

    def test_the_arena_s_boards_are_of_the_turn_before_and_end_with_seat_0(self):
        marks = [mark((1, [], 0, 30), (2, [DEMON], 4, 30)), mark((2, [], 0, 5), (2, [DEMON], 8, 21)), mark((2, [], 0, 0), (3, [DEMON], 9, 21))]
        x = lifelike.of_arena(marks, ["DEMON"], [2, 3, 4])
        self.assertEqual(x.seats, {2: {1: (2, 30)}, 3: {1: (2, 21)}})
        self.assertEqual(x.boards, {1: {1: ([DEMON], 4)}, 2: {1: ([DEMON], 8)}})
        self.assertEqual(lifelike.seen(x)["hurt", (2, 4)], [(9.0, 0)])

    def test_foreign_are_those_whose_types_the_lobby_lacks(self):
        self.assertEqual(lifelike.foreign([DEMON, BEAST, BEAST, NONE], frozenset(["DEMON"])), 2)

    def test_kept_and_shrank(self):
        lobby = lifelike.Lobby(frozenset(), {}, {2: {1: ([DEMON, DEMON, BEAST, NONE], 20)}, 4: {1: ([DEMON, BEAST], 10)}})
        got = lifelike.seen(lobby)
        self.assertEqual(got["kept", (2, 4)], [(0.5, 2)])
        self.assertEqual(got["shrank", (2, 4)], [(1.0, 2)])

    def test_pairs_are_weighed_like_the_real_ones(self):
        key = ("kept", (11, 14))
        found = [{key: [(1.0, 1), (1.0, 1), (1.0, 1), (0.0, 3)]}]
        self.assertAlmostEqual(lifelike.mean(found, key)[0], 0.75)
        self.assertAlmostEqual(lifelike.mean(found, key, {1: 0.25, 3: 0.75})[0], 0.25)
        self.assertIsNone(lifelike.mean(found, key, {2: 1.0}))

    def test_a_report_says_how_far_the_arena_is_off(self):
        a = lifelike.Lobby(frozenset(["DEMON"]), {2: {1: (2, 30)}, 3: {1: (2, 20)}}, {2: {1: ([DEMON], 8)}})
        b = a._replace(seats={2: {1: (3, 30)}, 3: {1: (3, 30)}})
        rows = {r["measure"]: r for r in lifelike.report([a], [a], [b])}
        self.assertEqual(rows["tier"]["off"], 1.0)
        self.assertEqual(rows["hurt"]["off"], -10.0)
        self.assertEqual(rows["stats"]["real"], 3.0)


if __name__ == "__main__":
    unittest.main()
