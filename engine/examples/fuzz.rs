//! Fuzz run: random legal actions in every seat, state invariants checked after every action, pool
//! conservation whenever no choice is pending.
//! `cargo run --release --example fuzz -- [games per configuration] [first seed]`
use hsbg_engine::{Game, RulesConfig, invariants};

struct Tally {
    games: u64,
    actions: u64,
    finished: u64,
    problems: Vec<String>,
}

fn run(seed: u64, cfg: &RulesConfig, t: &mut Tally) {
    let mut g = Game::new(seed, cfg.clone());
    // Log length at the last moment the pool was balanced (the trace starts there).
    let mut balanced_at = 0;
    let (actions, wrong) = invariants::play_on(&mut g, seed ^ 0x5EED_F00D, 40_000, |g| {
        // (At the turn cap the ranked survivors keep their cards: no balance after the end.)
        if g.is_over() || g.players.iter().any(|pl| !pl.pending.is_empty()) {
            return None;
        }
        let species = invariants::pool_species_violations(g);
        if !species.is_empty() {
            g.log.iter().skip(balanced_at).for_each(|l| println!("   {l}"));
            return Some(species.join("; "));
        }
        balanced_at = g.log.len();
        None
    });
    t.actions += actions;
    t.games += 1;
    t.finished += g.is_over() as u64;
    let wrong = wrong.or((!g.is_over()).then(|| "not over after 40000 actions".into()));
    if let Some(what) = wrong.filter(|_| t.problems.len() < 40) {
        t.problems.push(format!("seed {seed} turn {}: {what}", g.turn));
    }
}

fn main() {
    let mut args = std::env::args().skip(1);
    let n: u64 = args.next().and_then(|s| s.parse().ok()).unwrap_or(200);
    let first: u64 = args.next().and_then(|s| s.parse().ok()).unwrap_or(0);
    // A third argument turns the event log on (to trace one failing seed).
    let trace = args.next().is_some();
    let mut failed = false;
    // (forced Aberrations, Timewarped Tavern system on)
    for (forced, timewarp) in [(false, false), (true, false), (false, true)] {
        let cfg = RulesConfig {
            lobby_types: if forced { vec!["ABERRATION".into()] } else { vec![] },
            timewarp_enabled: timewarp,
            record_log: trace,
            ..RulesConfig::default()
        };
        let mut t = Tally {
            games: 0,
            actions: 0,
            finished: 0,
            problems: vec![],
        };
        let start = std::time::Instant::now();
        let mut panics = 0;
        for seed in first..first + n {
            let r = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
                run(seed, &cfg, &mut t)
            }));
            if r.is_err() {
                panics += 1;
                eprintln!("forced={forced} timewarp={timewarp} seed {seed} panicked");
            }
        }
        println!(
            "aberration_forced={forced} timewarp={timewarp}: {} games, {} actions, {} finished, \
             {panics} panics, {} problems, {:.1}s",
            t.games,
            t.actions,
            t.finished,
            t.problems.len(),
            start.elapsed().as_secs_f64()
        );
        for p in &t.problems {
            println!("  {p}");
        }
        failed |= panics > 0 || !t.problems.is_empty();
    }
    if failed {
        std::process::exit(1);
    }
}
