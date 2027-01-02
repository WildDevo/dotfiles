"""Run with: /usr/bin/python3 .config/tmux/tmux-agents/tests/test_agents.py"""
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
sys.dont_write_bytecode = True
import agents  # noqa: E402


def pane(**values):
    base = dict.fromkeys(agents.PANE_FIELDS, "")
    base.update(pane_id="%1", pane_tty="/dev/ttys001", pane_current_command="claude", session_attached="0",
                window_active="1", pane_active="1", session_name="main", window_index="1",
                pane_current_path="/tmp/project")
    base.update({k.replace("agents_", "@agents_"): v for k, v in values.items()})
    return base


def record(status, at=100, **extra):
    return dict({"pid": 42, "name": "Fix login", "status": status, "statusUpdatedAt": at * 1000}, **extra)


class Claude(unittest.TestCase):
    def state(self, rec, **values):
        found = agents.find_agents([pane(**values)], {"/dev/ttys001": rec} if rec else {}, 200)
        return found[0]["state"] if found else None

    def test_states(self):
        self.assertEqual(self.state(record("busy")), "working")
        self.assertEqual(self.state(record("waiting")), "waiting")
        self.assertEqual(self.state(record("something new")), "unknown")
        self.assertEqual(self.state(None), "unknown")

    def test_done_until_seen(self):
        self.assertEqual(self.state(record("idle", 100), agents_seen="50"), "done")
        self.assertEqual(self.state(record("idle", 100), agents_seen="150"), "idle")
        self.assertEqual(self.state(record("idle", 100), agents_since="150"), "idle")
        self.assertEqual(self.state(record("idle", 100), agents_seen="50", session_attached="1"), "idle")

    def test_suspended_agent_is_not_listed(self):
        self.assertIsNone(self.state(record("idle"), pane_current_command="zsh"))

    def test_version_number_as_process_name(self):
        self.assertEqual(self.state(record("busy"), pane_current_command="2.1.358"), "working")

    def test_reads_only_live_interactive_sessions(self):
        with tempfile.TemporaryDirectory() as home:
            os.mkdir(os.path.join(home, "sessions"))
            files = {"1": {"pid": 1, "kind": "interactive", "startedAt": 5},
                     "2": {"pid": 2, "kind": "interactive", "startedAt": 9},
                     "3": {"pid": 3, "kind": "background"}, "4": {"pid": 4, "kind": "interactive"},
                     "5": ["unexpected"]}
            for name, body in files.items():
                with open(os.path.join(home, "sessions", name + ".json"), "w") as f:
                    json.dump(body, f)
            with open(os.path.join(home, "sessions", "6.json"), "w") as f:
                f.write('{"pid": ')
            with mock.patch.dict(os.environ, CLAUDE_CONFIG_DIR=home), \
                    mock.patch.object(agents, "alive", lambda pid: pid != 4), \
                    mock.patch.object(agents, "process_ttys", lambda pids: {1: "/dev/a", 2: "/dev/a"}):
                found = agents.claude_sessions()
        self.assertEqual({t: r["pid"] for t, r in found.items()}, {"/dev/a": 1})


class Codex(unittest.TestCase):
    def test_title_states(self):
        self.assertEqual(agents.codex_state("[ ! ] Action Required | app"), "waiting")
        self.assertEqual(agents.codex_state("⠙ app"), "working")
        self.assertEqual(agents.codex_state("app"), "idle")

    def test_name(self):
        self.assertEqual(agents.codex_name("⠙ Fix parser", "/x/app"), "Fix parser")
        self.assertEqual(agents.codex_name("[ ! ] Action Required", "/x/app"), "app")
        self.assertEqual(agents.codex_name(os.uname().nodename, "/x/app"), "app")

    def test_change_is_stamped_on_the_pane(self):
        with mock.patch.object(agents, "tmux") as tmux:
            row = agents.find_agents([pane(pane_current_command="codex", pane_title="app",
                                           agents_codex="working:90")], {}, 200)[0]
        self.assertEqual((row["state"], row["since"]), ("done", 200))
        self.assertEqual(tmux.call_args[0][-1], "idle:200")


class Drawing(unittest.TestCase):
    def test_fit(self):
        self.assertEqual(agents.fit("abc", 5), "abc  ")
        self.assertEqual(agents.fit("abcdef", 4), "abc…")
        self.assertEqual(agents.fit("日本語", 4), "日… ")
        self.assertEqual(agents.fit("a\x1b[31mb", 6), "a[31mb")

    def test_keys(self):
        self.assertEqual(agents.parse_keys("j\x1b[A\x1b[24~\r"), ["j", "Up", "F12", "Enter"])
        self.assertEqual(agents.parse_keys("\x1b[<0;5;3M\x1b"), [(0, 2, True), "Esc"])


if __name__ == "__main__":
    unittest.main()
