"""Real games' whole positions, for a network to go on from (Arena.set_positions): which, and how often each.

tcai.human keeps every game's first position of every turn (positions.jsonl), with the hand, Tavern and Gold that a board alone
(Arena.set_starts) lacks. The player's actions are not learnt from, only where they led: nothing in real games says which of
them were good (EXPERIMENTS.md), while a position is one that the network might never get to by itself.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch

from .play import finite

GOOD = 4  # the last place of a game that went well


def of_games(path, held=False, good=False):
    """The positions of the lobbies trained on, or of the held-out ones; `good`: only those of the games that went well against
    strong opponents, the stronger half of the lobbies and a place in the top half."""
    rows = [json.loads(x) for x in (Path(path) / "positions.jsonl").read_text().splitlines()]
    rows = [r for r in rows if r["held"] == held]
    if good:
        half = np.median(list({r["who"]: r["hard"] for r in rows if r["hard"] is not None}.values()))
        rows = [r for r in rows if r["hard"] is not None and r["hard"] >= half and r["place"] <= GOOD]
    return rows


class Positions:
    """The positions that games of `arenas` begin from. By `error`, each as often as the network misjudges it: the place it foretells
    there, set right by turn, against how its games from there ended, as far as that is known to be no luck. One it has learnt makes room."""
    FADES = 0.97  # a round: the network that played the older games was another
    EVEN = 0.25  # the share of the games that is drawn evenly all the same
    BANDS = (1, 5, 7, 9, 11, 13)  # the turns that each stretch begins with
    LOOKS = 4  # so many draws of opponents, whose boards it sees too: with others it foretells 0.2 places more or less

    def __init__(self, rows, arenas, error=True):
        self.arenas, self.error, self.states = arenas, error, [r["state"] for r in rows]
        even = [1.0] * len(rows)
        self.built = np.array([a.set_positions(self.states, even) for a in arenas][0])
        self.band = np.digitize([r["turn"] for r in rows], self.BANDS) - 1
        self.n, self.sum, self.squares = np.zeros((3, len(rows)))
        self.seen = None

    def look(self, table, net, L):
        """What a network is shown in each position, against some draws of opponents; `table`: an arena for single games (`once`) without any."""
        table.resume(self.states * self.LOOKS)
        r, by = table.ask([(net.cs["board"][0], net.cs["choice"][1]), net.cs["opp"]]), lambda x: x.reshape(-1).view(np.uint8)
        n, count = r["n"], np.frombuffer(r["count"], np.uint8)
        f, c = np.zeros((n, L["OBS_FLOATS"]), np.float16), np.zeros((n, L["OBS_CARDS"]), np.int16)
        table.fill(by(np.arange(n, dtype=np.int64)), by(f), by(c))
        self.seen = np.frombuffer(r["game"], np.uint32), torch.from_numpy(f), torch.from_numpy(c), int(count.max()) + 2

    @torch.inference_mode()
    def foretold(self, net, at_once=512):
        """The place `net` expects from each position."""
        game, floats, cards, tokens = self.seen
        dev, out = next(net.parameters()).device, np.full(self.LOOKS * len(self.n), np.nan)
        for i in range(0, len(game), at_once):
            with torch.autocast(dev.type, torch.bfloat16, enabled=dev.type == "cuda"):
                v = net(finite(floats[i:i + at_once].to(dev)), cards[i:i + at_once].to(dev).long(), tokens)[1]
            out[game[i:i + at_once]] = (v.float().softmax(-1).cpu().numpy() * np.arange(1, 9)).sum(1)
        return out.reshape(self.LOOKS, -1).mean(0)

    def note(self, net):
        """After a round: how the games ended, and from it how often each position comes from now on. The arenas must be at rest."""
        ended = np.array([x for a in self.arenas for x in a.take_places()], np.int64).reshape(-1, 2)
        for total, x in ((self.n, 1.0), (self.sum, ended[:, 1]), (self.squares, ended[:, 1] ** 2)):
            total *= self.FADES
            np.add.at(total, ended[:, 0], x)
        known, place = self.n >= 2, self.sum / np.maximum(self.n, 1e-9)
        out = {"games": len(ended), "place": round(float(ended[:, 1].mean()), 2) if len(ended) else None, "known": int(known.sum())}
        if known.sum() < 50:
            return out
        luck = float((self.squares - self.n * place ** 2)[known].sum() / (self.n - 1)[known].sum())
        said, gap = self.foretold(net), np.full(len(self.n), np.nan)
        for b in np.unique(self.band[known]):
            w = known & (self.band == b) & np.isfinite(said)
            if w.sum() >= 12:
                gap[w] = place[w] - np.polyval(np.polyfit(said[w], place[w], 1, w=self.n[w] ** 0.5), said[w])
        w = np.isfinite(gap)
        blur = luck / np.maximum(self.n, 1e-9)  # what luck alone makes of the mean of so many games
        true = max(float((self.n * (gap ** 2 - blur))[w].sum() / self.n[w].sum()), 0.0)  # the square of the network's error, over all of them
        if self.error and true > 0:
            sure = true / (true + blur)  # how much of what is seen of a position is its own; of one that is not known yet nothing
            off = np.where(w, (sure * np.nan_to_num(gap)) ** 2 + true * (1 - sure), true) * self.built
            weights = self.EVEN * self.built / self.built.sum() + (1 - self.EVEN) * off / off.sum()
            out["most"] = round(float(np.sort(weights)[-len(weights) // 10:].sum()), 2)  # the share of the tenth that comes most
        else:
            weights = self.built / self.built.sum()
        for a in self.arenas:
            a.weigh_positions(weights.tolist())
        return {**out, "bias": round(float(np.nanmean(place[known] - said[known])), 2), "off": round(true ** 0.5, 3)}
