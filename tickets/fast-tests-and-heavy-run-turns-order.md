# Fast Tests And Turns For Heavy Runs Delivery Order

Source spec: `docs/specs/2026-12-23-fast-tests-and-heavy-run-turns.md`

The maintainer approved the spec's scope and this order on 2026-12-23. The
tickets land before `v2.0.0`.

1. `tickets/185-fast-test-guidance-in-tdd-and-quality-gates.md`
   - Status: Completed, merged and archived on 2026-12-23.
   - Blocked by: None
   - Enables: fast tests from the start, and a method for slow suites.
2. `tickets/186-take-turns-with-heavy-runs.md`
   - Status: Completed, merged and archived on 2026-12-23.
   - Blocked by: None
   - Enables: heavy runs one at a time on a shared computer.
3. `tickets/187-point-policy-and-briefs-to-taking-turns.md`
   - Status: Completed, merged and archived on 2026-12-23.
   - Blocked by: `tickets/186-take-turns-with-heavy-runs.md`
   - Enables: agents that know to take a turn.
4. `tickets/188-show-the-heavy-run-queue-skill.md`
   - Status: Completed, merged and archived on 2026-12-24.
   - Blocked by: `tickets/187-point-policy-and-briefs-to-taking-turns.md`
   - Enables: seeing the queue by asking, without a command to remember.

The maintainer asked for Ticket 188 on 2026-12-23, after the first three had
merged.

## Waves

- First: 185 and 186 in parallel. Ticket 185 writes under `skills/` and
  `stack/`; Ticket 186 writes under `tools/`, its own test module, and the
  `tools/` entry in `AGENTS.md`.
- Then: 187, from a `main` that holds 186. It also changes `AGENTS.md`.
- Last: 188, on its own. After it merges, sync the skill and the stack files,
  and add the skill's junction.

## Merge Notes

- Regenerate the skill-usage mod's registry copy after 185 changes the
  registry: `uv run python tests/test_skill_usage_mod.py --write`.
- After 185 merges, sync the installed `tdd`, `quality-gates` and
  `using-goated-ai-skills`, and the stack files. After 187, sync `subagent-driven-development` and the shared policy.
- The full test suite runs once per merge, on the merged work.

## Ready Frontier

- None. Every ticket here is completed and archived.

## Coverage

- AC1 to AC4 (guidance) → 185
- AC5 to AC11 (the helper) → 186
- AC12 (docs that agree) → 186 for `tools/README.md`, 187 for the rest
- AC13 (repo checks) → every ticket
- AC14 (showing the queue) → 188
