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
  to a test file. It clears by a skip line naming
  `standards-and-spec-review`, for the turn, or by a person's skip of that
  skill; loading the skill does not clear it, as for `scripted-edit`.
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
  the skill does not clear; near misses for a marker in a string, a comment
  that mentions one, a doc, a skip outside tests, and a line or file that
  already carried its marker. One existing closeout scenario that adds
  `# type: ignore` at the person's request now carries the skip line.
- **Elsewhere.** No notice, closeout item, registry reference signal, or
  usage-log entry beyond the hold itself, which the usage log records as it
  does every hold. The skill-usage mod names the hold (`meaning.ts`) and
  its adapter text fixture carries it.

## Implementation Notes

- **Word budget.** `standards-and-spec-review` (1,663 words) and
  `project-standards-calibration` (1,620) now pass the 1,500-word
  decomposition threshold the validator reports. Kept whole on purpose: the
  bar guard is part of every standards review, and the ratchet and
  circularity rules are part of every enforcement classification, so a
  reference would be read each time anyway, and it would add a registry
  `references` entry while other Wave 25 tickets edit the registry. Both stay
  well under the 300-line cap (176 and 207 lines).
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
  branch makes the review-and-verification count 14 and adds both touched
  skills to the list above the 1,500-word threshold. Another branch that
  adds fixtures or grows a skill edits the same lines; keep both, and rerun
  that test after the merge.
- An existing adapter test (`test_near_miss_an_edit_of_a_directive_comment_needs_proof`)
  and closeout scenario add suppression comments to test the Proof item;
  both now carry a `standards-and-spec-review` skip line first.

## Blocked By

- Pstack Ticket 128 and tiered Ticket 140. Overlaps Pstack Ticket 131 if
  `deslop` changes the shared core.

## Scope Exclusions

- Installing or wiring checks: Ticket 146.
- A `CONSTRAINTS.md`.
