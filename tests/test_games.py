"""ai/tcai/games.py: recorded games as today's format writes them."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ai"))
from taverncompass import trace  # noqa: E402
from tcai import games  # noqa: E402


class RestatedTest(unittest.TestCase):
    def test_an_older_trace_as_todays_format_writes_it(self):
        me = {"player": {"3088": 2}}
        old = {"v": 10, "decisions": [{"s": {"turn": 3, "power_games": 1, "fodder": 0, "me": me}, "a": {"k": "refresh"}},
                                      {"s": {"fodder": 2}, "a": {"k": "end"}}, {"s": {"power_games": 2, "fodder": 0}, "a": {"k": "end"}}]}
        s, out = {}, []
        for d in games.restated(old)["decisions"]:
            s = trace.patch(s, d["s"])
            out.append(s)
        self.assertEqual(out, [{"turn": 3, "power_games": [1], "me": me},
                               {"turn": 3, "power_games": [1], "me": {"player": {"3088": 2, "FODDER": 2}}},
                               {"turn": 3, "power_games": [2], "me": me}])
        self.assertIs(games.restated(today := {**old, "v": 20}), today)

    def test_a_sold_minion_and_a_combats_attack_are_gone(self):
        """As of 20: a minion whose sale opened a Discover, and a Humming Bird's Attack at the Timewarp."""
        friend, bird = {"card": "BG22_404", "atk": 5, "hp": 6}, {"card": "BG26_805", "atk": 2, "hp": 4}
        hummed = {**bird, "atk": 3, "ench": ["BG26_805e", "BG28_897e"], "ench_data": [1, 0]}
        board = {"minions": [bird, friend]}
        old = {"v": 19, "decisions": [{"s": {"me": {"minions": [hummed, friend]}}, "a": {"k": "choose", "i": 0}},
                                      {"s": {"me": board}, "a": {"k": "sell", "i": 1}},
                                      {"s": {"me": board, "choice": {"by": {"k": "sell", "card": "BG22_404"}}}, "a": {"k": "choose", "i": 0}}]}
        got = trace.states({"tribes": [], "combats": [], **games.restated(old)})
        self.assertEqual([x["me"]["minions"] for x in got], [[{**bird, "ench": ["BG28_897e"]}, friend], [bird, friend], [bird]])


if __name__ == "__main__":
    unittest.main()
