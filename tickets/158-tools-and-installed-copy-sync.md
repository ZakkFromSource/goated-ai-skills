# Ticket 158: Tools And Installed-Copy Sync

## Parent Spec

`docs/specs/2026-11-30-deterministic-skills.md` (R6, the installed-copy-sync
row and the `tools/` paragraph, R7, R8; AC8, AC9, AC11, AC12)

## Type

AFK. Decision D10 (the maintainer, 2026-11-30), and D13 (an agent decision
flagged for review, covered by the maintainer's approval of the spec). ADR 0005 allows installed-copy sync.

## What To Build

- **`tools/`** becomes the opt-in runnable layer from ADR 0005. A
  `tools/README.md` states its rules: opt-in, a dry run first, never required
  by a skill, tested in this repo, and writing only to targets the user
  configured.
- **Installed-copy sync**, its first tool, copies skills, stack files and
  the shared policy from this repo to the install targets a user config
  names. By default it shows a diff and writes nothing. It writes only with
  its flag, only to configured targets, and never deletes an installed file
  without a separate flag, listing what it would delete. The config format
  is documented with an example that holds no private paths.
- **Docs.** `docs/install.md` describes sync; `README.md`'s "no installer
  script" line changes to match.
- Add the `Unreleased` changelog line.

Load `code-security-review` for this change: it writes outside the repo
(R8). Record the enforcement decision: advisory (R7).

## Recommended First Reads

- The parent spec: R6, R8 and D13; ADR 0005.
- `docs/install.md` and `README.md` (installation sections).
- `stack/AGENTS.md`, for what the shared policy is and where frameworks load
  it.

## Acceptance Criteria

- [ ] `tools/README.md` states the layer's rules.
- [ ] Tests show sync's default run writes nothing, a run with the flag
      writes only to configured targets, and nothing is deleted without the
      delete flag.
- [ ] The install docs and `README.md` describe sync; no private path
      appears.
- [ ] The enforcement decision is recorded; the changelog line is added; the
      three repo checks pass.

## Expected Proof

- Unit tests against temporary install targets, and the repo checks.

## Blocked By

- `tickets/150-script-foundation.md`
- `tickets/144-goated-adopts-versioned-releases.md`, which creates
  `CHANGELOG.md` for the changelog line.

## Scope Exclusions

- Automatic framework detection, which stays excluded (ADR 0005).
- Factory helpers: the factory spec.
