"""tools/ship.py, in a repository of its own with another as the public one."""
import contextlib
import importlib.util
import io
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

spec = importlib.util.spec_from_file_location("ship", Path(__file__).parent.parent / "tools/ship.py")
ship = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ship)


@unittest.skipIf(os.name == "nt", "runs shell scripts")
class Ship(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.there, self.here = Path(d.name) / "there.git", Path(d.name) / "here"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", self.there], check=True)
        subprocess.run(["git", "init", "-q", "-b", "master", self.here], check=True)
        for p in (mock.patch.object(ship, "ROOT", self.here), mock.patch.object(ship, "private", lambda: re.compile("secret-machine|" + ship.SECRET))):
            p.start()
            self.addCleanup(p.stop)
        self.git("config", "user.name", "me")
        self.git("config", "user.email", "me@home.example")
        self.git("remote", "add", "origin", str(self.there))
        (self.here / "tools").mkdir()
        (self.here / "tools/check.sh").write_text("#!/bin/sh\ntest ! -e broken\n")
        (self.here / "tools/check.sh").chmod(0o755)
        self.commit("a", "1\n", "one, on secret-machine")
        self.git("push", "-q", "origin", "HEAD:main")  # the first time, by hand

    def git(self, *args):
        return ship.git(*args)

    def commit(self, name, text, message="more"):
        (self.here / name).write_text(text)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)

    def public(self):
        with contextlib.redirect_stdout(io.StringIO()):
            return ship.push(ship.ready(), "what is new")

    def main(self):
        return subprocess.run(["git", "rev-parse", "main"], cwd=self.there, capture_output=True, text=True).stdout.strip()

    def refused(self, why):
        before = self.main()
        with self.assertRaises(SystemExit) as e:
            self.public()
        self.assertIn(why, str(e.exception))
        self.assertEqual(self.main(), before)
        return str(e.exception)

    def test_one_commit_by_the_public_name_whatever_was_done_here(self):
        self.commit("a", "2\n", "two, by way of secret-machine")
        self.commit("b", "3\n", "three")
        before, new = self.main(), self.public()
        self.assertEqual(self.main(), new)
        self.assertEqual(self.git("rev-parse", new + "^"), before)
        self.assertEqual(self.git("rev-parse", new + "^{tree}"), self.git("rev-parse", "HEAD^{tree}"))
        self.assertEqual(self.git("log", "-1", "--format=%an %ae %cn %s", new), f"{ship.WHO['NAME']} {ship.WHO['EMAIL']} {ship.WHO['NAME']} what is new")
        self.assertEqual(self.public(), new)  # again: nothing to do

    def test_private_words_stay(self):
        self.commit("notes", "1\n2\nrun it on secret-machine\n")
        self.assertIn("notes:3", self.refused("private words"))
        self.commit("notes", "token hf_" + "a" * 30 + "\n")
        self.assertNotIn("hf_", self.refused("private words"))

    def test_what_is_not_committed_or_fails_the_checks_stays(self):
        self.commit("broken", "")
        self.refused("the checks failed")
        (self.here / "a").write_text("5\n")
        self.refused("not committed")

    def test_what_others_did_there_is_not_undone(self):
        self.commit("a", "2\n")
        theirs = self.git("commit-tree", "-p", "origin/main", "-m", "theirs", self.tree_with("c", "of another\n"))
        self.git("push", "-q", "origin", f"{theirs}:refs/heads/main")
        self.assertIn(theirs, self.refused("git cherry-pick"))
        self.git("cherry-pick", theirs)
        self.public()
        self.assertEqual(self.git("show", "origin/main:c"), "of another")

    def tree_with(self, name, text):
        self.git("checkout", "-q", "--detach", "origin/main")
        self.commit(name, text, "theirs")
        tree = self.git("rev-parse", "HEAD^{tree}")
        self.git("checkout", "-q", "master")
        return tree

    def test_what_is_private_is_read_where_it_stands(self):
        with mock.patch.dict(ship.__dict__):
            real = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(real)
            real.ROOT = self.here
            (self.here / "AGENTS.local.md").write_text("B is at 10.9.8.7, the proxy at 127.0.0.1:10999, the page at 127.0.0.1:8000\n")
            look = real.private()
        for bad in ("ssh 10.9.8.7", "http://127.0.0.1:10999/", "me@home.example", f"cd {Path.home()}/x"):
            self.assertRegex(bad, look)
        for good in ("110.9.8.71", "http://127.0.0.1:8000/", "0.0.0.0", "someone@home.example"):
            self.assertNotRegex(good, look)

    def test_a_release_says_the_same_in_both_languages(self):
        def write(zh, en):
            (self.here / "CHANGELOG.md").write_text(zh)
            (self.here / "CHANGELOG.en.md").write_text(en)
        write("# x\n\n## 1.2.3\n\n- 一\n- 二\n\n## 1.2.2\n\n- 旧\n", "# x\n\n## 1.2.3\n\n- one\n- two\n")
        number, text = ship.notes()
        self.assertEqual((number, text), ("1.2.3", "- 一\n- 二\n\n---\n\n- one\n- two"))
        self.assertIn("/v20270102.0100/TavernCompass-20270102.0100-mac.zip", ship.page(text, "20270102.0100"))
        for zh, en in (("## 1.2.3\n\n- 一\n", "## 1.2.4\n\n- one\n"), ("## 1.2.3\n\n- 一\n- 二\n", "## 1.2.3\n\n- one\n"), ("## 1.2.3\n\n## 1.2.2\n\n- 旧\n", "## 1.2.3\n\n- one\n")):
            write(zh, en)
            with self.assertRaises(SystemExit):
                ship.notes()


if __name__ == "__main__":
    unittest.main()
