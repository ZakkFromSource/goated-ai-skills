---
name: release-versioning
description: Use when cutting, tagging, or numbering a release of something others consume, keeping a changelog, deprecating or renaming what users call, undoing pushed work, or cleaning up branches after a merge.
metadata:
  goated-category: engineering
---

# Release Versioning

## Purpose

Give the people who consume a project (a library, CLI, plugin, app, or skill
pack) version numbers they can trust: a number that says whether upgrading
can break them, a tag that never moves, and a changelog that says what
changed and how to move to it.

Use this skill to record a project's release rules, to add a changelog line
with a change, to cut a release, and, through its references, to retire or
rename something users call, undo pushed work, clean up after a merge, or
deploy a running service. A release ends with a local tag and a changelog
section ready to push, or with the push done after an explicit yes.

## Inputs

- The project's standards profile, normally
  `docs/agents/project-standards.md`, and its `Releases` section if present.
- `CHANGELOG.md`, the existing tags (`git tag --list`), the default branch's
  state, and the files that carry the release's version.
- The changes since the last release: merged work, its tickets or pull
  requests, and their docs.
- The user's approval mode and any approval already given for a push,
  hosted release, branch deletion, or history rewrite.

## Dependencies

Hard: None.

Soft:
- `commit-message` for the release commit's wording
- `pr-description` when the release goes through a pull request
- `resolving-merge-conflicts` when a release branch or revert hits a conflict
- `doc-sync` when the release's docs may have drifted from its behavior
- `verification-before-completion` before calling the release checked

Scripts: `scripts/changelog.py` and `scripts/check_versions.py` need only
Python 3.11 or later and its standard library.

Fallback: Without companion skills or the scripts, apply the rules below by
hand, say which script step ran as its fallback, and state what was not
checked.

## Release Rules

Record these in the standards profile under a `Releases` heading the first
time the project adopts them, and follow the recorded version afterwards:

```markdown
## Releases

- Versioning: semantic, MAJOR.MINOR.PATCH, tags `v<version>`.
- Breaking: <what this project counts as breaking, in its users' terms>.
- User-facing paths: `src/`, `docs/`
- Version fields: `package.json`
```

- **Breaking means a user must change something to upgrade.** The project
  names what that covers: a removed or renamed command, option, file,
  format, or public API; changed output that tools parse; a stricter input.
  When unsure, treat a change as breaking.
- **Major** for a breaking change, **minor** for an addition or a
  behavior shift users can adopt without changes, **patch** for a fix. Before
  1.0.0 a breaking change may bump the minor version; 1.0.0 declares the
  interface stable.
- **An annotated tag is the source of truth for a version.** Version fields
  in files follow the tag. A component that ships on its own keeps its own
  version, and the release notes state it.
- **A pushed tag is never moved, deleted, or reused.** A bad release is fixed
  by the next patch, not by retagging. Moving a tag that only exists locally
  is fine.
- **The changelog follows [Keep a Changelog](https://keepachangelog.com/):**
  `## [Unreleased]` on top, then one section per version, newest first, with
  `### Added`, `Changed`, `Deprecated`, `Removed`, `Fixed`, and `Security`.
- **Each user-visible change adds its line under `Unreleased` in the same
  change**, written for the user: what they can now do, or what they must do.
  A breaking line starts `**Breaking:**` and carries its migration steps.
  Internal refactors, tests, and tooling get no line.
- **`User-facing paths`** lists the folders or files whose changes users can
  observe. An adapter may use it to ask for the changelog line at closeout
  when `CHANGELOG.md` exists; a change outside them needs no line.

## Workflow

1. **Adopt or read the rules.** Read the standards profile's `Releases`
   section. If it is missing, propose one from the project's shape and the
   rules above, with the breaking definition in its users' terms, and record
   it once the user agrees. Done when the profile names the breaking
   definition, user-facing paths, and version fields.

2. **Add a changelog line with a change.** When a change touches a
   user-facing path, add its line under `Unreleased` in the same change, in
   the section that fits. Done when the line names what users see, or the
   change is internal and the reason is stated.

3. **Check the release is ready.** On the default branch: the working tree is
   clean, it matches its remote, the project's checks pass, and docs describe
   the behavior being released (`doc-sync` when unsure). Done when each check
   has fresh evidence; a failure stops the release.

4. **Choose the version.** *Script step:* from the project root, run this
   skill's `python <skill>/scripts/changelog.py propose` (`--changelog
   <file>` for another name). The script reports the latest release,
   the entries by section, and the bump they imply. Then judge it: read each
   entry against the breaking definition, and choose major when any entry
   breaks users even if it is not marked. *Fallback:* read the `Unreleased`
   section and apply the bump rules above by hand. Done when the version and
   its reason are stated.

5. **Finalize the changelog.** *Script step:* run
   `python <skill>/scripts/changelog.py finalize --version <x.y.z> --date <YYYY-MM-DD>`,
   which reports the plan without changing the file; rerun it with `--write`
   to apply. It moves the entries under the new version, leaves `Unreleased`
   empty, and updates compare links. *Fallback:* make the same edit by hand.
   Done when `CHANGELOG.md` has the dated section and an empty `Unreleased`.

6. **Sync version fields.** Set each listed version field to the new version,
   then *script step:* run
   `python <skill>/scripts/check_versions.py --tag v<x.y.z> <file>...` with the
   profile's version fields. *Fallback:* open each file and compare by hand.
   Done when every field matches.

7. **Commit and tag locally.** Commit the release (`commit-message`), then
   create an annotated tag: `git tag -a v<x.y.z> -m "<x.y.z>"`. Done when
   `git show v<x.y.z>` shows the tag on the release commit.

8. **Stop and ask before pushing.** Show the commit, the tag, the changelog
   section, and the push commands, and ask before pushing the commit or the
   tag. Ask again, separately, before publishing a hosted release or package.
   An earlier yes covers only the push it named. Done when the user answers;
   without a yes, the release stays local and the report says so.

9. **Check it from a user's side.** After the push, install or fetch the
   released version the way a user would and run its main path. The previous
   release is the rollback: name it. Done when the check passed, or the
   failure and the rollback plan are reported.

## References

Read each only when its condition holds:

- [Deprecation](references/deprecation.md): read before retiring, renaming,
  or removing anything users call, or announcing that you will.
- [Recovery](references/recovery.md): read before undoing a commit, fixing a
  bad release, rewriting history, or recovering lost work.
- [Branch Cleanup](references/branch-cleanup.md): read after a merge is
  verified, before offering to delete branches or worktrees.
- [Deploying A Live Service](references/deploying-a-live-service.md): read
  only when the release deploys a running service, before the deploy.

## Output Contract

For a release, report:

- Version and bump, with the reason and any judgment that overrode the
  script's proposal.
- Changelog section added, and version fields checked.
- Readiness evidence: checks run, clean tree, docs state.
- Local state: release commit and annotated tag.
- Pushes and hosted releases: done after which yes, or waiting on the user.
- Post-release check and the named rollback release.
- Script steps that ran as their fallback, and why.

For a changelog line or rules adoption, report the line or the recorded
rules and where they live.

## Delegation

Main owns the version choice, the breaking judgment, and every push, tag,
release, and deletion. Delegate only bounded reads: listing changes since the
last tag, drafting changelog lines from merged work, or finding version
fields. Delegates return paths, commands, evidence, and uncertainty, and never
push, tag, or delete. Without delegation, run the same steps sequentially.

## Guardrails

- Ask before every push of a release commit or tag, and again before a hosted
  release; a tag push is not covered by permission to commit.
- Never move, delete, or reuse a pushed tag; release a new patch instead.
- Undo pushed work with a revert, never by rewriting shared history;
  [Recovery](references/recovery.md) owns the details.
- Never force-push the default branch.
- Keep secrets and credentials out of changelogs, tags, and release notes.
- Tool names in this skill, such as a package registry or a hosting site's
  release page, are examples; use the project's own.
