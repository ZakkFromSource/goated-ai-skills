# Proving A Gate

Read at workflow step 7, before the first proof. A gate that has never
failed may not run at all: a wrong path, a config file the tool never reads,
a CI step whose failure is ignored, or a pattern that matches nothing all
pass every time. A gate counts as enforced only after two runs.

## The Two Runs

1. **Known violation.** Make the smallest change the gate exists to stop,
   such as an unused import for lint, a badly indented line for formatting, a
   wrong argument type for the type check, a failing assertion for tests, or
   a dependency version with a published advisory for the audit. Show the
   change landed (a diff). Run the gate's listed command. It must exit
   non-zero and name the violation. A failure for another reason, such as a
   missing tool, proves nothing.
2. **Clean control.** Remove the violation and show the removal landed. Run
   the same command. It must pass. A gate that also fails on clean code is
   broken, not strict.

Record both runs: the command, the violation, the failing output's key line,
and the passing run. Only then record the check as `tooling-enforced` in the
profile's Commands And Checks table. A gate without both runs stays recorded
as unproven, whatever its configuration says.

## Placement Proofs

- **After an edit or at task end:** the two runs above, through the same
  command or hook that runs the check.
- **In CI:** CI runs the listed commands, so the local runs prove the check.
  Proving the CI wiring itself takes a run on the hosting service, which
  starts with a push: ask before pushing, or report the CI wiring as
  unproven until the user's next push shows a failing and a passing run.
- **Warn mode:** a warning gate is proven the same way; its known violation
  must produce the warning, and the run must still exit zero.
- **Ratchets:** prove the comparison once with `ratchet.py check`, passing a
  worse value than the recorded one: it must exit 1 and report `regressed`.

## Never

- Leave the planted violation in the code or commit it.
- Weaken a check so that the clean control passes; fix the code or the
  check's configuration and prove both runs again.
- Count a gate proven because a similar gate in another project worked.
