"""Networks for others, as they lie on Hugging Face (huggingface.co/TavernCompass): a folder each, with the weights (safetensors), what the network is
and how it was trained (config.json), and the log of its training (training_log.jsonl).

  python -m tcai.hub take FOLDER OUT.pt                      a checkpoint for tcai.ppo --init, tcai.exam and tcai.export, from a folder downloaded there;
                                                             beside it cardtext.npy, which those ask for as runs/cardtext.npy
  python -m tcai.hub give CHECKPOINT OUT [--run RUN] [--set KEY=VALUE ...]      such a folder, from a checkpoint and the folder it was trained in

`give` leaves out what says where it was trained: folders, memory, threads.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import torch

import tcarena
from .export import read, write
from .model import net_of, size_of

HERE = {"run", "init", "ref", "human", "guides", "text", "gpu_mem", "threads", "groups"}  # settings that say where, not how


def clean(row):
    """A line of a training's log without what is only of the computer it ran on."""
    row = {k: v for k, v in row.items() if k not in ("spent", "time")}
    if "args" in row:
        row["args"] = {k: v for k, v in row["args"].items() if k not in HERE}
    return row


def give(path, out, run=None, about=None):
    state = torch.load(path, map_location="cpu", weights_only=False)
    sd, L = state.get("net", state), tcarena.layout()
    net = net_of(sd, L, np.zeros((L["N_CARDS"], sd["text"].shape[1]), np.float32))
    out.mkdir(parents=True, exist_ok=True)
    write(out / "model.safetensors", sd, {"format": "pt"}, torch.float32)
    rows = [clean(json.loads(x)) for x in (Path(run) / "log.jsonl").read_text().splitlines()] if run else []
    upto = (about or {}).get("round")
    rows = [r for r in rows if upto is None or r.get("iteration", 0) <= upto]
    if rows:
        (out / "training_log.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    args = json.loads((Path(run) / "args.json").read_text()) if run else state.get("args", {})
    (out / "config.json").write_text(json.dumps({
        "model_type": "taverncompass", **(about or {}), "game_build": L["RULES"], "license": "apache-2.0", **size_of(sd), "parameters": sum(p.numel() for p in net.parameters()),
        "input": {k: L[k] for k in ("NET_FLOATS", "OBS_CARDS", "N_ACTIONS", "N_CARDS")}, "training": {k: v for k, v in args.items() if k not in HERE}}, indent=2, ensure_ascii=False) + "\n")


def take(folder, out):
    about = json.loads((folder / "config.json").read_text())
    sd = read(folder / "model.safetensors")[0]
    out.parent.mkdir(parents=True, exist_ok=True)
    torch.save({"net": sd, "args": about.get("training", {}), "iteration": about.get("round", 0)}, out)
    text = out.parent / "cardtext.npy"
    if not text.exists():
        np.save(text, sd["text"].numpy())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="do", required=True)
    a = sub.add_parser("take")
    a.add_argument("folder", type=Path)
    a.add_argument("out", type=Path)
    a = sub.add_parser("give")
    a.add_argument("checkpoint", type=Path)
    a.add_argument("out", type=Path)
    a.add_argument("--run", type=Path)
    a.add_argument("--set", nargs="*", default=[], help="KEY=VALUE to say in config.json: name, version, line (its name in EXPERIMENTS.md), parent, round")
    args = ap.parse_args()
    if args.do == "take":
        take(args.folder, args.out)
    else:
        about = dict(x.split("=", 1) for x in args.set)
        give(args.checkpoint, args.out, args.run, about | ({"round": int(about["round"])} if "round" in about else {}))


if __name__ == "__main__":
    main()
