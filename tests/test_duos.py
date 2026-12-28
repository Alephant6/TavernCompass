"""Duos, on two real games: HearthSim's replays battlegrounds_duos and battlegrounds_duos_trinkets
(github.com/HearthSim/hsreplay-test-data, CC0-1.0), turned back into log lines and anonymized. Patches 30.0 and 31.0.
"""
import unittest

from taverncompass import events as ev
from taverncompass.game import Tracker
from taverncompass.panels import between, ingame, lobby
from taverncompass.panels.base import place_style

from .helpers import DUOS_LOST, DUOS_WON, fixture_bytes, replay


def texts(panel):
    return [[c.text for c in row] for row in panel.rows]


class DuosTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.won, cls.lost = replay(path=DUOS_WON), replay(path=DUOS_LOST)

    def at_fight(self, game, turn):
        return next(e.at_start for e in game[1] if isinstance(e, ev.CombatStarted) and e.at_start.turn == turn)

    def test_the_place_is_the_teams(self):
        self.assertEqual((self.won[0].game.placement, self.lost[0].game.placement), (1, 4))
        self.assertEqual([place_style(p, duos=True) for p in (1, 2, 3, 4)], ["gold", "good", "bad", "bad"])

    def test_neither_we_nor_our_teammate_are_opponents(self):
        """While the teammate fights, the game makes its hero the player's."""
        for (t, _), us in ((self.won, {3, 4}), (self.lost, {2, 3})):
            self.assertEqual(set(t.game.opponents), set(range(1, 9)) - us)
            teams = {}
            for o in t.game.opponents.values():
                teams.setdefault(o.team, []).append((o.place, o.health))
            self.assertEqual([len(two) for two in teams.values()], [2, 2, 2])
            for one, other in teams.values():  # they share both
                self.assertEqual(one, other)

    def test_our_hero_stays_ours(self):
        g = self.won[0].game
        self.assertEqual((g.hero_card, g.tier, g.tier_turns), ("TB_BaconShop_HERO_56", 6, {2: 2, 3: 4, 4: 7, 5: 8, 6: 13}))
        self.assertEqual((len(g.final_board), g.comp), (7, "DRAGON"))

    def test_the_boards_of_both_opponents(self):
        """Each as it came into the fight, not what the first leg left of it."""
        g = self.at_fight(self.lost, 7)  # the state after fight 6 and before the second leg of 7
        self.assertEqual({s: (len(o.board), o.board_turn) for s, o in g.opponents.items() if s in (7, 8)}, {7: (6, 6), 8: (6, 6)})
        g = self.at_fight(self.won, 12)  # fight 11: a dead team, whose last boards fight; the other one comes first
        self.assertEqual({s: (len(o.board), o.board_turn) for s, o in g.opponents.items() if s in (5, 6)}, {5: (6, 11), 6: (6, 11)})
        self.assertEqual(g.turns[11].opponent, 5)

    def test_the_teams_health(self):
        """The game's tag of the damage taken counts some of it once for each hero of the team."""
        turns = self.lost[0].game.turns
        self.assertEqual([r.health for r in turns.values()], [55, 52, 52, 44, 37, 25, 18, 11, -4])
        self.assertEqual([r.taken for r in turns.values()], [0, 3, 0, 8, 7, 12, 7, 7, 15])
        self.assertEqual("".join(r.result for r in turns.values()), "WLTLLLLLL")

    def test_nothing_the_solo_rules_decide(self):
        """No input for the simulator, none for the advisor (they fight one board against one)."""
        self.assertEqual(self.won[0].game.combats, {})
        t = Tracker()
        lines = fixture_bytes(DUOS_LOST).decode("utf-8").splitlines(keepends=True)
        shop = next(i for i, line in enumerate(lines) if line.rstrip().endswith("tag=TURN value=9"))  # turn 5's shop
        t.feed_lines(lines[:shop + 1500])
        self.assertFalse(t.game.finished)
        self.assertTrue(t.game.shop)
        self.assertIsNone(t.recruit_snapshot())
        self.assertIsNone(ingame.banner(t.game))

    def test_panels(self):
        g = self.at_fight(self.won, 12)
        marked = [r[0] for r in texts(lobby.lobby(g)) if r[0].startswith("▶")]
        self.assertEqual(len(marked), 2)
        rows = [r for r in texts(ingame.left_block(g, in_fight=True)) if r and r[0] == "对手"]
        self.assertEqual(len(rows), 2)
        self.assertIn("第 1 名", " ".join(" ".join(r) for r in texts(between.game_end(self.won[0].game))))
        self.assertEqual(len(between.review(self.won[0].game).rows), 17)


if __name__ == "__main__":
    unittest.main()
