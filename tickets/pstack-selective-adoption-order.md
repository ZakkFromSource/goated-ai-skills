# Selective Pstack Skill Adoption Delivery Order

Source spec: `docs/specs/2026-11-29-pstack-selective-adoption.md`

The maintainer approved the spec on 2026-11-29 and asked that related
changes share a ticket, each sized for one session. The spec's rollout gates
each phase on the one before it, so every ticket in a phase is blocked by the
whole previous phase. The shared-policy line from R6 is delivered in Ticket
138 of [the tiered-autonomy order](model-tiered-autonomy-order.md), which
edits `stack/AGENTS.md` anyway.

1. `tickets/128-proof-that-can-fail-and-lessons-that-stick.md`
   - Status: Completed, merged and archived on 2026-12-17.
   - Blocked by: None.
   - Overlaps: `stack/goated-stack.yaml` with deterministic-skills Ticket 150
     in the same wave.
   - Enables: tests seen to fail, the evidence ladder Tickets 134 and 137
     use, and the premise step Ticket 133 builds on.
2. `tickets/129-design-and-planning-principles-from-pstack.md`
   - Status: Completed, merged and archived on 2026-12-17.
   - Blocked by: None.
   - Overlaps: none.
   - Enables: the missing design principles in their owning skills.
3. `tickets/130-delegation-retrieval-and-blind-evaluation.md`
   - Status: Completed, merged and archived on 2026-12-17.
   - Blocked by: None.
   - Overlaps: none.
   - Enables: gap-aware delegation and blind skill evaluation.
4. `tickets/131-add-deslop-for-the-writing-skills.md`
   - Status: Completed, merged and archived on 2026-12-17.
   - Blocked by: `tickets/128-proof-that-can-fail-and-lessons-that-stick.md`,
     `tickets/129-design-and-planning-principles-from-pstack.md`,
     `tickets/130-delegation-retrieval-and-blind-evaluation.md`,
     `tickets/150-script-foundation.md`
   - Overlaps: `retrospective` with Ticket 128, merged by then;
     `docs/install.md` with Ticket 139 in the same wave.
   - Enables: Ticket 132.
5. `tickets/132-sharper-writing-and-clarification-rules.md`
   - Status: Completed, merged and archived on 2026-12-18.
   - Blocked by: `tickets/131-add-deslop-for-the-writing-skills.md`
   - Overlaps: the writing skills with Ticket 131, merged by then.
   - Enables: Phase C.
6. `tickets/133-add-measurement-vetting.md`
   - Status: Completed, merged and archived on 2026-12-21.
   - Blocked by: `tickets/131-add-deslop-for-the-writing-skills.md`,
     `tickets/132-sharper-writing-and-clarification-rules.md`, `tickets/150-script-foundation.md`
   - Overlaps: `prototype` with Ticket 136 in the same wave; the registry and
     catalogs with Tickets 134 and 135.
   - Enables: the tiered-autonomy evidence loop, which is deferred.
7. `tickets/134-add-change-impact-review.md`
   - Status: Completed, merged and archived on 2026-12-21.
   - Blocked by: `tickets/131-add-deslop-for-the-writing-skills.md`,
     `tickets/132-sharper-writing-and-clarification-rules.md`, `tickets/150-script-foundation.md`
   - Overlaps: the registry and catalogs with Tickets 133 and 135.
   - Enables: Phase D.
8. `tickets/135-add-adversarial-review.md`
   - Status: Completed, merged and archived on 2026-12-21.
   - Blocked by: `tickets/131-add-deslop-for-the-writing-skills.md`,
     `tickets/132-sharper-writing-and-clarification-rules.md`, `tickets/150-script-foundation.md`
   - Overlaps: the registry and catalogs with Tickets 133 and 134; the
     contract and scenarios if `review-intake` changes.
   - Enables: Phase D.
9. `tickets/136-bakeoffs-and-decision-logs.md`
   - Status: Completed, merged and archived on 2026-12-21.
   - Blocked by: `tickets/131-add-deslop-for-the-writing-skills.md`,
     `tickets/132-sharper-writing-and-clarification-rules.md`
   - Overlaps: `prototype` with Ticket 133 in the same wave; `handoff` with
     Ticket 141, merged by then.
   - Enables: Phase D.
10. `tickets/137-add-app-verification-harness.md`
    - Status: Completed, merged and archived on 2026-12-22.
    - Blocked by: `tickets/133-add-measurement-vetting.md`,
      `tickets/134-add-change-impact-review.md`, `tickets/135-add-adversarial-review.md`,
      `tickets/136-bakeoffs-and-decision-logs.md`, `tickets/150-script-foundation.md`
    - Overlaps: none.
    - Enables: final delivery.

## Waves

- Wave 23: 128, 129 and 130 in parallel (Phase A), beside deterministic-skills
  150.
- Wave 24: 131 (Phase B).
- Wave 25: 132 (Phase B).
- Wave 26: 133, 134, 135 and 136 in parallel (Phase C).
- Wave 27: 137 (Phase D, HITL).

## Merge Notes

- Wave 26 adds three skills at once: merge them one at a time, keeping each
  skill's registry entry, fixtures and catalog lines.
- Any ticket that changes an enforced rule regenerates the adapter's text
  fixture after merging and runs the skill-usage mod's tests, as earlier
  rounds did.
- After each merge, sync the installed copies of the changed skills and
  stack files.

## Ready Frontier

- None. Every ticket here is completed and archived.

## Coverage

- AC1 (`app-verification-harness` and its live trial) → 137
- AC2 (`change-impact-review`) → 134
- AC3 (`measurement-vetting`) → 133
- AC4 (`adversarial-review`) → 135
- AC5 (`deslop` and the six soft dependencies) → 131
- AC6 (every R6 upgrade) → 128, 129, 130, 132 and 136, and the
  shared-policy line in tiered-autonomy Ticket 138
- AC6a (`tdd` tautology fixtures) → 128
- AC7 (an enforcement decision per ticket) → every ticket
- AC8 (no model names, `.cursor/` paths or private context) → every ticket,
  checked in the new-skill tickets 131, 133, 134, 135 and 137
- AC9 (skill evaluation) → 131, 133, 134, 135 and 137
- AC10 (repo checks) → every ticket
- Added by the agent-skills spec
  (`docs/specs/2026-11-30-agent-skills-selective-adoption.md`, R4, AC4): one
  upgrade each in Tickets 131, 132, 133, 134, 135 and 137. See
  [its order](agent-skills-selective-adoption-order.md).
- Added by the deterministic-skills spec
  (`docs/specs/2026-11-30-deterministic-skills.md`, R5, AC6): each new skill
  in Tickets 131, 133, 134, 135 and 137 registers a `kind`. See
  [its order](deterministic-skills-order.md).
- Added by the Pocock round-3 spec
  (`docs/specs/2026-11-30-pocock-round-3-adoption.md`, R1, AC1): the
  forced-red proof and boundary note in Ticket 128, and the "yes accepts"
  wording in Ticket 132. See [its order](pocock-round-3-order.md).
