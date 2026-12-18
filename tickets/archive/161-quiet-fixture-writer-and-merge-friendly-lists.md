# Ticket 161: Quiet Fixture Writer And Merge-Friendly Test Lists

## Source

The Wave 25 retrospective (2026-12-18). The maintainer accepted two fixes to
land before Wave 26, whose Tickets 154-158 each make more skills hybrid and
touch the registry.

## Type

AFK. Test tooling only: no skill, `stack/`, or `adapters/core/` change.

## Goal

Remove two sources of repeated merge friction:

1. `uv run python tests/test_skill_usage_mod.py --write` rewrote every
   generated module under `adapters/claude-code/skill-usage/tests/` with LF
   line endings. On a Windows checkout with `core.autocrlf=true`, unchanged
   modules then showed as modified with line-ending-only diffs, reverted by
   hand after every regeneration in Wave 25. `registry-fixture.ts` also
   conflicted on every merge that touched `stack/goated-stack.yaml`.
2. The exact `hybrids` set in `tests/test_skill_scripts.py` conflicted when
   Tickets 152 and 153 each added one skill, and the pinned counts in
   `tests/test_validator_compatibility.py` were repeated in several places,
   so a merge could update one copy and miss another.

## What Changed

- `tests/test_skill_usage_mod.py`: `--write` goes through a new
  `write_generated(path, text)`, which leaves a module untouched when its
  text, read with universal newlines, already equals the render. It prints
  `wrote` or `unchanged` for each module. New test:
  `test_write_leaves_a_module_that_differs_only_in_line_endings_untouched`.
- `render_registry_fixture()` writes the registry text as an array with one
  registry line per line, `REGISTRY_LINES`, and the module exports
  `text: REGISTRY_LINES.join('\n')`. `REGISTRY_FIXTURE.text` and `.declared`
  keep their names and values, so the mod's tests read it unchanged. New
  tests: `test_registry_fixture_holds_each_registry_line_on_a_line_of_its_own`,
  and `test_registry_fixture_lines_join_back_to_the_registry_text`, which
  parses every `REGISTRY_LINES` entry, joins them, and compares the result
  with the registry text, so a dropped line or a lost trailing empty entry
  fails in Python too.
  `adapters/claude-code/skill-usage/tests/registry-fixture.ts` is
  regenerated in the new layout.
- `tests/test_skill_scripts.py`: the `hybrids` set holds one skill per
  line, alphabetically, with a comment saying why.
- `tests/test_validator_compatibility.py`: `SKILL_COUNT`,
  `CATALOG_ENTRY_COUNT`, `SHARED_POLICY_WORDS`, and `FIXTURE_SCENARIO_COUNTS`
  (one fixture family per line, in output order) each own their count.
  `ROUTING_SCENARIO_COUNT` is read from the family table.
  `EXPECTED_SUCCESS_OUTPUT` and every assertion of a current-repository
  count read these. A comment above them says how to recompute a count: run
  `uv run python scripts/validate_skills.py` and read the success line named
  above each pin. Every pin keeps its value. The reporting test's synthetic
  inputs (`skill_count=37`, `registry_summary=(37, 1193, [])`) are
  arguments, not pins, and stay literal.

## `registry-fixture.ts` Decision

Keep committing it, in the line-per-line layout. The conflict came from its
layout, not from committing it: the whole registry was one JSON string on a
line of about 31,000 characters, so any two registry edits changed the same
line. With one registry line per fixture line, Git merges the fixture
wherever it merges the registry, and the merged fixture equals a fresh
render (probe below).

The alternatives cost more and were not taken:

- Building it at test time: the mod's tests run in Claude Code's plugin test
  kit, which has no file system, YAML parser, or Python. Both
  `claude plugin test .` and the `Skill-usage mod` workflow would first need
  to run the Python generator, which means changing the mod's test setup
  and CI. The brief rules that out.
- A `.gitattributes` merge rule: Git's built-in drivers are `text`,
  `binary`, and `union`. `binary` still conflicts, and `union` would mix the
  sides of a generated module. A custom driver lives in each clone's Git
  config, not the repository, so it would protect only clones that set it
  up.

Residual: the `declared` map in the fixture, like the registry itself, still
conflicts when two branches change references of skills that sit next to
each other in the registry. That is the same conflict the registry has.
Resolve the registry, then run `--write`.

## Probes

Recorded on 2026-12-18 on a Windows worktree with `core.autocrlf=true`.
Scripts were kept in the session scratchpad and are not tracked.

1. Writer noise, before the fix: on a clean checkout,
   `uv run python tests/test_skill_usage_mod.py --write` printed `wrote` for
   all four modules, and `git status --short` then listed `adapter-texts.ts`,
   `marker-fixtures.ts`, `registry-fixture.ts`, and `usage-log-session.ts`
   as modified. Git warned that LF would be replaced by CRLF in each. After
   the fix, on the same clean checkout, it printed `unchanged` for all four,
   and `git status --short` listed only the edited test file. The unit test
   failed when the unchanged-content check was disabled
   (`AssertionError: True is not false`) and passed once it was restored.
2. Registry fixture merge: a throwaway repository held the registry and its
   fixture. Branch A inserted a line at registry line 100 and branch B at
   line 600, and each regenerated the fixture; then B merged A. Old layout:
   `registry-fixture.ts` conflicted. New layout: the merge was clean, and the
   merged fixture equalled a fresh render of the merged registry.
3. Hybrid set merge: a throwaway repository held `tests/test_skill_scripts.py`.
   Branch A added `commit-message` to `hybrids` and branch B added `tdd`,
   each in alphabetical place; then B merged A. At `HEAD` before this ticket
   (several names per line, rewrapped): conflict. With this ticket's layout:
   clean, with all seven names one per line. Two additions that sort next
   to each other still conflict in any layout. That conflict is honest, and
   resolving it means keeping both lines.
4. Count owner: setting `SKILL_COUNT = 45` failed both
   `test_successful_cli_preserves_exact_output_and_zero_exit_status` and
   `test_aggregate_results_preserve_baseline_groups`. Restoring it to 44
   passed them.

## Hook-System Decision

None. `AGENTS.md` asks for a decision when a skill, its triggers, router
gate, route or ticket order, or script steps change. This ticket changes
only repository tests and one generated test module of the skill-usage mod.
It adds or changes no skill, trigger, gate, notice, closeout item,
registry reference signal, or usage-log entry, so `adapters/core/`,
`stack/enforcement-contract.md`, and the conformance scenarios stay as they
are. No `CHANGELOG.md` line is needed: this is test tooling, and no line is
added before `v2.0.0`.

## Acceptance Criteria

- [x] `--write` on a clean checkout leaves `git status` clean (probe 1 and
      the unit test).
- [x] The hybrid set reads one skill per line, and a simulated parallel
      addition merges cleanly (probe 3).
- [x] Each pinned count has one owner with a recompute comment, and every
      pin keeps its value (probe 4).
- [x] The `registry-fixture.ts` decision is recorded and implemented
      (probe 2).
- [x] The three repository checks pass.

## Scope Exclusions

- The enforcement core under `adapters/core/` (Ticket 162 runs there in
  parallel), skill folders, `stack/`, and `CHANGELOG.md`.
- The skill-usage mod's own code and tests, and its CI workflow.
