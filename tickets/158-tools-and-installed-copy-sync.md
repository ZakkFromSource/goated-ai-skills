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

## What Changed

- `tools/README.md` states the layer's rules and documents sync: flags, exit
  codes, the config format, its four layouts (`distribution`, `stack`,
  `flat-skills`, `policy-file`), what it touches, and what it refuses.
- `tools/sync_installed_copies.py` plans every target before writing any.
  The default run lists adds, updates and "would delete" files, with a
  unified diff per update. `--write` copies; `--write --delete` deletes
  extras inside managed folders only; `--delete` alone is refused.
- `tools/sync.example.yaml` holds `~`-relative example paths only.
- `tests/test_sync_installed_copies.py` drives `main()` against temporary
  folders only. The two repo-overlap cases run without `--write`, so a broken
  guard cannot write beside the repo.
- `docs/install.md` gains "Refresh With Installed-Copy Sync" and rewords the
  "Installer scripts" out-of-scope line; `README.md`'s "no installer script"
  line now points to the opt-in tool.

## Security Review

`code-security-review` ran as a static review gate on this change, not a full
audit. The trust path: the user's config and the checked-out registry and
source tree (inputs) drive writes and deletes in folders outside the repo
(sink). No high-evidence finding.

- **Path traversal.** Destination paths come from walking source folders
  (relative, no `..`) and from registry skill names, checked against
  `^[a-z0-9][a-z0-9-]*$` with each skill folder resolved inside `skills/`. The
  only path a config supplies is the target itself, which must be absolute
  (or `~`-relative). The config is read with `yaml.safe_load`.
- **Symlinks and junctions.** A link is detected with `lstat` (symlink, or a
  Windows reparse point, which covers junctions). Sync refuses a link under a
  target root, at a destination file, or anywhere in a source folder, so it
  neither writes nor deletes through one. The configured path itself, a
  folder target's root or a policy file, may be a link; the README says so.
  Tests cover a refused symlink and, on Windows, a refused junction, and a
  symlinked policy file written through (review fix F2).
- **Target validation.** Every target is checked before any write: a
  relative path, a target that is, holds, or sits inside the source repo,
  two targets where one holds the other, an unknown layout, name, skill or
  key, and a file where a folder belongs (or the reverse) all stop the run
  with exit 2 and nothing written.
- **Deletion.** Only with `--write --delete`, only files inside the folders
  sync manages, and only files found by the link-refusing walk.
- **Residual risk.** Checks happen at plan time, so a link created between
  planning and writing would be followed (check-then-act). Exploiting that
  needs write access to the user's own install folders already. Sync keeps
  no backup; the dry-run diff is the safeguard. A partial write is possible
  if the disk fails mid-run; a rerun completes it.

## Enforcement Decision

Advisory (spec R7). Sync is an opt-in tool a person runs, not a skill step,
so no gate, notice, or closeout item applies.

## Hook-System Decision

None. `tools/` is not a skill folder: this ticket adds or changes no skill,
trigger, router gate, route, ticket order, or script step, and the registry
is unchanged. No gate, notice, closeout item, registry reference signal, or
usage-log entry is added, so `adapters/core/`,
`stack/enforcement-contract.md`, and the conformance scenarios stay as they
are. No `CHANGELOG.md` line is added: none is written before `v2.0.0` is
cut.

## Acceptance Criteria

- [x] `tools/README.md` states the layer's rules.
- [x] Tests show sync's default run writes nothing, a run with the flag
      writes only to configured targets, and nothing is deleted without the
      delete flag.
- [x] The install docs and `README.md` describe sync; no private path
      appears.
- [x] The enforcement decision is recorded; the three repo checks pass. The
      changelog line waits for `v2.0.0`.

## Expected Proof

- Unit tests against temporary install targets, and the repo checks.

## Blocked By

- `tickets/150-script-foundation.md`
- `tickets/144-goated-adopts-versioned-releases.md`, which creates
  `CHANGELOG.md` for the changelog line.

## Scope Exclusions

- Automatic framework detection, which stays excluded (ADR 0005).
- Factory helpers: the factory spec.
