"""Ticket 167: the check commands a project lists in its standards profile
count as checks, except those listed since the session started.

The session tests drive the hook entry point over a real profile on disk, so
a row added during the session is really there when the command is judged.
The table tests give a profile's text and ask which commands it lists.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from claude_code_adapter_support import ROUTER, Session, next_turn, parse

from goated_core import listed_checks, shell

SUITE = "acme plugin run-suite ."
PROFILE = "docs/agents/project-standards.md"
EDIT = {"file_path": "src/export.py", "old_string": "rate = 1", "new_string": "rate = 2"}


def profile(*rows: str, heading: str = "## Commands And Checks",
            columns: str = "| Command | Purpose |\n| --- | --- |") -> str:
    """A standards profile whose table's first cells are `rows`."""

    table = "\n".join(f"| {row} | Checks the work. |" for row in rows)
    return f"# Project Standards\n\n{heading}\n\n{columns}\n{table}\n\n## Last Updated\n\n- Now\n"


class SessionTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.new_session(Path(temporary.name))

    def new_session(self, root: Path) -> None:
        self.s = Session(root)
        self.s.project.mkdir(parents=True)

    def write_profile(self, *rows: str) -> None:
        path = self.s.project / PROFILE
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(profile(*rows), encoding="utf-8")

    def start(self, source: str = "startup") -> None:
        self.s.hook("SessionStart", source=source)

    def route_and_change_code(self) -> None:
        self.s.load(ROUTER)
        self.s.say("goated-route: direct")
        self.s.call("Edit", EDIT)

    def change_code(self) -> None:
        self.s.prompt("Fix the rate.")
        self.route_and_change_code()

    def unmet(self) -> str:
        """The text of the closeout hold at the turn's end, "" for none."""

        return parse(self.s.hook("Stop", stop_hook_active=False,
                                 last_assistant_message="")).get("reason", "")

    def assert_proof(self, *, asked: bool) -> None:
        unmet = self.unmet()
        self.assertEqual("- Proof:" in unmet, asked, unmet)

    def test_a_command_the_profile_listed_at_the_start_is_proof(self) -> None:
        self.write_profile(f"`{SUITE}`")
        self.start()
        self.change_code()
        self.assert_proof(asked=True)
        self.s.run(SUITE)
        self.assert_proof(asked=False)

    def test_a_row_added_during_the_session_is_no_proof(self) -> None:
        self.write_profile("`acme other-suite`")
        self.start()
        self.change_code()
        self.write_profile("`acme other-suite`", f"`{SUITE}`")
        self.s.run(SUITE)
        self.assert_proof(asked=True)
        self.s.run("acme other-suite")
        self.assert_proof(asked=False)

    def test_a_restart_of_the_session_does_not_admit_a_row_added_in_it(self) -> None:
        for source in ("resume", "compact", "clear", "startup"):
            with self.subTest(source=source), tempfile.TemporaryDirectory() as root:
                self.new_session(Path(root))
                self.write_profile("`acme other-suite`")
                self.start()
                self.write_profile(f"`{SUITE}`")
                self.start(source)
                self.change_code()
                self.s.run(SUITE)
                self.assert_proof(asked=True)

    def test_a_profile_first_written_during_the_session_lists_no_check(self) -> None:
        self.start()
        self.write_profile(f"`{SUITE}`")
        self.start("resume")
        self.change_code()
        self.s.run(SUITE)
        self.assert_proof(asked=True)

    def test_a_session_whose_start_was_not_seen_counts_no_row(self) -> None:
        self.write_profile(f"`{SUITE}`")
        self.start("resume")
        self.change_code()
        self.s.run(SUITE)
        self.assert_proof(asked=True)

    def test_lost_session_state_counts_no_row(self) -> None:
        self.write_profile(f"`{SUITE}`")
        self.start()
        saved = list(self.s.config.state_dir.glob("*.json"))
        self.assertTrue(saved)
        for file in saved:
            file.unlink()
        self.change_code()
        self.s.run(SUITE)
        self.assert_proof(asked=True)

    def test_listed_checks_last_past_a_compaction(self) -> None:
        self.write_profile(f"`{SUITE}`")
        self.start()
        self.change_code()
        self.s.compact()
        next_turn(self.s)
        self.route_and_change_code()
        self.s.run(SUITE)
        self.assert_proof(asked=False)

    def test_an_unreadable_profile_leaves_the_built_in_checks(self) -> None:
        self.write_profile(f"`{SUITE}`")
        path = self.s.project / PROFILE
        path.write_bytes(path.read_bytes() + b"\xff\xfe\n")
        self.start()
        self.change_code()
        self.s.run(SUITE)
        self.assert_proof(asked=True)
        self.s.run("pytest -q")
        self.assert_proof(asked=False)

    def test_a_failed_listed_check_leaves_the_work_unfinished(self) -> None:
        self.write_profile(f"`{SUITE}`")
        self.start()
        self.change_code()
        self.s.run(SUITE, success=False)
        unmet = self.unmet()
        self.assertNotIn("- Proof:", unmet)
        self.assertIn("- Unfinished:", unmet)

    def test_a_listed_check_in_the_background_is_no_proof(self) -> None:
        self.write_profile(f"`{SUITE}`")
        self.start()
        self.change_code()
        self.s.run(f"{SUITE} &")
        self.assert_proof(asked=True)

    def test_a_subagents_commit_counts_its_sessions_listed_checks(self) -> None:
        self.write_profile(f"`{SUITE}`")
        self.start()
        self.s.prompt("Fix the rate.")
        agent = self.s.subagent("a1")
        agent.prompt("Fix the rate.", hook=False)
        fields = {"agent_id": "a1", "agent_type": "general-purpose"}
        agent.call("Edit", EDIT, **fields)

        def commit_hold() -> str:
            return str(parse(agent.hook(
                "PreToolUse", tool_name="Bash", tool_use_id="commit",
                tool_input={"command": 'git commit -m "Fix the rate"'}, **fields)))

        self.assertIn("- Proof:", commit_hold())
        agent.run(SUITE)
        self.assertNotIn("- Proof:", commit_hold())


class ProfileTableTests(unittest.TestCase):
    def counts(self, text: str, command: str) -> bool:
        listed = frozenset(listed_checks.listed_in(text))
        return shell.analyze(command, shell.POSIX, listed_checks=listed).is_check

    def test_a_listed_check_counts_in_the_shell_that_runs_it(self) -> None:
        listed = frozenset(listed_checks.listed_in(profile("`acme check .\\src\\ --all`")))
        for kind, command in ((shell.POWERSHELL, "acme check .\\src\\ --all"),
                              (shell.POWERSHELL, "acme check '.\\src\\' --all"),
                              (shell.POSIX, "acme check .\\src\\ --all")):
            with self.subTest(command=command, kind=kind):
                self.assertTrue(shell.analyze(command, kind, listed).is_check)
        self.assertFalse(shell.analyze("acme check .\\src --all", shell.POWERSHELL, listed).is_check)

    def test_the_listed_command_counts_however_the_shell_runs_it(self) -> None:
        text = profile(f"`{SUITE}`")
        for command in (SUITE, f"cd plugins/export && {SUITE}", f"{SUITE} 2>&1 | tail -5",
                        f"CI=1 {SUITE}", "acme  plugin run-suite '.'"):
            with self.subTest(command=command):
                self.assertTrue(self.counts(text, command))

    def test_a_command_with_other_words_does_not_count(self) -> None:
        text = profile(f"`{SUITE}`")
        for command in ("acme plugin run-suite", f"{SUITE} --help", "acme plugin list .",
                        "./acme plugin run-suite .", f"echo {SUITE}", f"{SUITE} &"):
            with self.subTest(command=command):
                self.assertFalse(self.counts(text, command))

    def test_a_row_names_one_command_perhaps_after_a_folder_change(self) -> None:
        self.assertTrue(self.counts(profile(f"`cd plugins/export && {SUITE}`"), SUITE))
        for row in (f"`{SUITE}` in `plugins/export`", SUITE, f"`acme build-all; {SUITE}`",
                    f"`acme gen \\| {SUITE}`"):
            with self.subTest(row=row):
                self.assertFalse(self.counts(profile(row), SUITE))

    def test_a_row_with_a_placeholder_lists_nothing(self) -> None:
        text = profile("`acme run-suite <folder>`")
        for command in ("acme run-suite", "acme run-suite <folder>", "acme run-suite src"):
            with self.subTest(command=command):
                self.assertFalse(self.counts(text, command))

    def test_a_listed_command_that_checks_nothing_never_counts(self) -> None:
        for command in ("git status --short", "git diff", "git commit -m x", "rg --files",
                        "echo ok", "printf ok", "true", "sleep 1", "cd src", "exit 0",
                        "cp a.py b.py", "npm install left-pad", "gh pr create"):
            with self.subTest(command=command):
                self.assertFalse(self.counts(profile(f"`{command}`"), command))

    def test_a_listed_install_never_counts_whether_or_not_it_names_a_package(self) -> None:
        for command in ("npm install", "npm --prefix web install", "pnpm install", "yarn",
                        "yarn --frozen-lockfile", "bundle install", "bundle", "uv sync",
                        "uv pip sync requirements.txt", "pip install -r requirements.txt",
                        "python -m pip install -e .", "poetry install", "dotnet restore",
                        "go mod download", "sudo npm install", "uv run pip install -r dev.txt"):
            with self.subTest(command=command):
                self.assertFalse(self.counts(profile(f"`{command}`"), command))

    def test_a_listed_runner_counts_only_when_what_it_runs_could(self) -> None:
        for command in ("uv run git status", "npx git diff", "poetry run rg --files",
                        "uv run echo ok", "uv run --with acme cp a.py b.py",
                        "uv run npx git status"):
            with self.subTest(command=command):
                self.assertFalse(self.counts(profile(f"`{command}`"), command))
        for command in (f"uv run {SUITE}", f"npx {SUITE}", f"uv run npx {SUITE}",
                        "uv lock --locked", "bundle audit"):
            with self.subTest(command=command):
                self.assertTrue(self.counts(profile(f"`{command}`"), command))

    def test_only_the_command_column_of_that_section_is_read(self) -> None:
        self.assertTrue(self.counts(
            "### commands and checks\n\n| Purpose | Command |\n| :-- | --: |\n"
            f"| Checks | `{SUITE}` |\n", SUITE))
        for text in (
                profile(f"`{SUITE}`", heading="## Ratchets"),
                profile("`acme x`") + f"\n| Command |\n| --- |\n| `{SUITE}` |\n",
                profile(f"`{SUITE}`", columns="| Tool | Purpose |\n| --- | --- |"),
                f"## Commands And Checks\n\n```\n| Command |\n| --- |\n| `{SUITE}` |\n```\n",
                "", "| Command |"):
            with self.subTest(text=text):
                self.assertFalse(self.counts(text, SUITE))


if __name__ == "__main__":
    unittest.main()
