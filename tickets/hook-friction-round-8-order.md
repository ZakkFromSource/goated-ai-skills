# Hook Friction Round 8 Delivery Order

Source spec: `docs/specs/2026-12-22-hook-friction-round-8.md`

The maintainer approved the spec and this order on 2026-12-22. The round
lands before `v2.0.0`.

1. `tickets/181-line-range-reads-and-security-by-project-path.md`
   - Status: Completed, merged and archived on 2026-12-22.
   - Blocked by: None
   - Enables: line-range reads before the router loads, and security holds
     that judge a file by its place in the project.
2. `tickets/182-branch-size-no-longer-asks-for-verification.md`
   - Status: Completed, merged and archived on 2026-12-22.
   - Blocked by: `tickets/181-line-range-reads-and-security-by-project-path.md`
   - Enables: a passing check as enough on a large branch.
3. `tickets/183-line-placement-edit-tools-and-truthful-docs.md`
   - Status: Completed, merged and archived on 2026-12-22.
   - Blocked by: None
   - Enables: route lines where the hold sees them, edit tools from the start,
     and public docs that match the repo.

Ticket 182 follows 181 because both change the Verification item's code, the
contract's closeout rows, and the same scenario files. Ticket 183 changes no
core code and shares no file with them, apart from fixtures and registry
entries that quote skill text.

## Waves

- First: 181 and 183 in parallel, beside Ticket 180, which is in
  `tickets/portable-enforcement-core-order.md` and changes no core code.
- Then: 182.

## Merge Notes

- The live hooks may run from the checkout, so merging 181 or 182 puts its
  rules in force at once.
- Regenerate the adapter's text fixture if a hold text changes:
  `uv run --no-project --with pyyaml --with jsonschema python tests/test_skill_usage_mod.py --write`.
- After 182 merges, sync the installed `verification-before-completion` and
  the stack files. After 183, sync the router, `software-design-principles`,
  and the shared policy.
- The full test suite runs once per merge, on the merged work.

## Ready Frontier

- None. Every ticket here is completed and archived.

## Coverage

- AC1, AC2 (line-range reads) → 181
- AC3 (a file's place in the project) → 181
- AC4 (comments in example env files) → 181
- AC5, AC6 (size and the other Verification triggers) → 182
- AC7 (saved session state) → 182
- AC8 (skill and policy text) → 182 for `verification-before-completion`, 183
  for the rest
- AC9 (public docs) → 183
- AC10 (contract and scenarios) → 181 and 182
- AC11 (repo checks) → every ticket
