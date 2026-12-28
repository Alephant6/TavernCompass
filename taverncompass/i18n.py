"""The two languages, Chinese and English. A text is written in Chinese where it is used, `t("第 {n} 回合", n=3)`,
and that text is the key of its English (english.py; tests/test_i18n.py finds what has none).

A program speaks one language, set before anything is read (`use`): its texts and the names of cards (cards.py), so
names compare within it whatever the game client speaks. A community node's names stay Chinese, the keys of its data;
what it says to a visitor is in theirs (`reader`).
"""
from __future__ import annotations

import os
import sys
from contextvars import ContextVar

ZH, EN = "zh", "en"
_language = ZH
reader: ContextVar[str | None] = ContextVar("reader", default=None)  # a request's own language, on a node


def use(language: str) -> None:
    global _language
    _language = EN if language == EN else ZH


def language() -> str:
    """The language card names are in."""
    return _language


def english() -> bool:
    """Whether the one who reads this reads English."""
    return (reader.get() or _language) == EN


def t(text: str, **values) -> str:
    """`text` in the reader's language, its {placeholders} filled. "对手|next": what follows the bar only tells
    apart two uses that English has two words for."""
    if english():
        from .english import TEXTS
        text = TEXTS.get(text, text)
    text = text.partition("|")[0]
    return text.format(**values) if values else text


def listed(names) -> str:
    return (", " if english() else "、").join(names)


def preferred(cfg: dict, game: str | None = None) -> str:
    """config.json's "language"; without one that of the game (`logwatch.game_locale`), whose names are on the screen beside
    ours; else that of the system (elsewhere Chinese: development)."""
    if cfg.get("language") in (ZH, EN):
        return cfg["language"]
    if game:
        return ZH if game.startswith("zh") else EN
    if sys.platform == "win32":
        import ctypes
        return ZH if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x04 else EN  # LANG_CHINESE
    if sys.platform == "darwin":
        from . import mac
        return ZH if mac.language().startswith("zh") else EN
    return EN if os.environ.get("TC_LANG") == EN else ZH
