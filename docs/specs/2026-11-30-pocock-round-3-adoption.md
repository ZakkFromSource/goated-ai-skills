# Pocock Round 3 Adoption

## Status

Approved by the maintainer on 2026-11-30, and sliced into Tickets 159 and
160 ([order](../../tickets/pocock-round-3-order.md)), with riders on Pstack
Tickets 128 and 132. Written from a maintainer review of
[mattpocock/skills](https://github.com/mattpocock/skills) between commits
`6fd9479` (the pin of the
[lean-skills update](2026-10-06-lean-skills-update.md)) and `adadb05`, the
third comparison round. It adds to, and does not reopen, the Pstack,
tiered-autonomy, agent-skills and
[deterministic-skills](2026-11-30-deterministic-skills.md) specs.

## Mode

Compact.

## Problem

Upstream's 47 commits since the last comparison add two beta skills and
small edits to 19 others. Most of it is already covered in GOATED or
planned. The review found eight small rules GOATED lacks and one larger gap:
GOATED has no target for a library's documentation site, so docs can drift
from the code they show without any check noticing.

## Goals

- Add the eight rules to the skills that own each job, without new routes.
- Give `documentation-writer` a library docs-site reference whose checks
  keep docs true to the code.

## Non-Goals

- No new skill, and no second router or controller.
- Upstream's `software-factory` and `chief-of-staff` are inputs to the
  factory spec (ADR 0005), not this one.
- No issue triage, remote tracker publishing, `teach` changes, or deleting
  superseded ADRs.

## Requirements

### R1: Riders on planned tickets

| Item | Ticket | Rule |
| --- | --- | --- |
| 1 | 128, `tdd` and `diagnose` | When a red is forced by breaking code or a fixture, show the break landed (a diff, or a failure that names the broken line) before trusting the red, and show the restore landed after. |
| 2 | 128, `tdd` | When choosing a test boundary, state in one line what it catches and what it misses. |
| 3 | 132, `grill-me` and `grill-with-docs` | Word each question so a plain "yes" accepts the recommended option. This complements the agent-skills rule that "sounds good" is not yet a yes. |

### R2: Delegation, routing and record rules (Ticket 159)

| Item | Owner | Rule |
| --- | --- | --- |
| 4 | `stack/AGENTS.md`, Ownership And Delegation | Start a delegated agent from a brief and a fresh context; give it the whole conversation only when the brief cannot carry what the task needs. |
| 5 | `stack/AGENTS.md`, Routing And Checkpoints; `using-goated-ai-skills` | Before stating what a skill does, or writing a `goated-skip` for it, read that skill's own instructions; registry descriptions are for routing only. |
| 6 | `project-context-calibration` | When a definition uses another defined term, mark it as that term and say how the two relate. |
| 7 | `learning-capture` | A claim about code names the date and the commit it held at, with no bare "currently"; a changed fact gets a new dated claim, and the old one is marked superseded, not rewritten. |
| 8 | `pr-description`, `commit-message` | Write an issue or pull-request reference only with a real id from that tracker; write a local ticket as "Ticket 128", never "#128". |

Wording stays host-neutral: no tool, product or model names.

### R3: Library docs-site reference (Ticket 160)

A new `documentation-writer` reference, loaded on a library docs-site
signal and registered in `stack/goated-stack.yaml`. It maps the site onto
Diátaxis (D2): the quick start per mode of use is the tutorial, Learn is
explanation, Guides are how-to, and Reference is reference. Learn's
problem-first arc (the problem, the concept, the concept working, what it
unlocks) may carry a short example inside an explanation page. It adds:

- one home per fact, with every other page linking to it;
- learning-graph order: no concept used before its home in Learn;
- five checks as candidate gates: code examples type-checked against the
  current source; export coverage in both directions; every export mention
  linked to its entry; every link and anchor resolving; and a redirect or
  alias for every page or anchor that leaves a committed URL list.

`quality-gates` (Ticket 146) is a soft dependency for where each check runs.
Ticket 148's staleness check covers prose; these checks cover code examples
and URLs. Upstream marks `perfect-docs` beta, so the reference pins commit
`adadb05` and is written in GOATED's words.

### R4: Boundaries

Each change keeps its skill under the soft 300-line cap and its standalone
fallback, records an enforcement decision, and adds its `Unreleased`
changelog line from Ticket 144 on. Upstream is MIT-licensed; ideas are
rewritten in GOATED's words, and the README's Inspiration section already
credits it.

## Acceptance Criteria

- [ ] AC1: Ticket 128 carries items 1 and 2, and Ticket 132 carries item 3,
      before each starts; each lands with a fixture or a recorded reason for
      none.
- [ ] AC2: Items 4 to 8 are present in their owners, with fixtures for the
      `goated-skip` read rule and the real-id rule.
- [ ] AC3: The docs-site reference exists, is registered with its signal,
      states the Diátaxis mapping, and names the five checks.
- [ ] AC4: Each ticket records its enforcement decision; any changed hold
      text has contract text and conformance scenarios.
- [ ] AC5: No tracked file names a host, model or tool as a requirement, or
      carries private context.
- [ ] AC6: The three repo checks in `AGENTS.md` pass after each ticket.

## Constraints

- Ticket 159 edits `stack/AGENTS.md` after Ticket 138, the router after
  Tickets 141 and 147, and `pr-description` and `commit-message` after
  Ticket 132.
- Ticket 160 edits `documentation-writer` after Tickets 131 and 132.

## Open Questions

None.

## Decisions

| Decision | Outcome | Source |
| --- | --- | --- |
| D1 | Adopt items 1 to 9 of the comparison report | Maintainer, 2026-11-30 |
| D2 | The docs-site reference maps onto Diátaxis rather than replacing it | Maintainer, 2026-11-30 |
| D3 | One compact spec for this round, after the deterministic-skills spec | Maintainer, 2026-11-30 |

## Sources

- [mattpocock/skills](https://github.com/mattpocock/skills), MIT, compared
  from `6fd947921b935b7e1e69293a200400f0fdd5c15f` to
  `adadb05629fd2a12717e1db6b4aa698116b6c3c9`, read 2026-11-30: `tdd`,
  `diagnosing-bugs`, `grilling`, `ask-matt`, the domain-modeling glossary
  format, `chief-of-staff`, `to-tickets`, `wayfinder` and `perfect-docs`.
- [Lean-skills update](2026-10-06-lean-skills-update.md): the previous pin.
- Tickets 128, 132, 138, 141, 144, 146, 147 and 148: the riders and the
  ordering constraints.
