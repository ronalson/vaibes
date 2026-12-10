"""Tests for bin/agent-role's choice of tool.

Each test runs agent-role with stub claude and agy executables first on PATH
that print the command they were given, and with HOME set to a temporary home.
"""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

AGENT_ROLE = Path(__file__).resolve().parent.parent / "bin" / "agent-role"
STUB = '#!/bin/sh\necho "$(basename "$0") $*"\n'


class AgentRoleTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.home = root / "home"
        agents = self.home / ".gemini/config/agents"
        agents.mkdir(parents=True)
        for role in ("scout", "reviewer"):
            (agents / f"vaibes-{role}.md").write_text("---\n---\n")
        self.bin = root / "bin"
        self.bin.mkdir()
        for name in ("claude", "agy"):
            stub = self.bin / name
            stub.write_text(STUB)
            stub.chmod(0o755)

    def run_role(self, *args, caller_env=None):
        env = {k: v for k, v in os.environ.items() if k not in ("CLAUDECODE", "ANTIGRAVITY_AGENT")}
        env.update(caller_env or {}, HOME=str(self.home), PATH=f"{self.bin}:{env['PATH']}")
        return subprocess.run([str(AGENT_ROLE), *args, "-p", "hi"], env=env, capture_output=True, text=True)

    def assertRuns(self, result, prefix):
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(result.stdout.startswith(prefix), result.stdout)

    def test_reviewer_from_claude_code_is_agy(self):
        self.assertRuns(self.run_role("reviewer", caller_env={"CLAUDECODE": "1"}), "agy --agent vaibes-reviewer ")

    def test_reviewer_with_no_known_caller_is_agy(self):
        self.assertRuns(self.run_role("reviewer"), "agy --agent vaibes-reviewer ")

    def test_reviewer_from_agy_is_claude(self):
        self.assertRuns(self.run_role("reviewer", caller_env={"ANTIGRAVITY_AGENT": "1"}), "claude --agent reviewer ")

    def test_reviewer_from_agy_started_by_claude_code_is_claude(self):
        # agy's shells inherit CLAUDECODE when Claude Code started agy.
        result = self.run_role("reviewer", caller_env={"CLAUDECODE": "1", "ANTIGRAVITY_AGENT": "1"})
        self.assertRuns(result, "claude --agent reviewer ")

    def test_reviewer_from_callers_own_family_is_refused(self):
        for via, env in (("claude", {"CLAUDECODE": "1"}), ("agy", {"ANTIGRAVITY_AGENT": "1"})):
            result = self.run_role("reviewer", "--via", via, caller_env=env)
            self.assertEqual(result.returncode, 1, via)
            self.assertIn("caller's own model family", result.stderr)
            self.assertEqual(result.stdout, "")

    def test_claude_scout_stays_the_default_in_claude_code(self):
        self.assertRuns(self.run_role("scout", caller_env={"CLAUDECODE": "1"}), "claude --agent scout ")


if __name__ == "__main__":
    unittest.main()
