"""python -m taverncompass --stats: your recorded results, printed as tables."""
from __future__ import annotations

from . import cards, ratings
from . import events as ev
from .i18n import listed, t
from .panels import ingame
from .store import Store


def print_guides(book) -> None:
    """The imported guides: how many, what the ratings say of them, and what in the files needs fixing
    (for who writes them: the overlay says nothing of this)."""
    if not book.comps and not book.errors:
        return
    print("\n" + t("攻略 {n} 篇", n=len(book.comps)))
    for c in book.comps:
        r = c.learned or {}
        if r.get("status") == "retired":
            print("  " + t("{comp}：已淘汰（{why}）", comp=c.name, why=ratings.text(r)))
        elif r.get("tier"):
            print("  " + t("{comp}：{tier}，{n} 局", comp=c.name, tier=r["tier"], n=r["games"])
                  + ("" if r.get("firm") else t("，初步")))
        if c.unmatched():
            print("  " + t("{comp}：认不出 {names}", comp=c.name, names=listed(c.unmatched())))
    for e in book.errors:
        print(f"  {e}")


def print_stats(store: Store) -> int:
    rows = store.per_hero()
    p = store.placements()
    if not p:
        print(t("还没有记录到完整对局。"))
        return 0
    print(t("共 {n} 局，平均排名 {avg}", n=len(p), avg=f"{sum(p) / len(p):.2f}"))
    columns = f"{t('场次'):>4}{t('均名'):>7}{t('前四'):>6}{t('吃鸡'):>6}"
    print(f"{t('英雄'):<12}{columns}")
    for hero, n, avg, top4, first in rows:
        print(f"{cards.called(hero, hero):<12}{n:>4}{avg:>7.2f}{top4 * 100:>5.0f}%{first * 100:>5.0f}%")
    picks = store.per_pick()
    if picks:
        print(f"\n{t('选过的卡'):<16}{columns}")
        for cat, card, n, avg, top4, first in picks:
            label = f"{t(ingame.OFFER_KINDS.get(cat, cat))}·{cards.name_of(card) or card}"
            print(f"{label:<16}{n:>4}{avg:>7.2f}{top4 * 100:>5.0f}%{first * 100:>5.0f}%")
    anomalies = store.per_anomaly()
    if anomalies:
        print(f"\n{t('规则'):<16}{columns}")
        for dbf, n, avg, top4, first in anomalies:
            print(f"{cards.name_of_dbf(dbf) or dbf:<16}{n:>4}{avg:>7.2f}{top4 * 100:>5.0f}%{first * 100:>5.0f}%")
    comps = store.per_comp()
    if comps:
        print(f"\n{t('终局阵容'):<10}{columns}")
        for comp, n, avg, top4, first in comps:
            print(f"{ev.race_name(comp):<10}{n:>4}{avg:>7.2f}{top4 * 100:>5.0f}%{first * 100:>5.0f}%")
    races = sorted(store.race_spreads().items(), key=lambda x: x[1].avg_place)
    if races:
        print_spreads(t("大厅有该种族"), [(ev.race_name(r), sp) for r, sp in races])
    combos = store.combo_spreads()
    if combos:
        print_spreads(t("种族组合（2 局以上）"), [(" ".join(map(ev.race_name, rs)), sp) for rs, sp in combos])
    return 0


def print_spreads(title: str, rows) -> None:
    """rows: (label, store.Spread); one column per place."""
    import unicodedata

    def pad(text, width):  # Chinese characters take two columns in a terminal
        return text + " " * (width - sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in text))

    width = max(len(title), *(len(label) for label, _ in rows)) * 2 + 2
    print("\n" + pad(title, width) + f"{t('局'):>4}{t('均名'):>6}{t('前四'):>6}  " + "".join(f"{i:>3}" for i in range(1, 9)))
    for label, sp in rows:
        print(pad(label, width) + f"{sp.games:>5}{sp.avg_place:>8.2f}{sp.top4 * 100:>7.0f}%  "
              + "".join(f"{n or '·':>3}" for n in sp.places))
