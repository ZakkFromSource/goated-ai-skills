# Ratchets And Circularity

Read while classifying enforcement (workflow step 5), and when filling the
profile's `Circularity` column and `Ratchets` table.

## Circularity

A check is only as independent as whoever wrote its verdict. Sort each check
by asking whether broken code could still satisfy it.

- **external**: its verdict comes from a source the project does not write,
  such as a vulnerability database, an accessibility standard's checker, or a
  measurement in a real browser.
- **project**: rules a person owns in a project file, such as lint
  configuration or declared layer boundaries.
- **suite**: the project's own tests. The only circular rank, since the same
  wrong assumption can shape both the code and the test that checks it.

Record the rank in the `Circularity` column of Commands And Checks. When no
check is external, add that to Unresolved Questions: every verdict then comes
from inside the project.

## Ratchets

A ratchet holds a measured value that has no agreed target, such as coverage,
a warning count, or a bundle size, at where it stands today.

- Record today's value, the direction it must hold (`must not fall` or
  `must not grow`), the command that measures it, and the date, in the
  profile's `Ratchets` table.
- Judge each check by the recorded number, never by a hoped-for one. Move
  the number when the project improves on it; a change the other way is a
  finding.
- Never record as enforced a target the project fails today.

## Source

These ranks and ratchets adapt agent-skills' `constraint-driven-development`
skill (MIT, commit `e997ac5`), restated in GOATED's words.
