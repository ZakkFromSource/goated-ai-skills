# Model-Tiered Autonomy, Track 1 Delivery Order

Source spec: `docs/specs/2026-11-29-model-tiered-autonomy.md`

The maintainer approved the spec on 2026-11-29 and asked that related
changes share a ticket, each sized for one session. This order runs
alongside [the Pstack adoption order](pstack-selective-adoption-order.md);
its waves share that order's numbers, so tickets from both can run in the
same wave where they do not overlap. Ticket 138 also carries the Pstack
spec's shared-policy line.

1. `tickets/138-trust-tiers-in-the-shared-policy.md`
   - Status: Completed, merged and archived on 2026-12-17 (ADR 0007 accepted).
   - Blocked by: None.
   - Overlaps: none.
   - Enables: every other ticket in this order.
2. `tickets/139-the-trust-config-and-tier-resolution.md`
   - Status: Completed, merged and archived on 2026-12-17.
   - Blocked by: `tickets/138-trust-tiers-in-the-shared-policy.md`
   - Overlaps: `docs/install.md` with Pstack Ticket 131 in the same wave.
   - Enables: Tickets 141 and 142.
3. `tickets/140-a-hold-on-pushes-past-the-hard-limits.md`
   - Status: Completed, merged and archived on 2026-12-17.
   - Blocked by: `tickets/138-trust-tiers-in-the-shared-policy.md`
   - Overlaps: the shared core, the contract and the scenario files with
     Pstack Ticket 131, if its `deslop` content check changes the core.
   - Enables: enforced hard limits at every tier.
4. `tickets/141-references-for-long-autonomous-runs.md`
   - Status: Completed, merged and archived on 2026-12-18.
   - Blocked by: `tickets/139-the-trust-config-and-tier-resolution.md`
   - Overlaps: `handoff` with Pstack Ticket 131, merged by then, and with
     Pstack Ticket 136, which follows it.
   - Enables: final delivery.
5. `tickets/142-add-automate-me.md`
   - Status: Completed, merged and archived on 2026-12-18.
   - Blocked by: `tickets/139-the-trust-config-and-tier-resolution.md`, `tickets/150-script-foundation.md`
   - Overlaps: the registry and catalogs with any Pstack ticket adding a
     skill in the same wave.
   - Enables: final delivery.

## Waves

- Wave 23: 138, beside Pstack Phase A and deterministic-skills 150.
- Wave 24: 139 and 140 in parallel, beside Pstack Ticket 131.
- Wave 25: 141 and 142 in parallel, beside Pstack Ticket 132.

## Merge Notes

- In Wave 24, merge 131 or 139 first, then the other, keeping both changes
  to `docs/install.md`.
- After 140 merges, regenerate the adapter's text fixture and run the
  skill-usage mod's tests.
- After each merge, sync the installed copies of the changed skills and
  stack files.

## Ready Frontier

- None. Every ticket here is completed and archived.

## Coverage

- AC1 (the policy text) → 138
- AC2 (the schema and its tests) → 139
- AC3 (tier-resolution fixtures) → 139
- AC4 (the ADR and the router's guardrail) → 138 and 139
- AC5 (the push hold) → 140
- AC6 (the four references) → 141
- AC7 (`automate-me`) → 142
- AC8 (the install docs) → 139
- AC9 (`CONTEXT.md` terms) → 138
- AC10 (repo checks) → every ticket
- Added by the deterministic-skills spec
  (`docs/specs/2026-11-30-deterministic-skills.md`, R5, AC6): `automate-me`
  in Ticket 142 registers a `kind`. See
  [its order](deterministic-skills-order.md).
