# Finding Hygiene

Read before the first probe of a review (workflow step 1) and again before
reporting findings (workflow step 6).

A review is only as good as the findings that survive it. These rules keep
false alarms, mislabeled history, and symptom-only advice out of the report.

## Check The Checkout First

Probing the wrong tree produces findings about code nobody is landing.

- Confirm the working tree is clean (`git status --short`) and that `HEAD`
  is the ref under review (`git rev-parse HEAD` against the ref's commit).
- If the tree is dirty or on another ref, read the reviewed ref without
  switching (`git show <ref>:<path>`, `git diff <fixed-point>...<ref>`), or
  ask before switching. Never stash, reset, or check out someone else's work
  to make room.
- Name the reviewed ref and its commit in the review, so a reader can tell
  which code each finding describes.

## Check A Finding Before Reporting It

A pattern that looks wrong in the diff is often handled elsewhere.

- Read the callers of the changed code: does any caller pass the value that
  would break it?
- Look for the guard: a validation at the boundary, a type that rules the
  state out, or an earlier return.
- Look for the test that covers the case. A passing test for exactly this
  input is evidence against the finding.
- If one of these already handles it, drop the finding. If the evidence is
  partial, keep it with lowered confidence and say what was not checked.

## Label Regressions Apart From Base Defects

- `regression`: this change introduced the problem; the fixed point did not
  have it.
- `base defect`: the problem exists at the fixed point and the change only
  passes near it.

Check by reading the same lines at the fixed point. A base defect is worth
reporting, but it blocks the change only when the spec asks the change to fix
it. Do not let a list of old problems bury the change's own.

## Name The Restructuring

"This function is too long" names a problem; "move the retry policy into the
client that owns the connection, and delete the copy in the caller" names a
fix. For each finding, name the structural change that removes the cause:

- move a check or rule to the module that owns the knowledge;
- merge duplicated logic into one owner and delete the copies;
- replace scattered conditionals with one table or state definition;
- pull a hidden dependency into an explicit parameter or interface;
- split a function only when its parts do unrelated jobs.

When no restructuring is warranted, say the local fix is enough.

## Zero Findings Is Valid

A review that finds nothing on an axis reports that, with the exact scope it
covered and its residual risk. Never pad an axis with weak or cosmetic
findings to look thorough; a padded list hides the findings that matter.

## Source

Adapted from agent-skills' `code-review-and-quality` (MIT, commit e997ac5),
restated in GOATED's words.
