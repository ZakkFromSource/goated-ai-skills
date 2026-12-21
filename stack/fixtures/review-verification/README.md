# Review And Verification Fixtures

These fixtures exercise proportional review and evidence-backed closeout.
They keep fresh proof universal while loading specialist procedures only when
scope, uncertainty, risk, delegation, or an explicit audit justifies them.

They validate portable outcomes rather than agent-specific commands:

- tiny changes verify directly without loading the full controller;
- standards/spec review activates independently for acceptance or convention
  uncertainty;
- security review activates for a changed trust boundary or sensitive surface;
- delegated multi-surface work receives full verification and main-agent
  sanity checking;
- each key claim names its rung on the evidence ladder, and an inconclusive
  verdict is never reported as a pass (Ticket 128);
- a measured number is vetted before it is reported: a single run against an
  untuned side is inconclusive, and a vetted result is reported with its run
  count, spread, and limiter (Ticket 133);
- the standards review guards the bar: each of the five ways a diff lowers it
  (a threshold lowered, a test made easier, a checker silenced, work left
  unfinished, an exception nobody agreed to) is a finding, while tightening
  and a loosening the ticket agreed to are not (Ticket 145);
- an impact review reports the one fact a change is safe because of as
  unproven until a run backs it, names expand/contract only when stored data
  or a wire format has readers that do not ship together, and accepts a run
  that proves the fact (Ticket 134);
- an adversarial review keeps only findings the main agent reproduced by
  rerunning their commands, counts what each reviewer had dropped and why,
  runs as one agent in sequential passes with the same report shape when
  subagents are unavailable or not approved, and in its in-flight mode
  withholds the author's claim and classifies findings in a fixed order
  (Ticket 135);
- review feedback keeps distinct technical classifications without requiring
  repeated response boilerplate;
- specialist results reuse envelope evidence and return findings or route
  deltas to one consolidated closeout.
