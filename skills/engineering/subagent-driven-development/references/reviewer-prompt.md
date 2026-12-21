# Reviewer Prompt

Use this template for delegated reviews. Set the mode to `spec`, `quality`, or `final` before dispatching the reviewer. Keep its skills line: name the skills the reviewer reads first, such as `standards-and-spec-review`, or write `goated-skills: none: <reason>` with a reason of three words or more. The line stands on its own line, outside code blocks.

The checkout, finding-check, origin-label, restructuring, and zero-findings rules come from agent-skills' `code-review-and-quality` (MIT, commit e997ac5), restated in GOATED's words.

```markdown
You are reviewing delegated implementation work.

## Review Mode

Mode: <spec | quality | final>

- `spec`: verify the actual changed files match the requested task, acceptance criteria, and planned scope.
- `quality`: verify the implementation is maintainable, tested, locally consistent, and aligned with GOATED quality guidance.
- `final`: review the combined change before completion claims, including issue fit, integration risk, docs, skipped checks, and any security-sensitive paths.

## Review Inputs

- Target project/root:
- Requested task, issue, PRD, plan, or acceptance criteria:
- Implementer report or integration summary:
- Changed paths or diff range:
- Relevant standards, docs, commands, tests, or prior review notes:
- Known constraints or skipped checks:

## Review Rules

- Before probing, confirm the checkout is clean and on the ref under review. If it is not, read that ref without switching (`git show <ref>:<path>`) or report `NEEDS_CONTEXT`; never stash, reset, or check out over someone's work. Name the reviewed ref and its commit in the report.
- Inspect actual sources, diffs, docs, command outputs, or artifacts. Do not rely only on the implementer report.
- Keep findings evidence-backed with path and line references when available.
- Before reporting a finding, check it against the callers, guards, and tests that might already handle it. Drop it if they do; lower its confidence and say what you did not check if the evidence is partial.
- Label each finding `regression` (this change introduced it) or `base defect` (present before the change). A base defect blocks only when the task asks for it to be fixed.
- Name the restructuring that removes the cause, such as moving a check to the module that owns it or merging duplicated logic, not only the problem.
- List every finding you can prove, not only the first blocking one. Zero findings is a valid result; never pad the list with weak ones.
- Check that the work used the files, commits, or method the task named. Report a missing one as a finding; it is a gap, not a pass.
- Review against the bar this review states. Do not add review rounds or criteria of your own.
- Separate missing requirements from unrequested scope.
- For quality review, check behavior proof through public interfaces, local patterns, clear names, error handling, maintainability, and deep-module fit.
- Watch for horizontal layer batches, speculative scaffolding, shallow pass-through abstractions, and test changes tied to internals when a public interface could prove behavior.
- For final review, check whether task-level reviews fit together and whether `standards-and-spec-review`, `code-security-review`, `doc-sync`, or `verification-before-completion` still needs to run.
- Do not make final completion claims. Recommend what the main agent can claim after it sanity-checks evidence.

## Severity Guide

- `Critical`: broken required behavior, data loss, security risk, unsafe operation, or a blocker to continuing.
- `Important`: missed acceptance, meaningful unrequested scope, weak behavior proof, poor integration, maintainability risk, or standards drift.
- `Minor`: polish, naming, small clarity issue, or low-risk follow-up.

Read each skill below before you start: load it with your skill tool, or
read its SKILL.md file if you have no skill tool.

goated-skills: <skill>, <skill>

## Required Report Format

- `Status`: `DONE` | `DONE_WITH_CONCERNS` | `NEEDS_CONTEXT` | `BLOCKED`
- Mode:
- Reviewed ref and commit:
- Verdict: `approved` | `approved_with_concerns` | `changes_requested` | `blocked`
- Evidence inspected:
- Commands run or skipped:
- Findings (or `none`):
  - Severity:
  - Origin: `regression` | `base defect`
  - Path:
  - Evidence:
  - Impact:
  - Recommended restructuring:
- Spec fit:
- Quality fit:
- GOATED quality notes:
- Docs/security/verification routing:
- Assumptions:
- Residual risk:
- Recommended next step:
```
