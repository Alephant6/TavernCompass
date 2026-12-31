#!/usr/bin/env python3
"""What leaves this computer, one command each. Every check comes first; then one step that happens whole or not at all;
then what arrived is looked at as a stranger sees it. A command that failed may simply be given again.

  tools/ship.py public MESSAGE              what is committed, to the public repository's main, as one commit
  tools/ship.py release MESSAGE             the same, and a signed release of it, which overlays and nodes update to (tools/release.py)
  tools/ship.py net FOLDER REPO VERSION     a network as tcai.hub `give` lays it out, to Hugging Face, under a tag that never moves
      --dry-run                             the checks alone

`master` itself is never pushed: its history names machines and networks. The public branch has one commit for each time this ran,
and those of others' pull requests. Nothing goes out that holds a private word (`private`), wherever it stands.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]

REPO = "lihan3238/TavernCompass"
WHO = {"NAME": "lihan3238", "EMAIL": "140466644+lihan3238@users.noreply.github.com"}
MODELS = "TavernCompass"  # on Hugging Face
SECRET = r"BEGIN [A-Z ]*PRIVATE KEY|\b(hf|ghp|gho)_[A-Za-z0-9]{20,}|\bgithub_pat_[A-Za-z0-9_]{20,}"


def git(*args: str, **kw) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, stdout=subprocess.PIPE, text=True, **kw).stdout.strip()


def private() -> re.Pattern:
    """What only we know: the machines of ~/.ssh/config, this home folder, our own mail address, and the addresses and proxies in
    AGENTS.local.md. Read where they stand, so that no list of them has to be kept, or could be published."""
    words = {str(Path.home()), git("config", "user.email")}
    notes, ssh = ROOT / "AGENTS.local.md", Path.home() / ".ssh/config"
    if ssh.is_file():
        hosts = [h for line in re.findall(r"(?im)^\s*Host\s+(.+)$", ssh.read_text()) for h in line.split()]
        words.update(h for h in hosts if len(h) > 3 and not re.search(r"[*?!]|github|gitlab|huggingface", h))
    if notes.is_file():
        text = notes.read_text(encoding="utf-8")
        words.update(x for x in re.findall(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", text) if not x.startswith(("127.", "0.")))
        words.update(re.findall(r"127\.0\.0\.1:1\d{4}\b", text))
    return re.compile("|".join([*(rf"(?<![\w-]){re.escape(w)}(?![\w-])" for w in sorted(words)), SECRET]))


def refuse_private(files: dict[str, bytes]) -> None:
    """Raises if one of these files holds a private word. The word is not printed: the screen may be shared too."""
    look, found = private(), []
    for name, data in files.items():
        if b"\0" in data[:4096] and not name.endswith(".safetensors"):
            continue
        text = data[:1 << 20 if name.endswith(".safetensors") else None].decode("utf-8", "replace")
        found += [f"{name}:{text.count(chr(10), 0, m.start()) + 1}" for m in look.finditer(text)]
    if found:
        raise SystemExit("private words, nothing was sent:\n  " + "\n  ".join(found[:20]))


def tree_files() -> dict[str, bytes]:
    names = git("ls-tree", "-r", "-z", "--name-only", "HEAD").split("\0")
    ask = "".join(f"HEAD:{n}\n" for n in names if n)
    out = subprocess.run(["git", "cat-file", "--batch"], cwd=ROOT, check=True, input=ask.encode(), stdout=subprocess.PIPE).stdout
    files, at = {}, 0
    for n in filter(None, names):
        end = out.index(b"\n", at)
        size = int(out[at:end].rsplit(b" ", 1)[1])
        files[n], at = out[end + 1:end + 1 + size], end + size + 2
    return files


def ready() -> str:
    """The public branch as it is there, once all is well with what is to go on top of it."""
    if git("status", "--porcelain"):
        raise SystemExit("what is not committed would not go along: commit it first")
    git("fetch", "-q", "origin", "main")
    there = git("rev-parse", "origin/main")
    ours = set(git("log", "--format=%T", "HEAD").split())
    since = next((c for c, t in (x.split() for x in git("log", "--format=%H %T", "origin/main").splitlines()) if t in ours), None)
    if since is None:
        raise SystemExit("no commit of the public main is a state of this branch: is this the right one?")
    lost = [x[2:] for x in git("cherry", "HEAD", there, since).splitlines() if x[0] == "+"]
    if lost:
        raise SystemExit("merged there and not here, it would be undone. First: git cherry-pick " + " ".join(lost))
    refuse_private(tree_files())
    if git("rev-parse", there + "^{tree}") != git("rev-parse", "HEAD^{tree}") \
            and subprocess.run([ROOT / "tools/check.sh", there], cwd=ROOT).returncode:
        raise SystemExit("the checks failed, nothing was sent")
    return there


def push(there: str, message: str) -> str:
    """The commit that main is at then."""
    if git("rev-parse", there + "^{tree}") == git("rev-parse", "HEAD^{tree}"):
        print("the public repository has all of it already")
        new = there
    else:
        who = {f"GIT_{x}_{k}": v for x in ("AUTHOR", "COMMITTER") for k, v in WHO.items()}
        new = git("commit-tree", "HEAD^{tree}", "-p", there, "-m", message, env={**os.environ, **who})
        git("push", "-q", f"--force-with-lease=main:{there}", "origin", f"{new}:refs/heads/main")
        print(f"pushed: https://github.com/{REPO}/commit/{new[:12]}")
    git("update-ref", "refs/heads/public", new)
    return new


def release(message: str, dry: bool) -> None:
    import release as builder
    from taverncompass import update
    there = ready()
    with tempfile.TemporaryDirectory() as out:  # what was released is on the page
        version, files = builder.build(Path(out))
        if dry:
            return
        at = push(there, message)
        # gh sends the files to a draft and shows it to others only once they are all there
        subprocess.run(["gh", "release", "create", "v" + version, *map(str, files), "-R", REPO, "--target", at, "--title", version, "--notes", message], check=True)
    with urllib.request.urlopen(f"https://github.com/{REPO}/releases/download/v{version}/latest.json", timeout=60) as r:
        got = update.manifest_body(json.loads(r.read()))
    if got["version"] != version:
        raise SystemExit(f"published, but what is there says {got['version']}: look at the page")
    print(f"released {version}. A network on trial here is replaced by the update: install it again between two games (tools/remote/deploy.sh)")


def told_to_the_hub(folder: Path, name: str) -> None:
    """The scores of config.json, into the card's metadata: the Hub shows them, finds the model by them, and the leaderboard finds it by its tag."""
    from huggingface_hub import EvalResult, ModelCard
    got = json.loads((folder / "config.json").read_text()).get("top4bench")
    if not got:
        return
    card = ModelCard.load(folder / "README.md")
    values = {"index": got["index"], **{t: v["points"] for t, v in got["tracks"].items()}}
    card.data.model_name = name
    card.data.eval_results = [EvalResult(task_type="reinforcement-learning", task_name="Hearthstone Battlegrounds, recruit phase", dataset_type=f"top4bench-{t}",
                                         dataset_name=f"Top4Bench: {t}", metric_type="points", metric_name="Points (100: always first)", metric_value=x) for t, x in values.items()]
    card.data.tags = sorted({*(card.data.tags or []), "top4bench"})
    card.save(folder / "README.md")


def net(folder: Path, repo: str, version: str, dry: bool) -> None:
    try:
        from huggingface_hub import HfApi
    except ImportError:  # only this needs it
        os.execvp("uv", ["uv", "run", "-q", "--no-project", "--with", "huggingface_hub", "python", *sys.argv])
    files = {str(p.relative_to(folder)): p for p in sorted(folder.rglob("*")) if p.is_file()}
    lacking = {"config.json", "README.md", "README_zh.md", "LICENSE"} - files.keys()
    if lacking or not any(n.endswith("model.safetensors") for n in files):
        raise SystemExit(f"{folder} lacks {', '.join(sorted(lacking)) or 'the weights'}")
    told_to_the_hub(folder, f"{repo} {version}")
    refuse_private({n: p.read_bytes() for n, p in files.items()})
    api, anyone, name = HfApi(), HfApi(token=False), f"{MODELS}/{repo}"
    if api.repo_exists(name) and version in {t.name for t in api.list_repo_refs(name).tags}:
        raise SystemExit(f"{name} has {version} already, and a tag does not move: take the next number")
    print(f"{len(files)} files, {sum(p.stat().st_size for p in files.values()) / 1e6:.0f} MB, for {name} {version}")
    if dry:
        return
    api.create_repo(name, exist_ok=True)
    api.upload_folder(repo_id=name, folder_path=folder, delete_patterns="*", commit_message=f"{repo} {version}")  # one commit
    api.create_tag(name, tag=version, tag_message=f"{repo} {version}")
    there = {f.rfilename: f for f in anyone.model_info(name, revision=version, files_metadata=True).siblings}
    wrong = [n for n, p in files.items() if n not in there or there[n].lfs and there[n].lfs.sha256 != hashlib.sha256(p.read_bytes()).hexdigest()]
    if wrong:
        raise SystemExit(f"it went up, but these are not there as they are here: {wrong}")
    print(f"https://huggingface.co/{name}/tree/{version}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true")
    sub = ap.add_subparsers(dest="do", required=True)
    for name in ("public", "release"):
        sub.add_parser(name).add_argument("message", help="one line in English: what is new")
    a = sub.add_parser("net")
    a.add_argument("folder", type=Path)
    a.add_argument("repo", help="TavernCompass-BG2-18M")
    a.add_argument("version", help="v1.0")
    args = ap.parse_args()
    if args.do == "net":
        net(args.folder, args.repo, args.version, args.dry_run)
    elif args.do == "release":
        release(args.message, args.dry_run)
    else:
        there = ready()
        if not args.dry_run:
            push(there, args.message)


if __name__ == "__main__":
    main()
