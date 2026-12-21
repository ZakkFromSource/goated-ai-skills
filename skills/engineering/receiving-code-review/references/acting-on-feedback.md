# Acting On Feedback

Read at step 5 when an accepted or disputed item needs a route, at step 6
before fixing more than one accepted item, and at step 7 when feedback asks
for cleanup, a new abstraction, more scaffolding, or tests of a particular
shape.

## Choose The Route

- Use `code-security-review` for exploitable risk, trust boundaries, auth, permissions, secrets, user data, persistence, unsafe execution, or security-sensitive config.
- Use `standards-and-spec-review` when the question is whether the implementation fits the issue, acceptance criteria, project standards, or allowed scope.
- Use `tdd` when the fix changes observable behavior, a public interface, or a regression-prone workflow that should have behavior proof.
- Use `code-refinement` when the accepted item is scoped cleanup, simplification, or refactoring that should preserve behavior.
- Use `writing-plans` before broad, risky, or multi-step feedback implementation.
- Use `subagent-driven-development` when independent accepted items can be delegated with clear write ownership and review evidence.
- Use `doc-sync` when accepted feedback changes docs, public behavior, architecture, standards, configuration, tests, or user-facing workflows.

## Implement One Item At A Time

- Prefer the smallest vertical slice that fixes and proves the reviewed behavior.
- Fix high-risk blockers first, especially correctness, security, data loss, broken builds, and failed acceptance.
- Then handle simple mechanical fixes, followed by more complex refactors or behavior changes.
- Verify each fix before moving to the next item. If items are tightly coupled and must be fixed together, name that coupling and verify the grouped behavior explicitly.
- Keep rejected, unclear, deferred, and non-actionable items out of the edit batch.

## Preserve Design Discipline

- Push back on horizontal batches, broad cleanup, speculative scaffolding, or "proper abstraction" requests unless source evidence shows they improve the current task.
- Evaluate abstraction suggestions through the deep-module lens: a useful abstraction should expose a small meaningful interface that hides real behavior and improves locality.
- Reject shallow pass-through layers, test-only hooks, and future-proofing that widen interfaces without reducing real complexity.
- Prefer tests through public interfaces and vertical behavior proof over implementation-detail tests created only to satisfy a review comment.
