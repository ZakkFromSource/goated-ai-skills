# Wave 26 Retrospective Delivery Order

Source: the Wave 26 retrospective (2026-12-21). The maintainer accepted
proposals 2 to 5; proposal 1 (the mod tests in the checks lists) was not
accepted. Blockers are written as ticket paths.

1. `tickets/165-pin-names-not-counts.md`
   - Status: Completed, merged on 2026-12-21 and archived on 2026-12-22.
   - Blocked by: None
   - Overlaps: `tests/test_validator_compatibility.py` with every ticket
     that adds a skill or fixture, including Ticket 137, and with Ticket 168.
   - Enables: merges that no longer need a hand recount.
2. `tickets/166-shared-tool-lookup-test.md`
   - Status: Completed, merged on 2026-12-21 and archived on 2026-12-22.
   - Blocked by: None
   - Overlaps: `skills/README.md`, Script Steps, with any ticket editing it.
   - Enables: final delivery.
3. `tickets/167-profile-listed-checks-count.md`
   - Status: Completed, merged on 2026-12-21 and archived on 2026-12-22.
   - Blocked by: None
   - Overlaps: the shared core, the contract and its scenarios with any core
     ticket in the same wave.
   - Enables: final delivery.
4. `tickets/168-split-not-trim.md`
   - Status: Completed, merged on 2026-12-21 and archived on 2026-12-22.
   - Blocked by: None
   - Overlaps: `scripts/validation/reporting.py` and the compatibility
     test's expected output with Ticket 165.
   - Enables: final delivery.

## Waves

- Wave 27: 165 to 168, beside Tickets 137 and 149. All four can run in
  parallel.

## Merge Notes

- Merge 165 first, so later merges in the wave use its name pins. A ticket
  that added a skill against the old count pins adds its names to the new
  lists at merge.
- Merge 168 after 165: both edit the compatibility test.

## Ready Frontier

- None. Every ticket here is completed and archived.

## Coverage

- Proposal 2 (name pins) → 165
- Proposal 3 (shared planted-tool test) → 166
- Proposal 4 (profile-listed checks count) → 167
- Proposal 5 (split, not trim) → 168
