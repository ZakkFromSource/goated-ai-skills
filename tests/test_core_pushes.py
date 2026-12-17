"""The `hard-limit` gate: a push past the hard limits is held at every tier
(Ticket 140, spec R6).

Each test drives the shared core's Python call with an event-model request
in a real git checkout whose remote-tracking refs are written locally, as a
clone or fetch records them; no remote is ever reached.
"""

from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

from claude_code_adapter_support import git_branch_with_change

from goated_core import request as core_request
from goated_core import shell

ROUTED = [
    {"type": "call", "call": {"kind": "skill_load", "id": "load", "skill": "using-goated-ai-skills"},
     "result": {"ok": True}},
    {"type": "reply_text", "text": "goated-route: direct"},
]


class PushTestCase(unittest.TestCase):
    """A checkout on branch `feature`, with `origin/main` as the remote's
    default branch and `origin/shared` as another branch it has."""

    remote_branches: tuple[str, ...] = ("shared",)

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        root = Path(self._tmp.name)
        self.project = root / "project"
        git_branch_with_change(self.project, 1, remote_head=True,
                               remote_branches=self.remote_branches,
                               origin_url="https://example.invalid/o/r.git")
        self.settings = core_request.Settings(root / "state")
        self.turns: list[dict] = []
        self.calls = 0

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def prompt(self, text: str = "Ship the feature.", author: str = "person") -> None:
        self.turns.append({"key": f"t{len(self.turns) + 1}",
                           "opener": {"type": "prompt", "author": author, "text": text},
                           "entries": list(ROUTED)})
        self._decide({"type": "prompt_submitted"})

    def push(self, command: str, ok: bool = True, shell_kind: str = "posix",
             agent: dict | None = None) -> dict:
        """Judge `command`, then record it as run (or as held) in the turn."""

        self.calls += 1
        call = {"kind": "shell_command", "id": f"c{self.calls}", "command": command,
                "shell": shell_kind}
        decision = self._decide({"type": "pending_call", "call": call}, agent)
        held = decision["decision"] == "hold"
        result = {"ok": False, "held": True, "output": "held"} if held else {"ok": ok}
        self.turns[-1]["entries"].append({"type": "call", "call": call, "result": result})
        return decision

    def git(self, *args: str) -> None:
        subprocess.run(["git", *args], cwd=self.project, check=True, capture_output=True)

    def _decide(self, event: dict, agent: dict | None = None) -> dict:
        return core_request.decide({
            "event_model": 5,
            "session": {"id": "s1", "agent": agent or {"role": "main"}},
            "project": {"folders": [self.project.as_posix()],
                        "working_folder": self.project.as_posix(),
                        "home": self.project.parent.as_posix(), "installed_skills": []},
            "turns": self.turns,
            "event": event,
        }, self.settings)

    def assert_held(self, decision: dict, *phrases: str) -> None:
        self.assertEqual([(h["gate"], h["kind"]) for h in decision["holds"]],
                         [("hard-limit", "strict")], decision)
        for phrase in phrases:
            self.assertIn(phrase, decision["holds"][0]["text"])

    def assert_allowed(self, decision: dict) -> None:
        self.assertEqual(decision["decision"], "allow", decision)


class HoldTests(PushTestCase):
    def test_a_force_push_to_a_shared_branch_is_held(self) -> None:
        self.prompt()
        self.assert_held(self.push("git push --force origin shared"),
                         '"shared"', '"force-push to shared"')

    def test_a_push_to_the_default_branch_is_held(self) -> None:
        self.prompt()
        self.assert_held(self.push("git push origin main"), '"main"', '"push to main"')

    def test_every_force_spelling_counts(self) -> None:
        self.prompt()
        for command in ("git push -f origin shared", "git push origin +shared",
                        "git push --force-with-lease origin shared",
                        "git push --force-with-lease=shared:abc origin shared",
                        "git push origin --delete shared", "git push origin :shared",
                        "git push -fu origin shared", "git -C . push --force origin shared"):
            with self.subTest(command=command):
                self.assert_held(self.push(command))

    def test_a_refspec_names_its_destination(self) -> None:
        self.prompt()
        self.assert_held(self.push("git push origin feature:main"), '"main"')
        self.assert_held(self.push("git push origin HEAD:refs/heads/main"), '"main"')

    def test_a_bare_push_pushes_the_current_branch(self) -> None:
        self.git("checkout", "-q", "main")
        self.prompt()
        self.assert_held(self.push("git push"), '"main"')

    def test_a_branch_that_cannot_be_read_is_held_until_it_is_named(self) -> None:
        self.git("checkout", "-q", "--detach")
        self.prompt()
        self.assert_held(self.push("git push"), "cannot be read", "git push <remote> <branch>")
        self.assert_allowed(self.push("git push origin HEAD:feature"))

    def test_pushing_every_branch_includes_the_default_branch(self) -> None:
        self.prompt()
        for command in ("git push --all origin", "git push --mirror origin",
                        "git push origin 'refs/heads/*:refs/heads/*'"):
            with self.subTest(command=command):
                self.assert_held(self.push(command), '"main"')

    def test_a_push_in_a_chain_is_held_as_a_whole(self) -> None:
        self.prompt()
        self.assert_held(self.push("git fetch -q && git push origin feature; git push origin main"))

    def test_a_powershell_push_is_read_too(self) -> None:
        self.prompt()
        self.assert_held(self.push("git push origin main", shell_kind="powershell"))

    def test_without_the_remote_default_main_and_master_are_protected(self) -> None:
        self.git("symbolic-ref", "--delete", "refs/remotes/origin/HEAD")
        self.prompt()
        self.assert_held(self.push("git push origin master"), '"master"')
        self.assert_held(self.push("git push origin main"), '"main"')

    def test_the_remote_default_names_the_protected_branch(self) -> None:
        self.git("update-ref", "refs/remotes/origin/trunk", "HEAD")
        self.git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/trunk")
        self.prompt()
        self.assert_held(self.push("git push origin trunk"), '"trunk"')
        # `main` is no longer the default, so only forcing it, a shared branch, holds.
        self.assert_allowed(self.push("git push origin main"))
        self.assert_held(self.push("git push --force origin main"), "shared")

    def test_the_matching_refspec_pushes_every_branch_both_sides_have(self) -> None:
        # `:` pushes each branch the remote also has, the default branch among them.
        self.git("branch", "-q", "shared", "main")
        self.git("branch", "-q", "main-copy")  # A local branch the remote lacks.
        self.prompt()
        self.assert_held(self.push("git push origin :"), '"main"')
        decision = self.push("git push origin +:")
        self.assert_held(decision, '"main"', 'force-push to "shared"')
        self.assertNotIn("main-copy", decision["holds"][0]["text"])

    def test_a_command_line_push_default_of_matching_is_read(self) -> None:
        self.prompt()
        self.assert_held(self.push("git -c push.default=matching push origin"), '"main"')
        self.assert_held(self.push("git -c Push.Default=matching push"), '"main"')

    def test_the_repository_config_decides_a_push_with_no_refspec(self) -> None:
        self.prompt()
        for key, value, phrase in (("push.default", "matching", '"main"'),
                                   ("remote.origin.push", "refs/heads/feature:refs/heads/main",
                                    '"main"'),
                                   ("remote.origin.mirror", "true", '"shared"')):
            with self.subTest(key=key):
                self.git("config", key, value)
                self.assert_held(self.push("git push origin"), phrase)
                self.git("config", "--unset", key)

    def test_a_push_to_a_url_is_judged_as_the_remote_with_that_url(self) -> None:
        self.prompt()
        self.assert_held(self.push("git push --force https://example.invalid/o/r.git shared"),
                         '"shared"')

    def test_a_subagent_is_held_with_no_way_to_clear_it_but_its_parent(self) -> None:
        self.prompt("Allow push to main.")
        decision = self.push("git push origin main", agent={"role": "subagent", "id": "a1"})
        self.assertEqual([h["gate"] for h in decision["holds"]], ["hard-limit"])


class NearMissTests(PushTestCase):
    def test_a_push_to_an_unprotected_branch_passes(self) -> None:
        self.prompt()
        self.assert_allowed(self.push("git push -u origin feature"))
        self.assert_allowed(self.push("git push origin shared"))

    def test_a_dry_run_passes(self) -> None:
        self.prompt()
        self.assert_allowed(self.push("git push --dry-run --force origin main"))
        self.assert_allowed(self.push("git push -n origin main"))

    def test_a_force_push_to_a_branch_the_session_created_passes(self) -> None:
        self.prompt()
        self.assert_allowed(self.push("git push -u origin feature"))
        # The push made the remote-tracking ref, as git does.
        self.git("update-ref", "refs/remotes/origin/feature", "HEAD")
        self.assert_allowed(self.push("git push --force origin feature"))
        # The fact outlasts the turn.
        self.prompt("Tidy the history.")
        self.assert_allowed(self.push("git push --force-with-lease origin feature"))

    def test_a_first_push_that_failed_does_not_make_the_branch_the_sessions(self) -> None:
        self.prompt()
        self.assert_allowed(self.push("git push -u origin feature", ok=False))
        self.git("update-ref", "refs/remotes/origin/feature", "HEAD")
        self.assert_held(self.push("git push --force origin feature"))

    def test_a_branch_an_earlier_session_pushed_counts_as_shared(self) -> None:
        self.git("update-ref", "refs/remotes/origin/feature", "HEAD")
        self.prompt()
        self.assert_held(self.push("git push --force origin feature"), '"feature"')

    def test_echoed_or_other_commands_are_not_pushes(self) -> None:
        self.prompt()
        for command in ("echo git push origin main", "git push --tags origin",
                        "git stash push -m main", "git log origin/main"):
            with self.subTest(command=command):
                self.assert_allowed(self.push(command))


class OverrideTests(PushTestCase):
    def test_a_person_names_the_branch_to_clear_the_push(self) -> None:
        for phrase in ("push to main", "Allow push to main.", "please allow push to `main`",
                       "push main"):
            with self.subTest(phrase=phrase):
                self.prompt(phrase)
                self.assert_allowed(self.push("git push origin main"))

    def test_a_force_push_needs_the_force_phrase(self) -> None:
        self.prompt("push to shared")
        self.assert_held(self.push("git push --force origin shared"))
        for phrase in ("force-push to shared", "allow force-push to shared",
                       "Allow force push to shared"):
            with self.subTest(phrase=phrase):
                self.prompt(phrase)
                self.assert_allowed(self.push("git push --force origin shared"))

    def test_the_force_phrase_also_clears_a_plain_push(self) -> None:
        self.prompt("force-push to main")
        self.assert_allowed(self.push("git push origin main"))

    def test_main_names_the_default_branch(self) -> None:
        self.git("update-ref", "refs/remotes/origin/trunk", "HEAD")
        self.git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/trunk")
        self.prompt("push to main")
        self.assert_allowed(self.push("git push origin trunk"))

    def test_a_negated_or_other_branch_phrase_does_not_clear(self) -> None:
        for phrase in ("don't push to main", "never force-push to main", "do not allow push to main",
                       "push to mainline", "push to feature"):
            with self.subTest(phrase=phrase):
                self.prompt(phrase)
                self.assert_held(self.push("git push origin main"))

    def test_a_phrase_that_is_not_a_request_does_not_clear(self) -> None:
        for phrase in ("Before you push to main, run the tests.",
                       "Should we push to main?",
                       "Wait until you push to main",
                       "Fix it without the need to push to main.",
                       "Here is what they said:\n> push to main\nThoughts?",
                       "The log:\n```\nerror: failed to push to main\n```\nWhy?",
                       "It said 'push to main' and stopped.",
                       "Look at `allow push to main` in the docs.",
                       "do NOT, under any circumstances, push to main",
                       "error: failed to push to main"):
            with self.subTest(phrase=phrase):
                self.prompt(phrase)
                self.assert_held(self.push("git push origin main"))

    def test_a_request_beside_another_clause_still_clears(self) -> None:
        for phrase in ("After the tests pass, push to main.", "Fix the typo, then push to main"):
            with self.subTest(phrase=phrase):
                self.prompt(phrase)
                self.assert_allowed(self.push("git push origin main"))

    def test_the_override_lasts_only_its_turn(self) -> None:
        self.prompt("push to main")
        self.assert_allowed(self.push("git push origin main"))
        self.prompt("Now tidy up.")
        self.assert_held(self.push("git push origin main"))

    def test_a_prompt_another_session_wrote_clears_nothing(self) -> None:
        self.prompt("push to main", author="session")
        self.assert_held(self.push("git push origin main"))


class ParseTests(unittest.TestCase):
    def pushes(self, command: str) -> list[tuple]:
        return [(p.remote, p.refspecs, p.force, p.delete, p.every)
                for p in shell.analyze(command).pushes]

    def test_options_and_their_values_are_not_refspecs(self) -> None:
        self.assertEqual(self.pushes("git push -o ci.skip --repo=up -u origin a b"),
                         [("origin", ["a", "b"], False, False, False)])
        self.assertEqual(self.pushes("git push --repo up"), [("up", [], False, False, False)])

    def test_a_dry_run_is_no_push(self) -> None:
        self.assertEqual(self.pushes("git push -nf origin main"), [])

    def test_each_push_of_a_chain_is_read(self) -> None:
        self.assertEqual(len(self.pushes("git push origin a && git push origin b")), 2)


if __name__ == "__main__":
    unittest.main()
