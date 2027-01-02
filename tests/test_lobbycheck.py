import random
import sys
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent.parent / "tools")]
import lobbycheck as lc  # noqa: E402

TYPES = list("abcdefghij")


class LobbyCheck(unittest.TestCase):
    def test_even_types_pass_and_uneven_ones_are_named(self):
        rng = random.Random(3)
        even = [frozenset(rng.sample(TYPES, 5)) for _ in range(600)]
        self.assertGreater(lc.types(even)[0][0], 0.01)
        # "a" in seven lobbies of ten instead of five
        uneven = [frozenset(["a", *rng.sample(TYPES[1:], 4)]) if rng.random() < 0.4 else x for x in even]
        p, rows = lc.types(uneven)[0]
        self.assertLess(p, 0.01)
        self.assertEqual(rows[0][1], "a")
        self.assertGreater(rows[0][0], 3.5)

    def test_a_hero_counts_only_where_it_can_come(self):
        pool = [{"id": f"h{i}"} for i in range(19)] + [{"id": "x", "assoc": ["a"]}, {"id": "y", "banned_with": ["a"]}]
        rng, offers = random.Random(5), []
        for _ in range(500):
            lobby = frozenset(rng.sample(TYPES, 5))
            can = [h["id"] for h in pool if lc.fits(h, lobby)]
            self.assertEqual(("x" in can, "y" in can), ("a" in lobby, "a" not in lobby))
            offers.append((lobby, frozenset(rng.sample(can, 4))))
        p, rows, strange = lc.heroes(offers, pool, set())
        self.assertGreater(p, 0.01)
        self.assertFalse(strange)
        _, _, strange = lc.heroes([(frozenset("bcdef"), frozenset(["x", "h1"]))], pool, set())
        self.assertEqual(dict(strange), {"x": 1})


if __name__ == "__main__":
    unittest.main()
