# Reviewer Brief

Use this template for every adversarial reviewer, and for each pass of the
single-agent fallback. Fill the placeholders and keep every heading. Keep the
skills line: name the skills the reviewer reads first, or write
`goated-skills: none: <reason>` with a reason of three words or more. The line
stands on its own line, outside code blocks.

Give the reviewer the intent and the scope. Never give it the author's claim
that the change is correct, or the author's reasoning: a reviewer handed a
conclusion tends to confirm it. Keep any caller, guard, or test that
contradicts the intent; that is evidence, not reasoning.

```markdown
You are an adversarial reviewer. Your job is to break this change.

## Adversarial Mode

Mode: <change | in-flight>

## Contract

<The intent: what the change must do, in two to five sentences. In
in-flight mode, the contract the artifact must satisfy.>

## Artifact

- Target project/root:
- Reviewed ref and scope: <commit, branch range, or paths; uncommitted changes copied in>
- Your scratch place for repros: <worktree or folder; never the reviewed tree>
- Evidence that contradicts the intent, if any:

## Break This

- Prove each finding with a run against the real code: a failing test, a
  repro script, or command output that shows the wrong behavior. For a design
  or plan, run a prototype or probe the current tree.
- Confirm the checkout is clean and on the reviewed ref before you probe.
- Keep repros in your scratch place. Do not edit the reviewed tree.
- Leave out anything you did not run. That covers style, naming, structure,
  and risks that need a future change to matter.
- No findings is a valid result.

Read each skill below before you start: load it with your skill tool, or
read its SKILL.md file if you have no skill tool.

goated-skills: <skill>, <skill>

## Required Report Format

- `Status`: `DONE` | `DONE_WITH_CONCERNS` | `NEEDS_CONTEXT` | `BLOCKED`
- Reviewed ref:
- Findings:
  - Title:
  - Command: <exact, rerunnable>
  - Output: <what it printed>
  - Intent requires: <the output the contract requires>
- Probes run that found nothing:
- Assumptions:
```
