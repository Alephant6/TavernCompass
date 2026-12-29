//! What has grown this game, which the engine's observation leaves out: the numbers a player reads on the cards,
//! and those the game keeps for the player. Two cards of the same stats, one giving +1/+1 a turn and one +16/+16,
//! looked the same to the network, and so did a position with ten Undead bonuses and one without (2026-12-25).
//!
//! Only what the overlay can tell in a real game is here (side.rs `set_side`): a number the network learns from in the
//! arena and that is always 0 on a player's screen would teach it wrong.

use std::sync::LazyLock;

use hsbg_engine::Game;
use hsbg_engine::actions::{N_BOARD, N_CHOICE, N_HAND, N_POWERS, N_SHOP};
use hsbg_engine::cards::{CardId, db};
use hsbg_engine::engine::Ctx;
use hsbg_engine::obs::N_OPP;
use hsbg_engine::rng::Rng;
use hsbg_engine::script::{Shown, script};
use hsbg_engine::state::{Item, Minion, Pending};
use hsbg_engine::types::Races;

/// Numbers read of a card's text.
const N_NUMBERS: usize = 4;
/// Of a card: those numbers as they stand, how far each is from the printed one, the Attack and Health it gains at the
/// end of each turn by spells cast on it (Echoing Roar: up to +250/+186 in the network's own games, and it saw only
/// that one had been cast), what is left of a Mission whose text does not say, or the Gold until a held card can be
/// played, and how many keywords leave it at the start of the next turn (Attack and Health that do were in none of 64
/// real games). Of a Hero Power the three after the text's are its counter, how many cards or minions it remembers,
/// and the turns until it can be used.
pub const GROWN_F: usize = 2 * N_NUMBERS + 4;
const N_OWN: usize = N_BOARD + N_HAND + N_SHOP + N_CHOICE;
/// Trinkets, and Rewards, whose numbers are read.
const N_HELD: usize = 2;
/// Of `tally`: what it lists first, what lasts, the minions owed, the Tavern's bonus of each type, then this turn, the
/// last combat and the next turn.
const COUNTS: usize = 27 + crate::side::LASTING.len() + 1 + 2 * Races::COUNT + 7;
/// The player's: the Hero Powers' numbers, then `tally`, then the numbers of its trinkets and Rewards.
pub const TALLY_F: usize = N_POWERS * GROWN_F + COUNTS + 2 * N_HELD * 2 * N_NUMBERS;
/// Of each opponent: the health the last combat cost it, and the triples it has made.
pub const THEIRS_F: usize = 2;
/// Of each card on the board and in hand, if the turn ended now (`morrow`): the Attack and Health it gains before the fight, those it
/// has gained when the next turn has begun, by how much the numbers of its text change until then, and whether it is gone.
pub const MORROW_F: usize = 4 + N_NUMBERS + 1;
/// Then of the player: the stats of the board that fights, and the next turn's Gold, cards in hand and price of the next Tier.
pub const MORROW_P: usize = 4;
pub const MORROW: usize = (N_BOARD + N_HAND) * MORROW_F + MORROW_P;
/// Everything here: of each own card (board, hand, shop, choice), of the player, for each opponent how many turns
/// ago its board was seen, then `THEIRS_F`, then what the next turn brings.
pub const ALL_F: usize = N_OWN * GROWN_F + TALLY_F + N_OPP + N_OPP * THEIRS_F + MORROW;

/// Observations are kept as f16, which ends at 65504.
const MOST: f32 = 60000.0;

/// The printed numbers of every card whose numbers change.
static PRINTED: LazyLock<Vec<Vec<i32>>> = LazyLock::new(|| {
    db().iter().map(|d| if changes(d.cid) { d.nums.clone() } else { vec![] }).collect()
});

fn changes(c: CardId) -> bool {
    script(c).is_some_and(|s| s.shown.is_some())
}

fn read(c: &Ctx, x: Shown, out: &mut [f32]) {
    let Some(f) = script(x.card).and_then(|s| s.shown) else { return };
    let printed = &PRINTED[x.card.idx()];
    for (i, v) in f(c, &x).into_iter().take(N_NUMBERS).enumerate() {
        out[i] = (v as f32).clamp(-MOST, MOST);
        out[N_NUMBERS + i] = (v as f32 - printed.get(i).copied().unwrap_or(0) as f32).clamp(-MOST, MOST);
    }
}

/// What is on the minion and in no text: `GROWN_F`'s last four.
fn carried(c: &Ctx, m: &Minion, out: &mut [f32]) {
    for (i, a) in m.attached.iter().enumerate() {
        if crate::side::GAINS.iter().any(|(_, k)| *k == db().get(*a).id) {
            let d = m.attachment_data_at(i); // packed: content::gain_data
            out[0] = (out[0] + (d >> 16) as f32).min(MOST);
            out[1] = (out[1] + (d & 0xFFFF) as f32).min(MOST);
        }
    }
    if db().get(m.card).mission && !changes(m.card) {
        out[2] = (c.mission_goal_of(m.card) - m.mission_progress).max(0) as f32;
    }
    out[3] = m.temp_kw.0.count_ones() as f32;
}

fn on_minion(m: &Minion) -> Shown<'_> {
    Shown { side: 0, card: m.card, golden: m.golden, minion: Some(m), data: 0 }
}

fn on_card(card: CardId, data: i32) -> Shown<'static> {
    Shown { side: 0, card, golden: db().get(card).normal.is_some(), minion: None, data }
}

/// Seat `p`'s cards by their place among the network's tokens (board, hand, shop, choice).
fn own(g: &Game, p: usize) -> Vec<(usize, Shown<'_>)> {
    let pl = &g.players[p];
    let of = |x| match x {
        &Item::Spell { card, data } => on_card(card, data),
        Item::Minion(m) => on_minion(m),
    };
    let mut out: Vec<(usize, Shown)> = pl.board.iter().take(N_BOARD).map(on_minion).enumerate().collect();
    out.extend(pl.hand.iter().take(N_HAND).enumerate().map(|(i, h)| (N_BOARD + i, of(&h.item))));
    out.extend(pl.tavern().iter().take(N_SHOP).enumerate().map(|(i, s)| (N_BOARD + N_HAND + i, of(&s.item))));
    let at = N_BOARD + N_HAND + N_SHOP;
    match pl.pending.last() {
        Some(Pending::Discover { options, .. }) => out.extend(options.iter().take(N_CHOICE).enumerate().map(|(i, x)| (at + i, of(x)))),
        Some(Pending::Timewarp { options, .. }) => out.extend(options.iter().take(N_CHOICE).enumerate().map(|(i, x)| (at + i, of(&x.0)))),
        _ => {}
    }
    let carries = |m: &Minion| !m.attached.is_empty() || db().get(m.card).mission || m.temp_kw.0 != 0;
    out.retain(|(_, x)| changes(x.card) || x.minion.is_some_and(carries));
    out
}

/// What the game keeps for the player (side.rs `set_side` reads each from the log). Not the damage taken: the log
/// told it in a third of the positions where there was some (2026-12-25).
fn tally(g: &Game, p: usize) -> Vec<i32> {
    let (pl, st) = (&g.players[p], &g.players[p].stats);
    let stacks = |id: &str| pl.effects.iter().filter(|e| db().get(e.card).id == id).map(|e| e.stacks).sum::<i32>();
    let due = |id: &str| pl.scheduled.iter().filter(|s| db().get(s.script).id == id).count() as i32;
    let beasts = st.race_bonus.iter().filter(|x| x.0 & Races::BEAST.0 != 0).fold((0, 0), |s, x| (s.0 + x.1, s.1 + x.2));
    let mut v = vec![
        st.undead_atk, st.undead_hp, beasts.0, beasts.1, st.volumizer_atk, st.volumizer_hp,
        st.automatons_summoned, st.baller_bonus, st.growing_ooze_bonus,
        st.spells_cast, st.tavern_spells_cast, st.battlecries_triggered, st.deathrattles_triggered,
        st.elementals_played, st.golden_played, st.cards_discarded, st.magnetized,
        st.tavern_tier_atk, st.tavern_tier_hp, st.tavern_elemental_atk, st.tavern_elemental_hp, pl.tavern_turn_health,
        st.spell_discount_next, pl.next_battlecry_discount, pl.fodder_queue.first().copied().unwrap_or(0) as i32,
        st.refresh_atk,
        due(crate::side::NEXT_TURN[0]),
    ];
    v.extend(crate::side::LASTING.iter().map(|id| stacks(id)));
    v.push(pl.owed.len() as i32);
    for r in 0..Races::COUNT {
        let of = st.tavern_race.iter().filter(|x| x.0 >> r & 1 != 0).fold((0, 0), |s, x| (s.0 + x.1, s.1 + x.2));
        v.extend([of.0, of.1]);
    }
    v.extend([st.spells_cast_turn, st.tavern_spells_cast_turn, st.minions_played_turn, st.elementals_played_turn, st.last_damage, st.combat_cards,
              due(crate::side::NEXT_TURN[1])]);
    v
}

/// The numbers of a card's text as they stand.
fn numbers(g: &mut Game, p: usize, it: &Item) -> [f32; N_NUMBERS] {
    let mut out = [0.0; 2 * N_NUMBERS];
    if changes(it.card()) {
        g.with_recruit(p, |c| {
            read(c, match it {
                &Item::Spell { card, data } => on_card(card, data),
                Item::Minion(m) => on_minion(m),
            }, &mut out)
        });
    }
    std::array::from_fn(|i| out[i])
}

/// Fills `out` (`MORROW` numbers, zero) with what the next turn makes of seat `p`'s cards if this one ended now, losses in the fight left
/// out: a player reads on a Scout that it will offer a higher Tier, and knows the Gold to come. The engine plays it on a copy with luck of
/// its own, so that nothing of what the game is going to draw shows.
pub fn morrow(g: &Game, p: usize, out: &mut [f32]) {
    let mut now = g.clone();
    let mut next = g.clone();
    let Some(other) = (0..g.players.len()).find(|&q| q != p && g.players[q].alive) else { return };
    next.players[other].ended_turn = false; // or the round would be fought
    next.players[p].pending.clear();
    next.players[p].waiting.clear();
    next.rng = Rng::new(0x3077 ^ (g.turn as u64) << 8 ^ p as u64);
    if next.end_turn(p).is_err() || !next.players[p].alive || next.turn != g.turn {
        return;
    }
    let of = |g: &Game, eid: u32| {
        let pl = &g.players[p];
        let hand = pl.hand.iter().filter_map(|h| h.item.as_minion());
        pl.board.iter().chain(hand).find(|m| m.eid == eid).cloned()
    };
    let total = |g: &Game| g.players[p].board.iter().map(|m| (m.atk + m.hp) as f32).sum::<f32>();
    let fights = next.clone();
    next.skip_to_next_turn(p);
    let (cards, mine) = out.split_at_mut((N_BOARD + N_HAND) * MORROW_F);
    let pl = &g.players[p];
    let board = pl.board.iter().take(N_BOARD).enumerate().map(|(i, m)| (i, 0, Item::Minion(m.clone())));
    let hand = pl.hand.iter().take(N_HAND).enumerate().map(|(i, h)| (N_BOARD + i, h.hid, h.item.clone()));
    for (i, hid, it) in board.chain(hand) {
        let out = &mut cards[i * MORROW_F..(i + 1) * MORROW_F];
        let then = match &it {
            Item::Minion(m) => {
                if let Some(x) = of(&fights, m.eid) {
                    out[0] = ((x.atk - m.atk) as f32).clamp(-MOST, MOST);
                    out[1] = ((x.hp - m.hp) as f32).clamp(-MOST, MOST);
                }
                of(&next, m.eid).map(|x| {
                    out[2] = ((x.atk - m.atk) as f32).clamp(-MOST, MOST);
                    out[3] = ((x.hp - m.hp) as f32).clamp(-MOST, MOST);
                    Item::Minion(x)
                })
            }
            Item::Spell { .. } => next.players[p].hand.iter().find(|h| h.hid == hid).map(|h| h.item.clone()),
        };
        match then {
            None => out[MORROW_F - 1] = 1.0,
            Some(x) => {
                let (a, b) = (numbers(&mut now, p, &it), numbers(&mut next, p, &x));
                out[4..4 + N_NUMBERS].iter_mut().zip(a.iter().zip(b)).for_each(|(o, (a, b))| *o = (b - a).clamp(-MOST, MOST));
            }
        }
    }
    let then = &next.players[p];
    mine.copy_from_slice(&[total(&fights).min(MOST), then.gold as f32, then.hand.len() as f32, then.upgrade_cost as f32]);
}

/// Fills `out` (ALL_F numbers, zero) with what has grown for seat `p`.
pub fn observe(g: &Game, p: usize, out: &mut [f32]) {
    let (cards, rest) = out.split_at_mut(N_OWN * GROWN_F);
    let (mine, seen) = rest.split_at_mut(TALLY_F);
    let (powers, mine) = mine.split_at_mut(N_POWERS * GROWN_F);
    let (counts, numbers) = mine.split_at_mut(COUNTS);
    let (own, pl) = (own(g, p), &g.players[p]);
    let held = [&pl.trinkets, &pl.rewards].into_iter().enumerate().flat_map(|(k, v)| v.iter().take(N_HELD).enumerate().map(move |(i, &c)| (k * N_HELD + i, c)));
    let held: Vec<(usize, CardId)> = held.filter(|x| changes(x.1)).collect();
    for (h, out) in pl.powers.iter().take(N_POWERS).zip(powers.chunks_exact_mut(GROWN_F)) {
        let is = [h.counter + h.level, (h.memory.len() + h.values.len()) as i32, h.cooldown as i32];
        out[2 * N_NUMBERS..].iter_mut().zip(is).for_each(|(x, v)| *x = v as f32);
    }
    for (h, out) in pl.hand.iter().take(N_HAND).zip(cards.chunks_exact_mut(GROWN_F).skip(N_BOARD)) {
        out[2 * N_NUMBERS + 2] = h.held_gold as f32;
    }
    if !own.is_empty() || !held.is_empty() || pl.powers.iter().any(|h| changes(h.card)) {
        // The numbers are worked out as the game does it, on a copy.
        g.clone().with_recruit(p, |c| {
            for (i, x) in own {
                let (text, on) = cards[i * GROWN_F..(i + 1) * GROWN_F].split_at_mut(2 * N_NUMBERS);
                if let Some(m) = x.minion {
                    carried(c, m, on);
                }
                read(c, x, text);
            }
            for (i, h) in pl.powers.iter().take(N_POWERS).enumerate() {
                read(c, on_card(h.card, 0), &mut powers[i * GROWN_F..(i + 1) * GROWN_F]);
            }
            for (i, h) in held {
                read(c, on_card(h, 0), &mut numbers[i * 2 * N_NUMBERS..(i + 1) * 2 * N_NUMBERS]);
            }
        });
    }
    let v = tally(g, p);
    assert_eq!(v.len(), COUNTS);
    counts.iter_mut().zip(v).for_each(|(x, v)| *x = (v as f32).clamp(-MOST, MOST));
    // The opponents in the order of the engine's observation.
    let (seen, theirs) = seen.split_at_mut(N_OPP);
    let theirs = &mut theirs[..N_OPP * THEIRS_F];
    for (k, (x, y)) in seen.iter_mut().zip(theirs.chunks_exact_mut(THEIRS_F)).enumerate().take(g.players.len() - 1) {
        let q = (p + k + 1) % g.players.len();
        let (board, turn) = g.known_board(p, q);
        *x = if board.is_empty() { 0.0 } else { g.turn.saturating_sub(turn) as f32 };
        let st = &g.players[q].stats;
        y.copy_from_slice(&[(-st.last_damage).max(0) as f32, st.triples as f32]);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::side::{SideIn, blank_game, set_side};
    use serde_json::json;

    /// What the network sees of a side as the log gives it.
    fn seen(side: serde_json::Value) -> (Game, Vec<f32>) {
        let mut g = blank_game(&[], 1);
        g.players[0].shop.clear();
        g.players[0].pending.clear();
        let s: SideIn = serde_json::from_value(side).unwrap();
        set_side(&mut g, 0, &s, &mut vec![], &mut vec![]);
        let mut f = vec![0.0; ALL_F];
        observe(&g, 0, &mut f);
        (g, f)
    }

    #[test]
    fn what_a_card_gives_now_is_seen_and_how_far_it_grew() {
        // Timewarped Painter, +9/+9 a turn; printed, it gives +1/+1.
        let painter = |a: i32| json!({"tier": 5, "minions": [{"card": "BG34_Giant_319", "atk": 4, "hp": 9, "tier": 5, "data": [a, a, a - 1, 0]}]});
        let (grown, fresh) = (seen(painter(9)).1, seen(painter(1)).1);
        assert!(grown[..N_NUMBERS].contains(&9.0) && grown[N_NUMBERS..2 * N_NUMBERS].contains(&8.0), "{:?}", &grown[..GROWN_F]);
        assert!(fresh[..N_NUMBERS].contains(&1.0) && fresh[N_NUMBERS..GROWN_F].iter().all(|&x| x == 0.0), "{:?}", &fresh[..GROWN_F]);
        // It stands on the first token of the board, nowhere else.
        assert!(grown[GROWN_F..N_OWN * GROWN_F].iter().all(|&x| x == 0.0));
    }

    #[test]
    fn what_a_minion_gains_each_turn_is_seen() {
        let with = |ench: &str, a: i32, h: i32| seen(json!({"tier": 5, "minions": [{"card": "BG26_146", "atk": 4, "hp": 9, "tier": 5, "ench": [ench], "ench_data": [a], "ench_data2": [h]}]})).1;
        assert_eq!(with("BG28_814e", 250, 186)[2 * N_NUMBERS..GROWN_F], [250.0, 186.0, 0.0, 0.0]);
        assert_eq!(with("BG37_311e", 93, 50)[2 * N_NUMBERS..GROWN_F], [93.0, 50.0, 0.0, 0.0]);
        // Ambitious Cannoneer: End your turn with this at 6 Attack or higher.
        let left = |n: i32| seen(json!({"tier": 5, "minions": [{"card": "BG37_314", "atk": 4, "hp": 9, "tier": 4, "data": [n, 0, 0, 0]}]})).1[2 * N_NUMBERS + 2];
        assert_eq!((left(1), left(0)), (1.0, 0.0));
    }

    #[test]
    fn what_the_next_turn_brings_is_seen() {
        // Patient Scout: Discover a Tier 1 minion when sold; it offers a higher Tier each turn. A Tavern Coin stays in hand.
        let side = json!({"tier": 3, "minions": [{"card": "BG24_715", "atk": 1, "hp": 1, "tier": 2, "data": [2, 0, 0, 0]}, {"card": "BG26_146", "atk": 4, "hp": 9, "tier": 5, "ench": ["BG28_814e"], "ench_data": [5], "ench_data2": [3]}],
                          "hand": [{"card": "BG28_810", "atk": 0, "hp": 0}]});
        let (mut g, _) = seen(side);
        g.turn = 5;
        let mut f = vec![0.0; MORROW];
        morrow(&g, 0, &mut f);
        let card = |i: usize| f[i * MORROW_F..(i + 1) * MORROW_F].to_vec();
        assert_eq!(card(0), [0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0], "a Scout offers one Tier more");
        assert_eq!(card(1)[..4], [5.0, 4.0, 5.0, 4.0], "Echoing Roar comes before the fight and stays, and so does the Lullabot's own Health");
        assert_eq!((g.players[0].hand.len(), card(N_BOARD)), (1, vec![0.0; MORROW_F]), "a coin is still there");
        assert_eq!(f[MORROW - MORROW_P..][..3], [24.0, 8.0, 1.0], "the board that fights, the Gold of turn 6 and the hand");
    }

    #[test]
    fn a_turn_that_opens_with_a_choice_goes_on_behind_it() {
        // Malchezaar, no Refresh left, beside a trinket that Discovers at the start of the turn: two are left again, and the card is in hand.
        let (mut g, _) = seen(json!({"tier": 3, "minions": [{"card": "BG26_524", "atk": 5, "hp": 4, "tier": 4, "data": [0, 0, 0, 0]}], "extras": ["BG30_MagicItem_420"]}));
        g.turn = 8;
        let mut f = vec![0.0; MORROW];
        morrow(&g, 0, &mut f);
        assert_eq!((f[4], f[MORROW - 2]), (2.0, 1.0));
    }

    #[test]
    fn what_leaves_with_the_turn_is_seen() {
        // Temple Keeper gave it Reborn and Taunt until next turn; the printed Taunt of the second one stays.
        let of = |card: &str| json!({"tier": 5, "minions": [{"card": card, "atk": 4, "hp": 9, "tier": 5, "ench": ["BG37_312e2", "BG37_312e3"], "kw": {"REBORN": 1, "TAUNT": 1}}]});
        assert_eq!(seen(of("BG26_146")).1[GROWN_F - 1], 2.0);
        assert_eq!(seen(of("BG37_326")).1[GROWN_F - 1], if db().get(db().id("BG37_326")).kw.has(hsbg_engine::types::Kw::TAUNT) { 1.0 } else { 2.0 });
    }

    #[test]
    fn the_numbers_of_trinkets_and_rewards_are_seen() {
        let with = |n: i32| seen(json!({"tier": 5, "extras": ["BG28_Reward_509"], "extra_data": {"BG28_Reward_509": [n]}})).1;
        let at = N_OWN * GROWN_F + N_POWERS * GROWN_F + COUNTS + N_HELD * 2 * N_NUMBERS;
        assert_ne!(with(3)[at..at + 2 * N_NUMBERS], with(1)[at..at + 2 * N_NUMBERS]);
    }

    #[test]
    fn what_the_game_keeps_for_the_player_is_seen() {
        let (g, none) = seen(json!({"tier": 5}));
        assert_eq!(tally(&g, 0).len(), COUNTS);
        assert!(none.iter().all(|&x| x == 0.0));
        let tags = ["UNDEAD_ATK", "BEAST_HP", "4468", "AUTOMATONS", "BALLERS", "3088", "3873", "TAVERN3_ATK", "ELEMENTAL_HP", "SPELL_OFF",
                    "BATTLECRY_OFF", "TURN_TAVERN", "REFRESH_ATK", "BG34_Treasure_900", "BG28_884", "DEMON_TAVERN_ATK",
                    "430", "5088", "NUM_MINIONS_PLAYED_THIS_TURN", "ELEMENTALS_TURN", "COMBAT_CARDS", "BG31_881"];
        let mut places = std::collections::HashSet::new();
        for t in tags {
            let (_, f) = seen(json!({"tier": 5, "player": {t: 10}}));
            let at: Vec<usize> = f.iter().enumerate().filter(|(_, x)| **x != 0.0).map(|(i, _)| i).collect();
            assert_eq!(at.len(), 1, "{t}");
            assert!((N_OWN * GROWN_F..N_OWN * GROWN_F + TALLY_F).contains(&at[0]) && places.insert(at[0]), "{t}");
        }
    }
}
