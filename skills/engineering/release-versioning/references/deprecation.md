# Deprecation

Read before retiring, renaming, or removing anything users call: a command,
option, function, endpoint, file, format, or skill, or before announcing that
you will.

## Advisory First

A deprecation is advisory by default: the old shape keeps working and users
are told to move. Make it compulsory, with a removal date that does not wait
for users, only with a stated cause such as a security flaw, a legal
requirement, or a dependency that is going away. Name that cause in the
notice.

## The Notice

Every deprecation notice, in the changelog's `Deprecated` section and where
users meet the old shape (help text, a runtime warning, the docs page),
names:

- **Status:** deprecated since `<version>`.
- **Replacement:** what to use instead, or "none" with the reason.
- **Removal:** the version that removes it, at least one minor release
  later; for a breaking removal, the next major.
- **Reason:** why it is going, in one sentence.
- **Migration:** the steps, with a before-and-after example when the change
  is not a pure rename.

## Who Migrates

The owner of the deprecated shape migrates its users it can reach, such as
callers in the same repository, its own docs and examples, and its own
templates, in the change that deprecates it. For users it cannot reach, it
keeps the old shape working until the removal version.

## The Window

Keep a deprecated shape working for at least one minor release before
removing it. Removing it is a breaking change, so it ships in a major
version with a `**Breaking:**` line under `Removed` and the migration steps
repeated.

## Renaming In A Skill Pack Or Plugin

When the thing users install or call by name is renamed, such as a skill
folder or a command:

1. Ship the new name in a **minor** version.
2. Keep a stub under the old name that does nothing but name its
   replacement, so a user's existing setup still finds it and is told where
   to go. For a skill, a stub `SKILL.md` keeps its name and says, in its
   description and body, to use the new skill instead.
3. List the rename under `Deprecated` with the removal version.
4. Removing the stub is the breaking change: it waits for the next **major**
   version.

Nothing breaks on the minor upgrade; the major upgrade breaks only users who
ignored the notice for a whole release.

## Stored Data And Wire Formats

When the deprecated shape lives in stored data or a format other programs
read, replace it in expand-and-contract phases: add the new shape, write
both, move existing data, switch readers, stop writing the old shape, then
remove it in a later release. Each phase ships on its own with a way back.
