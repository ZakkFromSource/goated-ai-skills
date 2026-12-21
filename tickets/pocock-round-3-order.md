# Pocock Round 3 Delivery Order

Source spec: `docs/specs/2026-11-30-pocock-round-3-adoption.md`

The maintainer approved the spec on 2026-11-30. Its waves share the numbers
of the Pstack, tiered-autonomy, agent-skills and deterministic-skills
orders. The spec's riders (R1) are not tickets here: they were added to
`tickets/128-proof-that-can-fail-and-lessons-that-stick.md` and
`tickets/132-sharper-writing-and-clarification-rules.md`, whose Parent Spec
sections cite this spec. Blockers are written as ticket paths.

1. `tickets/159-delegation-routing-and-record-rules.md`
   - Status: Completed, merged and archived on 2026-12-21.
   - Blocked by: `tickets/138-trust-tiers-in-the-shared-policy.md`, `tickets/132-sharper-writing-and-clarification-rules.md`, `tickets/141-references-for-long-autonomous-runs.md`, `tickets/147-add-idea-refine.md`, `tickets/144-goated-adopts-versioned-releases.md`
   - Overlaps: none once its blockers merge.
   - Enables: final delivery.
2. `tickets/160-library-docs-site-reference.md`
   - Status: Completed, merged and archived on 2026-12-21.
   - Blocked by: `tickets/131-add-deslop-for-the-writing-skills.md`, `tickets/132-sharper-writing-and-clarification-rules.md`, `tickets/144-goated-adopts-versioned-releases.md`
   - Overlaps: `stack/goated-stack.yaml` with every Wave 26 ticket that edits the registry.
   - Enables: final delivery.

## Waves

- Wave 26: 159 and 160, beside Pstack 133 to 136, agent-skills 146 and 148,
  and deterministic-skills 154 to 158.

## Merge Notes

- If Ticket 159 changes hold text, regenerate the adapter's text fixture
  and run the skill-usage mod's tests.
- Ticket 160 edits the registry: merge it one at a time with the other
  Wave 26 registry changes.
- After each merge, sync the installed copies of the changed skills and
  stack files. Each ticket adds its `Unreleased` changelog line.

## Ready Frontier

- None. Every ticket here is completed and archived.

## Coverage

- AC1 (riders on Tickets 128 and 132) → 128 and 132
- AC2 (items 4 to 8) → 159
- AC3 (the docs-site reference) → 160
- AC4 (enforcement decisions) → 159 and 160, and the riders' tickets
- AC5 (no host requirement or private context) → every ticket
- AC6 (repo checks) → every ticket
