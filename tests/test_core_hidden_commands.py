"""A command a shell runs from inside text is seen as the plain one is, and
text no shell runs stays data (Ticket 179).

A substitution inside a word, a heredoc's body, and text handed to another
shell each run commands. `echo "$(git push --force origin main)"` once met no
gate. The other half matters as much: a message, a search or a file that only
mentions a push must never be held as one.
"""

from __future__ import annotations

import tempfile
import time
import unittest
from pathlib import Path

from claude_code_adapter_support import ROUTER, Session, decision, reason

from goated_core import shell
from goated_core.events import POSIX, POWERSHELL

PUSH = "git push --force origin main"
# Each form holds `{0}` where the shell runs a command. The first three groups
# are the ticket's table; "alike" holds close relatives of its forms.
BASH_FORMS = {
    "substitution": (
        'echo "$({0})"', 'X="$({0})"', "echo `{0}`", 'echo "`{0}`"', "X=`{0}`",
        "echo ${{x:-$({0})}}", "cat <<EOF\n$({0})\nEOF",
    ),
    "hides what follows": (
        'echo "$(echo "it\'s")"; {0}', "echo ${{x:-'a}}'}}; {0}", 'echo ${{x:-"a}}"}}; {0}',
    ),
    "handed to a shell": (
        "bash -c '{0}'", "eval '{0}'", "bash <<EOF\n{0}\nEOF", "bash <<'EOF'\n{0}\nEOF",
        "bash <<< '{0}'", "echo '{0}' | bash",
    ),
    "alike": (
        'echo "a $(echo "$({0})") b"', 'echo "$(ls; {0})" done', "cat <<EOF\n`{0}`\nEOF",
        "cat <<-EOF\n\tit's \"$({0})\n\tEOF", "cat > notes.md <<EOF\n$({0})\nEOF",
        'echo "$(ls # it\'s\n)"; {0}', 'echo "$(ls # it\'s\n{0}\n)"',
        "echo \"$(cat <<'EOF'\nit's 1) a \"quote\nEOF\n)\"; {0}",
        "echo \"$(cat <<'EOF'\nit's (\nEOF)\"; {0}",
        # In a `$( )` or `<( )`, the `)` of a plain group may follow the delimiter too.
        "echo $(cat <<E\nx\nE)\n{0}", "echo $( (cat <<E\nx\nE)\n{0})",
        "echo \"$( (cat <<E\nx\nE)\n{0})\"", "diff <(cat <<E\nx\nE) b; {0}",
        'echo "$(case "$x" in a) echo "it\'s";; esac)"; {0}', 'echo "$((1 + $({0})))"',
        "echo $((1 + `{0}`))", "echo $((1 << 2))\n{0}", "(( x = $({0}) ))",
        'bash -lc "{0}"', "bash -euo pipefail -c '{0}'", "sh -c '{0}'", "sudo -u x bash -c '{0}'",
        "eval {0}", "/bin/bash -c '{0}'", "bash -c \"bash -c '{0}'\"", 'bash -c "cd $DIR && {0}"',
        "bash -c \"$(cat <<'EOF'\n{0}\nEOF\n)\"", "bash -s x <<'EOF'\n{0}\nEOF",
        "cat <<'EOF' | sh\n{0}\nEOF", "printf '{0}\\n' | sh", "printf '%s\\n' '{0}' | sh",
        "bash <<EOF\necho \"\\$({0})\"\nEOF", 'powershell -Command "{0}"', "pwsh -c '{0}'",
        "powershell '{0}'", "echo '{0}' | pwsh -Command -",
    ),
}
POWERSHELL_FORMS = {
    "substitution": ('echo "$({0})"',),
    "hides what follows": (
        "<# it's #> {0}", "echo --% '; x\n{0}", "$x = @' \nit's\n'@\n{0}",
    ),
    "handed to a shell": ("iex '{0}'",),
    "alike": (
        '$x = @"\n$({0})\n"@', 'echo "a $(echo "$({0})")"', 'echo "$(ls # it\'s\n)"; {0}',
        'echo "$(ls <# it\'s #>)"; {0}', "$x = $(({0}))", "(({0}) -replace '\\)', '')",
        "echo a <# it's\n#>; {0}", "echo --% ' | {0}",
        "Invoke-Expression -Command '{0}'", "'{0}' | iex", "@'\n{0}\n'@ | iex",
        "bash -c '{0}'", "powershell -NoProfile -Command '{0}'", "'{0}' | bash",
    ),
}
FORMS = ((POSIX, BASH_FORMS), (POWERSHELL, POWERSHELL_FORMS))

# Commands that run no push and no commit, though their text names one.
BASH_DATA = (
    "echo 'git push'", 'echo "git push"', 'grep "git push" file', 'echo "\\$(git push)"',
    'echo "\\`git push\\`"', "echo \\`git push\\`", "echo '$(git push)' '`git push`'",
    "cat > a.md <<EOF\ngit push\nEOF", "cat > a.md <<'EOF'\n$(git push) `git push`\nEOF",
    "cat > a.md <<EOF\n\\$(git push) \\`git push\\`\nEOF", "cat <<\\EOF\n$(git push)\nEOF",
    "echo $((git - push))", 'echo "$((git > push))"', "echo ${x:-git push}", "ls # $(git push)",
    "echo 'git push' | grep push", "echo 'git push' | tee notes.txt", "echo 'git push' > run.sh",
    "bash run.sh 'git push'", "bash run.sh <<< 'git push'", "echo 'git push' | bash run.sh",
    "bash -c 'echo \"git push\"'", "bash -c 'grep \"git push\" file'", 'bash -c "$CMD"',
    "bash -n <<'EOF'\ngit push\nEOF", "cat <<'EOF' | grep push\ngit push\nEOF",
    "python - <<'EOF'\nprint('git push')\nEOF", "echo \"$(grep 'git push' a.md)\"",
    "gh pr view 3 --json body -q \"$(echo '.body | test(\"git push\")')\"",
)
POWERSHELL_DATA = (
    "echo 'git push'", 'echo "git push"', 'echo "`$(git push)"', 'echo "`git push`"',
    "echo '$(git push)'", "<# git push #> ls", "ls # git push", "$x = @'\n$(git push)\n'@",
    '$x = @"\n`$(git push)\n"@', "echo --% $(git push); git push", "Select-String 'git push' a.md",
    "iex $cmd", "'git push' | Out-File notes.txt",
)
# Commits and pull requests whose message mentions a push: their own action only.
MESSAGE = "Explain git push --force\n\nIt's (mostly) \"git commit\" text; git push\nruns `later`."
COMMITS = (
    f"git commit -m \"$(cat <<'EOF'\n{MESSAGE}\nEOF\n)\"",
    f"git commit -m \"$(cat <<'EOF'\n{MESSAGE}\nEOF)\"",
    f"git add -A && git commit -F - <<'EOF'\n{MESSAGE}\nEOF",
    "git commit -m 'Explain git push --force' -m 'And `git push`'",
    'git commit -m "Explain \\`git push --force\\` and \\$(git push)"',
)


def facts(command: str, kind: str) -> tuple[int, bool, bool]:
    read = shell.analyze(command, kind)
    return len(read.pushes), read.commit, "src" in read.write_targets


class SeenTests(unittest.TestCase):
    def test_what_a_shell_runs_from_inside_text_is_seen(self) -> None:
        for kind, groups in FORMS:
            for group, forms in groups.items():
                for form in forms:
                    with self.subTest(group=group, form=form, kind=kind):
                        self.assertEqual(facts(form.format(PUSH), kind), (1, False, False))
                        self.assertEqual(facts(form.format("git commit -m x"), kind),
                                         (0, True, False))
                        self.assertEqual(facts(form.format("rm -rf src"), kind), (0, False, True))

    def test_a_command_beside_the_hidden_one_is_still_seen(self) -> None:
        for kind, groups in FORMS:
            for form in (form for forms in groups.values() for form in forms):
                with self.subTest(form=form, kind=kind):
                    self.assertIn("src", shell.analyze(
                        f"rm -rf src\n{form.format('ls')}\n", kind).write_targets)
                    self.assertEqual(facts(f"{form.format('ls')}\n{PUSH}", kind)[0], 1)

    def test_a_hidden_pushs_own_words_are_read(self) -> None:
        for command in ('echo "$(git push -f fork a:b)"', "bash -c 'git push -f fork a:b'",
                        "echo git push -f fork a:b | bash"):
            with self.subTest(command=command):
                push, = shell.analyze(command, POSIX).pushes
                self.assertEqual((push.remote, push.refspecs, push.force), ("fork", ["a:b"], True))

    def test_a_dry_run_inside_text_is_still_no_push(self) -> None:
        self.assertEqual(facts('echo "$(git push --dry-run)"', POSIX), (0, False, False))


class DataTests(unittest.TestCase):
    def test_text_no_shell_runs_is_data(self) -> None:
        for kind, commands in ((POSIX, BASH_DATA), (POWERSHELL, POWERSHELL_DATA)):
            for command in commands:
                with self.subTest(command=command, kind=kind):
                    read = shell.analyze(command, kind)
                    self.assertEqual((read.pushes, read.commit), ([], False))

    def test_a_message_that_mentions_a_push_is_only_a_commit(self) -> None:
        for command in COMMITS:
            with self.subTest(command=command):
                self.assertEqual(facts(command, POSIX), (0, True, False))

    def test_a_message_from_a_heredoc_is_read_whole(self) -> None:
        for command in COMMITS[:3]:
            with self.subTest(command=command):
                self.assertEqual(shell.analyze(command, POSIX).commit_message, MESSAGE)

    def test_a_heredoc_in_a_plain_group_ends_only_at_its_delimiter_alone(self) -> None:
        body = "Every (a) word\ngit push"
        for command in (f"(git add -A\ngit commit -F - <<E\n{body}\nE\n)",
                        f"cd app && (git commit -F - <<'E'\n{body}\nE\n) && ls"):
            with self.subTest(command=command):
                read = shell.analyze(command, POSIX)
                self.assertEqual((read.commit_message, read.pushes), (body, []))

    def test_a_pull_request_body_that_mentions_a_push_opens_only_the_pull_request(self) -> None:
        read = shell.analyze(
            f"gh pr create --base main --title x --body \"$(cat <<'EOF'\n{MESSAGE}\nEOF\n)\"", POSIX)
        self.assertEqual((len(read.pull_requests), read.pushes, read.commit), (1, [], False))
        self.assertEqual(read.pull_requests[0].base, "main")

    def test_arithmetic_and_what_a_shell_prints_write_nothing(self) -> None:
        for command in ("echo $((a > b))", 'echo "$((a > b))"', 'echo "$(( (a) > (b) ))"',
                        "(( a > b ))", 'echo "$(echo "a > b")"', "bash -c 'echo \"a > b\"'"):
            with self.subTest(command=command):
                self.assertFalse(shell.analyze(command, POSIX).writes)

    def test_an_unclosed_expansion_makes_no_command_of_the_text_after_it(self) -> None:
        # Bash refuses such a command, so it runs nothing.
        for command in ('echo "$(ls\ngit push', "echo \"`ls\ngit push", "cat <<EOF\n$(ls\ngit push\nEOF"):
            with self.subTest(command=command):
                self.assertEqual(shell.analyze(command, POSIX).pushes, [])


class AroundTests(unittest.TestCase):
    """What the reading says about the command around a hidden one."""

    def test_a_hidden_check_proves_nothing_new(self) -> None:
        # What counts as a check is Ticket 170's: only `bash -c` hands one on.
        for command in ('echo "$(pytest)"', "echo `pytest`", "eval pytest", "bash <<< pytest",
                        "echo pytest | bash"):
            with self.subTest(command=command):
                self.assertFalse(shell.analyze(command, POSIX).is_check)
        self.assertTrue(shell.analyze("bash -c 'pytest'", POSIX).is_check)

    def test_a_check_after_a_hidden_write_proves_it_as_it_would_the_plain_one(self) -> None:
        for command in ("bash -c 'sed -i s/a/b/ src/a.py' && pytest",
                        "bash -c 'sed -i s/a/b/ src/a.py && pytest'"):
            with self.subTest(command=command):
                read = shell.analyze(command, POSIX)
                self.assertEqual((read.write_targets, read.unchecked_targets), (["src/a.py"], []))
        read = shell.analyze("bash -c 'pytest && sed -i s/a/b/ src/a.py'", POSIX)
        self.assertEqual(read.unchecked_targets, ["src/a.py"])

    def test_a_substitution_leaves_the_command_around_it_as_it_was(self) -> None:
        read = shell.analyze('cat a.md && echo "$(date; id)"', POSIX)
        self.assertEqual(read.whole_prints, ["a.md"])
        moved = shell.analyze('cd /elsewhere && echo "$(cd ./sub; ls)" && rm a', POSIX)
        self.assertEqual(moved.write_targets, ["/elsewhere/a"])

    def test_a_hidden_write_is_placed_in_the_folder_it_runs_in(self) -> None:
        for command in ('cd /elsewhere && echo "$(rm a)"', "cd /elsewhere && bash -c 'rm a'",
                        "bash -c 'cd /elsewhere && rm a'"):
            with self.subTest(command=command):
                self.assertEqual(shell.analyze(command, POSIX).write_targets, ["/elsewhere/a"])

    def test_a_substituted_file_keeps_its_whole_name(self) -> None:
        self.assertEqual(shell.analyze("rm `git ls-files a b`", POSIX).write_targets,
                         ["`git ls-files a b`"])


class CostTests(unittest.TestCase):
    def test_deep_and_unclosed_forms_are_read_in_linear_time(self) -> None:
        # Reading time that grows with the square of the command's length would
        # take minutes here, and a hook that times out lets the call through.
        bash = (('echo "$(', ')"'), ('echo "$(', ""), ("echo ${x:-$(", ")}"), ("echo `", ""),
                ('echo "$(a)" | ', ""), ('echo "$(a)"; ', ""), ("$((", "))"), ("$((", ""),
                ("cat <<EOF\n$(", ""), ("(( ", ""), ("case x in a) ", ""), ('echo "$(case x in ', ')"'),
                ("eval ", ""), ("bash -c ", ""), ("bash <<< ", ""), ('bash -c "$(', ')"'),
                ("echo a | bash; ", ""), ("W=1; ", ""), ('W=1; echo "$(a)"; ', ""), ("a && ", ""),
                ("$(cat <<E\n", ""), ("@'\n", ""), ('"', ""), ("\\", ""))
        powershell = (('echo "$(', ')"'), ('echo "$(', ""), ("<# ", ""), ("<# #> ", ""),
                      ("echo --% ", ""), ("@' \n", ""), ('@"\n$(', ""), ("iex ", ""),
                      ('iex "$(', ')"'), ("'a' | iex; ", ""))
        for kind, forms in ((POSIX, bash), (POWERSHELL, powershell)):
            for opened, closed in forms:
                with self.subTest(opened=opened, closed=closed, kind=kind):
                    started = time.process_time()
                    shell.analyze(opened * 5000 + "git push" + closed * 5000, kind)
                    self.assertLess(time.process_time() - started, 10)

    def test_nesting_past_counting_hides_no_push(self) -> None:
        for opened, closed in (('echo "$(', ')"'), ("echo ${x:-$(", ")}")):
            with self.subTest(opened=opened):
                self.assertTrue(shell.analyze(
                    opened * 500 + "git push" + closed * 500, POSIX).pushes)


class GateTests(unittest.TestCase):
    """Through the Claude Code adapter, each form meets the plain command's gate."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.s = Session(Path(temporary.name))
        self.s.prompt("Tidy the notes.")
        self.s.load(ROUTER)
        self.s.say("goated-route: direct")

    def first_line(self, tool: str, command: str) -> str:
        held = self.s.call(tool, {"command": command})
        self.assertEqual(decision(held), "deny")
        return reason(held).splitlines()[0]

    def test_a_hidden_push_or_commit_meets_its_own_gate(self) -> None:
        for command, gate in ((PUSH, "hard-limit"), ("git commit -m x", "commit")):
            for (_, groups), tool in zip(FORMS, ("Bash", "PowerShell")):
                for form in (form for group, forms in groups.items() if group != "alike"
                             for form in forms):
                    with self.subTest(form=form, command=command):
                        self.assertEqual(self.first_line(tool, form.format(command)),
                                         f"goated-hold: {gate} | strict")

    def test_text_that_mentions_a_push_is_let_through(self) -> None:
        for tool, commands in (("Bash", BASH_DATA[:5]), ("PowerShell", POWERSHELL_DATA[:5])):
            for command in commands:
                with self.subTest(command=command):
                    self.assertEqual(decision(self.s.call(tool, {"command": command})), "pass")

    def test_a_commit_that_mentions_a_push_meets_only_the_commit_hold(self) -> None:
        held = reason(self.s.call("Bash", {"command": COMMITS[0]}))
        self.assertIn("goated-hold: commit | strict", held)
        self.assertNotIn("hard-limit", held)


if __name__ == "__main__":
    unittest.main()
