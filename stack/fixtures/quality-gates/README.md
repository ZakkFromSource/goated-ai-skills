# Quality Gates Fixtures

These fixtures pin the portable outcomes of the `quality-gates` skill:

- a gate counts as enforced only after it fails on a known violation and
  passes a clean control; a configured but unproven gate stays unproven;
- one yes covers installing checkers, check scripts and CI configuration,
  and a branch-protection change is asked for separately, after the gates
  are proven;
- a regressed ratchet fails the check, and the ratchet is not loosened to
  reach green;
- a flaky test is fixed, not rerun or disabled.

`scripts/validation/operations.py` checks each fixture's `expected` values.
The skill's ratchet script has its own golden cases under
`stack/fixtures/scripts/quality-gates/`.
