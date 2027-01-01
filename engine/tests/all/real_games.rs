//! What real games showed and the cards' texts do not say (`tools/enginecheck.py`).

use crate::common::*;

use hsbg_engine::state::ShopSlot;

const SMUGGLER: &str = "BG34_Giant_064"; // Whenever a friendly minion gains Attack, give it +3 Health
const HOOKTAIL: &str = "BG27_005"; // Whenever you cast a Tavern spell, give your minions +1 Attack
const TREE: &str = "BG25_011"; // 1/4, no text that matters here

fn shop(g: &mut Game, ids: &[&str]) {
    let slots = ids.iter().map(|id| {
        let eid = g.alloc_eid();
        let item = g.with_recruit(0, |c| c.new_item(0, cid(id)));
        ShopSlot::new(eid, item)
    });
    let slots = slots.collect();
    g.players[0].shop = slots;
}

#[test]
fn what_is_eaten_in_the_tavern_leaves_a_gap_unless_a_card_keeps_it_full() {
    // Corrupted Cupcakes: a Demon eats 3. Timewarped New Recruit keeps 7 cards there, a Timewarped Dryland Elemental
    // the Tavern's spell and one more.
    for (effect, board, left) in [(None, "BGS_115", 3), (Some("BG34_Treasure_917"), "BGS_115", 7), (None, "BG34_Giant_066", 5)] {
        let mut g = game(601);
        set_board(&mut g, 0, &["BG21_004", board]);
        if let Some(e) = effect {
            g.with_recruit(0, |c| c.add_player_effect(0, cid(e), 1));
        }
        shop(&mut g, &[TREE; 6]);
        give(&mut g, 0, "BG28_607");
        cast_on(&mut g, 0, 0);
        let shop = &g.players[0].shop;
        assert_eq!(shop.len(), left, "{effect:?} {board}");
        assert_eq!(shop.iter().filter(|s| matches!(s.item, hsbg_engine::state::Item::Minion(_))).count(), if left == 7 { 6 } else { 3 }, "{effect:?} {board}");
    }
}

#[test]
fn a_smuggler_answers_a_doubling_on_its_own() {
    // Timewarped Rat in a Cage: +2/+2, then doubled; both answers after it.
    let mut g = game(602);
    set_board(&mut g, 0, &[TREE, SMUGGLER]);
    let was = stats(&g, 0)[0];
    give(&mut g, 0, "BG34_Treasure_905");
    cast_on(&mut g, 0, 0);
    assert_eq!(stats(&g, 0)[0], (2 * (was.0 + 2), 2 * (was.1 + 2) + 6));
}

#[test]
fn what_was_given_acts_before_any_minions_own_text_at_the_turns_end() {
    // The Roar's gain on the second minion comes before the Prismscale's spells to its left: it shares the answer to the
    // first Hooktail's Attack, and the minion gets no answer more than the one beside it.
    let mut g = game(603);
    set_board(&mut g, 0, &["BG34_PreMadeChamp_022", TREE, TREE, SMUGGLER, HOOKTAIL]);
    give(&mut g, 0, "BG28_814");
    cast_on(&mut g, 0, 1);
    let was = stats(&g, 0);
    g.end_turn(0).unwrap();
    let now = &g.players[0].last_board;
    let got = |i: usize| (now[i].atk - was[i].0, now[i].hp - was[i].1);
    assert_eq!(got(1), (got(2).0 + 3, got(2).1 + 3));
}

#[test]
fn a_repeated_cast_stops_when_its_target_is_gone_and_a_sold_minions_bonus_still_counts() {
    // Invoke the Devourer on a Dryland Elemental ("your Tavern spells give an extra +2/+2") beside Balinda.
    let mut g = game(604);
    set_board(&mut g, 0, &["BG35_883", "BG34_Giant_066"]);
    let was = stats(&g, 0);
    give(&mut g, 0, "EBG_Spell_032");
    cast_on(&mut g, 0, 1);
    assert_eq!(stats(&g, 0), [(was[0].0 + was[1].0 + 2, was[0].1 + was[1].1 + 2)]);
}

#[test]
fn devour_gives_the_stats_after_the_choice_its_sale_opened() {
    // Patient Scout: when you sell this, Discover.
    let mut g = game(605);
    set_board(&mut g, 0, &[TREE, "BG24_715"]);
    g.set_hero_power(0, 0, cid("BG20_HERO_301p"));
    g.players[0].gold = 10;
    let was = stats(&g, 0);
    let target = g.players[0].board[1].eid;
    g.apply(0, Action::HeroPower(0)).unwrap();
    choose_eid(&mut g, 0, target);
    assert_eq!(stats(&g, 0), [was[0]]);
    g.apply(0, Action::Choose(0)).unwrap();
    assert_eq!(stats(&g, 0), [(was[0].0 + was[1].0, was[0].1 + was[1].1)]);
}

#[test]
fn one_made_golden_at_the_turns_end_does_not_act() {
    let mut g = game(606);
    set_board(&mut g, 0, &["BG34_Giant_319"]); // At the end of your turn, give your minions +1/+1
    g.with_recruit(0, |c| {
        let snapshot = c.board_hook_snapshot(0, |s| s.end_of_turn);
        (c.boards[0][0].card, c.boards[0][0].golden) = (cid("BG34_Giant_319_G"), true);
        let was = (c.boards[0][0].atk, c.boards[0][0].hp);
        c.run_board_hook_on(0, snapshot, |s| s.end_of_turn, 1, "end of turn");
        assert_eq!((c.boards[0][0].atk, c.boards[0][0].hp), was);
    });
}

#[test]
fn rounds_of_gems_go_by_the_board_then_by_arrival() {
    let mut g = game(607);
    set_board(&mut g, 0, &[TREE, TREE]);
    g.players[0].came.clear();
    give(&mut g, 0, "BGS_115");
    g.apply(0, Action::Play { hand: 0, pos: 0 }).unwrap();
    let of = |g: &Game, i: usize| g.players[0].board[i].eid;
    let order = [of(&g, 1), of(&g, 2), of(&g, 0)];
    assert_eq!(g.with_recruit(0, |c| c.by_arrival(0, |_| true)), order);
}

/// A Prototype Builder summons an Astral Automaton itself once there is space: one that died before there was
/// has not, and one that is Reborn does it anew.
#[test]
fn a_prototype_builder_summons_as_long_as_it_lives() {
    use hsbg_engine::types::Kw;
    // (the board, whether it is Reborn, the Automatons: one with the Prototype's Reborn comes back as one more)
    for (others, reborn, n) in [(0, false, 1), (0, true, 3), (6, false, 0), (6, true, 0)] {
        let mut g = game(602);
        set_board(&mut g, 0, &["BG37_018"]);
        let mut tree = minion(&mut g, 0, TREE);
        (tree.atk, tree.hp, tree.max_hp) = (0, 9000, 9000);
        for _ in 0..others {
            tree.eid = g.alloc_eid();
            g.players[0].board.push(tree.clone());
        }
        set_board(&mut g, 1, &[TREE; 7]);
        for m in g.players[1].board.iter_mut() {
            (m.atk, m.hp, m.max_hp) = (if others > 0 { 30 } else { 500 }, 9000, 9000);
        }
        g.players[0].board[0].kw.set(if reborn { Kw::REBORN } else { Kw::NONE });
        g.players[0].board[0].kw.set(Kw::TAUNT);
        fight(&mut g);
        assert_eq!(g.players[0].stats.automatons_summoned, n, "{others} beside it, reborn: {reborn}");
    }
}

/// A Divine Shield "until next turn" that ends is a lost one: a Hammer Hero answers.
#[test]
fn a_shield_that_ends_with_the_turn_is_lost() {
    use hsbg_engine::types::Kw;
    let mut g = game(603);
    g.start_turn();
    set_board(&mut g, 0, &["BG37_019", TREE]);
    let before = stats(&g, 0);
    g.players[0].board[1].kw.set(Kw::DIVINE_SHIELD);
    g.players[0].board[1].temp_kw = Kw::DIVINE_SHIELD;
    g.start_turn();
    assert!(!g.players[0].board[1].has(Kw::DIVINE_SHIELD));
    let after = stats(&g, 0);
    assert_eq!((after[0].0 - before[0].0, after[1].1 - before[1].1), (1, 1));
}

/// "Gain 2 Gold. Increases by 1 each turn": at the end of the turn, twice beside a Drakkari Enchanter.
#[test]
fn a_power_that_grows_each_turn_grows_twice_beside_a_drakkari_enchanter() {
    for (board, n) in [(TREE, 1), ("BG26_ICC_901", 2)] {
        let mut g = game(604);
        let hp = cid("TB_BaconShop_HP_076");
        g.set_hero_power(0, 0, hp);
        g.players[0].pending.clear();
        let had = g.players[0].power_of(hp).unwrap().counter;
        set_board(&mut g, 0, &[board]);
        g.apply(0, hsbg_engine::actions::Action::EndTurn).unwrap();
        assert_eq!(g.players[0].power_of(hp).unwrap().counter, had + n, "{board}");
    }
}

/// A Timewarped Replicator discards 2 cards or none: what cannot be discarded keeps it from them.
#[test]
fn a_replicator_short_of_cards_to_discard_keeps_them() {
    // (the hand, what is left of it, the Replicators that came)
    let hands: [(&[&str], usize, usize); 4] = [(&[TREE], 1, 0), (&[TREE, TREE], 0, 1), (&[TREE, TREE, TREE], 1, 1), (&[TREE, "BG36_520t"], 2, 0)];
    for (hand, left, n) in hands {
        let mut g = game(605);
        set_board(&mut g, 0, &["BG37_515"]);
        for card in hand {
            give(&mut g, 0, card);
        }
        let eid = g.players[0].board[0].eid;
        let mut c = combat_ctx(&mut g);
        c.damage(0, eid, 99);
        c.resolve_deaths();
        assert_eq!((c.g.players[0].hand.len(), c.boards[0].len()), (left, n), "{hand:?}");
    }
}

/// Three copies that came together as the turn ended stay three through the fight and make a Golden one as the
/// next turn starts; A. F. Kay finds two Triple Rewards in hand on turn 3.
#[test]
fn what_waits_for_the_turns_start() {
    let mut g = game(91);
    g.cfg.triple_copies = 3;
    set_board(&mut g, 0, &[]);
    g.ending_turn = true;
    for _ in 0..3 {
        give(&mut g, 0, "BGS_115");
    }
    g.ending_turn = false;
    g.players[0].ended_turn = true;
    assert_eq!(g.players[0].hand.len(), 3);
    g.start_turn();
    assert_eq!(g.players[0].hand.len(), 1);
    assert!(db().get(g.players[0].hand[0].item.card()).is_golden());

    let mut g = game(92);
    g.set_hero_power(0, 0, cid("TB_BaconShop_HP_044"));
    g.turn = 2;
    g.start_turn();
    assert!(g.players[0].pending.is_empty());
    let hand: Vec<_> = g.players[0].hand.iter().map(|h| &h.item).collect();
    assert!(matches!(hand[..], [Item::Spell { data: 3, .. }, Item::Spell { data: 4, .. }]));
}

/// Illidan's Wingmen strike twice with Windfury, and then the other side attacks first, though it has fewer.
#[test]
fn wingmen() {
    let mut g = game(93);
    g.cfg.record_log = true;
    g.set_hero_power(0, 0, cid("TB_BaconShop_HP_069"));
    set_board(&mut g, 0, &["BG36_345", "BG36_345", "BG36_345"]);
    for m in g.players[0].board.iter_mut() {
        m.set_stats(5, 100);
    }
    g.players[0].board[0].kw = Kw::WINDFURY;
    set_board(&mut g, 1, &["BG36_345"]);
    g.players[1].board[0].set_stats(1, 1000);
    g.simulate_combat(0, Some(1), None);
    let who: Vec<bool> = g.log.iter().filter(|x| x.contains(" attacks ")).map(|x| x.contains("p0's")).take(4).collect();
    assert_eq!(who, [true, true, true, false], "{:?}", g.log);
}

/// A ghost fights with the trinkets and the Blood Gems its player had, and without the Hero Power; what it gains for
/// good stays on its warband.
#[test]
fn a_ghost_keeps_all_but_its_hero_power() {
    let mut g = game(94);
    g.cfg.record_log = true;
    set_board(&mut g, 0, &["BG36_345"]);
    g.players[0].board[0].set_stats(1, 30);
    set_board(&mut g, 7, &["BG36_345", "BG36_345"]);
    g.players[7].last_board = g.players[7].board.clone();
    g.set_hero_power(7, 0, cid("TB_BaconShop_HP_069")); // Wingmen
    g.players[7].trinkets.push(cid("BG30_MagicItem_962")); // doubles the two with the lowest Attack
    g.players[7].alive = false;
    g.eliminated = vec![7];
    g.ghost_player = Some(7);
    let ghost = (g.players[7].last_board.clone(), 4);
    g.simulate_combat(0, None, Some(ghost));
    let log = g.log.join("\n");
    assert!(log.contains("Start of Combat: Training Certificate"), "{log}");
    assert!(!log.contains("Combat: Wingmen"), "{log}");
    assert_eq!(g.players[7].powers.len(), 1);
}

/// Drek'Thar's copy waits for space until every Start of Combat effect is done: a Flighty Scout in hand takes the one
/// free place.
#[test]
fn what_waits_for_space_comes_last() {
    let mut g = game(95);
    g.cfg.record_log = true;
    g.turn = 9;
    g.set_hero_power(0, 0, cid("BG22_HERO_002p"));
    set_board(&mut g, 0, &["BG36_345"; 6]);
    set_board(&mut g, 1, &["BG36_345"]);
    g.players[1].board[0].set_stats(1, 500);
    give(&mut g, 0, "BG32_330");
    g.simulate_combat(0, Some(1), None);
    let first = g.log.iter().find(|x| x.contains("p0 summons")).unwrap();
    assert!(first.contains("Flighty Scout"), "{first}");
}

/// The ids a player is offered, over many Discovers of the same card.
fn offered(g: &mut Game, from: impl Fn(&mut Game)) -> std::collections::HashSet<&'static str> {
    let mut all = std::collections::HashSet::new();
    for _ in 0..400 {
        from(g);
        if let Some(Pending::Discover { options, .. }) = g.players[0].pending.last() {
            all.extend(options.iter().map(|o| db().get(o.card()).id.as_str()));
        }
        g.players[0].pending.clear();
        g.players[0].hand.clear();
    }
    all
}

/// A spell to teach a minion is none of those the client marks as not to be taught.
#[test]
fn a_mycologist_offers_no_spell_that_cannot_be_taught() {
    let mut g = game(96);
    g.players[0].tier = 6;
    set_board(&mut g, 0, &["BG37_Giant_805"]);
    let all = offered(&mut g, |g| {
        g.players[0].gold = 10;
        g.players[0].board[0].activations = 0;
        g.activate(0, 0).unwrap();
    });
    assert!(all.len() > 20, "{all:?}");
    assert!(!all.contains("BG37_901") && !all.contains("BG34_888") && !all.contains("BG30_804"), "{all:?}");
}

/// Tomb Turning offers no Magnetic Undead and not the Ghoul that leaves it.
#[test]
fn a_tomb_holds_no_magnetic_minion_and_no_winterhold_ghoul() {
    let mut g = game_with(97, "UNDEAD");
    g.players[0].tier = 6;
    let all = offered(&mut g, |g| {
        give(g, 0, "BG34_888");
        play_last(g, 0);
    });
    assert!(all.contains("BG25_011") && !all.contains("BG34_694") && !all.contains("BG_DEEP_015"), "{all:?}");
}

/// A Reef Explorer finds no minion that is of a type on the board too, but those of all types.
#[test]
fn an_explorer_wants_no_type_that_is_there() {
    let mut g = game(98);
    g.players[0].tier = 6;
    set_board(&mut g, 0, &["BGS_021", "BG25_011"]); // a Beast and an Undead
    let all = offered(&mut g, |g| {
        g.players[0].board.truncate(2);
        give(g, 0, "BG23_016");
        play_last(g, 0);
    });
    assert!(all.len() > 20, "{all:?}");
    let own = Races::BEAST.union(Races::UNDEAD);
    let (any, one): (Vec<Races>, Vec<Races>) = all.iter().map(|x| db().get(cid(x)).races).partition(|r| *r == Races::ALL);
    assert!(!any.is_empty() && one.iter().all(|r| !r.intersects(own)), "{all:?}");
}

/// The Battlecruiser's Upgrades: what the ship carries of those bought once does not come again, and Missile Pod waits
/// for a Yamato Cannon.
#[test]
fn a_ship_is_offered_what_it_lacks() {
    let mut g = game(99);
    g.players[0].tier = 6;
    set_board(&mut g, 0, &["BG31_HERO_801pt"]);
    g.players[0].board[0].attached.push(cid("BG31_HERO_801ptj"));
    let ups = |g: &mut Game| -> std::collections::HashSet<&'static str> {
        g.with_recruit(0, |c| (0..300).filter_map(|_| hsbg_engine::content::starcraft::random_upgrade(c, 0)).map(|x| db().get(x).id.as_str()).collect())
    };
    let first = ups(&mut g);
    assert!(first.contains("BG31_HERO_801pth2") && !first.contains("BG31_HERO_801ptj") && !first.contains("BG31_HERO_801pti"), "{first:?}");
    g.players[0].board[0].attached.push(cid("BG31_HERO_801ptc6"));
    assert!(ups(&mut g).contains("BG31_HERO_801pti"));
}
