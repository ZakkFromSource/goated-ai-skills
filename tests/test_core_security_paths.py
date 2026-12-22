"""The security categories judge a file by its place in its project (Ticket 181).

A file's path is matched from the root of its nearest checkout, or from the
project folder when it is in none; a folder above that root never counts.
When no root can be found, the whole path is used. The `security` gate and
the Security and Verification closeout items must agree, so each case here
asks both: the gate about the write, and the turn's end once it landed.
"""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from core_scenarios import observed

from goated_core import request as core_request

# A linked worktree's `.git` is a file that names its git folder.
WORKTREE_GIT = "gitdir: /elsewhere/.git/worktrees/copy\n"


class SecurityPathsTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.requests = 0

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def folder(self, path: str, git: str | None = None) -> Path:
        """A folder at `path` under the test's own: in no checkout, or with
        `git` "clone" or "worktree", the root of one."""

        folder = self.root / path
        folder.mkdir(parents=True, exist_ok=True)
        if git == "clone":
            (folder / ".git").mkdir()
        elif git == "worktree":
            (folder / ".git").write_text(WORKTREE_GIT, encoding="utf-8")
        return folder

    def decide(self, project: Path, event: dict, entries: list[dict],
               working_folder: Path | None = None) -> dict:
        """The core's decision on `event` in a routed turn of its own session."""

        self.requests += 1
        opening = [
            {"type": "call", "call": {"kind": "skill_load", "id": "r1",
                                      "skill": "using-goated-ai-skills"}, "result": {"ok": True}},
            {"type": "reply_text", "text": "goated-route: direct"},
        ]
        return observed(core_request.decide({
            "event_model": 5,
            "session": {"id": f"s{self.requests}", "agent": {"role": "main"}},
            "project": {"folders": [project.as_posix()],
                        "working_folder": (working_folder or project).as_posix(),
                        "home": self.root.as_posix(), "installed_skills": []},
            "turns": [{"key": "t1", "opener": {"type": "prompt", "author": "person",
                                               "text": "Change it."},
                       "entries": opening + entries}],
            "event": event,
        }, core_request.Settings(self.root / "state")))

    def assert_sensitive(self, expected: bool, project: Path, call: dict,
                         working_folder: Path | None = None) -> None:
        """Whether the gate holds `call`, and whether the turn's end asks for
        Security and Verification once `call` landed, are all `expected`."""

        call = {"id": "w1", **call}
        gate = self.decide(project, {"type": "pending_call", "call": call}, [], working_folder)
        self.assertEqual(("security", "justified-skip") in gate["holds"], expected, gate)
        review = {"type": "call", "result": {"ok": True},
                  "call": {"kind": "skill_load", "id": "r2", "skill": "code-security-review"}}
        end = self.decide(project, {"type": "turn_end"}, [
            review, {"type": "call", "call": call, "result": {"ok": True}}], working_folder)
        for item in ("Security", "Verification"):
            self.assertEqual(item in end["items"], expected, (item, end))


def edit(path: str | Path, removed: str = "limit = 1", added: str = "limit = 2") -> dict:
    path = path if isinstance(path, str) else path.as_posix()
    return {"kind": "file_write", "path": path, "edits": [{"removed": removed, "added": added}]}


class ProjectPathTests(SecurityPathsTestCase):
    def test_a_folder_above_the_project_never_counts(self) -> None:
        for name, git in (("trees/12-tokens-per-second", "worktree"),
                          ("auth-service/app", "clone"),
                          ("auth-service/plain-app", None),
                          ("secrets", "clone")):
            project = self.folder(name, git)
            for path, sensitive in (("src/render.py", False), ("src/auth/render.py", True),
                                    ("src/userAuth.ts", True), ("migrations/1.py", True)):
                with self.subTest(project=name, path=path):
                    self.assert_sensitive(sensitive, project, edit(path))
                    self.assert_sensitive(sensitive, project, edit(project / path))

    def test_a_checkout_nested_in_the_project_is_matched_from_its_own_root(self) -> None:
        """The gate alone is asked: the closeout leaves another checkout's files out."""

        project = self.folder("app", "clone")
        nested = "trees/12-tokens-per-second"
        self.folder(f"app/{nested}", "worktree")
        # A submodule is a checkout of its own project, whatever its folder's name.
        submodule = self.folder("app/libs/auth")
        (submodule / ".git").write_text("gitdir: ../../.git/modules/auth\n", encoding="utf-8")
        for path, held in ((f"{nested}/src/render.py", False),
                           (f"{nested}/src/auth/render.py", True),
                           ("libs/auth/src/render.py", False),
                           ("libs/auth/src/login.py", True),
                           # The same folder name in the project's own checkout still counts.
                           ("lib/12-tokens-per-second/render.py", True)):
            with self.subTest(path=path):
                call = {"id": "w1", **edit(path)}
                gate = self.decide(project, {"type": "pending_call", "call": call}, [])
                self.assertEqual(("security", "justified-skip") in gate["holds"], held)

    def test_a_path_is_read_from_the_root_wherever_the_session_works(self) -> None:
        project = self.folder("auth-service/app", "clone")
        working = self.folder("auth-service/app/src/auth")
        self.assert_sensitive(True, project, edit("render.py"), working)
        self.assert_sensitive(False, project, edit("../render.py"), working)

    def test_a_project_folder_inside_a_larger_checkout_is_matched_from_the_checkout(self) -> None:
        self.folder("mono", "clone")
        project = self.folder("mono/auth-service")
        self.assert_sensitive(True, project, edit("src/render.py"))

    def test_every_spelling_of_the_path_gets_the_same_answer(self) -> None:
        project = self.folder("auth-service/app", "clone")
        spellings = ["src/../src/{}", "./src/{}", "~/auth-service/app/src/{}"]
        if os.name == "nt":
            drive, rest = os.path.splitdrive(os.path.realpath(project))
            spellings += [f"/{drive[0].lower()}{rest.replace(os.sep, '/')}/src/{{}}",
                          str(project / "src") + "\\{}", str(project / "src").upper() + "\\{}"]
        for spelling in spellings:
            with self.subTest(spelling=spelling):
                self.assert_sensitive(False, project, edit(spelling.format("render.py")))
                self.assert_sensitive(True, project, edit(spelling.format("userAuth.py")))

    def test_a_shell_write_is_judged_as_an_edit_is(self) -> None:
        project = self.folder("auth-service/app", "clone")
        for command, sensitive in (("echo x > src/render.txt", False),
                                   ("cp a.json src/render.json", False),
                                   ("cd ./src && cp a.json render.json", False),
                                   ("cp a.json src/auth/render.json", True),
                                   ("cd ./src/auth && cp a.json render.json", True),
                                   # It names no file, so it has no place to judge.
                                   ("git apply fix.patch", False)):
            with self.subTest(command=command):
                self.assert_sensitive(sensitive, project, {
                    "kind": "shell_command", "shell": "posix", "command": command})

    def test_a_write_after_a_cd_that_cannot_be_followed_is_matched_as_written(self) -> None:
        """The file's folder is unknown, so no checkout's name is taken off its path."""

        self.folder("ws")
        self.folder("ws/app", "clone")
        self.folder("ws/auth", "clone")
        self.folder("ws/web", "clone")
        self.folder("repo", "clone")
        self.folder("repo/k8s", "clone")
        self.folder("repo/src/auth")
        for project, working, command, sensitive in (
            ("ws", "ws", "cd web && cp a.json auth/a.json", True),
            ("ws", "ws", 'cd "$REPO" && cp a.json auth/a.json', True),
            ("ws", "ws/app", 'cd "$D" && cp a.json ../auth/a.json', True),
            ("repo", "repo", "cd deploy && cp a.yaml k8s/a.yaml", True),
            # This one can be followed: `auth/` is a folder of the `web` clone.
            ("ws", "ws", "cd ./web && cp a.json auth/a.json", True),
            # Nor is the session's folder put on it: the `cd` may have left that folder.
            ("repo", "repo/src/auth", "cd other && cp a.json b.json", False),
            ("ws", "ws", "cd web && cp a.json b.json", False),
        ):
            with self.subTest(command=command):
                self.assert_sensitive(sensitive, self.root / project, {
                    "kind": "shell_command", "shell": "posix", "command": command},
                    self.root / working)

    def test_a_write_to_unnamed_files_is_not_placed_in_the_session_folder(self) -> None:
        project = self.folder("app", "clone")
        working = self.folder("app/src/auth")
        self.assert_sensitive(False, project, {
            "kind": "shell_command", "shell": "posix", "command": "git apply fix.patch"}, working)

    def test_the_whole_path_is_used_when_no_root_can_be_found(self) -> None:
        """The shell expands the name, so the file's folder is not known."""

        project = self.folder("app", "clone")
        for path, sensitive in (("/srv/auth-service/$APP/render.json", True),
                                ("/srv/service/$APP/render.json", False)):
            with self.subTest(path=path):
                self.assert_sensitive(sensitive, project, {
                    "kind": "shell_command", "shell": "posix", "command": f'cp a.json "{path}"'})


class ExampleEnvCommentTests(SecurityPathsTestCase):
    """A comment-only change to an example env file is not security-sensitive."""

    def test_changing_only_comments_in_an_example_env_file_is_not_sensitive(self) -> None:
        project = self.folder("app", "clone")
        for path, removed, added in (
            (".env.example", "# The API's address.", "# The API's address, with no slash."),
            (".env.example", "API_KEY=", "# Ask the team for a key.\nAPI_KEY="),
            (".env.example", "API_KEY=", "API_KEY=\n# Ask the team for a key."),
            ("web/.env.sample", "# Old note\nAPI_KEY=", "API_KEY="),
            ("web/.env.sample", "# Old note\n", ""),
            (".env.template", "A=1\n\n# a\n", "A=1\n# b\n"),
            (".ENV.EXAMPLE", "# a", "# b"),
        ):
            with self.subTest(path=path, removed=removed, added=added):
                self.assert_sensitive(False, project, edit(path, removed, added))

    def test_any_other_change_to_an_env_file_is_sensitive(self) -> None:
        project = self.folder("app", "clone")
        for path, removed, added in (
            (".env.example", "# DEBUG=1", "DEBUG=1"),
            (".env.example", "DEBUG=1", "# DEBUG=1"),
            (".env.example", "# a", "# a\nDEBUG=1"),
            (".env.example", "DEBUG=1", "DEBUG=2"),
            (".env.example", "DEBUG=1\nA=1", "A=1\nDEBUG=1"),
            (".env.example", "DEBUG=1 # a", "DEBUG=1 # b"),
            (".env", "# a", "# b"),
            (".env.local", "# a", "# b"),
            (".env.production.example", "# a", "# b"),
            ("server.key", "# a", "# b"),
        ):
            with self.subTest(path=path, removed=removed, added=added):
                self.assert_sensitive(True, project, edit(path, removed, added))

    def test_a_fragment_that_may_join_a_comment_to_a_setting_is_sensitive(self) -> None:
        """An edit may stop inside a line, and the core does not see the rest
        of it: `# DEBUG=1` with its `# ` removed turns the setting on."""

        project = self.folder("app", "clone")
        for removed, added in (("# ", ""), ("#", ""), ("# Set this: ", ""), ("# a", ""),
                               ("# ", "\n"), ("# a", "# a\n"), ("A=1\n# ", "A=1\n"),
                               ("# a\n", "# a"), ("A=1\n", "A=1\n# "), ("\n", ""),
                               ("\nA=1", "A=1"), ("\n# a", "# a"),
                               # Spaces alone show no line break to keep.
                               (" ", "\n"), ("  ", " \n ")):
            with self.subTest(removed=removed, added=added):
                self.assert_sensitive(True, project, edit(".env.example", removed, added))

    def test_a_line_break_other_than_a_newline_is_sensitive(self) -> None:
        """Some readers of the file end the comment there, so what follows is a setting."""

        project = self.folder("app", "clone")
        for line_break in ("\r", "\x0b", "\x0c", "\x1c", "\x85", "\u2028", "\u2029"):
            for removed, added in (("# a", f"# a{line_break}X=1"), (f"# a{line_break}X=1", "# a")):
                with self.subTest(removed=removed, added=added):
                    self.assert_sensitive(True, project, edit(".env.example", removed, added))

    def test_windows_line_endings_are_read_as_newlines(self) -> None:
        project = self.folder("app", "clone")
        for removed, added, sensitive in (
            ("# a\r\nA=1\r\n", "# b\r\nA=1\r\n", False),
            ("# a\r\n", "", False),
            ("A=1", "# a\r\nA=1", False),
            ("\r\n# a\r\n", "\r\n# a\r\n# b\r\n", False),
            ("# a\r\n", "# a\r\nA=1\r\n", True),
        ):
            with self.subTest(removed=removed, added=added):
                self.assert_sensitive(sensitive, project, edit(".env.example", removed, added))

    def test_a_change_whose_lines_are_not_shown_is_sensitive(self) -> None:
        project = self.folder("app", "clone")
        write = {"kind": "file_write", "path": ".env.example"}
        for call in (
            {**write, "whole_file": True, "edits": [{"removed": None, "added": "# a\n"}]},
            {**write, "edits": [{"removed": None, "added": "# b"}]},
            {**write, "edits": [{"removed": "# a", "added": None}]},
            {**write, "edits": []},
            {**write, "edits": [{"removed": "# a", "added": "# b"},
                                {"removed": "DEBUG=1", "added": "DEBUG=2"}]},
            {"kind": "shell_command", "shell": "posix", "command": "echo '# a' >> .env.example"},
        ):
            with self.subTest(call=call):
                self.assert_sensitive(True, project, call)


if __name__ == "__main__":
    unittest.main()
