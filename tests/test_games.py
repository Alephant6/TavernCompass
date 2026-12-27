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
        self.assertIs(games.restated(today := {**old, "v": 18}), today)


if __name__ == "__main__":
    unittest.main()
