# Remote development scripts

These scripts are for people who develop on Linux or WSL and play on another Windows computer. They deploy and check the overlay over SSH.

First enable OpenSSH Server on Windows (the remote login service that comes with Windows), give it an alias in `~/.ssh/config`, then set the environment variable:

```sh
export TC_HOST=我的游戏电脑   # ssh alias (the placeholder means "my gaming PC")
export TC_HOST=local          # or: you play on the very Windows that runs this WSL (no SSH)
```

| Script | What it does |
| --- | --- |
| `deploy.sh [--restart] [--now]` | Installs the program to `%USERPROFILE%\TavernCompass` over there: the whole package is first sent alongside (`.next`) and renamed into place once complete, so if the transfer breaks halfway the old one is still there. Refuses while a game is being played, unless `--now` is added. `bgsim.exe` and the network are sent only when changed. With `--restart` it restarts the overlay in the desktop session (using a scheduled task `TavernCompass`): the scheduled task starts the waiting process, which, if Hearthstone is open, immediately launches the overlay with the same arguments (`--trace`) and registers itself with those arguments to start at boot |
| `watch.sh` | Checks every 20 seconds and prints one line per change: game start, end (with HDT's place), growth of `error.log`, starts and stops of the overlay, the waiting process or the Hearthstone process (the overlay exits 20 seconds after Hearthstone closes and comes back when Hearthstone opens again) |
| `postgame.sh` | After a game, fetches the log, the HDT result and the overlay's trace, compares the place, hero and final board given by this program, hslog (HearthSim's log parsing library, used as a reference) and HDT, then evaluates simulation accuracy; each game's shop draws accumulate in `~/.local/share/taverncompass/pool-draws.jsonl`, and `tools/pooleval.py` checks the refresh odds against them |
| `ps.sh script.ps1` | Runs a PowerShell script over there |
| `local.sh` | Loaded by the scripts above when `TC_HOST=local`: no SSH, calls this machine's Windows programs directly |
| `playing.ps1`, `swap.ps1`, `restart.ps1`, `status.ps1`, `extract.py` | The parts that run on Windows: see whether a game is being played, swap in the new one, restart the overlay, one status line for `watch.sh`, fetch the compressed GameState lines of the newest `Power.log` |

The reference environment `postgame.sh` uses:

```sh
uv venv .venv-oracle && uv pip install --python .venv-oracle/bin/python hslog==1.20.0 hearthstone==9.24.0
```

**Checking whether a game was played right**: hslog reads the place from the same tag, so it is not independent; when HDT is not open there is no ground truth, and on elimination the leaderboard's 1–8 should not conflict. `tools/review.py` shows how many fights were held and whether any timed out, `tools/simeval.py` how accurate the simulation is, `tools/followed.py` the placement in games played by following the advice.

Restart the overlay only when no game is being played: a restart rereads the current log from the start and loses no data, but the screen flickers.
