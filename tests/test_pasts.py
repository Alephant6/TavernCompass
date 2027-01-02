"""ai/tcai/pasts.py: what it reads out of a game, and that its trees tell a fact that helps from one that does not."""
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ai"))
from taverncompass import trace  # noqa: E402
from tcai import pasts  # noqa: E402


class Pasts(unittest.TestCase):
    def test_a_real_game_is_read(self):
        (_, t), = trace.from_log(ROOT / "tests/fixtures/bg_last_leaves.Power.log.gz")
        rows, aims = pasts.rows(t)
        self.assertGreater(len(rows), 5)
        self.assertEqual({tuple(len(r[k]) for k in pasts.SETS) for r in rows}, {(26, 10, 28)})
        self.assertEqual(rows[0]["now"][0], 5)
        fight = next(c for c in t["combats"] if c["t"] == 5)
        self.assertEqual(aims[0], (pasts.stats(fight["sides"][1]["minions"]), fight["taken"], t["place"]))
        self.assertTrue(all(r["now"][22] == -1 or r["now"][22] >= 1 for r in rows))
        self.assertTrue(any(r["facts"][0] > 0 for r in rows))

    def test_what_helps_is_told_from_noise(self):
        rng, games = np.random.default_rng(2), []
        for _ in range(150):
            x = rng.normal(size=(8, 3))
            y = np.sign(x[:, 0]) + x[:, 2] * (x[:, 0] > 0) + rng.normal(size=8) * 0.1
            games.append(([{"now": [a], "facts": [b], "past": [c]} for a, b, c in x], [(v, v, v) for v in y]))
        now, facts, past = pasts.compare(games)[:3]
        self.assertLess(abs(facts["less"]), 0.05)
        self.assertGreater(past["less"], 0.3)
        self.assertGreater(past["less"], 5 * past["se"])


if __name__ == "__main__":
    unittest.main()
