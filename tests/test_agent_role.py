"""Tests for bin/agent-role's choice of tool.

agent-role finds its caller from the processes above it, so each test detaches
a chain of shells renamed `claude` or `agy` (with `exec -a`) from the test
runner, which itself may run under Claude Code. Stub claude and agy
executables first on PATH print the command they were given, and HOME is a
temporary home.
"""

import os
import shlex
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

AGENT_ROLE = Path(__file__).resolve().parent.parent / "bin" / "agent-role"
STUB = '#!/bin/sh\necho "$(basename "$0") $*"\n'


class AgentRoleTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.home = self.root / "home"
        agents = self.home / ".gemini/config/agents"
        agents.mkdir(parents=True)
        for role in ("scout", "reviewer"):
            (agents / f"vaibes-{role}.md").write_text("---\n---\n")
        self.bin = self.root / "bin"
        self.bin.mkdir()
        for name in ("claude", "agy"):
            stub = self.bin / name
            stub.write_text(STUB)
            stub.chmod(0o755)

    def run_role(self, *args, callers=(), caller_env=None):
        """Run agent-role under processes named callers, outermost first."""
        out, code = self.root / "out", self.root / "code"
        for path in (out, code):
            path.unlink(missing_ok=True)
        # "; true" keeps bash from replacing itself with the last command, so
        # each renamed shell stays a parent of the next.
        q_out, q_code, q_tmp = (shlex.quote(str(p)) for p in (out, code, f"{code}.tmp"))
        cmd = f'{shlex.quote(str(AGENT_ROLE))} {shlex.join(args)} > {q_out} 2>&1; echo $? > {q_tmp}; mv {q_tmp} {q_code}'
        for name in reversed(callers):
            cmd = f"(exec -a {name} /bin/bash -c {shlex.quote(cmd + '; true')}); true"
        env = {k: v for k, v in os.environ.items() if k not in ("CLAUDECODE", "ANTIGRAVITY_AGENT")}
        env.update(caller_env or {}, HOME=str(self.home), PATH=f"{self.bin}:{env['PATH']}")
        # The outer shell exits at once, so the chain is reparented to launchd
        # and the test runner's own ancestors are out of reach. The chain waits
        # for that exit first ($$ in a subshell is still the outer shell's PID).
        cmd = f"while kill -0 $$ 2>/dev/null; do sleep 0.01; done; {cmd}"
        subprocess.run(["/bin/bash", "-c", f"({cmd}) </dev/null >/dev/null 2>&1 &"], env=env, check=True)
        deadline = time.monotonic() + 10
        while not code.exists():
            self.assertLess(time.monotonic(), deadline, "agent-role did not finish")
            time.sleep(0.05)
        return int(code.read_text()), out.read_text()

    def assertRuns(self, result, prefix):
        code, out = result
        self.assertEqual(code, 0, out)
        self.assertTrue(out.startswith(prefix), out)

    def test_reviewer_from_claude_is_agy(self):
        self.assertRuns(self.run_role("reviewer", "-p", "hi", callers=["claude"]), "agy --agent vaibes-reviewer ")

    def test_reviewer_from_agy_is_claude(self):
        self.assertRuns(self.run_role("reviewer", "-p", "hi", callers=["agy"]), "claude --agent reviewer ")

    def test_innermost_caller_wins(self):
        # Both nestings set both variables, so only the process tree tells them apart.
        both = {"CLAUDECODE": "1", "ANTIGRAVITY_AGENT": "1"}
        self.assertRuns(self.run_role("reviewer", "--which", callers=["claude", "agy"], caller_env=both), "claude\n")
        self.assertRuns(self.run_role("reviewer", "--which", callers=["agy", "claude"], caller_env=both), "agy\n")

    def test_reviewer_with_no_caller_falls_back_to_env_then_agy(self):
        self.assertRuns(self.run_role("reviewer", "--which"), "agy\n")
        self.assertRuns(self.run_role("reviewer", "--which", caller_env={"CLAUDECODE": "1"}), "agy\n")
        self.assertRuns(self.run_role("reviewer", "--which", caller_env={"ANTIGRAVITY_AGENT": "1"}), "claude\n")

    def test_reviewer_from_callers_own_family_is_refused(self):
        for via in ("claude", "agy"):
            code, out = self.run_role("reviewer", "--via", via, "-p", "hi", callers=[via])
            self.assertEqual(code, 1, via)
            self.assertIn("caller's own model family", out)

    def test_explicit_via_in_a_pane_without_caller_runs_it(self):
        # A Rex or herdr pane has no caller above it; the page passes --via.
        self.assertRuns(self.run_role("reviewer", "--via", "claude", "-p", "hi"), "claude --agent reviewer ")

    def test_claude_scout_stays_the_default_under_claude(self):
        self.assertRuns(self.run_role("scout", "-p", "hi", callers=["claude"]), "claude --agent scout ")


if __name__ == "__main__":
    unittest.main()
