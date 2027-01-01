<div align="center">

<img src="node/web/static/favicon.svg" width="96" alt="">

# TavernCompass

**An open source overlay for Hearthstone Battlegrounds: lethal warnings, combat odds, opponents' boards, comp guides,<br>and a play advisor that learnt against real players' boards.**

[![Release](https://img.shields.io/github/v/release/lihan3238/TavernCompass?color=e8a33d)](https://github.com/lihan3238/TavernCompass/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/lihan3238/TavernCompass/total?color=e8a33d)](https://github.com/lihan3238/TavernCompass/releases)
[![License](https://img.shields.io/github/license/lihan3238/TavernCompass)](LICENSE)
[![Stars](https://img.shields.io/github/stars/lihan3238/TavernCompass?style=social)](https://github.com/lihan3238/TavernCompass/stargazers)

[中文](README.md) · [Download](https://github.com/lihan3238/TavernCompass/releases/latest) · [Community site](https://bg.lihan3238.com) · [Features](#features) · [Play advisor](#play-advisor-beta) · [Community](#community-no-central-server) · [Install](#install)

</div>

![The overlay on turn 9](docs/images/overlay-en.png)

<sub>A sketch, not a screenshot: the dark panels are the overlay, the coloured frames are parts of the game. The overlay only uses the empty strips beside the game and the top centre. Drawn by `tools/preview.py` from a test game.</sub>

## Why this one

- **English and Chinese.** Texts, card names, card pictures and our own guides, following the language of your game; the right-click menu switches.
- **Only what you can't see or work out in time.** Nothing the game already shows, such as turn, health or tier.
- **Any screen.** From 1080p to 4K, full screen or in a window, whatever the shape and the scaling: it keeps its size beside the game.
- **No spoilers.** Combat results change only after the fight has played out on screen.
- **Out of the way.** Shown only while Hearthstone is in front, and never takes the focus. Updates install between games and roll back by themselves if they fail.
- **Windows and Mac.** The Mac needs Apple silicon and macOS 12 or later.
- **Read-only.** It reads the game's own log and, on Windows, from memory, the lobby's five tribes, which the game shows anyway. It writes nothing into the game, injects nothing, and leaves the connection alone.
- **The data belongs to players.** Free, open source, no ads. Every overlay keeps its own copy of the guides and recent games, so nothing depends on one company's server.

## Features

During a game:

- **Lethal warnings.** Red when your next opponent's last board could kill you, green when you could kill them.
- **Combat odds.** 10,000 simulated fights with the two real boards: win, tie, loss and the range of damage.
- **Opponents' boards.** The next opponent's last board is always shown. Point at a portrait on the leaderboard for anyone else's.
- **Comp guides.** The list on the right is sorted for this lobby and your cards: green is recommended, white has all its cards here, yellow lacks some core cards, and red (under "All") cannot be built. Pick one and it shows the core cards you have and need, and marks them in the shop.
- **Refresh odds.** The chance that one refresh shows a core card you still need.
- **Hero choice.** Stats from real games, and which guides suit each hero.
- **Timewarp.** How well each option fits your board and your guide.
- **Card pictures.** Point at a card name in the overlay.

Between games: a summary, a turn-by-turn review and your results this session. `run-console.bat --stats` in the program's folder prints long-term stats.

## Play advisor (beta)

The advice comes from a neural network, not from a table:

- It learns by playing full games in a rules engine, against itself, its past versions and boards from players' real games. Only the final place counts.
- Before each piece of advice it tries the candidate moves a few steps ahead, using only what you can see.
- The boards, starts and exams it trains on come from players' real games, sent anonymously by overlays that share; only complete records are used.
- The rules are checked against the game: every step of 578 real games, over 110,000 actions, played again in the engine. 12 come out otherwise, and [`tools/enginecheck.py`](tools/enginecheck.py) says why for each.
- Each patch has its own version of the rules. The overlay tells from the shop which one your server runs.

It is still a beta. Training goes on and stronger networks will follow by automatic update (about 35 MB, fetched only when there is a new one); the right-click menu turns the advice off. It is not always right: tell us in the [issues](https://github.com/lihan3238/TavernCompass/issues) when a move looks wrong. Code and notes (in Chinese) are in [`ai/`](ai/README.md). The networks, those of the lines we left too, are on [Hugging Face](https://huggingface.co/TavernCompass). The [Top4Bench leaderboard](https://huggingface.co/spaces/TavernCompass/Top4Bench) shows how well each plays, and your own AI can enter it.

## Community: no central server

On [bg.lihan3238.com](https://bg.lihan3238.com) you can publish and improve comp guides, see how guides, heroes and cards do in real games, and download the overlay. The site is in both languages too.

Every community site keeps what it takes in as a signed log in which each page carries the fingerprint of the one before, so nobody can alter or hide anything when passing it on. Every site keeps a full copy, and every overlay checks what it gets and works out the stats itself. Anyone can run a site, and sites sync with each other.

**Your games are uploaded anonymously by default.** They count in the stats and guide ratings and help train the advisor. A record holds no nickname, account or exact time. Nothing in it links your games to each other.

Settings are in `%APPDATA%\TavernCompass\config.json`, on a Mac in `~/Library/Application Support/TavernCompass/config.json`:

| Setting | What it does |
| --- | --- |
| `"language": "en"` | `"en"` or `"zh"`; without it, the language of your game |
| `"share_enabled": false` | don't upload games |
| `"keep_logs": false` | don't keep anonymized game logs on this computer (up to 300 MB) |
| `"nodes": []` | connect to no community site; or list the addresses you want |
| `"auto_update": false` | don't update automatically |

`run-console.bat --share-preview` prints what would be sent.

Guides are plain text files in the `guides` folder beside `config.json`. The keys work in English (`Comp:`, `Tribes:`, `Core:`, `Support:`, `Early:`, `Trinkets:`, `Heroes:`, `Timing:`, `Tips:`), and so do card names. The site's "Publish a guide" page checks them as you type.

## Install

You need neither Python nor administrator rights.

### Windows

1. Get `TavernCompass-<version>.zip` (about 19 MB) from the [community site](https://bg.lihan3238.com) or [Releases](https://github.com/lihan3238/TavernCompass/releases). The small file with `-update` in its name is for automatic updates.
2. Unzip it somewhere you can write to, such as `D:\`, but not in `Program Files`.
3. Open the `TavernCompass` folder and double-click `酒馆罗盘.exe`. That is the program: "TavernCompass" in Chinese.

You only do this once. From then on the overlay opens and closes with Hearthstone. To stop that, turn off "Open and close with Hearthstone" in the right-click menu. Do that before you delete the folder, too.

The overlay needs the game's log and turns it on by itself. If Hearthstone was running at that moment, it asks you to restart the game once.

If something goes wrong, look at `%APPDATA%\TavernCompass\error.log`.

`酒馆罗盘.exe` is Python's own signed `pythonw.exe` under another name.

### Mac

For Apple silicon and macOS 12 or later. Tested on an M1 MacBook Air with macOS 27 and the Chinese client, full screen and in a window.

1. Get `TavernCompass-<version>-mac.zip` from the [community site](https://bg.lihan3238.com) ("For Mac") or [Releases](https://github.com/lihan3238/TavernCompass/releases). The one with `-mac-update` in its name is for automatic updates.
2. Unzip it, **move TavernCompass to the Applications folder**, and open it from there.
3. The first time, macOS says it cannot verify the app, because we have no paid Apple developer certificate. Click Done, then go to System Settings, Privacy & Security, scroll down to TavernCompass and click Open Anyway. You only do this once.

From then on it opens and closes with Hearthstone, as on Windows. It has no Dock icon; right-click the overlay for its menu. What differs:

- It never reads the game's memory. Tribes are told from the cards seen, so the first turns may miss some.
- Settings, guides and `error.log` are in `~/Library/Application Support/TavernCompass`.
- Updates replace the overlay but not the Python inside the app. If that ever has to change, you download the app again.
- To uninstall, turn off "Open and close with Hearthstone" in the menu, then move the app to the Trash.

If Hearthstone fails to start right after you installed Battle.net, or the overlay finds no log: the installer starts Battle.net with the wrong rights. Quit Battle.net and Hearthstone completely, then open Battle.net from Applications.

## Safety

This is about Windows only. The five tribes of a lobby are not in the log, so the overlay reads them from the game's memory, as HDT and Firestone do. It reads nothing else there. The Chinese client's terms forbid programs that read game data at all, and other regions have terms of their own. We know of no announced ban for using HDT or Firestone, but the risk is yours to judge. "Detect lobby tribes" in the right-click menu turns it off; tribes are then told from the cards seen.

## Known limits

- Developed and tested on the Chinese client. All regions run the same client build (Blizzard's version servers list the same one) and cards are read by id, so yours should work, but nobody has confirmed it yet. Reports are welcome.
- The simulation (win odds) leaves out anomalies. The network behind the play advice has not been trained on them either, nor on games where everyone gets trinkets or quests. None of these are in the game now; if they return, it needs to be trained again. Trinkets and quest rewards that single heroes bring (Marin the Manager, Sire Denathrius) count in the odds, and the network has been trained on them.
- Duos has no win odds or play advice, and no boards when you hover the leaderboard: two players of each team fight in turn, which the solo simulation cannot play. Opponents, their boards, places and the review all work.
- After a Unity upgrade of Hearthstone, what the overlay reads from memory moves. It looks for the new places by itself; if it cannot find them, `error.log` says so and tribes are told from the cards seen.

## Contributing

Guides, community sites, code and experiments on training the play AI are welcome; issues and pull requests in English are fine. When you report a problem, attach `error.log`, but never `Power.log`: it contains your BattleTag. The developer documentation is in Chinese; start with [CONTRIBUTING.md](CONTRIBUTING.md).

## License

- Code and [networks](https://huggingface.co/TavernCompass): [AGPL-3.0](LICENSE).
- Reading memory: method and offsets from [UnitySpy](https://github.com/Zero-to-Heroes/unity-spy-.net4.5), MIT.
- Combat engine (`engine/`): from [HSBRSIM](https://github.com/Gallo13th/HSBRSIM)'s fork of [AutoTavern](https://github.com/MCG-NJU/AutoTavern), MIT.
- Guides belong to their authors, under the license each states. Those shipped with the program are CC0.
- Card data and pictures: [HearthstoneJSON](https://hearthstonejson.com/), © Blizzard Entertainment.

Not affiliated with Blizzard Entertainment or NetEase.
