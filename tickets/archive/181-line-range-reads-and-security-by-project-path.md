# Ticket 181: Line-Range Reads Pass, And Security Reads The Project Path

## Parent Spec

`docs/specs/2026-12-22-hook-friction-round-8.md` (R1 to R3; AC1 to AC4,
AC10, AC11)

## Type

AFK. Decisions D1 and D2 (the maintainer, 2026-12-22); R2 is a fix.

## What To Build

Three triggers stop holding work that has nothing to hold. One agent can do
this in two phases, and each phase lands green.

- **Phase 1, line-range reads (R1).** In a `posix` command, `sed` is a plain
  read when its only option is `-n`, given on its own, and its script holds
  only line numbers or number ranges, each followed by `p` and separated by
  `;`. Every other form stays held. The existing plain-read rules on
  redirects, pipes, and unreadable text still apply. This reverses the part
  of Ticket 088 that left `sed` out; `awk` and `jq` stay out.
- **Phase 2, the security categories.**
  - **The project path only (R2).** A file's path is matched from the root of
    its nearest checkout, or from the project folder when it has none. A
    folder above that root never counts. When no root can be found, the whole
    path is used, as today.
  - **Comments in example env files (R3).** A change round 7's R9 reads as
    comment-only in `.env.example`, `.env.sample`, or `.env.template` is not
    a security-sensitive change.
  - Both rules hold wherever the categories are used: the `security` gate,
    the Security and Verification items, and the `sensitive-category-count`
    signal. Give the decision one owner, so the four uses cannot drift apart.

These rules loosen safety checks. When a reading is in doubt, the call is
held. The contract text and the conformance scenarios change with the code.

Hook decision: no new gate, notice, or closeout item. Existing triggers get
narrower.

## Recommended First Reads

- The parent spec: R1 to R3, AC1 to AC4, and Constraints.
- `stack/enforcement-contract.md`: Plain Reads, Security-Sensitive Paths, and
  the `router-first` and `security` rows of the Gates table.
- `tickets/archive/088-adapter-wider-plain-reads.md`: why `sed` was left out.
- `tickets/archive/123-core-narrower-triggers-and-hold-texts.md`: round 7's
  comment-only rule and its accepted gaps.
- In `adapters/core/goated_core/`: the read-only command tables in
  `shell.py`; the security categories, their callers, and the comment-only
  check in `actions.py`.

## Acceptance Criteria

- [x] Before the router loads, `sed -n 10,40p a.py`,
      `sed -n '1,5p;9p' a.py b.py`, and `sed -n '1,40p' a.py | head` pass.
- [x] `sed -i`, `sed 1,5p a.py`, `sed -n '/x/p' a.py`,
      `sed -n '1,5w out' a.py`, `sed -n '1e ls' a.py`,
      `sed -n 1,5p a.py -i`, `sed -n -f s.sed a.py`, and
      `sed -n 1,5p a.py > b.py` are held.
- [x] Every command that was a plain read before still is, and no `sed` form
      passes in a `powershell` command.
- [x] An edit to `src/render.py` meets no security hold in a worktree folder
      named `12-tokens-per-second`, or in a project under `auth-service/`. An
      edit to `src/auth/render.py` in either is held.
- [x] A comment-only edit to `.env.example` meets no security hold and
      triggers no Security or Verification item. Turning a comment into a
      setting, writing the whole file, and a comment-only edit to `.env` are
      held.
- [x] The contract states each rule, and conformance scenarios cover holding,
      each way it clears, and a near miss for each changed trigger.
- [x] The repo checks in `AGENTS.md` pass. (The full suite ran at the merge
      with Ticket 183. Its one failure was a test quoting policy text that 183
      shortened, fixed right after.)

## Expected Proof

- The conformance scenarios, through the core and the example translator.
- The core's shell and security tests, including the write forms of `sed`
  that must stay held, and the Claude Code adapter's tests through its hook.
- A security review of the diff, since each rule loosens a safety check.
- The repo checks in `AGENTS.md`.

## Blocked By

- None

## Scope Exclusions

- Any other `sed` form, `awk`, `jq`, and more git subcommands.
- Judging security by the content of the change instead of its path, apart
  from R3.
- A check for keys pasted into comments, which the maintainer declined.
- The Verification item's size trigger, which is Ticket 182's.

## Implementation Notes

Recorded 2026-12-22, for the reviewer.

- **Hook decision: no new gate, notice, or closeout item.** Existing triggers
  get narrower. No hold text in the adapter's text fixture changed. A held
  `sed` command now carries the existing note on why it is no plain read.
- **One owner.** `sensitive_category` in `actions.py` answers for the
  `security` gate, the Security and Verification items, and the
  `sensitive-category-count` signal, a subagent's changes included.
- **`sed` file words.** A file word must open with a letter, a digit, `_`,
  `.`, `/`, or `~`, since the shell may expand `*` into a file named `-i`.
  Spaces and newlines in the script are held.
- **Nearest checkout is taken literally.** A submodule or a nested clone is
  matched from its own root, so an edit to `src/index.ts` in a submodule at
  `libs/auth/` is no longer sensitive.
- **Some edits are newly held.** A relative path is now placed from the
  session's folder, so `render.py` written from `src/auth/` is sensitive. A
  project folder inside a larger checkout counts the folders between them.
- **The comment-only check got stricter, for the Setup item too.** Round 7's
  check read removing `# ` from `# DEBUG=1` as comment-only. An edit that may
  join or split a line it does not show whole now counts. So deleting a
  comment line is spared only when the edit takes its line break too.
- **Accepted gaps.** The core sees only the edit's text. It takes a setting
  the edit shows for a whole line, and a comment it starts with for the start
  of one. Where either is untrue, the edit still reads as comment-only: a
  comment put above `DEBUG=1` where the file holds only `# DEBUG=1`, an edit
  inside a value after its `#`, or `# a` and its line break removed after
  `X=1`, which joins the next line. The contract lists them.
- **Review fixes.** A relative shell target after a `cd` the core cannot
  follow is matched by its path as written, not from the session's folder.
  Replaced text of spaces alone, and text with a line break other than `\n`
  or `\r\n`, no longer read as comment-only.
- **Known limit.** The event model carries one session folder, not one per
  call. When a session changes folder during a turn, the turn's end places
  the turn's earlier relative paths from the new folder, so the gate and the
  Security item can disagree on one.
