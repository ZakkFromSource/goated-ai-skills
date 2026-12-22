# Hook Friction Round 8

## Status

Approved by the maintainer on 2026-12-22. Ticket ready: Tickets 181 to 183,
in [the order file](../../tickets/hook-friction-round-8-order.md). The
maintainer chose an option for each of the four main decisions
([Decisions](#decisions)); details settled by the lead are marked as such.
Builds on [the round 7 spec](2026-11-23-hook-friction-round-7.md).

## Mode

Compact.

## Problem

An analysis of the usage log from 2026-11-18 to 2026-12-22 covered 461
sessions in 10 projects, with their transcripts. Agents follow the holds
once they meet them: 98% of the turns held by `commit` or `router-first`
ended with the ask met. Some of the holds are wrong, though, and wrong holds
teach agents to write skip lines instead of doing the work.

- **Reading a file by line range counts as a command.** Before the router
  loads, `router-first` lets plain reads through.
  [Ticket 088](../../tickets/archive/088-adapter-wider-plain-reads.md) left
  `sed` out of them on purpose, since it can also write files. Claude Code
  tells agents to read files with `sed -n`. Of the 202 `router-first` holds
  on Bash commands since 2026-12-17, at least 68 (34%) would have passed if
  printing a range of lines counted as a read.
- **The security gate reads the folders above the project.** It matches its
  words against the whole path. A worktree folder named
  `12-tokens-per-second` makes every code file in it a secrets file, and a
  project under `auth-service/` makes every code file an auth file. Five of
  the 94 security holds came only from a worktree's folder name.
- **Comments in example env files are held for a security review.** Of 37
  held edits to `.env.example`, 36 changed only comment lines. Round 7 (R9)
  already spares such an edit the Setup item, but not the `security` gate.
- **A large branch is asked for the full verification skill again after its
  check has passed.** The Verification item was asked 333 times, and its hold
  text gives the branch's size as the only reason in 165 of them (50%). In
  100 of those 165 the Proof item was already met. Across all the asks, the
  skill was loaded after about a third and declined after the rest.
- **A route line in message text can be lost.** Claude Code may store a
  message that makes a tool call without its text, so the hold never sees
  the line. The router's output contract lists message text first among the
  places to write it.
- **The rule against scripted code edits is met too late.** It is stated
  only in `software-design-principles`, while Claude Code's own guidance
  suggests shell edits for small changes. The `scripted-edit` gate held 391
  times, and in 92% of the held turns the agent made the change again with
  an edit tool or otherwise met the hold.
- **The public docs deny that the adapter exists.** `README.md` says there
  is no hook setup, and its repo map leaves out `adapters/` and `tools/`.
  `docs/install.md` explains how to install the adapter and later lists
  runtime hooks as out of scope. `docs/how-to-use.md` calls hook setup out
  of scope.

## Goals

- A read by line range passes before the router loads.
- The security gate judges a file by its place in the project, and a
  comment in an example env file is not a security change.
- A large branch whose check passed after the last code change is not asked
  for the verification skill because of its size.
- Agents put route and skip lines where the hold can see them, and use the
  edit tools for code from the start.
- The public docs describe the opt-in adapter and tools truthfully before
  v2.0.0 is tagged.

## Non-Goals

- New gates, closeout items, notices, or line formats.
- A line that defers a closeout item to the ticket's end. Only about 11% of
  the verification skips give that reason.
- Reading a background check's result when it arrives (round 5's O2). About
  a quarter of the verification skips wait on a running check or job, so it
  stays the first candidate for a later round.
- Repeat holds on parallel calls in one message. The core cannot tell which
  calls share a message.
- Judging dependency manifests, or the security gate as a whole, by the
  content of the change. Only one of the four held `pyproject.toml` edits
  left its dependencies alone.
- `sed` in any other form, and `awk` and `jq`.
- More git subcommands as plain reads. They would have freed five holds.
- The router's coverage of the onboarding skills, and any merging or
  retiring of skills.

## Requirements

- **R1, line-range reads** (decision D1). In a `posix` command, `sed` is a
  plain read when its only option is `-n`, given on its own, and its script
  holds only line numbers or number ranges, each followed by `p` and
  separated by `;`, quoted or not (`sed -n '10,40p;80p' a.py`). Any other
  option, address, or command holds the call as today. The other plain-read
  rules, such as those on redirects and unreadable text, still apply.
- **R2, a file's place in the project** (lead decision, a fix). The security
  categories match a file's path from the root of its nearest checkout, or
  from the project folder when it has none. Folders above that root never
  count. When no root can be found, the whole path is used, as today. The
  rule holds wherever the categories are used: the `security` gate, the
  Security and Verification items, and the `sensitive-category-count`
  signal.
- **R3, comments in example env files** (decision D2). A change that round
  7's R9 reads as comment-only in `.env.example`, `.env.sample`, or
  `.env.template` is not a security-sensitive change, in every place R2
  names. A changed setting line, a whole-file write, an edit that does not
  show its text, and any change to another env file stay sensitive.
- **R4, size no longer asks for Verification** (decision D3). The branch's
  size stops being a trigger of the Verification item. On a large branch,
  Proof still asks for a check after the last code change, and Unfinished
  still answers a failed one. A `full` route, a subagent's code change, and
  a security-sensitive file trigger Verification as today. Verification
  points, which served only the size trigger, are removed. The Review item,
  its 400-line threshold, and its review points are unchanged.
  `verification-before-completion` states the same activation rule.
- **R5, where a route line goes** (lead decision). The router's output
  contract tells agents to write a route line in a call's own field, such as
  its description or a skill load's arguments, and to use message text only
  where the framework is known to keep it. The shared policy already sends
  skip lines to the same place.
- **R6, edit tools first** (lead decision). The shared policy says that
  where the framework has file edit tools, agents change code with them, even
  if the framework suggests shell edits, and use a script only for a
  mechanical rewrite across many files. A framework that edits only through
  the shell is not told to use a tool it lacks. `software-design-principles`
  keeps its line, since skills must work alone, and gains the same
  condition.
- **R7, truthful public docs** (lead decision). `README.md`,
  `docs/install.md`, and `docs/how-to-use.md` say that the enforcement
  adapter and the tools exist, are opt-in, and are needed by no skill. The
  README's repo map lists `adapters/` and `tools/`. No page calls the
  shipped hooks out of scope. What is still excluded, such as framework
  detection and factory orchestration, stays listed.

## Acceptance Criteria

- [ ] **AC1** (R1). Before the router loads, `sed -n 10,40p a.py`,
      `sed -n '1,5p;9p' a.py b.py`, and `sed -n '1,40p' a.py | head` pass.
      `sed -i`, `sed 1,5p a.py`, `sed -n '/x/p' a.py`,
      `sed -n '1,5w out' a.py`, `sed -n '1e ls' a.py`,
      `sed -n 1,5p a.py -i`, `sed -n -f s.sed a.py`, and
      `sed -n 1,5p a.py > b.py` are held.
- [ ] **AC2** (R1). Every command that was a plain read before still is, and
      no form passes in a `powershell` command.
- [ ] **AC3** (R2). An edit to `src/render.py` meets no security hold in a
      worktree folder named `12-tokens-per-second`, or in a project under
      `auth-service/`. An edit to `src/auth/render.py` in either is held.
- [ ] **AC4** (R3). A comment-only edit to `.env.example` meets no security
      hold and triggers no Security or Verification item. Turning a comment
      into a setting, writing the whole file, and a comment-only edit to
      `.env` are held.
- [ ] **AC5** (R4). On a branch with 400 or more changed lines, a turn on a
      `standard` route whose check passed after its last code change is not
      asked for Verification, at a commit or at its end. Without a check it
      is asked for Proof, and after a failed one for Unfinished.
- [ ] **AC6** (R4). A `full` route, a subagent's code change, and a
      security-sensitive file still ask for Verification. The Review item
      and its points behave as before.
- [ ] **AC7** (R4). Session state saved before the change, verification
      point included, still loads.
- [ ] **AC8** (R4, R5, R6). The router, the shared policy, and the two
      changed skills carry the new text, which names no framework, tool, or
      model. The router stays within its 1,600-word cap, and the shared
      policy ends no longer than its current 1,508 words.
- [ ] **AC9** (R7). A search of the three pages finds no statement that the
      repo ships no hooks, and every link in the changed text resolves.
- [ ] **AC10.** Each changed gate and closeout item has conformance scenarios
      for holding, each way it clears, and a near miss, and the contract
      states the new rule.
- [ ] **AC11.** The repo checks in `AGENTS.md` pass.

## Proof Surface

The conformance scenarios under `stack/fixtures/enforcement/`, run through
the example translator, and the core's unit tests. The skill text, policy
text, and docs are proved by the repo checks in `AGENTS.md`.

## Constraints

- This round lands before v2.0.0 (decision D4). It adds no line format and
  changes no schema.
- A rule change, its contract text, and a conformance scenario land in one
  change, as the maintainer contract requires.
- The core stays harness-neutral. Statements about what one framework stores
  or suggests belong in that adapter's own docs.
- R1 to R3 loosen safety rules, so each needs its near misses proved before
  it merges. When a reading is in doubt, the call is held.
- R4 to R6 change installed files, so installed copies need syncing after
  they merge.
- The live hooks may run from a checkout, so merging can put a rule in force
  at once.

## Decisions

The maintainer chose D1 to D4 on 2026-12-22.

- **D1, line ranges only,** rather than any `sed -n` script that cannot
  write, or keeping `sed` held. This reverses part of Ticket 088's scope
  exclusion. Trade-off: searches such as `sed -n '/name/,+5p'` stay held.
- **D2, comments only,** rather than also holding a comment that looks like
  a key, or keeping the hold. Trade-off: a real key pasted into a comment no
  longer meets this gate.
- **D3, a passing check is enough when size is the only reason,** rather
  than keeping today's rule, or asking only at a turn's end. The last would
  mostly move the ask: 196 of 309 turns were asked only at a commit.
  Trade-off: on a large branch, a narrow check can stand in for a wider
  review of the claim. The Review item still applies there.
- **D4, before v2.0.0,** rather than releasing first and shipping this round
  as v2.1.0. Trade-off: the release waits for one more small wave.
- **Lead decisions:** R2, R5, R6, and R7 follow from the evidence and change
  no agreed trade-off. R4 removes the size trigger, since once a passing
  check meets it, Proof and Unfinished already ask for everything it would.

## After Release

Not an acceptance gate. About two weeks after installed copies are synced,
compare with the figures above:

- `router-first` holds on Bash commands that only read line ranges should be
  near zero.
- The share of `security` holds declined, 84% in this data, should fall.
- Verification asks should fall, with no rise in work reported done and then
  reopened.

## Open Questions

None.

## Sources

- The maintainer's private analysis of the usage log and transcripts,
  2026-12-22. The figures above come from it.
- [The enforcement contract](../../stack/enforcement-contract.md): Plain
  Reads, Security-Sensitive Paths, Closeout Items, Review Points, and Lines.
- [The round 7 spec](2026-11-23-hook-friction-round-7.md): R1 and R9.
- [ADR 0003](../adr/0003-opt-in-framework-enforcement-adapters.md): adapters
  are opt-in and never define a contract.
- [Project standards](../agents/project-standards.md), Releases.
