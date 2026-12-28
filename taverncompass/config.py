"""Where the overlay keeps its files (%APPDATA%\\TavernCompass, on macOS ~/Library/Application Support/TavernCompass)
and its settings (config.json)."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from .i18n import t

APP_DIR = Path(os.environ.get("APPDATA") or Path.home() / ("Library/Application Support" if sys.platform == "darwin" else ".config")) \
    / "TavernCompass"  # TavernCompass.pyw's data_dir is the same
COMMUNITY_STATS = "community_stats.json"  # written by the community sync (share.Sync)
COMP_RATINGS = "comp_ratings.json"  # comp id -> its rating learned from games (share.Sync.write_ratings)
LOGS_DIR = "logs"  # finished games' anonymized logs (gamelog.Keeper), turned into traces (share.Sync)
DEFAULT_NODES = ["https://bg.lihan3238.com"]  # the project's public community node


def nodes(cfg: dict) -> list[str]:
    """The community nodes: config.json's list when it has one (an empty list: not connected),
    otherwise the public node."""
    return list(cfg.get("nodes", DEFAULT_NODES))


def load_config() -> dict:
    p = APP_DIR / "config.json"
    if not p.exists():
        return {}
    try:
        with open(p, encoding="utf-8-sig") as f:  # Notepad and PowerShell 5 write a BOM
            cfg = json.load(f)
        return cfg if isinstance(cfg, dict) else {}
    except (OSError, ValueError) as e:
        print(t("config.json 无法读取，使用默认设置：{error}", error=e), file=sys.stderr)
        return {}


def save_config(cfg: dict):
    with open(APP_DIR / "config.json", "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
