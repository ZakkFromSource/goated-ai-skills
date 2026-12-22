# Portable Enforcement Core Delivery Order

Source spec: `docs/specs/2026-11-17-portable-enforcement-core.md`

Parallel waves across the round 2 and round 3 order files:
[hook-friction-round-3-waves.md](hook-friction-round-3-waves.md), which
replaces waves 5 to 10 of
[hook-friction-round-2-waves.md](hook-friction-round-2-waves.md)

1. `tickets/archive/079-enforcement-contract-and-event-model.md`
   - Status: Completed, merged and archived on 2026-11-18.
   - Blocked by: `tickets/archive/065-adapter-loads-count-until-compaction.md`,
     `tickets/archive/068-adapter-reference-reads-turn-signals.md`,
     `tickets/archive/069-adapter-closeout-review-and-verification.md`,
     `tickets/archive/070-adapter-review-intake-hold.md`,
     `tickets/archive/072-orientation-and-plans-in-routes.md`,
     `tickets/archive/073-notices-for-retrospective-and-onboarding.md`,
     `tickets/archive/077-undocumented-override-phrases.md`,
     `tickets/archive/086-adapter-repeated-failure-red-runs.md`,
     `tickets/archive/087-adapter-routing-orientation-by-reads-and-outside-writes.md`,
     `tickets/archive/088-adapter-wider-plain-reads.md`,
     `tickets/archive/089-adapter-design-holds-without-written-text.md`,
     `tickets/archive/090-adapter-test-edit-reference-thresholds.md`,
     `tickets/archive/091-adapter-review-size-and-installs.md`,
     `tickets/archive/092-adapter-whole-reads-and-read-order.md`,
     `tickets/archive/093-adapter-inline-script-writes.md`,
     `tickets/archive/094-adapter-own-subagent-reports-continue-the-turn.md`,
     `tickets/archive/095-adapter-joint-holds-in-one-message.md`,
     `tickets/archive/096-adapter-early-closeout-note.md`
   - Enables: a harness-neutral statement of the rules, and scenarios any
     adapter can be checked against.
2. `tickets/archive/098-adapter-contract-gaps.md`
   - Status: Completed, merged and archived on 2026-11-18.
   - Blocked by: `tickets/archive/079-enforcement-contract-and-event-model.md`
   - Enables: an adapter as strict as the contract it enforces, before its
     code moves.
3. `tickets/archive/080-adapter-rules-read-the-event-model.md`
   - Status: Completed, merged and archived on 2026-11-18.
   - Blocked by: `tickets/archive/079-enforcement-contract-and-event-model.md`,
     `tickets/archive/098-adapter-contract-gaps.md`
   - Enables: rules that no longer know which harness they run in.
4. `tickets/archive/081-shared-enforcement-core.md`
   - Status: Completed, merged and archived on 2026-11-18.
   - Blocked by: `tickets/archive/080-adapter-rules-read-the-event-model.md`
   - Enables: one core, callable by import or by a JSON command.
5. `tickets/archive/082-neutral-usage-log-and-report.md`
   - Status: Completed, merged and archived on 2026-11-18.
   - Blocked by: `tickets/archive/081-shared-enforcement-core.md`,
     `tickets/archive/078-skill-usage-reference-counts.md`
   - Enables: the same measurement in every harness.
6. `tickets/archive/083-adapter-guide-and-worked-example.md`
   - Status: Completed, merged and archived on 2026-11-18.
   - Blocked by: `tickets/archive/081-shared-enforcement-core.md`
   - Enables: adapters written by anyone, checked by the scenarios.
7. `tickets/084-pi-agent-adapter.md`
   - Blocked by: `tickets/archive/083-adapter-guide-and-worked-example.md`,
     `tickets/archive/082-neutral-usage-log-and-report.md`
   - Enables: the enforced workflow in Pi Agent.
8. `tickets/085-opencode-adapter.md`
   - Blocked by: `tickets/084-pi-agent-adapter.md`
   - Enables: the enforced workflow in OpenCode.
9. `tickets/180-one-hook-system-for-any-harness-prototype.md`
   - Blocked by: `tickets/archive/083-adapter-guide-and-worked-example.md`
   - Enables: a decision on one shared adapter for every harness with hooks,
     and what becomes of 084 and 085.
10. `tickets/184-upgrade-check-by-model-and-harness-version.md`
    - Blocked by: `tickets/182-branch-size-no-longer-asks-for-verification.md`
    - Enables: seeing what a model or harness upgrade changed.

The extraction is two tickets. Ticket 080 is the prefactoring: it makes
the rules read the event model while they still live in the Claude Code
adapter, proved by the existing tests. Ticket 081 is then a mechanical
move plus the two ways in. Together they would not fit one session, and
080 alone leaves a working adapter.

Ticket 079 waits for the last adapter tickets of the three preceding
specs, in `tickets/adapter-written-line-holds-order.md`,
`tickets/registry-reference-reads-order.md` and
`tickets/skill-placement-gates-order.md`: they settle the rules the
contract states and change the files the extraction moves. Tickets 077 and
078 are in `tickets/skill-usage-data-detail-order.md`; 077 may change the
override parsing the extraction then moves.

Ticket 079 also waits for Tickets 086 to 096, hook-friction round 3, in
`tickets/adapter-low-signal-holds-order.md` and
`tickets/adapter-hold-delivery-and-coverage-order.md`. They change gates
and how holds are delivered, so the contract is written once, after them.
The waves from here on are in
[hook-friction-round-3-waves.md](hook-friction-round-3-waves.md).

Ticket 098 was added by Ticket 079's review. Where the adapter was looser
than the contract, the maintainer decided on 2026-11-18 that the contract
states today's behaviour and marks each gap, and that 098 fixes the code
before 080 starts moving it.

Ticket 085 follows 084 so the second real adapter can reuse what the
first learned; they could run in parallel if the maintainer prefers, at
the cost of some duplicated translation code.

Ticket 180 was added on 2026-12-22, when the maintainer asked for research
and a prototype of hooks that work in any harness, before `v2.0.0`. Tickets
084 and 085 stay held until its verdict, which may replace them.

Ticket 184 waits for round 8, so its first figures describe the corrected
rules. If 180 finds that the log or the event model must change too, make one
format change instead of two.

The maintainer approved the order up to `v2.0.0` on 2026-12-22. Ticket 180
runs beside round 8 (`tickets/hook-friction-round-8-order.md`), then 184. A
spec from 180's verdict and the second real adapter come next. That adapter
has no ticket yet, and the release waits for it.

## Ready Frontier

- `tickets/084-pi-agent-adapter.md`
- `tickets/180-one-hook-system-for-any-harness-prototype.md`
- `tickets/184-upgrade-check-by-model-and-harness-version.md`

Tickets 079, 098, 080, 081, 082 and 083 are completed and archived.

## Coverage

- AC1 (the ADR) → 079
- AC2 (the contract covers every gate) → 079, 098 (its gaps)
- AC3 (the core knows no harness) → 081
- AC4 (Claude Code behaviour unchanged) → 080, 081
- AC5 (command and import agree) → 081
- AC6 (conformance scenarios) → 079
- AC7 (the worked example) → 083
- AC8 (the same log from any harness) → 082
- AC9 (the mod reads the log) → 082
- AC10 (Pi Agent adapter) → 084
- AC11 (OpenCode adapter) → 085
- AC12 (repo checks) → every ticket
