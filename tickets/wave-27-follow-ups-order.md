# Wave 27 Follow-Ups Delivery Order

Source: follow-ups that Wave 27's reviews and syncs found (2026-12-21 and
2026-12-22), and Ticket 179, which Ticket 170's reviews found. The maintainer
accepted them on 2026-12-22. Blockers are written as ticket paths.

1. `tickets/170-a-check-counts-only-when-it-checks.md`
   - Status: Completed, merged and archived on 2026-12-22.
   - Blocked by: None
   - Overlaps: the shared core, the contract and its scenarios with any core
     ticket in the same wave.
   - Enables: Ticket 179.
2. `tickets/171-sync-the-category-readmes.md`
   - Status: Completed, merged and archived on 2026-12-22.
   - Blocked by: None
   - Overlaps: none.
   - Enables: final delivery.
3. `tickets/172-say-that-listed-commands-are-proof.md`
   - Status: Completed, merged and archived on 2026-12-22.
   - Blocked by: None
   - Overlaps: `project-standards-calibration` with Ticket 163; the
     registry with any ticket that adds a reference.
   - Enables: final delivery.
4. `tickets/173-descriptions-use-the-words-people-use.md`
   - Status: Completed, merged and archived on 2026-12-22.
   - Blocked by: None
   - Overlaps: none.
   - Enables: final delivery.
5. `tickets/174-validator-prints-any-character.md`
   - Status: Completed, merged and archived on 2026-12-22.
   - Blocked by: None
   - Overlaps: none.
   - Enables: final delivery.
6. `tickets/179-hidden-commands-meet-the-gates.md`
   - Status: Completed, merged and archived on 2026-12-22.
   - Blocked by: `tickets/170-a-check-counts-only-when-it-checks.md`
   - Overlaps: the shared core, the contract and its scenarios with any core
     ticket in the same wave.
   - Enables: final delivery.

## Waves

- Wave 28: 170 to 174, beside Tickets 163 and 164. All can run in parallel.
- Wave 29: 179, beside Tickets 175 to 177.

## Merge Notes

- Merge 172 after 163 when they share a wave: both may edit
  `project-standards-calibration`, which is 4 words under its limit.
- Ticket 170 changes an enforced rule: regenerate the adapter's text fixture
  if a hold's text changes, and run the skill-usage mod's tests.

## Ready Frontier

- None. Every ticket here is completed and archived.

## Coverage

- Commands wrongly read as checks, or not read as checks → 170
- READMEs the sync tool misses → 171
- Skill guidance and the schema text on listed checks → 172
- Two description gaps, and the Codex and Hermes install notes → 173
- The validator's encoding stop → 174
- Pushes and commits hidden inside quoted or nested text, and what a crash in
  the core does → 179
