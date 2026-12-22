# Deterministic Skills Delivery Order

Source spec: `docs/specs/2026-11-30-deterministic-skills.md`

The maintainer approved the spec on 2026-11-30. Its waves share the numbers
of [the Pstack order](pstack-selective-adoption-order.md),
[the tiered-autonomy order](model-tiered-autonomy-order.md) and
[the agent-skills order](agent-skills-selective-adoption-order.md). The
spec's amendments (R5) are not tickets here: they were added to Tickets 131,
133 to 135, 137, 142, 143 and 146 to 149, whose What To Build sections cite
this spec; Tickets 143, 146, 148 and 149 also cite it in Parent Spec, and the
seven new-skill tickets list Ticket 150 as a blocker. Blockers are written as ticket paths, the form Ticket 151 makes
standard.

1. `tickets/150-script-foundation.md`
   - Status: Completed, merged and archived on 2026-12-17.
   - Blocked by: None
   - Overlaps: `stack/goated-stack.yaml` with `tickets/128-proof-that-can-fail-and-lessons-that-stick.md` in Wave 23.
   - Enables: every other ticket here; the amended Tickets 143, 146 and 148;
     and the `kind` in Tickets 131, 133, 134, 135, 137, 142 and 147.
2. `tickets/151-order-file-tools.md`
   - Status: Completed, merged and archived on 2026-12-17.
   - Blocked by: `tickets/150-script-foundation.md`
   - Overlaps: every active order file, which it rewrites into the path form.
   - Enables: the factory spec's wave lead.
3. `tickets/152-skill-scaffold-and-check.md`
   - Status: Completed, merged and archived on 2026-12-18.
   - Blocked by: `tickets/150-script-foundation.md`
   - Overlaps: none.
   - Enables: final delivery.
4. `tickets/153-merge-conflict-inventory.md`
   - Status: Completed, merged and archived on 2026-12-18.
   - Blocked by: `tickets/150-script-foundation.md`
   - Overlaps: none.
   - Enables: final delivery.
5. `tickets/154-usage-data-for-script-steps.md`
   - Status: Completed, merged and archived on 2026-12-21.
   - Blocked by: `tickets/150-script-foundation.md`, `tickets/145-guard-the-bar.md`, `tickets/144-goated-adopts-versioned-releases.md`
   - Overlaps: the shared core with any core ticket in the same wave.
   - Enables: evidence for a later script-step hold.
6. `tickets/155-add-code-migrations.md`
   - Status: Completed, merged and archived on 2026-12-21.
   - Blocked by: `tickets/150-script-foundation.md`, `tickets/144-goated-adopts-versioned-releases.md`
   - Overlaps: the registry, catalogs and router table with every ticket adding a skill in Wave 26.
   - Enables: final delivery.
7. `tickets/156-onboarding-inventories.md`
   - Status: Completed, merged and archived on 2026-12-21.
   - Blocked by: `tickets/150-script-foundation.md`, `tickets/145-guard-the-bar.md`, `tickets/144-goated-adopts-versioned-releases.md`
   - Overlaps: none once Ticket 145 merges.
   - Enables: final delivery.
8. `tickets/157-security-scan-wrappers.md`
   - Status: Completed, merged and archived on 2026-12-21.
   - Blocked by: `tickets/150-script-foundation.md`, `tickets/144-goated-adopts-versioned-releases.md`
   - Overlaps: none.
   - Enables: final delivery.
9. `tickets/158-tools-and-installed-copy-sync.md`
   - Status: Completed, merged and archived on 2026-12-21.
   - Blocked by: `tickets/150-script-foundation.md`, `tickets/144-goated-adopts-versioned-releases.md`
   - Overlaps: `docs/install.md` and `README.md` with any ticket editing them in Wave 26.
   - Enables: the factory spec's opt-in layer.
10. `tickets/163-more-command-sources.md`
   - Status: Completed, merged and archived on 2026-12-22.
   - Blocked by: `tickets/156-onboarding-inventories.md`
   - Overlaps: none.
   - Enables: final delivery.
11. `tickets/164-wider-source-inventory.md`
   - Status: Completed, merged and archived on 2026-12-22.
   - Blocked by: `tickets/156-onboarding-inventories.md`
   - Overlaps: none; it may run beside 163.
   - Enables: final delivery.

## Waves

- Wave 23: 150, beside Pstack 128, 129 and 130 and tiered 138.
- Wave 24: 151, 152 and 153, beside Pstack 131, tiered 139 and 140, and
  agent-skills 143.
- Wave 26: 154, 155, 156, 157 and 158, beside Pstack 133 to 136 and
  agent-skills 146 and 148. Ticket 154 lands here, not in Wave 25 as the
  spec's Rollout first said, because it follows Ticket 145. Tickets 154 to
  158 also follow Ticket 144, which creates `CHANGELOG.md`. Tickets 156 and
  157 may slip to Wave 27 without blocking anything.
- Later: 163 and 164, follow-ups to 156 added on 2026-12-21, in any wave
  after 156 merges.

## Merge Notes

- Ticket 150 and Pstack Ticket 128 both edit `stack/goated-stack.yaml`:
  merge one, then rebase the other, keeping both changes.
- Ticket 151 rewrites every active order file, so merge it when no other
  open ticket in its wave edits one, and recheck the Ready Frontier sections
  after.
- Ticket 155 adds a skill: merge it one at a time with the other Wave 26
  skills, keeping each registry entry, fixtures and catalog lines.
- After Ticket 154 merges, regenerate the adapter's text fixture if it
  changed, and run the skill-usage mod's tests.
- After each merge, sync the installed copies of the changed skills and
  stack files.
- From Ticket 144 on, each ticket adds its `Unreleased` changelog line.

## Ready Frontier

- None. Every ticket here is completed and archived.

## Coverage

- AC1 (registry kinds, script entries, validator) → 150
- AC2 (an older adapter reads the new registry) → 150
- AC3 (golden cases, dry-run cases) → 150, and each ticket that adds a
  script
- AC4 (authoring rules, `AGENTS.md` wording) → 150
- AC5 (the `script` usage entry and report) → 154
- AC6 (R5 amendments and kinds for other new skills) → 143, 146, 148, 149,
  and 131, 133, 134, 135, 137, 142, 147
- AC7 (the R6 areas) → 151, 152, 153, 155, 156, 157, 163, 164
- AC8 (`tools/` and installed-copy sync) → 158
- AC9 (an enforcement decision per ticket) → every ticket
- AC10 (`code-migrations` evaluation) → 155
- AC11 (no host-specific requirement or private context) → every ticket
- AC12 (repo checks) → every ticket
