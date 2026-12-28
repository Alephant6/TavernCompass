"""Between games: waiting, the end of a game, the turn-by-turn review."""
from __future__ import annotations

from .. import cards
from ..events import BgGame, race_name
from ..i18n import english, t
from .base import Cell, Panel, place_style, place_text, record_text, result_text, watched


def waiting(problem: str | None = None, session=(), shown: str | None = None, notice=()) -> Panel:
    """Between games: the current session (store.Store.session), newest first; a click on a game
    spells out its final board (`shown`: that game's seed). `notice`: one-time hints."""
    rows = ([[Cell(problem, "bad")]] if problem else []) + [[Cell(n, "gold")] for n in notice]
    rows.append([Cell(t("等待对局"))])
    if session:
        rows += [[]] + session_rows(session, shown)
    return Panel("waiting", t("酒馆罗盘"), rows=rows)


SESSION_SHOWN = 8  # games of the session listed, newest first; the head line counts them all


def session_rows(games, shown: str | None) -> list:
    """The current session (store.Store.session, newest first): totals, then the newest games;
    a click on one spells out its final board (shown: that game's seed)."""
    places = [g["place"] for g in games]
    rows = [[Cell(t("本次 {n} 局  均 {avg} 名", n=len(games), avg=f"{sum(places) / len(places):.1f}"), "dim")]]
    for g in games[:SESSION_SHOWN]:
        act = f"game:{g['seed']}"
        comp = race_name(g["comp"]) if g["comp"] else ""
        rows.append([Cell(g["hero"] or "?", "", act), Cell(place_text(g["place"]), place_style(g["place"]), act),
                     Cell(comp, "dim", act)])
        if g["seed"] == shown:
            rows += [[Cell(""), Cell(final_minion_text(m), "dim", act)] for m in g["board"]]
    if len(games) > SESSION_SHOWN:
        rows.append([Cell(t("还有 {n} 局", n=len(games) - SESSION_SHOWN), "dim")])
    return rows


def final_minion_text(m) -> str:
    """A final board entry [card id, attack, health] as "12/14 金拔线机"."""
    card, atk, hp = m
    return f"{atk}/{hp} {t('金') if card.endswith('_G') else ''}{cards.name_of(card) or card}"


def interrupted(game: BgGame) -> Panel:
    """The client stopped in the middle of a game (crash, quit, lost connection and restart)."""
    return Panel("waiting", t("对局中断"), rows=[
        [Cell(t("{hero}  第 {n} 回合中断", hero=game.hero_name or t("这局"), n=game.turn), "bad")],
        [Cell(t("重连后继续"), "dim")]])


REVIEW_NAME = {False: 4, True: 10}  # (English: True) characters of a hero's name in the review: it sits in the strip left of the leaderboard


def review(game: BgGame) -> Panel | None:
    """After a game: one row per turn, narrow enough for the strip left of the leaderboard (the
    totals of gold and rerolls are in the end panel). A fight against a dead seat's last board
    shows that hero's name dim, as the game greys its portrait."""
    if not game.turns:
        return None
    rows = []
    for r in game.turns.values():
        o = game.opponents.get(r.opponent)
        name = (cards.hero_known_as(o.hero_card) or o.hero_name if o else "") or "—"
        if len(name) > (most := REVIEW_NAME[english()]):
            name = name[:most - 1] + "…"
        ghost = o is not None and o.dead_turn is not None and o.dead_turn < r.turn
        rows.append([Cell(str(r.turn), "dim"), Cell(str(r.tier)), Cell(name, "dim" if ghost or not r.result else ""),
                     Cell(result_text(r), {"W": "good", "L": "bad"}.get(r.result, "dim")),
                     Cell("" if r.health is None else str(r.health), "dim")])
    return Panel("review", t("对局复盘"), header=[t("回合"), t("等级"), t("对手|column"), t("结果"), t("血")], rows=rows, compact=True)


def game_end(game: BgGame, session=(), shown: str | None = None) -> Panel:
    """`session`: store.Store.session(), listed under the result."""
    if game.completed:
        result = Cell(place_text(game.placement), place_style(game.placement, game.duos))
    elif game.spectated:
        result = Cell(t("离开观战"), "dim")
    else:
        result = Cell(t("对局中断"), "dim")
    rows = [[Cell(game.hero_name or game.hero_card, "bold"), result, Cell(t("{n} 回合", n=game.turn), "dim")]]
    if game.final_board:
        n = sum(1 for m in game.final_board if game.comp in m.races or "ALL" in m.races)
        comp = race_name(game.comp) + (f" {n}/{len(game.final_board)}" if game.comp != "MIXED" else "")
        rows.append([Cell(t("阵容"), "dim"), Cell(comp)])
    if game.results():
        recs = game.turns.values()
        rows.append([Cell(t("战斗"), "dim"), Cell(record_text(game))])
        unspent = sum(r.unspent for r in recs)
        rows.append([Cell(t("操作"), "dim"), Cell(t("刷新 {a}  冻结 {b}", a=sum(r.rerolls for r in recs), b=sum(r.freezes for r in recs))
                                                 + (t("  浪费铸币 {n}", n=unspent) if unspent else ""), "")])
    if session:
        rows += [[]] + session_rows(session, shown)
    return Panel("end", watched(t("对局结束"), game), rows=rows)
