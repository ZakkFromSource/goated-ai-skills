# Ticket 127: The Skill-Usage Pane Leads With Unprompted Loads

## Parent Spec

None. The design comes from a maintainer grill on 2026-11-29, recorded
under Background and Decisions below. The maintainer approved it the same
day.

## Type

AFK. The maintainer settled the last open question on 2026-11-29 (D15).

## Background

The skill-usage mod (`adapters/claude-code/skill-usage/`) draws a map of
where skill loads came from, around a central ring. The ring fills with the
share of settled holds that were handled (followed or declined), and its
centre reads "N% handled". That display predates most of the adapter's
gates.

The maintainer's own GOATED usage log, 145 sessions, shows why the ring no
longer helps:

- Holds settled as 746 answered, 236 declined and 16 unanswered: about 98%
  handled. The ring is nearly always full, so it does not tell one session
  from another.
- Loads vary much more. Of 930 skill loads, 392 (42%) came only after a hold
  asked for them. Some skills almost never load unasked (`doc-sync` 69 of 80
  loads after a hold, the router 57 of 70, the orientation skill 42 of 42),
  while others mostly do (`commit-message` 118 of 165 chosen by the agent).
- The core report's Holds table shows more holds than outcomes: it counts a
  hold each time it is shown, but settles each gate once per turn
  (`adapters/core/goated_core/usage_report.py`). In that log, 1,418 holds
  were shown and about 1,000 gate-turns settled, so about 30% of holds were
  the same gate holding again in the same turn. `design-reads` repeats most:
  98 holds over 40 turns, up to 8 in one turn.

The question the pane should answer at a glance is therefore "is the stack
working on its own?", not "did the agent comply?".

## Decisions

All confirmed by the maintainer on 2026-11-29.

| # | Decision |
| --- | --- |
| D1 | The headline measure is the **unprompted share**: loads caused by the agent, a route line, or a subagent, divided by those plus loads caused by a hold. |
| D2 | Loads the user causes (a typed `/command`, or a prompt naming the skill) are left out of both parts of the share. They still show on their stations. |
| D3 | Holds declined with a skip line are not in the share; the Hooks station shows them. |
| D4 | The share is for the current session, shown beside a **usual** share: this project's share across all its stored sessions, or across every project while this project has fewer than 5 stored sessions. |
| D5 | The ring is drawn in the load colour, with no good or bad tone, plus a tick at the usual share. There is no target. |
| D6 | With no load counted yet (a new session, or one where every load was the user's), the ring is an empty track, the centre reads "— unprompted", and the usual share still shows. Never a 0% or 100% made from nothing. |
| D7 | The centre reads, top to bottom: "N% unprompted", `SKILLS`, "N loaded" (distinct skills loaded, as today), "usual N%". |
| D8 | The handled share leaves the centre and joins the Hooks station label, with **friction** beside it: settled holds per writing turn (one per gate per turn, as the mod's `×N` rows and rates count them), plus repeats per writing turn, for example "98% · 1.0/turn · +0.4 repeats". A red "N unanswered" follows when above zero. |
| D9 | The map keeps its stations and links as they are: `Your /cmd`, `You asked`, `Router`, `Agent` with its small `Subagents` node, `Hooks`, and `References`. Its animations stay. |
| D10 | Below the map, the Session tab shows, in order: a summary line, the skill ledger, the activity feed, the per-hook table, and the references table. |
| D11 | The summary line keeps only Routes and Writing turns. Routed skills, Side sessions, Adapter holds, Overrides and Subagents move to All time. |
| D12 | The **skill ledger** replaces the Session tab's skill table: each skill's loads as a bar split into free (agent, route line or subagent) and forced (after a hold), with "free/total" beside it. User-caused loads are not in the bar. |
| D13 | The red "not followed" badge on Hooks goes, since the Hooks label now carries the count. The amber waiting, pink reads-before-load and blue subagents badges stay. |
| D14 | All time opens with a strip of the unprompted share for the last 20 sessions, with a line at the usual share. |
| D15 | All time's per-skill table becomes a skill ledger too, in the same form as the Session tab's, so a skill's row reads the same on both tabs. |

The maintainer reads the pane first, to tune gates and skills. Later, once
other people adopt the mod, the tuning views may move to a secondary tab and
the centre may take a measure for a wider audience; that is not this ticket.

## What To Build

- The unprompted share (D1 to D3) and the usual share (D4), from the loads
  by cause the mod already stores per session and the project key each
  stored session carries. A session another adapter logged counts in the
  share like any other.
- Friction (D8) from settled holds and repeats per writing turn. The GOATED
  usage log carries no writing turns, so sessions read from it add nothing
  to friction or its usual. If the stored summary does not already count
  holds shown apart from holds settled, add that count as an optional field,
  so older summaries still read.
- The new centre, ring, tick and empty state (D5 to D7), and the Hooks label
  (D8). The map's layout and animations otherwise stay (D9).
- The Session tab's order, summary line and skill ledger (D10 to D12), and
  the badge change (D13).
- The All time trend strip (D14), the summary-line parts that move there
  (D11), and All time's skill ledger (D15).
- `/skill-usage report` shows the unprompted share, its usual, and friction
  where it shows totals today.
- The picture's text description, read by screen readers, says the new
  centre and Hooks figures.
- The mod's README: the pane section, the picture's ring sentence, and the
  badge list.

## Recommended First Reads

- `adapters/claude-code/skill-usage/README.md`: The Pane, and the picture
  and badge paragraphs.
- `adapters/claude-code/skill-usage/hooks/picture.tsx`: the map data and
  badge types, the ring and its centre text, and the Hooks badge.
- `adapters/claude-code/skill-usage/hooks/view.tsx`: the Session tab, its
  summary line, the usage tables, the All time tab, and the report text.
- `adapters/claude-code/skill-usage/hooks/meaning.ts`: station names and
  rate tones.
- `adapters/claude-code/skill-usage/hooks/classify.ts`: loads by origin,
  writing turns, and adapter hold counts.
- `adapters/claude-code/skill-usage/hooks/holds.ts`: how a repeated hold
  collapses into one row marked `×N`.
- `adapters/core/goated_core/usage_report.py`, its docstring: holds counted
  per showing, outcomes per gate and turn.

## Acceptance Criteria

- [x] A session with 6 agent, 2 route-line, 0 subagent and 5 hold-caused
      loads, plus 2 loads the user asked for, shows "62% unprompted"; the
      user's 2 loads do not change the share. "N loaded" still counts
      distinct skills, the user's included.
- [x] A session whose only loads came from the user shows the empty ring and
      "— unprompted", with the usual share.
- [x] The usual share uses only this project's stored sessions once it has
      5 or more, and every project's before that.
- [x] The ring has no good or bad tone at any share, and its tick sits at
      the usual share.
- [x] A gate held three times in one turn and then answered counts as one
      settled hold and two repeats on the Hooks label.
- [x] The Hooks label shows the handled share and, only when above zero,
      the unanswered count; the red Hooks badge is gone, and the other three
      badges still show.
- [x] The Session tab shows, in order: map, a summary line with only Routes
      and Writing turns, skill ledger, activity feed, per-hook table,
      references.
- [x] A skill loaded twice by the agent and once after a hold shows a ledger
      bar of 2 free and 1 forced, "2/3".
- [x] All time opens with the 20-session strip, and shows the summary-line
      parts the Session tab dropped.
- [x] All time's per-skill table is a ledger: a skill loaded freely 5 times
      and after a hold 3 times across stored sessions shows a bar of 5 free
      and 3 forced, "5/8", in the same form as the Session tab's row.
- [x] Summaries stored by earlier versions still read, with no repeats
      figure where they kept no count.
- [x] The README describes the new centre, Hooks label, ledger, badges and
      strip.

## Hook-Support Decision

None. This ticket changes only how the skill-usage mod draws and words what
it already counts. It adds, renames or retires no skill, changes no
trigger, router gate, route, ticket order or script step, and changes no
gate, hold text, closeout item or what the adapter or core logs. The shared
core under `adapters/core/` and the registry are untouched, so no gate,
notice, closeout item, registry reference signal or usage-log entry is
needed. The one new stored count, `repeats` in a session summary, is the
mod's own and optional, read from the holds it already hears.

## Expected Proof

- Mod tests for each criterion, each with a near miss.
- The mod's type check adds no errors.
- `claude plugin test .` and `claude plugin validate .` in
  `adapters/claude-code/skill-usage`.
- The repo checks in `AGENTS.md`.
- A live look at the pane in one session, with what was seen noted in the
  closeout.

## Blocked By

- None.

## Scope Exclusions

- Changing any gate, hold text, or what the adapter or core logs.
- The core report command's own output (`goated_usage_report.py`).
- A public-facing centre measure or a secondary tuning tab.
- The Unused tab.
- Syncing installed copies: the lead does that after merging.
