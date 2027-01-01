//! What follows a choice waits for it, and what an action sets off comes when all of it is done: the order of
//! the client's own log (98 of 99 real games have such a case).

#[allow(unused_imports)]
use crate::common::*;

use hsbg_engine::script::{Me, script};
use hsbg_engine::state::{Item, Pending};

const TELESCOPE: &str = "BG28_521"; // Planar Telescope: Discover a minion of your most common type
const AMALGAM: &str = "BG37_Giant_911"; // Timewarped Amalgam of the Deep: Activate (1): Discover

fn hand(g: &Game) -> Vec<&str> {
    g.players[0].hand.iter().map(|h| db().get(h.item.card()).id.as_str()).collect()
}

#[test]
fn after_you_cast_and_after_you_play_wait_for_the_discover() {
    // Timewarped Terrorguard: after you cast a Tavern spell, 2 Fodders. Primitive Painter: after you play a card.
    let mut g = game(501);
    set_board(&mut g, 0, &["BG37_Giant_503", "BG33_893"]);
    let before = stats(&g, 0);
    give(&mut g, 0, TELESCOPE);
    play_last(&mut g, 0);
    assert!(matches!(g.players[0].pending.as_slice(), [Pending::Discover { .. }]));
    assert!(g.players[0].fodder_queue.is_empty());
    assert_eq!(stats(&g, 0), before);
    g.apply(0, Action::Choose(0)).unwrap();
    assert_eq!(g.players[0].fodder_queue, vec![2]);
    assert!(g.players[0].waiting.is_empty());
}

#[test]
fn after_you_spend_gold_comes_last() {
    // Sky Admiral Rogers, 1 Gold short of a Bounty: it comes after the Amalgam's Discover, and the count goes
    // on at once (the client logs [10, 1, 10, 0] meanwhile).
    let mut g = game(502);
    set_board(&mut g, 0, &["BG33_823", AMALGAM]);
    g.players[0].board[0].counter = 9;
    g.players[0].gold = 5;
    g.apply(0, Action::Activate(1)).unwrap();
    if let Some(Pending::Target { .. }) = g.players[0].pending.last() {
        g.apply(0, Action::Choose(0)).unwrap();
    }
    assert!(matches!(g.players[0].pending.as_slice(), [Pending::Discover { .. }]));
    assert_eq!((g.players[0].board[0].counter, g.players[0].spend_due.len(), g.players[0].hand.len()), (0, 1, 0));
    g.apply(0, Action::Choose(0)).unwrap();
    assert!(g.players[0].spend_due.is_empty());
    assert_eq!(g.players[0].hand.len(), 2);
    assert!(hsbg_engine::content::is_bounty(g.players[0].hand[1].item.card()), "{:?}", hand(&g));
}

#[test]
fn what_is_due_acts_after_the_triple_of_a_bought_minion() {
    // Two Rogers and a third bought with the last Gold that was missing: the two are one by then, and its
    // count starts anew.
    let mut g = game(503);
    g.cfg.triple_copies = 3;
    set_board(&mut g, 0, &["BG33_823", "BG33_823"]);
    for m in &mut g.players[0].board {
        m.counter = 7;
    }
    g.players[0].gold = 3;
    let third = g.with_recruit(0, |c| Item::Minion(c.new_minion(0, cid("BG33_823"))));
    let sid = g.alloc_eid();
    g.players[0].shop = vec![hsbg_engine::state::ShopSlot::new(sid, third)];
    g.apply(0, Action::Buy(0)).unwrap();
    assert_eq!(hand(&g), ["BG33_823_G"]);
    assert!(g.players[0].spend_due.is_empty());
}

#[test]
fn a_visit_to_the_timewarp_comes_before_the_turn() {
    let mut g = game(504);
    g.cfg.timewarp_enabled = true;
    let first = g.cfg.timewarp_turns[0];
    while g.turn < first {
        end_turn_all(&mut g);
    }
    assert!(matches!(g.players[0].pending.last(), Some(Pending::Timewarp { .. })));
    assert!(g.players[0].turn_due && g.players[0].tavern().is_empty());
    leave_timewarp(&mut g, 0);
    assert!(!g.players[0].turn_due && !g.players[0].tavern().is_empty());
    assert!(g.players[0].gold > 0);
}

#[test]
fn eternus_visits_the_timewarp_and_skips_the_first_turn() {
    // One visit, then a turn without Gold (six logged games).
    let mut g = game(509);
    g.set_hero_power(0, 0, cid("BG37_HERO_301p"));
    g.turn = 0;
    g.start_turn();
    assert!(matches!(g.players[0].pending.as_slice(), [Pending::Timewarp { major: true, .. }]));
    leave_timewarp(&mut g, 0);
    assert!(g.players[0].pending.is_empty() && !g.players[0].tavern().is_empty());
    assert_eq!((g.players[0].gold, g.players[0].skipping), (0, true));
}

#[test]
fn a_slinger_gilds_the_murloc_you_choose() {
    // Brann repeats the Battlecry: the chosen one is Golden already, no other is touched.
    let mut g = game(505);
    set_board(&mut g, 0, &["BG_LOE_077", "BG37_862", "BG37_022"]);
    give(&mut g, 0, "BG37_Giant_801");
    play_last(&mut g, 0);
    let Some(Pending::Target { options, .. }) = g.players[0].pending.last().cloned() else { panic!("a target") };
    assert_eq!(options.len(), 2);
    g.apply(0, Action::Choose(1)).unwrap();
    assert_eq!(g.players[0].board.iter().map(|m| m.golden).collect::<Vec<_>>(), [false, false, true, false]);
}

#[test]
fn a_traverser_gives_the_dragon_and_its_battlecry_on_a_full_board() {
    let mut stats_moved = false;
    for seed in 0..12 {
        let mut g = game(520 + seed);
        set_board(&mut g, 0, &["BG37_Giant_307", "BG37_012", "BG36_345", "BG36_345", "BG36_345", "BG36_345", "BG36_345"]);
        g.players[0].board.remove(1);
        let two = g.players[0].board[0].clone();
        g.players[0].board.insert(1, Minion { eid: 9001, ..two });
        let before = stats(&g, 0);
        g.with_recruit(0, |c| c.run_board_hook(0, |s| s.end_of_turn, 1, "end of turn"));
        // Beside what the Battlecries give.
        let drakes = hand(&g).iter().filter(|x| db().get(cid(x)).name.ends_with("Chromadrake")).count();
        assert!(drakes >= 2, "one for each Traverser: {:?}", hand(&g));
        assert_eq!(g.players[0].board.len(), 7);
        stats_moved |= stats(&g, 0) != before;
    }
    assert!(stats_moved, "a Bronze or Green Chromadrake among 24");
}

#[test]
fn a_wildcard_elemental_joins_the_pair_with_the_lowest_client_number() {
    let mut g = game(506);
    g.cfg.triple_copies = 3;
    set_board(&mut g, 0, &["BG37_886", "BG37_886", "BGS_121", "BGS_121"]);
    give(&mut g, 0, "BG26_175");
    let golden: Vec<_> = g.players[0].hand.iter().map(|h| db().normal_of(h.item.card())).collect();
    assert_eq!(golden, [cid("BGS_121")], "{:?}", hand(&g));
    assert_eq!(g.players[0].board.iter().map(|m| m.card).collect::<Vec<_>>(), [cid("BG37_886"); 2]);
}

#[test]
fn a_card_without_a_tier_gives_the_tour_group_nothing() {
    let mut g = game(507);
    set_board(&mut g, 0, &["BG37_Giant_902", "BG36_345"]);
    give(&mut g, 0, "BG20_GEM");
    let before = stats(&g, 0);
    cast_on(&mut g, 0, 0);
    assert_eq!(stats(&g, 0), vec![(before[0].0 + 1, before[0].1 + 1), before[1]]);
}

#[test]
fn a_winners_bread_gives_later_what_it_said_when_cast() {
    let mut g = game(508);
    set_board(&mut g, 0, &["BG36_345"]);
    (g.players[0].stats.spell_atk, g.players[0].stats.spell_hp) = (1, 3);
    give(&mut g, 0, "BG36_883");
    cast_on(&mut g, 0, 0);
    let due = &g.players[0].scheduled[0];
    assert_eq!((due.a, due.b, due.if_won), (5, 9, true));
}

#[test]
fn a_smuggler_answers_all_a_turns_end_gives_a_minion_once() {
    // Surfin' Sylvanas: +2 Attack to its neighbours, again for a Golden minion. Timewarped Whelp Smuggler: +3 Health.
    let mut g = game(511);
    set_board(&mut g, 0, &["BGS_115", "BG32_235", "BGS_115", "BG34_Giant_064", "TB_BaconUps_156"]);
    let was = stats(&g, 0);
    g.end_turn(0).unwrap();
    let now = &g.players[0].last_board;
    for (i, m) in now.iter().enumerate() {
        let gain = if i == 0 || i == 2 { (4, 3) } else { (0, 0) };
        assert_eq!((m.atk - was[i].0, m.hp - was[i].1), gain, "place {i}");
    }
}

#[test]
fn half_the_stats_are_rounded_up() {
    let mut g = game(512);
    set_board(&mut g, 0, &["BGS_115"]);
    let was = stats(&g, 0)[0];
    let mut m = minion(&mut g, 0, "BGS_115");
    m.set_stats(5, 9);
    let sid = g.alloc_eid();
    g.players[0].shop = vec![hsbg_engine::state::ShopSlot::new(sid, Item::Minion(m))];
    give(&mut g, 0, "BG35_911");
    cast_on(&mut g, 0, 0);
    assert_eq!(stats(&g, 0)[0], (was.0 + 3, was.1 + 5));
}

#[test]
fn oozes_discarded_together_are_one_behind_though_ghursha_hears_them() {
    // Timewarped K'thir discards the hand, +3/+3 for each; Mindbender Ghur'sha: +4/+4 for each to the others.
    // The Oozes give +2/+1, +2/+1 and +4/+2.
    let mut g = game(513);
    set_board(&mut g, 0, &["BG37_Giant_526", "BG36_097", "BGS_115"]);
    let was = stats(&g, 0)[2];
    for _ in 0..3 {
        give(&mut g, 0, "BG36_305");
    }
    g.apply(0, Action::Activate(0)).unwrap();
    assert!(g.players[0].hand.is_empty());
    assert_eq!(stats(&g, 0)[2], (was.0 + 8 + 3 * (3 + 4), was.1 + 4 + 3 * (3 + 4)));
}

#[test]
fn a_purchase_makes_its_triple_before_it_is_heard() {
    // Timewarped Behemoth gains the stats of the card bought, which is part of a Golden one by then.
    let mut g = game(514);
    g.cfg.triple_copies = 3;
    set_board(&mut g, 0, &["BG34_Giant_777", "BGS_115", "BGS_115"]);
    let was = stats(&g, 0)[0];
    let third = minion(&mut g, 0, "BGS_115");
    let own = (third.atk, third.hp);
    let sid = g.alloc_eid();
    g.players[0].shop = vec![hsbg_engine::state::ShopSlot::new(sid, Item::Minion(third))];
    g.players[0].gold = 3;
    g.apply(0, Action::Buy(0)).unwrap();
    assert_eq!(hand(&g), ["TB_BaconUps_156"]);
    assert_eq!(stats(&g, 0), [(was.0 + own.0, was.1 + own.1)]);
}

#[test]
fn the_other_card_of_a_pair_is_discarded_before_the_summon_is_heard() {
    // Ghur'sha has given for the discard by the time the played minion is there to be given to as well.
    let mut g = game(515);
    set_board(&mut g, 0, &["BG36_097"]);
    let a = give(&mut g, 0, "BGS_115");
    let b = give(&mut g, 0, "BGS_115");
    (g.players[0].hand[0].link, g.players[0].hand[1].link) = (b, a);
    play_last(&mut g, 0);
    assert!(g.players[0].hand.is_empty());
    let d = db().get(cid("BGS_115"));
    assert_eq!(stats(&g, 0)[1], (d.atk + 4, d.hp + 4));
}

#[test]
fn a_tavern_spell_counts_when_its_choice_is_made() {
    let mut g = game(516);
    set_board(&mut g, 0, &["BG37_Giant_503", "BG33_893"]);
    give(&mut g, 0, TELESCOPE);
    play_last(&mut g, 0);
    let st = &g.players[0].stats;
    assert_eq!((st.spells_cast, st.tavern_spells_cast), (1, 0));
    g.apply(0, Action::Choose(0)).unwrap();
    assert_eq!(g.players[0].stats.tavern_spells_cast, 1);
}

#[test]
fn an_ooze_past_a_card_that_does_nothing_is_one_behind_too() {
    // Shambling Horror discards the card aimed at, then the one left of it, then the one right of it. (2 of 2 real ones)
    let mut g = game(514);
    set_board(&mut g, 0, &["BG37_052"]);
    for card in ["BG25_011", "BG36_305", "BG36_305"] {
        give(&mut g, 0, card);
    }
    let was = stats(&g, 0)[0];
    g.apply(0, Action::Activate(0)).unwrap();
    let Some(Pending::Target { options, .. }) = g.players[0].pending.last() else { panic!("no target asked for") };
    let ooze = g.players[0].hand[1].hid;
    let i = options.iter().position(|e| *e == ooze).unwrap();
    g.apply(0, Action::Choose(i)).unwrap();
    assert!(g.players[0].hand.is_empty());
    assert_eq!(stats(&g, 0)[0], (was.0 + 4, was.1 + 2), "+2/+1 each, not +4/+2 from the second");
}

#[test]
fn a_lockbox_opens_as_the_turn_ends() {
    // What comes out is a card added to the hand: Peggy Sturdybone gives her +2/+2 before the fight.
    let mut g = game(515);
    set_board(&mut g, 0, &["BG25_032", "BG36_521"]);
    give(&mut g, 0, "BG36_520t");
    let Item::Spell { data, .. } = &mut g.players[0].hand[0].item else { panic!() };
    *data = 1;
    let was = stats(&g, 0)[1];
    g.end_turn(0).unwrap();
    let m = &g.players[0].last_board[1];
    assert_eq!((m.atk, m.hp), (was.0 + 2, was.1 + 2));
    assert!(g.players[0].hand[0].item.as_minion().is_some_and(|m| m.golden));
}

#[test]
fn a_hero_power_is_a_card_discovered() {
    // Unmasked Identity with Hooktusk; Power of the Storm's choice is no Discover.
    let mut g = game(516);
    set_board(&mut g, 0, &["BG36_344"]);
    let was = stats(&g, 0)[0];
    g.with_recruit(0, |c| drop(c.offer_hero_powers(0, 3, 0, &[])));
    g.apply(0, Action::Choose(0)).unwrap();
    assert_eq!(stats(&g, 0)[0], (was.0 + 2, was.1 + 2));
    g.with_recruit(0, |c| {
        c.storm_offer = true;
        c.offer_hero_powers(0, 2, 0, &[]);
        c.storm_offer = false;
    });
    g.apply(0, Action::Choose(0)).unwrap();
    assert_eq!(stats(&g, 0)[0], (was.0 + 2, was.1 + 2));
}

#[test]
fn a_smuggler_answers_the_second_roar_of_one_action() {
    // A Golden Reverb Whelp casts Echoing Roar twice: what the second adds to the first's counts as Attack gained.
    let mut g = game(517);
    set_board(&mut g, 0, &["BGS_115", "BG34_Giant_064"]);
    let was = stats(&g, 0);
    for _ in 0..2 {
        give(&mut g, 0, "BG28_814"); // each its own action
        cast_on(&mut g, 0, 0);
    }
    assert_eq!(stats(&g, 0), was);
    give(&mut g, 0, "BG31_300_G");
    g.apply(0, Action::Play { hand: 0, pos: 2 }).unwrap();
    g.apply(0, Action::Choose(0)).unwrap();
    assert_eq!(stats(&g, 0)[0], (was[0].0, was[0].1 + 3));
    assert_eq!(stats(&g, 0)[1], was[1]);
}

#[test]
fn after_you_sell_waits_for_the_discover() {
    // Patient Scout beside a Twisted Wrathguard: after you sell a minion, a Fodder to the next Refresh.
    let mut g = game(518);
    set_board(&mut g, 0, &["BG35_155", "BG24_715"]);
    let fodder = |g: &Game| g.players[0].fodder_queue.iter().map(|&n| n as i32).sum::<i32>();
    g.apply(0, Action::Sell(1)).unwrap();
    assert_eq!((g.players[0].pending.len(), fodder(&g)), (1, 0));
    g.apply(0, Action::Choose(0)).unwrap();
    assert_eq!(fodder(&g), 1);
}

#[test]
fn a_tavern_kept_full_waits_for_the_discover() {
    // Timewarped New Recruit: always 7 cards. The purchase that ends an Obsessive Artisan's Mission: Discover first.
    let mut g = game(519);
    set_board(&mut g, 0, &["BG37_001"]);
    g.with_recruit(0, |c| c.add_player_effect(0, cid("BG34_Treasure_917"), 1));
    g.players[0].gold = 40;
    let shop = |g: &Game| g.players[0].shop.len();
    for n in 1..=5 {
        assert_eq!(shop(&g), 7);
        g.apply(0, Action::Buy(0)).unwrap();
        assert_eq!((g.players[0].pending.len(), shop(&g)), if n < 5 { (0, 7) } else { (1, 6) });
    }
    g.apply(0, Action::Choose(0)).unwrap();
    assert_eq!(shop(&g), 7);
}

#[test]
fn the_last_health_is_paid_only_where_the_damage_is_undone() {
    // Desperate Dig, 3 Health with 3 left: refused, but not beside an Ashen Corruptor.
    for (board, left) in [("BGS_115", None), ("BG32_873", Some(3))] {
        let mut g = game(520);
        set_board(&mut g, 0, &[board]);
        (g.players[0].health, g.players[0].armor) = (3, 0);
        let sid = g.alloc_eid();
        g.players[0].shop = vec![hsbg_engine::state::ShopSlot::new(sid, Item::spell(cid("BG28_571")))];
        assert_eq!(g.apply(0, Action::Buy(0)).is_ok(), left.is_some());
        assert_eq!((g.players[0].health, g.players[0].alive), (left.unwrap_or(3), true));
    }
}

const SMUGGLER: &str = "BG34_Giant_064"; // Whenever a friendly minion gains Attack, give it +3 Health
const HOOKTAIL: &str = "BG27_005"; // Whenever you cast a Tavern spell, give your minions +1 Attack
const KALECGOS: &str = "BGS_041"; // After you trigger a Battlecry, give your Dragons +3/+3

#[test]
fn a_smuggler_answers_a_spells_hooktails_one_by_one() {
    // Strike Oil gives nothing: each Hooktail is answered. Wave of Gold: what it gives first shares the answer of the
    // last Hooktail, unless both are new to the minion; what it gives Golden ones comes after.
    let mut g = game(521);
    set_board(&mut g, 0, &["BGS_115", SMUGGLER, HOOKTAIL, HOOKTAIL]);
    let was = stats(&g, 0)[0];
    give(&mut g, 0, "BG28_805");
    play_last(&mut g, 0);
    assert_eq!(stats(&g, 0)[0], (was.0 + 2, was.1 + 6));
    set_board(&mut g, 0, &["BGS_115", "TB_BaconUps_156", SMUGGLER, HOOKTAIL]);
    for new in [3, 0] {
        let was = stats(&g, 0);
        give(&mut g, 0, "BG34_990");
        play_last(&mut g, 0);
        let now = stats(&g, 0);
        assert_eq!(now[0], (was[0].0 + 1 + 3, was[0].1 + 3 + 3 + new));
        assert_eq!(now[1], (was[1].0 + 1 + 6, was[1].1 + 6 + 6 + new));
    }
}

#[test]
fn a_smuggler_answers_a_battlecry_and_what_follows_it_once() {
    // Electric Synthesizer: +1/+1 to the other Dragons. Twice while both are new to the minion.
    let mut g = game(522);
    set_board(&mut g, 0, &["BG33_924", SMUGGLER, KALECGOS]);
    for new in [3, 0] {
        let was = stats(&g, 0)[0];
        give(&mut g, 0, "BG26_963");
        play_last(&mut g, 0);
        assert_eq!(stats(&g, 0)[0], (was.0 + 4, was.1 + 4 + 3 + new));
    }
}

#[test]
fn after_a_battlecry_waits_for_its_own_discover() {
    // Reef Explorer with Brann: Kalecgos after each of the two Discovers. Primalfin Lookout: both after the last.
    let mut g = game(523);
    g.players[0].tier = 5;
    g.lobby_races = Races::ALL;
    g.universe = ["BG23_016", "BGS_020", "BG29_300", "BG25_011"].map(cid).to_vec().into();
    g.universe.to_vec().into_iter().for_each(|c| g.pool.put(c, 5));
    set_board(&mut g, 0, &["BG33_924", KALECGOS, "BG_LOE_077", "BG29_300"]);
    for (card, after) in [("BG23_016", [3, 6]), ("BGS_020", [0, 6])] {
        let was = stats(&g, 0)[0];
        give(&mut g, 0, card);
        play_last(&mut g, 0);
        for got in after {
            g.apply(0, Action::Choose(0)).expect(card);
            assert_eq!(stats(&g, 0)[0], (was.0 + got, was.1 + got), "{card}");
        }
        assert_eq!(g.players[0].pending.len(), 0);
    }
}

#[test]
fn a_scholars_copy_keeps_the_extra_of_its_card_and_is_your_spell_to_balinda() {
    let mut g = game(524);
    set_board(&mut g, 0, &["BG37_023", "BG35_883"]);
    let was = stats(&g, 0)[0];
    let hid = give(&mut g, 0, "BG28_897"); // +2/+2
    g.with_recruit(0, |c| c.boost_hand_spell(0, hid, 3, 3));
    g.end_turn(0).unwrap();
    let m = &g.players[0].last_board[0];
    assert_eq!((m.atk, m.hp), (was.0 + 10, was.1 + 10));
}

#[test]
fn a_magnets_keywords_are_gained() {
    // Desert Duelist: whenever a friendly minion gains a Bonus Keyword, +6/+6 to all. A Prosthetic Hand has Reborn.
    let mut g = game(525);
    set_board(&mut g, 0, &["BG26_146", "BG37_888"]);
    let was = stats(&g, 0);
    for (n, gain) in [(1, 6), (2, 6)] {
        give(&mut g, 0, "BG_DEEP_015");
        g.apply(0, Action::Magnetize { hand: 0, board: 0 }).unwrap();
        assert_eq!(stats(&g, 0), vec![(was[0].0 + 3 * n + gain, was[0].1 + n + gain), (was[1].0 + gain, was[1].1 + gain)]);
    }
}

#[test]
fn a_spell_aura_magnetized_as_the_turn_ends_counts_from_the_next_turn() {
    // Polarization attaches an Enchanted Sentinel (your Tavern spells give an extra +1/+1); then a Timewarped Sensei
    // casts Repair Jobs (+4/+8).
    let sentinel = cid("BG35_341");
    let mut g = (526..900)
        .map(|seed| {
            let mut g = game(seed);
            g.players[0].tier = 4;
            set_board(&mut g, 0, &["BG26_148", "BG34_Giant_209"]);
            g.players[0].board[0].attached.push(cid("BG36_MidGameEffect_000t65"));
            g.end_turn(0).unwrap();
            g
        })
        .find(|g| g.players[0].last_board[0].attached.contains(&sentinel))
        .unwrap();
    let (m, print) = (&g.players[0].last_board[0], db().get(cid("BG26_148")));
    assert_eq!((m.atk, m.hp), (print.atk + 3 + 4, print.hp + 5 + 8));
    assert_eq!(g.with_recruit(0, |c| c.spell_extra(0)), (1, 1));
}

#[test]
fn a_golden_engineer_triggers_again_what_the_first_time_improved() {
    // Nether Drake: +2/+1 to your Dragons, improved by as much: +2/+1, then +4/+2.
    let mut g = game(527);
    set_board(&mut g, 0, &["BG31_301_G", "BG24_003"]);
    let was = stats(&g, 0)[1];
    g.players[0].gold = 5;
    g.apply(0, Action::Activate(0)).unwrap();
    if let Some(Pending::Target { .. }) = g.players[0].pending.last() {
        g.apply(0, Action::Choose(0)).unwrap();
    }
    assert_eq!(stats(&g, 0)[1], (was.0 + 6, was.1 + 3));
}

#[test]
fn a_dead_sergeant_gives_what_it_had_grown_to() {
    let mut g = game(528);
    set_board(&mut g, 0, &["BG37_Giant_820", "BGS_115t"]);
    set_board(&mut g, 1, &["BG26_148"]);
    g.players[0].board[0].counter = 2;
    let mut c = combat_ctx(&mut g);
    let (e, other) = (c.boards[0][0].eid, c.boards[0][1].eid);
    let was = c.minion(other).unwrap().hp;
    c.destroy(e);
    c.resolve_deaths();
    assert_eq!(c.minion(other).unwrap().hp, was + 3 * 3);
}

#[test]
fn a_form_has_what_it_has_everywhere_on_top_of_the_stats_it_keeps() {
    // Robust Evolution of a 2/1, with 6 damage taken.
    let mut g = game(530);
    g.lobby_races = Races::ALL;
    let promoter = cid("BG37_007"); // +1/+2 for each damage your hero has taken this game
    g.universe = vec![promoter].into();
    g.pool.put(promoter, 5);
    g.players[0].stats.damage_taken_total = 6;
    set_board(&mut g, 0, &["BG25_010"]); // 2/1, Tier 3
    give(&mut g, 0, "BG30_804");
    cast_on(&mut g, 0, 0);
    let m = &g.players[0].board[0];
    assert_eq!((m.card, m.atk, m.hp), (promoter, 8, 13));
}

#[test]
fn the_relics_apprentice_comes_with_its_spell() {
    let mut g = game(531);
    g.players[0].tier = 3;
    let relic = cid("BG33_Reward_011");
    g.with_recruit(0, |c| {
        let me = Me { side: 0, eid: 0, card: relic, golden: false, opt: 0, pos: 0, data: 0 };
        script(relic).unwrap().start_of_turn.unwrap()(c, me);
    });
    assert!(g.players[0].hand.is_empty());
    let Some(Pending::Discover { options, .. }) = g.players[0].pending.last() else { panic!("a spell to teach") };
    let spell = options[0].card();
    g.apply(0, Action::Choose(0)).unwrap();
    let m = g.players[0].hand[0].item.as_minion().unwrap_or_else(|| panic!("{:?}", hand(&g)));
    assert_eq!((hand(&g), m.counter), (vec!["BG33_890t"], spell.0 as i32 + 1));
}

#[test]
fn a_locked_chest_beside_a_discarded_card_goes_too() {
    // Umbral: discard a card and its neighbors, 1 Gold for each.
    let mut g = game(532);
    set_board(&mut g, 0, &["BG37_052"]);
    let card = give(&mut g, 0, "BG28_897");
    give(&mut g, 0, "BG36_520t");
    give(&mut g, 0, "BG28_897");
    let gold = g.players[0].gold;
    let (eid, card_id) = (g.players[0].board[0].eid, cid("BG37_052"));
    g.with_recruit(0, |c| {
        let me = Me { side: 0, eid, card: card_id, golden: false, opt: 0, pos: 0, data: 0 };
        script(card_id).unwrap().activate.unwrap().1(c, me, card);
    });
    assert_eq!((g.players[0].hand.len(), g.players[0].gold), (1, gold + 2));
}
