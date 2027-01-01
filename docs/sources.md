# Projects we learn from, and data sources

Clone them shallowly into a temporary folder and read them there. They do not enter this repository, their code is not run, and code without a licence or under the GPL is not copied.

| Project | Licence | Used for |
| --- | --- | --- |
| Firestone (Zero-to-Heroes/firestone) | none | ideas only |
| `@firestone-hs/simulate-bgs-battle`; the official repositories of HDT and HSTracker | all rights reserved | ideas only |
| cinder-hs, bg-sim, tavern-ledger | GPL/AGPL | ideas only |
| hs-game-converter-csharp-port (turns the log into events for Firestone) | MIT | events in the log |
| jbzdarkid/Hearthstone-Deck-Tracker (v1.60.7), Archer222arc/HSTracker (v3.7.1), BubbleCal/HSTracker | MIT | HDT and HSTracker as they were before they changed their licence |
| kumatch/hsbg-kifu | MIT | fields of the log (`log-schema.md` in its `docs/`) |
| python-hearthstone, hslog | MIT | a second opinion on parsing the log |
| AutoTavern (MCG-NJU) | MIT | where the engine comes from (`engine/README.md`); how to train |
| Zero-to-Heroes/unity-spy-.net4.5 | MIT | reading memory |
| HearthSim/hsreplay-test-data | CC0 | replays of real games with every tag: the two Duos fixtures were made from it |

- **Reading memory**: `memory.OFF` is the set for Unity 6000.3 x64 in unity-spy's `MonoLibraryOffsets.cs`. When Hearthstone moves to another Unity, the places are found again by themselves (`docs/log-rules.md`, on memory). If that fails too (`reading game memory` in `error.log`), update from there; names and paths of fields are in `UnitySpy.HearthstoneLib`.
- **Card data** comes from HearthstoneJSON and hsdata (which does what: [patches.md](patches.md)) and is Blizzard's. Copies in the pool follow hearthstone.wiki.gg.
- **Statistics**: HSReplay's and Firestone's (static.zerotoheroes.com) need written permission, and 炉石盒子 (NetEase's companion app) has no interface. None are used.
