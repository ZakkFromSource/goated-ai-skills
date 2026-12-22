# Ticket 184: Show What A Model Or Harness Upgrade Changed

## Parent Spec

`docs/specs/2026-11-17-portable-enforcement-core.md` (R8; AC8)

That spec limits the log to what the skill-usage mod stores. On 2026-12-22
the maintainer approved adding the model and the harness version, and a short
check to run after each upgrade.

## Type

AFK.

## Problem

An upgrade can change how well the hooks fit, and nothing shows it:

- **A model upgrade changes behavior under the same rules.** In five weeks of
  usage, one model version was held about twice as often per model call as
  the one before it. The usage log records neither the model nor the harness
  version, so this took a separate reading of private transcripts.
- **A harness upgrade can switch enforcement off.** The adapter reads its
  harness's event and transcript formats. When it cannot, it allows the call
  and warns the user, but the log records nothing. A break looks the same as
  a quiet week.

## What To Build

- **Two facts in the log.** Each session's entries can be tied to the model
  that was acting and the harness's own version, both as the harness states
  them. A model that changes mid-session is recorded from that point. When
  the harness does not say, the log says unknown and never guesses. A version
  comes from the session itself, since one machine can hold several installed
  versions.
- **Actions let through unchecked.** Each time the adapter allows a call or a
  turn's end because it could not check it, the log records that it happened
  and the kind of cause, with no path, command, or message text.
- **A before-and-after report.** The report command can compare two models or
  two harness versions: sessions, turns, holds per turn by gate, the share
  met and declined, and actions let through unchecked. It prints the counts
  behind each rate, and says when a side has too little data to compare.
- **A short upgrade check**, written in `adapters/README.md`: start a fresh
  session, see one hold and its clearing, then run the report. It says what
  each result means and what to do next, and points to the existing Model
  Upgrade Calibration guidance when skill text may need to change.

No rule may read the model or the version. Keep both out of what the core
judges, so every decision stays the same whichever model is running.

The log's format gets a new version. Entries of versions 1 to 3 stay readable,
and the skill-usage mod reads the new version.

Hook decision: a usage-log entry. No gate, notice, or closeout item changes.

## Recommended First Reads

- `adapters/README.md`: The Usage Log.
- `stack/schemas/usage-log.schema.json`, and `usage_log.py` in
  `adapters/core/goated_core/`.
- `adapters/core/goated_usage_report.py`: the report command.
- `adapters/claude-code/goated_adapter/`: where the hook input and transcript
  are read, and where an unchecked action is let through.
- `adapters/claude-code/skill-usage/hooks/usage-log.ts`: the mod's reader.
- `skills/agent-workflows/framework-agnostic-skill-creator/references/skill-evaluation.md`:
  Model Upgrade Calibration.
- `tickets/archive/082-neutral-usage-log-and-report.md`: the log's design.

## Acceptance Criteria

- [ ] A recorded session's log gives its model and harness version. A session
      that switches model shows both, each from the right point.
- [ ] A harness that states neither is logged as unknown, and a subagent is
      logged with its own model.
- [ ] An event with no transcript, and one the adapter cannot read, are each
      allowed as today and leave one entry with the kind of cause.
- [ ] The report compares two models and two harness versions on a sample log,
      shows the counts behind each rate, and declines to compare when a side
      has too little data.
- [ ] A log mixing versions 1 to 3 with the new one is read in full by the
      report and by the skill-usage mod.
- [ ] The same request gives the same decision whatever the model or version,
      and a check fails if a rule reads either.
- [ ] The new entries hold no prompt text, command, path, or message text.
- [ ] Following the written check in a fresh session shows a hold, its
      clearing, and both in the report under the right version.
- [ ] `adapters/README.md`, `adapters/writing-an-adapter.md`, and the log's
      schema describe the new fields.
- [ ] The repo checks in `AGENTS.md` pass.

## Expected Proof

- The usage-log, report, and Claude Code adapter tests, with sample logs of
  each version.
- The skill-usage mod's tests (`claude plugin test .` in
  `adapters/claude-code/skill-usage`).
- One live run of the written check, with the harness version noted.
- The repo checks in `AGENTS.md`.

## Blocked By

- `tickets/182-branch-size-no-longer-asks-for-verification.md`

## Scope Exclusions

- Changing any rule by model, or tuning gates from the report's results.
- Sending the log anywhere, or running the check automatically.
- Recording cost, tokens, or provider.
- The blind test of the stack against no stack, which is later work.
- Filling in the model or version for sessions already logged.
