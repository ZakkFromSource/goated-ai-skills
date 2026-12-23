---
name: quality-gates
description: Use when a project's automated checks or CI must be chosen, installed, wired, or proven, when a check's bar or a coverage or warning ratchet must be set, when a test suite is slow, or when a gate keeps failing, flaking, or getting switched off.
metadata:
  goated-category: engineering
---

# Quality Gates

## Purpose

Set up a project's automated checks and keep them honest. Decide the bar,
pick checks whose verdicts do not all come from the agent's own tests, run
each where it is cheapest, list every command once, and count a gate as
enforced only after it has been seen to fail on a known violation.

Use this skill to add or tighten checks such as tests, lint, formatting, type
checks, dependency audits, coverage, or size budgets; to wire them into local
scripts and CI; to hold a measured value with a ratchet; to speed up a slow
test suite; or to fix a gate that fails, flakes, or was switched off. It does
not record setup steps (`setup-scribe`), review one diff against the bar
(`standards-and-spec-review`), or speed up a slow product (`diagnose`).

## Inputs

- The project's standards profile, normally
  `docs/agents/project-standards.md`: its Commands And Checks and Ratchets
  tables.
- Manifests and lockfiles, existing check scripts, task runners, hook
  configuration, and CI configuration.
- The project's instructions and the user's approval mode.
- For upkeep: the failing or flaky gate's output, and its history.

## Dependencies

Hard: None.

Soft:
- `project-standards-calibration` to create the standards profile when none
  exists, and for the circularity ranks and ratchet rules it records
- `code-security-review` before writing dependency manifests or CI
  configuration
- `setup-scribe` when installing a checker changes the project's setup steps
- `diagnose` for a gate that fails for an unknown reason or flakes
- `tdd` for its rules on fast tests, and `measurement-vetting` before
  reporting a speedup, when a test suite is slow
- `verification-before-completion` before calling the gates proven

Scripts: `scripts/ratchet.py` needs only Python 3.11 or later and its
standard library.

Fallback: Without companion skills or Python, apply the rules below by hand,
say which script step ran as its fallback, and state what was not checked.

## Workflow

1. **Read before asking.** List the checks the project already has, where
   each runs, and whether any was seen failing. Read the profile, manifests,
   scripts, hooks, and CI files first. Done when each existing check has a
   command, a placement, and evidence or "unproven".

2. **Decide the bar.** Ask at most four questions, each with a default, and
   only those the project's files do not already answer:
   - Which dimensions beyond the floor? Default: the floor only, which is
     tests, formatting, lint, a type check where the language has one, and a
     dependency vulnerability audit.
   - Block or warn? Default: block for the floor; warn for a new dimension
     until it is proven and clean.
   - A target number, or today's value? Default: today's value, held by a
     ratchet.
   - The slowest acceptable check? Default: seconds after an edit, a few
     minutes at task end, anything longer in CI only.

   Done when each answer, or the default taken, is stated.

3. **Choose the checks.** Read [Choosing Checks](references/choosing-checks.md)
   before choosing tools or ranks. Rank each check by circularity:
   `external` (a vulnerability database, a published standard), `project`
   (rules a person owns), or `suite` (tests the agent wrote). Include at
   least one `external` check where the ecosystem offers one. Done when each
   check has a tool, a rank, and the dimension it covers.

4. **Place each check by cost.** Run each check after an edit, at task end,
   or in CI, cheapest first, scoped to the changed files where the tool
   allows. Done when each check has one placement and a reason.

5. **Propose, then get one yes.** Show the checks, tools, placements,
   commands, and every file to be written or installed. One yes covers
   installing checkers, adding check scripts, and writing CI configuration.
   Before writing a dependency manifest or CI file, load
   `code-security-review`. Done when the user said yes, or the proposal is
   the result.

6. **Write the checks.** Read [Writing Checks And CI](references/writing-checks-and-ci.md)
   before the first write. Install the checkers, add one script per check,
   and list each command once in the profile's Commands And Checks table. CI
   runs the same commands, never a second copy. In that table, a `Command`
   cell holding only a code span marks a check, and an enforcement adapter may
   count running it as proof. Keep a command that checks nothing (a setup
   step, a formatter that rewrites files, a dry run) out of the table, or put
   words beside its code span, such as "(dry run, not a check)". Done when
   every check runs locally from its listed command.

7. **Prove each gate.** Read [Proving A Gate](references/proving-a-gate.md)
   before the first proof. Plant a known violation, run the gate, and see it
   fail for that violation; remove it, run again, and see it pass on the
   clean control. Only then record the check as `tooling-enforced`. Done when
   each gate has both runs as evidence, or stays recorded as unproven.

8. **Hold measured values with ratchets.** *Script step:* for a value with
   no target, run `python <skill>/scripts/ratchet.py record NAME=VALUE --date
   <YYYY-MM-DD> --direction "<must not fall|must not grow>" --command
   "<cmd>"`, which plans the row in the profile's Ratchets table, then rerun
   it with `--write`. At each later check, run `python
   <skill>/scripts/ratchet.py check NAME=VALUE...`; exit 1 means a value
   regressed. A better value is recorded with `record` to tighten the
   ratchet; the script refuses to loosen one. *Fallback:* edit and compare
   the Ratchets table by hand. Done when each ratchet has a row and a check
   result.

9. **Ask separately for hosted settings.** Branch protection, required
   status checks, repository secrets, and other settings on a hosting site
   are not covered by step 5's yes. Ask for each after its gates are proven,
   naming the setting and its effect. Done when the user answered; without a
   yes, the setting stays unchanged and the report says so.

## Upkeep

- **A failing gate is fixed, not disabled.** Fix the code or the check.
  Turning a check off, adding a suppression, or skipping a test needs the
  user's yes and a stated reason, recorded beside the check.
- **A flaky test is fixed, not rerun.** Find why it flakes (`diagnose`);
  rerunning until green hides the bug.
- **A slow test suite is repaired, not thinned.** Read
  [Slow Test Suites](references/slow-test-suites.md) before changing it.
- **A ratchet only tightens.** Loosening one takes the user's yes and a hand
  edit stating why.
- **Production secrets stay out of CI.** Checks run without them; a check
  that needs one is redesigned or stays manual.
- **CI failures come back as input.** Read the failing job's output and fix
  the cause in the next change, rather than retrying the job.

## Output Contract

Report:

- The bar: each question's answer or default.
- Each check: command, dimension, circularity rank, placement, and block or
  warn.
- Files installed or written, and the yes that covered them.
- Proof per gate: the violation planted, the failing run, and the clean
  control's passing run; gates left unproven, and why.
- Ratchets: each measure, its recorded value, and its check result.
- Hosted settings asked for: changed after which yes, or unchanged.
- Script steps that ran as their fallback, and why.

## Delegation

Main owns the bar, the yes, every write, and the proof. Delegate only bounded
reads: inventorying existing checks and CI, or finding an ecosystem's checker
for one dimension. Delegates return paths, commands, evidence, and
uncertainty, and never install, write CI configuration, or change hosted
settings. Without delegation, run the same steps sequentially.

## Guardrails

- Never count a gate as enforced before it has failed on a known violation
  and passed a clean control.
- Never change branch protection or another hosted setting on the yes that
  covered local writes.
- Keep one list of commands; CI calls those commands.
- Never disable, skip, or suppress a check to reach green without the user's
  yes.
- Never put production secrets or credentials in CI configuration or check
  scripts.
- Tool and host names in this skill and its references are examples; use the
  project's own ecosystem, on any operating system.

## References

Read each at the step that names it:

- [Choosing Checks](references/choosing-checks.md): step 3, before choosing
  tools or ranks.
- [Writing Checks And CI](references/writing-checks-and-ci.md): step 6,
  before the first write.
- [Proving A Gate](references/proving-a-gate.md): step 7, before the first
  proof.
- [Slow Test Suites](references/slow-test-suites.md): Upkeep, before changing
  a slow suite.

Ideas adapted from agent-skills' `ci-cd-and-automation` and
`constraint-driven-development` skills (MIT, commit e997ac5), restated in
GOATED's words.
