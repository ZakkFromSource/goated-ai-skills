"""Ticket 170: a shell command counts as a check only when it checks something
and is certain to have run it.

The tables ask the core's one reading of a check, `ShellCommand.is_check`, for
the built-in checks and for one a project lists. The session tests show the
closeout and the `repeated-failure` gate following that reading.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from claude_code_adapter_support import ROUTER, Session, parse, reason

from goated_core import shell
from goated_core.events import POSIX, POWERSHELL

SUITE = "acme plugin run-suite ."
EDIT = {"file_path": "src/export.py", "old_string": "rate = 1", "new_string": "rate = 2"}


class ReadingTests(unittest.TestCase):
    def assert_reads(self, expected: bool, *commands: str, kind: str = POSIX) -> None:
        for command in commands:
            with self.subTest(command=command):
                self.assertEqual(shell.analyze(command, kind).is_check, expected)

    def test_what_the_ticket_keeps_still_counts(self) -> None:
        self.assert_reads(
            True, "pytest", "pytest || true", "pytest 2>&1 | tee log.txt", "cd app && pytest",
            "CI=1 pytest", "npm run ci", "make ci", "bash -c 'npm test'", "ruff check .",
            "ruff format --check .", "npx jest")

    def test_a_check_after_or_may_have_been_skipped(self) -> None:
        self.assert_reads(
            False, "true || pytest", "make x || pytest", "make x || cd app && make y || pytest",
            "make x ||\n  pytest", "(make x) || pytest", "{ make x; } || pytest",
            "true $(date) || pytest", "make x || (cd app && pytest)", "make x || pytest | tee log",
            "bash -c 'true || pytest'")

    def test_an_or_that_does_not_guard_the_check_leaves_it_counting(self) -> None:
        self.assert_reads(
            True, "make x || true; pytest", "make x || true\npytest", "make x || true && pytest",
            "pytest || pytest --lf", "(make x || true) && pytest")

    def test_a_check_after_false_and_never_runs(self) -> None:
        self.assert_reads(False, "false && pytest", "false && make x && pytest; true",
                          "false && f()\n{ true; } | { pytest; }")
        self.assert_reads(True, "false; pytest", "false || true && pytest",
                          "make x || y=()\npytest")

    def test_a_check_in_a_branch_loop_or_function_may_not_run(self) -> None:
        self.assert_reads(
            False, "if false; then pytest; fi", "if [ -f x ]; then echo; else pytest; fi",
            "for f in $FILES; do pytest $f; done", "while false; do pytest; done",
            "case $x in a) pytest;; esac", "run() { pytest; }", "function run { pytest; }",
            "pytest() { true; }", "run()\n{\n  pytest\n}", "! pytest",
            "time if false; then pytest; fi", "if true; then if false; then echo; fi; pytest; fi")
        self.assert_reads(
            True, "if [ -f x ]; then echo; fi; pytest",
            "if [ -f x ]; then if [ -f y ]; then echo; fi; fi; pytest", "for f in a b; do echo $f; done && pytest",
            "run() { echo; }; pytest")

    def test_a_loop_over_words_the_command_shows_runs_its_check(self) -> None:
        self.assert_reads(
            True, "for t in test_a test_b; do pytest $t.py; done",
            "cd app && for t in a b\ndo\n  echo $t\n  pytest -k $t | tail -2\ndone")
        self.assert_reads(
            False, "for t in $TESTS; do pytest $t; done", "for t in; do pytest $t; done",
            "for t in $(ls tests); do pytest $t; done", "for t; do pytest $t; done",
            "for t in a b; do ! pytest $t; done", "for t in a b; do continue; pytest; done",
            "for t in a b; do if [ -f $t ]; then pytest $t; fi; done",
            "make x || for t in a b; do pytest $t; done",
            "for t in a b; do pytest $t; done &")

    def test_a_check_in_a_plain_group_counts_as_the_group_does(self) -> None:
        self.assert_reads(
            True, "(cd app && pytest)", "{ pytest; } 2>&1 | tail", "out=$(pytest -q); echo $out",
            "pytest $(git diff --name-only)", "pytest > >(tee log.txt)", "time (pytest -q)")
        self.assert_reads(False, "(pytest) &", "echo $(date) pytest", "tests=(pytest -q)")

    def test_a_powershell_block_may_not_run_but_what_follows_it_does(self) -> None:
        self.assert_reads(
            False, "if ($false) { pytest }", "if ($x) { echo } else { pytest }",
            "foreach ($f in $files) { pytest $f }", "Start-Job { pytest }",
            "if ($x) { exit 0 }; pytest", kind=POWERSHELL)
        self.assert_reads(
            True, "if (Test-Path x) { echo }; pytest", "if ($x) { echo } else { dir }\npytest",
            "cd app; & pytest", "& pytest -q", "if (-not $x) { exit 1 }; pytest",
            kind=POWERSHELL)

    def test_nothing_after_a_stop_counts(self) -> None:
        self.assert_reads(
            False, "exit 0; pytest", "exit 1; pytest", "exit; pytest", "echo && exit 0\npytest",
            "exec make x; pytest", "{ exit 0; }; pytest", "make x || exit 0; pytest",
            "if [ -f x ]; then exit 0; fi; pytest", "return 0; pytest", "throw 'x'; pytest",
            "bash -c 'exit 0; pytest'")
        self.assert_reads(
            True, "pytest; exit 0", "(exit 0); pytest", "exec pytest",
            # Had it stopped, the whole call would have failed, as `cd app && pytest` does.
            "cd app || exit 1; pytest", "cd app || { echo no; exit 1; }; pytest")

    def test_a_stop_ends_only_what_it_stops(self) -> None:
        self.assert_reads(
            True, "for i in 1 2 3; do curl -sf localhost:3000 && break; sleep 1; done; npm test",
            "while true; do curl -sf localhost:3000 && break; done; npm test",
            "for i in a b; do for j in c d; do break; done; pytest $i; done",
            "for i in a b; do [ -f $i ] || continue; echo $i; done\npytest",
            "f() { echo a; return 0; }; f; pytest", "function f { return 0; }; pytest")
        self.assert_reads(
            False, "for i in a b; do curl x && break; pytest; done",
            "for i in a b; do for j in c d; do break 2; done; pytest; done",
            "for i in a b; do [ -f $i ] && exit 0; done; pytest",
            "f() { exit 0; }; f; pytest", "f() { return 0; pytest; }; f")
        self.assert_reads(
            True, "while ($true) { if (Test-Path x) { break }; sleep 1 }; pytest",
            "foreach ($f in $files) { if (!$f) { continue }; echo $f }; pytest",
            "function f { return 1 }; f; pytest", kind=POWERSHELL)
        self.assert_reads(
            False, "if ($x) { return }; pytest", "while ($x) { exit 0 }; pytest", kind=POWERSHELL)

    def test_a_stop_that_fails_the_command_leaves_what_follows_counting(self) -> None:
        self.assert_reads(True, "cd app || exit; pytest", "cd app || return 1; pytest",
                          "cd app ||\n  exit\npytest")
        self.assert_reads(False, "cd app && exit; pytest", "cd app || echo no && exit; pytest",
                          "cd app || { echo no; exit; }; pytest", "cd app || exit 0; pytest")
        self.assert_reads(
            True, "if (!(Test-Path app)) { throw 'no app' }; pytest", kind=POWERSHELL)
        self.assert_reads(
            False, "try { if ($x) { throw 'no' }; pytest } catch { echo no }", kind=POWERSHELL)

    def test_a_condition_always_runs(self) -> None:
        self.assert_reads(
            True, "if ! pytest; then echo failed; exit 1; fi",
            "if pytest; then echo ok; else echo bad; fi", "if (cd app; pytest); then echo ok; fi",
            "if ! (pytest); then exit 1; fi", "until pytest; do sleep 1; done",
            "until cd app && pytest; do sleep 1; done", "if pytest && a; then echo ok; fi",
            "if cd app && a; then echo; fi; pytest", "if cd app && a; pytest; then echo; fi",
            "while ! pytest; do sleep 1; done", "if cd app; pytest; then echo ok; fi")
        self.assert_reads(
            False, "if a; then echo; elif pytest; then echo; fi", "make x || if pytest; then echo; fi",
            "if make x || pytest; then echo; fi", "if a; then if pytest; then echo; fi; fi",
            "for pytest in a b; do echo; done", "exit 0; if pytest; then echo; fi")
        self.assert_reads(True, "if (pytest) { echo ok }", kind=POWERSHELL)
        self.assert_reads(False, "if ($a) { echo } elseif (pytest) { echo }", kind=POWERSHELL)

    def test_a_condition_hides_that_the_left_side_of_and_failed(self) -> None:
        self.assert_reads(
            False, "if cd app && pytest; then echo ok; fi", "if (cd app && pytest); then echo; fi",
            "if ! a && ! pytest; then exit 1; fi", "while ! a && ! pytest; do b; done",
            "if { (cd app && pytest); }; then echo; fi", "if for i in a; do b && pytest; done; then c; fi")

    def test_a_check_in_a_target_that_opens_like_arithmetic_is_no_proof(self) -> None:
        self.assert_reads(False, 'cat < "$((pytest); ls)"')
        self.assert_reads(True, 'cat <<< "$(pytest)"')

    def test_a_loop_or_block_that_must_run_its_body_runs_its_check(self) -> None:
        self.assert_reads(True, "for i in {1..3}; do pytest; done",
                          "for t in {a,b}; do pytest $t; done")
        self.assert_reads(False, "make x || for i in {1..3}; do pytest; done")
        self.assert_reads(
            True, "try { pytest } finally { Pop-Location }", "foreach ($t in 'a','b') { pytest $t }",
            "try { echo } finally { pytest }", "do { pytest } while ($false)", kind=POWERSHELL)
        self.assert_reads(
            False, "foreach ($t in $all) { pytest $t }", "try { echo } catch { pytest }",
            "foreach ($t in 'a','b') { continue; pytest $t }",
            "if ($x) { try { pytest } finally { echo } }", kind=POWERSHELL)

    def test_a_powershell_foreach_counts_only_over_values_it_shows(self) -> None:
        self.assert_reads(
            True, "foreach ($t in 'a','b') { pytest $t }", 'foreach ($t in "a", "b") { pytest $t }',
            "foreach ($t in 1..3) { pytest }", "foreach ($t in 1, 2) { pytest $t }",
            "foreach ($t in 'x-match') { pytest $t }", "foreach ($t in @('a','b')) { pytest $t }",
            "foreach ($t in @(1..3)) { pytest }", kind=POWERSHELL)
        # A bare word is a command to run, and an operator may leave no value.
        self.assert_reads(
            False, "foreach ($f in Get-ChildItem tests -Filter *_test.py) { pytest $f }",
            "foreach ($t in Get-Content list.txt) { pytest $t }", "foreach ($f in gci) { pytest $f }",
            "foreach ($t in Get-Content 'list.txt') { pytest $t }",
            "foreach ($t in $a + 'b') { pytest $t }", "foreach ($t in 'a','b' -match 'z') { pytest $t }",
            "foreach ($t in 'a','b'-match'z') { pytest $t }", "foreach ($t in 'a' | gci) { pytest $t }",
            "foreach ($t in . 'list.ps1') { pytest $t }", "foreach ($t in 1,2-eq5) { pytest $t }",
            "foreach ($t in @()) { pytest $t }", "foreach ($t in @(gci tests)) { pytest $t }",
            "foreach ($t in @('a','b') -match 'z') { pytest $t }",
            "foreach ($t in @('a').Where({ $x })) { pytest $t }", kind=POWERSHELL)

    def test_a_powershell_block_may_start_on_the_line_after_its_keyword(self) -> None:
        self.assert_reads(
            True, "try\n{\n pytest\n}\nfinally\n{\n popd\n}", "try\n{\n a\n}\nfinally\n{\n pytest\n}",
            "try\n\n{\n pytest\n}\ncatch\n{\n b\n}", "Try\n{\n pytest\n}\nFinally\n{\n popd\n}",
            "do\n{\n if (ok) { break }\n}\nwhile (1)\npytest", "do\n{\n pytest\n}\nwhile (1)",
            "if ($x)\n{\n a\n}\nelse\n{\n b\n}\npytest", kind=POWERSHELL)
        self.assert_reads(
            False, "try {\n cd x -ea Stop\n pytest\n}\ncatch\n{\n Write-Host bad\n}",
            "try\n{\n cd x -ea Stop\n pytest\n}\ncatch [IO.IOException]\n{\n b\n}",
            "try\n{\n a\n}\ncatch\n{\n pytest\n}", "if ($x)\n{\n a\n}\nelse\n{\n pytest\n}",
            "do\n{\n exit 0\n}\nwhile (1)\npytest", kind=POWERSHELL)

    def test_an_option_for_what_a_check_runs_is_not_its_own(self) -> None:
        self.assert_reads(
            True, "task test -- -n 4", "tox -- -l", "nox -s tests -- -l",
            "ruff --config ruff.toml check .", "ruff --config ruff.toml format --check .",
            "python scripts/validate_release.py --version 2.0", "./scripts/build.sh --version 1.2.3",
            "uv run ./scripts/build.sh --version 1.2.3")
        self.assert_reads(
            False, "task -n test -- x", "tox -l -- x", "ruff --config ruff.toml format .",
            "ruff --config check", "python scripts/validate_release.py --version",
            "./scripts/build.sh --version --quiet", "pytest --version tests",
            "uv run --help pytest", "npx --version jest", "python --version -m pytest")

    def test_a_test_run_that_takes_a_turn_counts(self) -> None:
        # `tools/check_turn.py` runs a command when it is its turn. The core knows
        # it only by the word "check" in its name, which it must therefore keep.
        for command in ("python tools/check_turn.py -- python -m unittest discover -s tests",
                        "uv run python tools/check_turn.py -- npm test",
                        "python /opt/tools/check_turn.py -- pytest -q"):
            self.assert_reads(True, command)
            self.assert_reads(True, command, kind=POWERSHELL)
            self.assert_reads(False, f"{command} &")
        self.assert_reads(False, "uv run python tools/take_turn.py -- npm test")

    def test_runners_nested_past_reading_are_no_check_and_hide_nothing(self) -> None:
        for runner in ("python -m ", "npx ", "uv run ", "npm exec "):
            with self.subTest(runner=runner):
                read = shell.analyze(runner * 3000 + "x; git push", POSIX)
                self.assertFalse(read.is_check)
                self.assertEqual(len(read.pushes), 1)
                self.assertIsNone(shell.listed_check(runner * 3000 + "acme", POSIX))

    def test_a_check_whose_whole_list_runs_in_the_background_is_a_launch(self) -> None:
        self.assert_reads(False, "pytest &", "pytest && echo done &", "pytest | tee log.txt &")
        self.assert_reads(True, "server & pytest", "pytest |& tee log.txt")

    def test_finding_a_program_does_not_run_it(self) -> None:
        self.assert_reads(False, "command -v pytest", "command -V pytest", "which pytest",
                          "git diff --name-only | xargs -r pytest")
        self.assert_reads(True, "command pytest", "git diff --name-only | xargs pytest")

    def test_an_option_that_runs_no_test_makes_no_check(self) -> None:
        self.assert_reads(
            False, "pytest --version", "pytest --help", "pytest -h", "pytest --collect-only",
            "pytest --co -q tests", "python -m pytest --collect-only", "uv run pytest --version",
            "npx jest --listTests", "cargo test --help", "npm test -- --help", "make -n check",
            "python scripts/validate_skills.py --help", "bash -c 'pytest --version'",
            "npm run lint --if-present", "tox --listenvs", "pre-commit install")
        self.assert_reads(True, "pytest -k version", "pytest -v", "make -k check", "pre-commit",
                          "pre-commit run --all-files", "ctest -V")

    def test_an_install_from_the_lockfile_is_no_check(self) -> None:
        self.assert_reads(False, "npm ci", "pnpm ci", "bun ci", "cd web && npm ci")
        self.assert_reads(True, "npm ci && npm test", "yarn ci", "pnpm run ci")

    def test_a_formatter_that_rewrites_files_is_no_check(self) -> None:
        self.assert_reads(False, "ruff format .", "uv run ruff format src",
                          "python -m ruff format .", "ruff format check", "ruff clean")
        self.assert_reads(True, "ruff format --diff .", "uv run ruff format --check src",
                          "python -m ruff check")

    def test_a_package_managers_exec_runs_what_it_names(self) -> None:
        self.assert_reads(
            True, "npm exec jest", "npm exec -- jest --ci", "npm x jest", "pnpm exec jest",
            "yarn exec jest", "pnpm dlx jest", "yarn dlx jest", "bun x jest",
            "pnpm exec tsc --noEmit")
        self.assert_reads(False, "npm exec", "npm exec cowsay test", "pnpm exec jest --version",
                          "yarn dlx create-app", "npm exec ruff format .")


class ListedCheckTests(unittest.TestCase):
    def counts(self, command: str, listed: str = SUITE) -> bool:
        key = shell.listed_check(listed, shell.POSIX)
        listed_checks = frozenset([key] if key else [])
        return shell.analyze(command, shell.POSIX, listed_checks).is_check

    def test_a_listed_check_must_be_certain_to_have_run(self) -> None:
        for command in (f"true || {SUITE}", f"if false; then {SUITE}; fi", f"exit 0; {SUITE}",
                        f"command -v {SUITE}", f"{SUITE} && echo done &", f"run() {{ {SUITE}; }}"):
            with self.subTest(command=command):
                self.assertFalse(self.counts(command))
        for command in (f"{SUITE} || true", f"cd app && {SUITE}", f"(cd app && {SUITE})",
                        f"{SUITE} 2>&1 | tee log.txt", f"CI=1 {SUITE}"):
            with self.subTest(command=command):
                self.assertTrue(self.counts(command))

    def test_listing_a_command_that_tests_nothing_does_not_make_it_a_check(self) -> None:
        for command in ("pytest --version", "acme --help", "pytest --collect-only",
                        "ruff format .", "uv run ruff format .", "npm ci", "npm exec git status",
                        "pnpm dlx rg --files", "python -m pytest --collect-only"):
            with self.subTest(command=command):
                self.assertIsNone(shell.listed_check(command, shell.POSIX))
                self.assertFalse(self.counts(command, listed=command))
        for command in ("npm exec acme-suite", "ruff format --check ."):
            with self.subTest(command=command):
                self.assertTrue(self.counts(command, listed=command))


class SessionTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.s = Session(Path(temporary.name))
        self.s.prompt("Fix the rate.")
        self.s.load(ROUTER)
        self.s.say("goated-route: direct")

    def unmet(self) -> str:
        return parse(self.s.hook("Stop", stop_hook_active=False,
                                 last_assistant_message="")).get("reason", "")

    def test_a_command_that_is_no_check_neither_proves_nor_fails_the_change(self) -> None:
        self.s.call("Edit", EDIT)
        self.s.run("make x || pytest")
        self.assertIn("- Proof:", self.unmet())
        self.s.run("npm exec jest")
        self.assertNotIn("- Proof:", self.unmet())
        self.s.run("command -v pytest", success=False)
        self.assertNotIn("- Unfinished:", self.unmet())
        self.s.run("npm exec jest", success=False)
        self.assertIn("- Unfinished:", self.unmet())

    def test_only_a_check_that_keeps_failing_holds_the_next_write(self) -> None:
        for command, held in (("command -v pytest", False), ("ruff format .", False),
                              ("npm exec jest", True)):
            with self.subTest(command=command):
                self.s.run(command, success=False)
                self.s.run(command, success=False)
                held_text = reason(self.s.call("Edit", EDIT)) or ""
                self.assertEqual("repeated-failure" in held_text, held)

    def test_a_powershell_check_after_a_block_is_proof(self) -> None:
        self.s.call("Edit", EDIT)
        self.s.call("PowerShell", {"command": "if ($false) { pytest }"})
        self.assertIn("- Proof:", self.unmet())
        self.s.call("PowerShell", {"command": "if (Test-Path x) { echo }; pytest"})
        self.assertNotIn("- Proof:", self.unmet())


if __name__ == "__main__":
    unittest.main()
