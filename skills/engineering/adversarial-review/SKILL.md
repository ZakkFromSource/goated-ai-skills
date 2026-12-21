---
name: adversarial-review
description: Use when the user asks to break, stress-test, interrogate, or adversarially review a change, design, or decision, and wants only findings that a run reproduces, not a quality or standards review.
metadata:
  goated-category: engineering
---

# Adversarial Review

## Purpose

Try to break a change and keep only what a run proves. Reviewers attack the
change against its intent. The main agent reruns each finding's command and
keeps a finding only when the output shows a failure that breaks the intent.
The result is a report of verified findings. This skill applies no fixes.

It has two modes:

- **Change mode**, the default: a diff, branch, commit range, or pull request
  with code that can run.
- **In-flight mode**: a decision, plan, or claim made before there is code to
  run, reviewed while changing course is still cheap.

This is a correctness review. Spec fit, standards, and maintainability belong
to `standards-and-spec-review`; trust boundaries belong to
`code-security-review`; reach beyond the diff, such as callers and consumers
of a changed interface, belongs to `change-impact-review`.

## Inputs

- The scope the user names. Otherwise, the branch diff from its merge base
  with the base branch, through the working tree.
- The change's intent: the request, the commits, and any pull request
  description.
- For in-flight mode, the artifact (the decision, plan, diff hunk, or claim)
  and the contract it must satisfy.
- Whether subagents are available and approved for this run, and any reviewer
  models the user has configured.

## Dependencies

Hard: None.

Soft:
- receiving-code-review when verified findings will be acted on
- tdd when an in-flight claim is about behavior: its RED test is the doubt step
- grill-with-docs when the intent cannot be stated without a material guess

Fallback: Without subagents, or when the user has not approved them, run one
reviewer in sequential passes with the same brief and report shape. Without
companion skills, keep the findings report and hand it to the user.

## Workflow

1. State the intent:
   - Restate in your own words what the change must do, from the request, the
     commits, and the pull request description. Ask the user when the intent
     is unclear; a guessed intent makes every verdict a guess.
   - Done when the intent is written in two to five sentences that a reviewer
     can test against.

2. Choose the mode and the reviewers:
   - Use in-flight mode when there is no code to run yet; read
     [In-Flight Mode](references/in-flight-mode.md) and follow it in place of
     steps 3 to 5.
   - Use one or more independent reviewers when subagents are available and
     approved. Otherwise run the single-agent fallback below.
   - Use a different model for a reviewer only when the user has configured
     one, and only with the user's consent for this run.

3. Brief the reviewers:
   - Read [Reviewer Brief](references/reviewer-brief.md) whole and write every
     reviewer's brief from it. Every reviewer gets the same brief: the scope,
     the intent, and the instruction to break the change, prove each finding
     with a run against the real code, and report only what was run.
   - Give each reviewer its own scratch place for repros, such as a separate
     worktree or temporary folder, with the scope's uncommitted changes copied
     in. A reviewer never edits the reviewed tree.
   - Done when each reviewer has started or each sequential pass is planned.

4. Verify every finding:
   - Rerun each finding's exact command yourself, against the reviewed ref.
   - Keep a finding only when the output shows the failure and the failure
     breaks the intent. Drop a finding whose command was not given, does not
     reproduce, shows output the intent allows, or needs a future change to
     matter. Style, naming, structure, and speculative risk are dropped.
   - Merge findings that share one root cause, and credit every reviewer that
     found it.
   - Done when every reported finding is kept or dropped with a reason.

5. Report:
   - Write the report in the Output Contract shape. Adversaries find different
     failures, so keep every verified finding, not one reviewer's list.
   - Apply no fixes. Hand the report to the user, or to `receiving-code-review`
     when the findings will be acted on.

### Single-Agent Fallback

When subagents are unavailable or not approved, run the same brief yourself in
sequential passes, one attack angle per pass, such as inputs and edge cases,
state and ordering, callers and contracts, and failure paths. Keep each pass's
repros apart and record each pass as a reviewer in the report. Verify and
report exactly as in steps 4 and 5. State in the report that the reviewer was
not independent of the author's context, since shared context hides shared
blind spots.

## Output Contract

```markdown
## Adversarial Review

- Mode: <change | in-flight>
- Scope: <ref range, paths, or artifact>
- Reviewers: <count and kind, such as 3 subagents | 1 agent in 4 sequential passes>
- Intent: <the restatement>

### Verified Findings

1. <title>
   - Command: <exact command>
   - Output: <what it printed, trimmed to the failure>
   - Intent requires: <the output the intent requires>
   - Breaks the intent by: <one sentence>
   - Found by: <reviewer or pass names>

<or: No verified findings.>

### Dropped

| Reviewer | Dropped | Why |
| --- | --- | --- |
| <reviewer or pass> | <count> | <not run, did not reproduce, allowed by the intent, style only, needs a future change> |

- Independence: <independent reviewers | single agent, not independent of the author's context>
```

In-flight mode replaces Verified Findings with its classified findings and adds
the cycle count, as [In-Flight Mode](references/in-flight-mode.md) shows. Zero
verified findings is a valid result; report it plainly.

## Delegation

Main owns the intent, the scope, the brief, every rerun, the keep-or-drop
call, and the report. Reviewers own only their attacks and repros. A reviewer
returns the report section of its brief: `Status` (`DONE`,
`DONE_WITH_CONCERNS`, `NEEDS_CONTEXT`, or `BLOCKED`) and each finding with its
command, output, and the output the intent requires. On `NEEDS_CONTEXT`,
answer and restart that reviewer once; on `BLOCKED`, record it in the Dropped
table as a gap, never as a clean pass. Without delegation, use the
single-agent fallback.

## Guardrails

- A finding without the command that produced it is dropped, however
  plausible. Reviewer confidence is a claim, not a reproduction.
- Rerun before keeping. Never copy a reviewer's output into the report as
  verified.
- Do not fix, refactor, or commit during the review. The report is the result.
- Keep repros out of the reviewed tree, and delete scratch folders you made
  when the review ends.
- A reviewer never receives the author's claim that the change is correct;
  give it the intent and the scope.
- Do not send code or data to another model or external tool without the
  user's consent for that run. Keep credentials and private data out of
  briefs and reports.

## References

- [Reviewer Brief](references/reviewer-brief.md): read whole at step 3, and
  write every reviewer's brief from it.
- [In-Flight Mode](references/in-flight-mode.md): read at step 2 when there
  is no code to run yet.

## Source

Change mode adapts Pstack's `interrogate` skill (cursor/plugins, MIT, commit
`4d5593e`). In-flight mode adapts agent-skills' `doubt-driven-development`
skill (MIT, commit `e997ac5`). Both are restated in GOATED's words.
