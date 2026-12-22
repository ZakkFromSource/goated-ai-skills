# Ticket 182: Branch Size No Longer Asks For Verification

## Parent Spec

`docs/specs/2026-12-22-hook-friction-round-8.md` (R4; AC5 to AC8, AC10, AC11)

## Type

AFK. Decision D3 (the maintainer, 2026-12-22).

## What To Build

On a branch with 400 or more changed lines, a passing check after the last
code change is enough. The closeout stops asking for the verification skill
because of size alone.

- **The Verification item.** Branch size stops being a trigger. A `full`
  route, a subagent's code change, and a security-sensitive file still are.
- **Proof and Unfinished keep their jobs.** A large branch with no check after
  the last code change is asked for Proof, and one whose check failed for
  Unfinished, as today.
- **Verification points go.** They served only the size trigger. Session state
  saved with one still loads.
- **Review is unchanged:** its item, its 400-line threshold, and its review
  points.
- **The skill says the same.** `verification-before-completion` drops branch
  size from the conditions that always call for its full controller. The new
  text names no framework, tool, or model.

Update the contract, the Claude Code adapter's README row, the conformance
scenarios, and any registry entry or fixture that quotes the old rule in the
same change.

Hook decision: no new gate, notice, or closeout item. One trigger of an
existing closeout item is removed.

## Recommended First Reads

- The parent spec: R4, AC5 to AC7, and decision D3 with its trade-off.
- `stack/enforcement-contract.md`: Closeout Items, and Review Points.
- `skills/engineering/verification-before-completion/SKILL.md`: Activation.
- `tickets/archive/122-core-reviews-kept-across-small-follow-ups.md`: where
  verification points came from.
- In `adapters/core/goated_core/`: the Verification item in `actions.py`, and
  the saved session state.

## Acceptance Criteria

- [x] On a branch with 400 or more changed lines, a turn on a `standard` route
      whose check passed after its last code change is not asked for
      Verification, at a commit or at its end.
- [x] The same turn without a check is asked for Proof, and after a failed
      check for Unfinished.
- [x] A `full` route, a subagent's code change, and a security-sensitive file
      still ask for Verification, on a branch of any size.
- [x] The Review item and its points behave as before.
- [x] Session state saved before the change, verification point included,
      still loads.
- [x] The skill, the contract, and the adapter's README state the same rule,
      and no text still mentions a verification point.
- [x] Conformance scenarios cover the item holding, each way it clears, and
      the large-branch near miss.
- [ ] The repo checks in `AGENTS.md` pass. (The validator and the context
      comparison pass; the full suite is left to the merge.)

## Expected Proof

- The conformance scenarios, through the core and the example translator.
- The core's closeout and saved-state tests, and the Claude Code adapter's
  tests through its hook.
- The repo checks in `AGENTS.md`.

## Blocked By

- `tickets/181-line-range-reads-and-security-by-project-path.md`

## Scope Exclusions

- The Review item, and any change to the 400-line threshold.
- Asking for Verification only at a turn's end, which the maintainer declined.
- Reading a background check's result when it arrives.
- A skip line that defers a closeout item.
