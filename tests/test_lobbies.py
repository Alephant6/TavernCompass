"""ai/tcai/lobbies.py: opponents who keep the cards of one real player's game."""
import json
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ai"))
with mock.patch.dict(sys.modules, tcarena=types.SimpleNamespace(layout=lambda: {"RULES": "r", "LIVE": "{}"})):  # the arena is built for training only
    from tcai import lobbies


def board(who, turn, cards, each, tier=1):
    return {"who": who, "turn": turn, "place": 1, "held": True, "side": {"tier": tier, "health": 20, "minions": [{"card": c, "atk": each, "hp": each} for c in cards]}}


def lines():
    """Two recorders, seen on turns 1 to 8, and thirty opponents a turn, seen once each, twice as strong as the recorders are."""
    own = [board(w, t, [f"{w}{k}" for k in range(3)], t + d) for w, d in (("A", 0), ("B", 2)) for t in range(1, 9)]
    met = [board(f"m{t}-{i}", t, ["X", "Y", "Z"], 2 * (t + i % 3), min(6, 1 + t // 2 + i % 2)) for t in range(1, 15) for i in range(30)]
    return "\n".join(map(json.dumps, own + met))


class Carried(unittest.TestCase):
    def setUp(self):
        self.of = {}
        for r in map(json.loads, lobbies.carried(lines(), n=6, upto=14).splitlines()):
            self.of.setdefault(r["who"], {})[r["turn"]] = r

    def test_who_is_followed(self):
        own, others = lobbies.players(lines())
        self.assertEqual(set(own), {"A", "B"})
        self.assertEqual(len(others), 14 * 30)
        self.assertEqual(sorted(self.of), ["A#0", "A#1", "A#2", "B#0", "B#1", "B#2"])

    def test_the_cards_stay_to_the_end_of_the_game_and_after_it(self):
        for who, turns in self.of.items():
            self.assertEqual(sorted(turns), list(range(1, 15)))
            self.assertEqual({tuple(m["card"] for m in r["side"]["minions"]) for r in turns.values()}, {tuple(f"{who[0]}{k}" for k in range(3))})
            self.assertTrue(all(r["side"]["health"] is None for r in turns.values()))

    def test_they_are_as_strong_as_the_opponents_met(self):
        self.assertEqual(lobbies.power(self.of["A#0"][2]), 2 * 2 * 3)  # the early boards are as they were
        for t in range(4, 15):
            weak, strong = (lobbies.power(self.of[w][t]) for w in ("A#0", "B#0"))
            self.assertTrue(12 * t <= weak <= strong <= 12 * (t + 2), (t, weak, strong))
            self.assertLess(weak, strong)

    def test_they_level_as_those_met_do_and_never_back(self):
        for turns in self.of.values():
            tiers = [turns[t]["side"]["tier"] for t in range(1, 15)]
            self.assertEqual(tiers, sorted(tiers))
            self.assertEqual(tiers[:3], [1, 1, 1])
            self.assertTrue(all(min(6, 1 + t // 2) <= tiers[t - 1] <= min(6, 2 + t // 2) for t in range(4, 15)), tiers)
        self.assertGreater(len({turns[8]["side"]["tier"] for turns in self.of.values()}), 1)

    def test_hard_ones_are_stronger(self):
        hard = {(r["who"], r["turn"]): r for r in map(json.loads, lobbies.carried(lines(), n=2, upto=14, hard=0.1).splitlines())}
        self.assertGreater(lobbies.power(hard["A#0", 9]), lobbies.power(self.of["A#0"][9]))


if __name__ == "__main__":
    unittest.main()
