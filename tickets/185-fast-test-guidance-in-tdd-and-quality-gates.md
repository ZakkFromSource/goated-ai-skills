# Ticket 185: Teach Fast Tests Where Tests And Checks Are Written

## Parent Spec

`docs/specs/2026-12-23-fast-tests-and-heavy-run-turns.md` (R1 to R3; AC1 to
AC4, AC13)

## Type

AFK.

## What To Build

An agent meets the rules for fast tests at the moment they apply:

- **While writing tests:** a short section in `tdd`'s `test-design.md` with
  the rules in R1. The registry already gives that page a signal when a test
  file is new or grows, so no hook is needed. For how to wait on a condition,
  name `diagnose` as a skill rather than linking into its folder.
- **While writing a check command:** the limits in R2, in `quality-gates`'
  `writing-checks-and-ci.md`.
- **While repairing a slow suite:** the new `slow-test-suites.md` in
  `quality-gates`, with the method in R3 and its list of tool quirks. It
  points to the other two pages for their rules instead of repeating them.

`quality-gates` gains a pointer to the new page and a trigger for a slow test
suite. A slow product stays with `diagnose`, and vetting a measured number
stays with `measurement-vetting`.

Candidate quirks, each kept only if current documentation confirms it:

- Flutter builds the app once for each integration test file.
- pytest keeps the temporary folders of its last three runs.
- pytest collects again for each file name it is given.
- pytest-xdist with a per-test timeout can run a hanging test again.
- Python's `socket.socketpair` on Windows can wait without end.

Hook decision: none. `test-design.md` keeps its registry signal, and
`slow-test-suites.md` is advisory, since no portable tool call shows that a
suite is slow.

## Recommended First Reads

- `skills/engineering/tdd/references/test-design.md`
- `skills/engineering/quality-gates/SKILL.md` and its
  `references/writing-checks-and-ci.md`
- `skills/README.md`: references entries, word budgets, frontmatter.
- `docs/agents/project-standards.md`, Test Speed: a model of one project's
  rules.
- `stack/goated-stack.yaml`: the `tdd` and `quality-gates` entries.
- `docs/agents/skill-descriptions.md`, and the trigger prompt fixtures.

## Acceptance Criteria

- [ ] `test-design.md` holds every rule in R1, in its table of contents, and
      names no project.
- [ ] `writing-checks-and-ci.md` holds the three limits in R2.
- [ ] `slow-test-suites.md` holds the method in R3, with the user's yes for
      removing, skipping or weakening a test.
- [ ] Each quirk kept cites the documentation that confirms it. The ticket
      lists any that were dropped.
- [ ] The registry lists the new page with an advisory reason, and
      `quality-gates` says when to read it.
- [ ] A request to speed up a slow test suite selects `quality-gates` in the
      trigger fixtures, and a near miss about a slow product does not.
- [ ] `quality-gates/SKILL.md` stays within 1,500 words, and `tdd/SKILL.md`
      does not grow.
- [ ] Each rule has one owner; no page repeats another's.
- [ ] The repo checks in `AGENTS.md` pass.

## Expected Proof

- The trigger prompt, reference declaration, validator and adapter reference
  read tests.
- `scripts/validate_skills.py` and `scripts/compare_v1_v2_context.py`.
- Manual markdown review.

## Blocked By

- None

## Scope Exclusions

- The turn-taking helper, the shared policy and `subagent-driven-development`
  (Tickets 186 and 187).
- A new skill, a scanner, or changes to this repo's own tests for speed.
