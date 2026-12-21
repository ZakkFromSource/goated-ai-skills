# Ticket 160: Library Docs-Site Reference

## Parent Spec

`docs/specs/2026-11-30-pocock-round-3-adoption.md` (R3, R4; AC3, AC4, AC5,
AC6)

## Type

AFK. Decisions D1 and D2 (the maintainer, 2026-11-30).

## What To Build

A new `documentation-writer` reference for a library's public docs site,
loaded on a library docs-site signal and registered in
`stack/goated-stack.yaml` with that signal.

- **Structure, mapped onto Diátaxis (D2).** The quick start for each mode of
  use is the tutorial, Learn is explanation, Guides are how-to, and
  Reference is reference. Learn's problem-first arc (the problem, the
  concept, the concept working, what it unlocks) may carry a short example
  inside an explanation page.
- **One home per fact.** Every other page links to the fact's home, with at
  most a one-line gloss.
- **Learning-graph order.** No concept is used before its home in Learn; a
  forward mention that survives every ordering is kept to a name and a link.
- **Five candidate checks:** code examples type-checked against the current
  source; export coverage in both directions; every export mention linked
  to its entry; every internal link and anchor resolving; and a redirect or
  alias for every page or anchor that leaves a committed URL list.
  `quality-gates` is a soft dependency for where each check runs, with a
  fallback when it is not installed.

Write it in GOATED's words, from upstream's beta `perfect-docs` at commit
`adadb05`. Tool names stay examples. Record the enforcement decision: a
registry reference signal, or none with a reason. Add the `Unreleased`
changelog line.

## Recommended First Reads

- The parent spec: R3, R4 and D2.
- `skills/engineering/documentation-writer/SKILL.md` and its references,
  as Tickets 131 and 132 left them, including the Diátaxis rule.
- `skills/README.md` (reference declarations) and the
  `documentation-writer` entry in `stack/goated-stack.yaml`.
- `tickets/146-add-quality-gates.md`, for the soft dependency.
- In `mattpocock/skills` (MIT, commit `adadb05`):
  `skills/in-progress/perfect-docs/`, all seven files.

## Acceptance Criteria

- [ ] The reference exists and is linked from `documentation-writer` with
      when to read it.
- [ ] Its registry entry has a signal or an advisory reason.
- [ ] It states the Diátaxis mapping and names the five checks, each with
      what it guarantees.
- [ ] A fixture shows a library docs-site request loading the reference,
      with a near miss for ordinary docs.
- [ ] No tool is named as a requirement; `documentation-writer` stays under
      the soft line cap.
- [ ] The enforcement decision is recorded; the changelog line is added;
      the three repo checks pass.

## Expected Proof

- The repo checks and the new fixture.

## Blocked By

- `tickets/131-add-deslop-for-the-writing-skills.md` and
  `tickets/132-sharper-writing-and-clarification-rules.md`, which edit
  `documentation-writer`.
- `tickets/144-goated-adopts-versioned-releases.md`, which creates
  `CHANGELOG.md` for the changelog line.

## Enforcement Decision

A registry reference entry with an advisory reason, and no signal. No
existing signal kind tells a library's public docs site from ordinary docs:
the site's folder varies by project, and a `write-under-path` signal on a
folder such as `docs/` would also fire for runbooks and internal guides,
which the near-miss fixture
`stack/fixtures/output-communication/documentation-ordinary-docs-near-miss.yaml`
rules out. A new signal kind would need a schema and adapter change outside
this ticket. No gate, notice, closeout item, or usage-log entry changes: the
skill's triggers, route, and script steps are unchanged.
`documentation-writer`'s "read when" sentence in step 4 stays the owner of
when to read it.

`quality-gates` (Ticket 146) is a soft dependency for where each check runs.
The reference and `SKILL.md` give the fallback without it: run each adopted
check as a project command in CI and see it fail once on a planted
violation.

## Scope Exclusions

- Building any of the five checks for GOATED's own docs.
- A separate docs skill.
