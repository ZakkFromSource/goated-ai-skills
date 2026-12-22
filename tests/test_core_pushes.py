"""The `hard-limit` gate: a push past the hard limits is held at every tier
(Ticket 140, spec R6).

Each test drives the shared core's Python call with an event-model request
in a real git checkout whose remote-tracking refs are written locally, as a
clone or fetch records them; no remote is ever reached.
"""

from __future__ import annotations

import subprocess
import tempfile
import time
import unittest
from pathlib import Path

from claude_code_adapter_support import git_branch_with_change

from goated_core import request as core_request
from goated_core import shell
from goated_core.overrides import parse_overrides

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
                         '"shared"', '"force-push shared to origin"')

    def test_a_push_to_the_default_branch_is_held(self) -> None:
        self.prompt()
        self.assert_held(self.push("git push origin main"), '"main"', '"push main to origin"')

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


class PlainRequestTests(PushTestCase):
    """A push asked for in ordinary words clears the hold (Ticket 169)."""

    def assert_each(self, phrases: tuple[str, ...], command: str, clears: bool) -> None:
        for phrase in phrases:
            with self.subTest(phrase=phrase, command=command):
                self.prompt(phrase)
                decision = self.push(command)
                self.assert_allowed(decision) if clears else self.assert_held(decision)

    def test_a_request_naming_main_clears_it(self) -> None:
        self.assert_each((
            "push main to origin, and can you confirm the order?",
            "push main to origin, and can you just confirm that these 6 suggested tasks "
            "(they are in the list) can they all be worked on now in parallel, or should I "
            "start them in a particular order?",
            "push everything to origin main", "push the main branch",
            "push our main branch to github", "Can you push main to origin?",
            "Could you please push to main?", "Can you fix the typo and push it to main?",
            "push to origin/main", "push to main on origin", "push it to the main branch",
            "Push my last commit to main now please.", "push main to the remote",
            "I want you to merge it and push to main", "you can push to main",
            "It's ok to push to main.", "Looks good, go ahead and push to main",
            "Tests are green so push main to origin", "- merge the branch\n- push to main",
            "push to `origin/main`", "push to **main**", "git is set up. Push main to origin!",
            "push main to origin, then start ticket 3, and what's next?",
            "push main to origin but don't push the feature branch",
            "push main to origin, but don't force-push it",
            "I said push to main", "push to main when the tests pass",
            "could you push the merged main branch to origin?", "push the merge to main",
            "1. merge ticket 169\n2. push main to origin", "Next steps: push main to origin",
            "Merge it to main and push main", "Skip the PR and push to main",
            "push to main from feature", "push the docs changes to main",
            "push main to origin\r\nthanks", "- merge it\r\n- push main to origin\r\n",
            "push\u00a0main to origin", "Describe it in the ticket, then push main to origin",
            "push main to origin. No rush.",
            "push main to origin, are the other tickets ready?",
        ), "git push origin main", True)

    def test_a_request_naming_no_branch_clears_the_checked_out_one(self) -> None:
        self.git("checkout", "-q", "main")
        self.assert_each((
            "push it, then can you check the tickets?", "go ahead and push, and what's next?",
            "push to origin", "yes, push", "push it", "Push.", "ok push", "commit and push",
            "please push the changes", "Commit this and push it up now", "Can you push it?",
            "push it to GitHub", "Can you please commit this and push?", "push the current branch",
            "you can push everything", "Let's push it.", "push it before I leave",
        ), "git push origin main", True)

    def test_a_request_naming_no_branch_clears_no_other(self) -> None:
        self.assert_each(("push it", "push to origin", "yes, push", "push everything to github"),
                         "git push origin HEAD:main", False)

    def test_a_request_naming_another_branch_does_not_clear_main(self) -> None:
        self.git("checkout", "-q", "main")
        self.assert_each((
            "push it to feature", "push main to feature", "push feature to origin",
            "push the feature branch", "push to origin feature", "push to origin/feature",
            "push the tags to origin", "push the feature branch to origin, and what's next?",
            "push the feature changes", "push it from feature", "push to origin from feature",
            "push the changes from feature to shared", "push the work for feature",
        ), "git push origin main", False)

    def test_a_named_remote_is_the_only_one_cleared(self) -> None:
        self.git("remote", "add", "upstream", "https://example.invalid/up/r.git")
        self.git("checkout", "-q", "main")
        phrases = ("push main to origin", "push to origin", "push it to origin/main")
        self.assert_each(phrases, "git push origin main", True)
        self.assert_each(phrases, "git push upstream main", False)

    def test_a_remotes_name_is_a_branch_only_when_that_branch_is_pushed(self) -> None:
        self.git("update-ref", "refs/remotes/origin/origin", "HEAD")
        self.assert_each(("force-push to origin",), "git push --force origin origin", True)
        self.assert_each(("push to origin", "force-push main to origin"),
                         "git push --force origin origin", False)

    def test_a_request_without_force_never_clears_a_force_push(self) -> None:
        self.git("checkout", "-q", "main")
        self.assert_each((
            "push main to origin", "push it", "Can you push main to origin?", "yes, push",
            "push everything to origin main",
            # A force-push names the branch whose commits it may discard.
            "force-push it", "force push", "force-push to origin", "force-push to shared",
        ), "git push --force origin main", False)
        self.assert_each(("force-push main to origin", "Can you force push to main?",
                          "go ahead and force-push to origin main"),
                         "git push --force origin main", True)

    def test_a_push_nobody_asked_for_stays_held(self) -> None:
        self.git("checkout", "-q", "main")
        self.assert_each((
            # Questions about the push itself.
            "Should we push main to origin?", "Did you push to main?",
            "what happens if I push to main?", "Should we commit, push to main, and what's next?",
            "push to main?", "push to main??", "(push to main?)", "push to main, right?",
            "push to main, or open a PR?", "push to main, and is that safe?",
            "push it, should we?", "push main to origin, what do you think?",
            "Can you push to main without approval?", "Can you push to main if the tests fail?",
            "Can you explain how you commit and push to main?", "Can we push it?",
            "Will you push to main?", "Why push to main", "Do you think you can push to main",
            "Is it ok to push to main?", "Can you explain why you push to main?",
            # Negations, before and after.
            "don't push to main", "Don't push it.", "Do not\npush to main",
            "Do not let setup.py, or anything else, push to main", "Commit, but do not push.",
            "push to main. Actually, don't.", "push it. No wait, don't push it yet.",
            "push main to origin, never mind", "push to main, but not yet",
            "Don't\r\npush to main", "> push to main\r\n", "push to main. No.",
            "push to main - or not", "push it! (don't)", "push to main; stop",
            "push to main... never mind that", "push to main\n\nJust kidding, don't do that",
            # Conditions, and a push left for later or to the person.
            "Before you push to main, run the tests", "Before you push it, run the tests.",
            "Tell me whether to push to main or not", "push to main once I approve it",
            "push to main, but only when I say so", "When I say go, push to main",
            "push to main tomorrow", "I will push it myself.", "I'll go ahead and push to main",
            "push to main later",
            # Text shown, reported or described.
            "It said 'push it'.", "The hold wants \"push main to origin\".",
            "It said ‘push to main’.", "Notes:\n> push it", "```\npush main to origin\n```",
            "~~~\npush main to origin\n~~~", "    push main to origin",
            "The docs say: push to main", "He said to commit and push to main.",
            "Write a line for the README: push main to origin",
            "Draft a script with these steps:\n- run the tests\n- push to main",
            "The last push to main broke CI.", "push to main failed", "push to main was rejected",
            "We usually commit and push to main.", "Nobody should commit and push to main.",
            "Only admins are allowed to push to main.", "Show me how this push hook works.",
            "How did the last push go? Check the push.", "Use push-to-talk.",
            "Add a flag to allow push to main", "Yes.", "ok, do it",
            "Dana: push to main", "push it, they said", "Explain these prompts:\n1. push it",
            # A push joined to a step the prompt only talks about.
            "Step 3 is commit and push to main", "In your summary you merge and push to main",
            "Could you explain, step by step, push to main?", "Do review this: push to main",
            "Add a script to commit and push to main", "Fix the job that should build and push it",
            "Make the bot commit and push to main.", "CI runs on commit and push to main.",
            "Let me commit and push to main.", "Compare squash and push to main.",
            "Before you tag, commit, and push to main, ask me", "Ask me, then push to main",
            "Do not do these:\n- push to main", "Do this once I approve:\n- push to main",
            "Do you see these steps:\n- push to main",
            "Tomorrow, push to main", "Later, push it", "push it as a PR", "push for more",
        ), "git push origin main", False)

    def test_a_request_that_rules_out_main_does_not_clear_it(self) -> None:
        self.git("checkout", "-q", "main")
        self.assert_each((
            "push it, but not to main", "push it, just not to main", "push, but to feature not main",
            "push it (to feature)", "push it as feature", "push it to origin as feature",
            "push it, but to a new branch", "push it, on a new branch",
            "push it and use a new branch", "push everything but main",
            "push everything but the main branch", "push it, but not the main branch",
            "push it, please, only to feature", "push it - under a new name",
            "push it, the feature branch", "push to main via a PR", "push it. Not to main though.",
        ), "git push origin main", False)
        self.assert_each((
            "push main, not the feature branch", "push main as we discussed", "push to main as well",
            "push main to origin, but don't open a PR",
            "push main, then make a new branch for ticket 170",
            "push main to origin as soon as the suite passes",
        ), "git push origin main", True)

    def test_a_request_for_one_remote_only_clears_no_other(self) -> None:
        self.git("remote", "add", "upstream", "https://example.invalid/up/r.git")
        self.git("checkout", "-q", "main")
        self.assert_each(("push main but only to origin", "push it, origin only"),
                         "git push upstream main", False)

    def test_a_request_taken_back_or_put_off_later_stays_held(self) -> None:
        self.git("checkout", "-q", "main")
        self.assert_each((
            "push to main. Actually, open a PR instead.", "push to main. Ask me first though.",
            "push to main. Hold on a sec.", "push to main. Forget that.", "push to main. Not yet though.",
            "push to main. Is that ok?", "push to main, pending my approval",
            "Get my approval and push to main", "push to main. Hmm, wait.",
            "push to main. Wait, let me check first.", "push to main. Only once I approve.",
            "push to main. But not until I've looked.", "push to main. I changed my mind.",
            "push to main. Sorry, I meant feature.", "push to main - actually no, feature",
            "push to main. Oops, wrong window.", "push to main\nLet's not.", "push to main, jk",
            "push to main and then tidy up. Actually, leave it.", "push to main. Ok?",
            "Show me the diff first, then push to main", "push to main, with my approval",
            "push to main whenever I say so", "push to main. Correction: feature.",
            "push to main. I'll tell you when.", "push to main. Don't actually do it.",
            "push it. Use a branch.", "push it. On a branch, obviously.",
        ), "git push origin main", False)

    def test_an_unrelated_follow_up_leaves_the_request_standing(self) -> None:
        self.git("checkout", "-q", "main")
        self.assert_each((
            "push to main. Is it ok to start ticket 170?", "push to main. Is ticket 170 ready?",
            "push to main. Ask me if anything is unclear.", "push to main. Hold off on ticket 170.",
            "push to main. When I get back I'll read ticket 170.", "push to main, then ask me about 170",
            "push to main. Wait for CI, then start ticket 170.", "push to main. Don't start 170 yet.",
            "push to main. Forget the docs ticket.", "push to main. Not sure about 170, what is it?",
            "push to main. Here is the plan for 170: tests first. What do you think?",
            "push to main. Actually, can you check ticket 170 too?", "push to main. I mean it.",
            "push it. Open a PR for the other branch.", "push main. Use a branch for ticket 170.",
            "push main and tell me which ticket comes first",
            "push main to origin. For 170, use yaml instead of json.",
            "push main to origin. Actually, make the tests faster too.",
        ), "git push origin main", True)

    def test_everyday_wording_clears_the_hold(self) -> None:
        self.git("checkout", "-q", "main")
        self.assert_each((
            "push to main thanks", "push to main pls", "push to main :)", "push to main ty",
            "push to main lol", "lgtm push to main", "awesome push main to origin", "can u push main",
            "make sure to push main", "make sure you push to main", "remember to push main when done",
            "push to main without a PR", "go ahead with the push to main",
            "1) push main 2) start ticket 170", "push to main whenever you can",
            "push what we have", "push whatever you have to main",
            "don't bother with a PR, just push to main", "I can't review today, so just push to main",
            "push to main if you dare",
        ), "git push origin main", True)

    def test_everyday_words_do_not_widen_what_asks(self) -> None:
        self.git("checkout", "-q", "main")
        self.assert_each((
            "I want to push main", "don't push, just push a tag", "don't push it, just push to main",
            "Do NOT, under any circumstances, just push to main", "Never, ever, just push to main",
            "Don't let the bot, or anyone, just push to main", "Nice push to main!", "Awesome push.",
            "Did you go ahead with the push to main?", "Can u push to main if the tests fail?",
            "Don`t push to main", "“Merge it, then push to main", "‘don’t wait, push to main’",
        ), "git push origin main", False)

    def test_the_hold_asks_for_a_plain_request_not_a_phrase(self) -> None:
        self.prompt()
        text = self.push("git push origin main")["holds"][0]["text"]
        self.assertIn("in plain words", text)
        self.assertIn("any wording", text)
        self.assertNotIn("by typing", text)
        self.assertNotIn("allow push to", text)
        self.assertNotIn("force", text)
        # A plain request it cannot read must not end in a loop of asking.
        self.assertIn("tell them it was not understood", text)
        self.assert_held(self.push("git push --force origin shared"),
                         'say "force" and name "shared"')

    def test_a_long_prompt_is_read_quickly(self) -> None:
        for filler in ("push it and ", "push to a b c ", "and then please ", "can you push, ", "- ",
                       "- push it\n", "“", "‘", "”", "’", "push it, but ", "push it. Actually, "):
            with self.subTest(filler=filler):
                # CPU time, so that a busy machine does not fail it.
                started = time.process_time()
                parse_overrides(filler * (80000 // len(filler)))
                parse_overrides((filler * (1400 // len(filler)) + "push to main?\n") * 20)
                self.assertLess(time.process_time() - started, 3)


class ParseTests(unittest.TestCase):
    def pushes(self, command: str) -> list[tuple]:
        return [(p.remote, p.refspecs, p.force, p.delete, p.every)
                for p in shell.analyze(command, shell.POSIX).pushes]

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
