# Ticket 145: Guard The Bar

## Parent Spec

`docs/specs/2026-11-30-agent-skills-selective-adoption.md` (R4 rows one and
two, R7; AC4, AC5, AC8, AC11)

## Type

AFK. Decision D12 (the maintainer, 2026-11-30).

## What To Build

- **`standards-and-spec-review`** checks a diff for the five patterns of a
  weakened bar that R4 lists exactly: a lowered threshold or a check moved
  out of a stage; a test skipped, deleted or stripped of assertions; a new
  suppression comment; unfinished work; an unagreed exception.
- **`project-standards-calibration`** records ratchets (today's value, held)
  and each check's circularity rank (external, project, suite).
- **The adapter** gives a notice, or a justified-skip gate, when a write adds
  a suppression comment or a skip marker in a test file. The other three
  patterns stay review-only. Make the change once in the shared core, with
  contract text and conformance scenarios.

## Recommended First Reads

- The parent spec: R4's first two rows, R7 and the Risks section.
- `skills/engineering/standards-and-spec-review/SKILL.md` and
  `skills/agent-workflows/project-standards-calibration/SKILL.md`.
- `stack/enforcement-contract.md` and the shared core under `adapters/core/`.
- Tickets 128 and 140, merged before this one, for their core changes.
- In agent-skills (MIT, commit `e997ac5`): `constraint-driven-development`,
  Steps 6 and 7, and `references/floor-guard.md`.

## Acceptance Criteria

- [ ] Review fixtures cover all five patterns and a near miss.
- [ ] Conformance scenarios cover the suppression and skip signals holding,
      clearing each way, and near misses.
- [ ] The standards profile's output shape carries ratchets and the
      circularity rank.
- [ ] Touched skills stay under the soft line cap; the three repo checks
      pass; the adapter's text fixture is regenerated and the skill-usage
      mod's tests run.

## Expected Proof

- The repo checks, fixtures and conformance scenarios.

## Enforcement Decision (R7)

Recorded 2026-12-17 with the implementation. No skill is added or renamed,
and no trigger, router gate, route or ticket order, or script step changes.

- **A new gate, `bar-guard`, justified-skip, in the shared core**
  (`adapters/core/goated_core/bar_guard.py`, judged in `actions.py`),
  written over the event model. It holds a file edit tool's write to a
  project code file that adds a suppression comment, or adds a skip marker
  to a test file. It clears by a skip line naming the gate,
  `goated-skip: bar-guard: <reason>`, for the turn, or by a person's
  `skip standards-and-spec-review`; loading the skill does not clear it,
  as for `scripted-edit`. The skip line names the gate, not the review
  skill, so it records no review and waives neither `pr-review` nor the
  closeout's Review item (maintainer decision at review, 2026-12-17).
- **Environment skips are exempt** (maintainer decision at review,
  narrowed at re-review): a `skipIf`, `skipUnless`, or `skipif` counts
  unless its condition (first positional argument or `condition=`
  keyword) tests the platform, a tool, a module, or the environment, and
  counts with no condition at all; a skip call counts unless an `if` or
  `except` around it tests the same. Unconditional skips and expected
  failures still hold. Known false holds, listed in the contract: the
  `# noqa: E402` or `F401` import-path shim, a skip under
  `except OSError:` or in the `else` of an environment `if`, a skip under
  a flag set elsewhere, and a pytest string condition.
- **Why a gate and not a notice.** A notice is read and passed over; the
  point of the guard is that loosening the bar is loud, and a skip line
  makes the agent say who agreed or why the check is wrong, in the
  transcript, at the moment of the write. Justified-skip keeps the cost to
  one line per turn.
- **Low false positives, by construction.** A suppression counts only at
  the start of a comment's text, a skip only in code, neither in a string
  or docstring; a write adds a marker only when its text holds more of it
  than the text it replaces (the file on disk for a whole-file write), so
  rewording or rewriting a line that already carried one adds nothing;
  Markdown and configuration files are not judged, and skips only in test
  files. A `.todo` test, `.only`, and prose that mentions a marker are not
  markers.
- **Not judged, accepted.** A shell write's text is not kept by the core
  (`shell.py` keeps only line counts), so a heredoc that adds a suppression
  is not held; the review reads the whole diff either way, and a script's
  write meets `scripted-edit`. Rust's `#[allow(...)]` and Java's
  `@SuppressWarnings` are attributes, not comments, and are left to the
  review. The other three patterns stay review-only, as D12 decided.
- **Contract and scenarios.** The Gates row, the firing order, and a
  Detection Detail section with both marker tables. Scenarios in
  `stack/fixtures/enforcement/bar-guard.yaml`: the suppression and the skip
  signals each hold and clear by skip line and by a person's skip; loading
  the skill, or a skip line naming it, does not clear; the gate's skip line
  waives neither `pr-review` nor the Review item; near misses for a marker
  in a string, a comment that mentions one, a doc, a skip outside tests, a
  skip on the environment, and a line or file that already carried its
  marker. One existing closeout scenario that adds
  `# type: ignore` at the person's request now carries the skip line.
- **Elsewhere.** No notice, closeout item, or registry reference signal.
  The usage log records the hold as it does every hold, and a
  `goated-skip: bar-guard: …` line as a skip entry whose `skill` is the
  gate's name, which the skill-usage mod shows as
  `bar-guard › bar-guard: <reason>` (documented in its README). The mod
  names the hold (`meaning.ts`) and its adapter text fixture carries it.

## Implementation Notes

- **Word budget.** The bar guard's five patterns live in
  `standards-and-spec-review/references/bar-guard.md`, and the circularity
  ranks and ratchets in
  `project-standards-calibration/references/ratchets-and-circularity.md`,
  each linked from a short step in `SKILL.md` and declared in the registry
  with an advisory reason (maintainer decision at review). Both skills stay
  under the 1,500-word decomposition threshold, so neither joins the list
  the validator reports.
- **Attribution (AC4).** Both references restate agent-skills'
  `constraint-driven-development` (commit `e997ac5`, MIT) in GOATED's own
  words and say so in a Source line. The passages that tracked the source
  closely were rewritten, the last of them (the ratchet's comparison
  sentence) at re-review, so no sentence is copied and no MIT
  notice is carried.
- **Shared text owner.** `design_reads.replaced_texts` now owns "the text a
  write replaces" (an edit's replaced text, or the file on disk for a
  whole-file write); the design signals and the bar guard both read it.

## Closeout: Merging Beside Other Tickets

- After this branch and any other Wave 25 branch that touches the core's
  hold texts or the registry merge, regenerate
  `adapters/claude-code/skill-usage/tests/adapter-texts.ts` and
  `registry-fixture.ts` with
  `uv run python tests/test_skill_usage_mod.py --write` rather than
  hand-merging them.
- A branch that adds a scenario file under `stack/fixtures/enforcement/`
  also edits the file list `tests/test_adapter_conformance.py` asserts;
  keep every name, in sorted order.
- `tests/test_validator_compatibility.py` pins the validator's output: this
  branch makes the review-and-verification count 14. Another branch that
  adds fixtures or grows a skill edits the same lines; keep both, and rerun
  that test after the merge.
- An existing adapter test (`test_near_miss_an_edit_of_a_directive_comment_needs_proof`)
  and closeout scenario add suppression comments to test the Proof item;
  both now carry a `bar-guard` skip line first.

## Blocked By

- Pstack Ticket 128 and tiered Ticket 140. Overlaps Pstack Ticket 131 if
  `deslop` changes the shared core.

## Scope Exclusions

- Installing or wiring checks: Ticket 146.
- A `CONSTRAINTS.md`.
