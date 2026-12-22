# Ticket 171: Installed-Copy Sync Covers The Skill READMEs

## Parent Spec

None. A follow-up from Wave 27's two syncs (2026-12-21 and 2026-12-22),
accepted by the maintainer on 2026-12-22.

## Type

AFK.

## What To Build

`tools/sync_installed_copies.py` copies `stack/` and each skill's own folder.
A `distribution` install also holds `skills/README.md` and one README per
category, which the tool never compares or copies. Both syncs in Wave 27
reported success while one of those READMEs was out of date, and it had to
be copied by hand.

Make the `distribution` layout cover them:

- `skills/README.md` and the README of each category that holds a selected
  skill are listed, diffed and copied like any other file.
- With a `skills` list in the config, a category with no selected skill is
  left alone.
- Nothing else directly under `skills/` or a category folder is listed or
  touched, with `--delete` too, so a user's own files there stay safe.

The other layouts don't change.

## Recommended First Reads

- `tools/README.md`, The Config and What Sync Touches.
- `tools/sync_installed_copies.py`: `plan_target` and `compare_file`.
- `tests/test_sync_installed_copies.py`.

## Acceptance Criteria

- [ ] A dry run lists a missing or changed category README and
      `skills/README.md`, and `--write` copies them.
- [ ] A second run after `--write` reports the target up to date.
- [ ] An unknown file beside those READMEs is never listed or deleted.
- [ ] A link where a README belongs is refused, as links are elsewhere.
- [ ] `tools/README.md` names the READMEs in the layout table and in What
      Sync Touches.
- [ ] The repo checks pass, as `AGENTS.md` scopes them for a wave ticket.

## Expected Proof

- Tests for each criterion, the first failing before the change.

## Blocked By

- None

## Scope Exclusions

- Creating the framework's own links to installed skills.
- Backups, and any write to a place the config doesn't name.
