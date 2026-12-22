# Commit Output Variants

Read this reference only when the user explicitly asks for staging or commit
commands. The default `commit-message` result is message text without commands.

The `SKILL.md` workflow owns scope selection, read-only git behavior, quote safety, verification caveats, and private-detail sanitization. These variants preserve output shape; they do not loosen those gates.

## Contents

- [Shell And Commands](#shell-and-commands)
- [Staged-Only Scope](#staged-only-scope)
- [Ambiguous Or Independent Change Groups](#ambiguous-or-independent-change-groups)
- [Notes Shape](#notes-shape)
- [Variant Checks](#variant-checks)

## Shell And Commands

The examples mark command blocks `<shell>`. Replace it with the label of the
shell the user will run the commands in:

1. Use the shell the user names, or the one their request shows.
2. Otherwise use the user's shell as the environment states it. The shell your
   own tools run in may be a different one.
3. If neither says, use `text`. Do not guess from the operating system.

Common labels are `powershell`, `bash`, `zsh`, and `fish`.

The commands themselves are the same in each of these shells:

- Give staging and committing a block each, staging first, with no operator
  joining them. The user commits only after staging succeeds.
- Pass the subject and every body paragraph as its own `-m "..."`. Git puts a
  blank line between them, so the message needs no line breaks inside quotes.

## Staged-Only Scope

When selected changes are already staged, state exactly:

```text
No git add command needed; selected changes are already staged.
```

Then emit only the commit command:

````markdown
## Git Command

```<shell>
git commit -m "Subject" -m "First body paragraph" -m "Second body paragraph"
```

## Commit Message Preview

```text
Subject

First body paragraph

Second body paragraph
```

## Commit Scope

Included files:
- `path/or/group`: already staged and selected for this commit

Not included:
- None
````

## Ambiguous Or Independent Change Groups

When the dirty tree contains obvious independent groups, return a commit plan instead of blending unrelated work:

````markdown
## Commit Plan

1. <Group name>
   - Rationale: <why these files belong together>
   - Stage:
     ```<shell>
     git add -- "path/or/group"
     ```
   - Commit, once staging succeeds:
     ```<shell>
     git commit -m "Subject" -m "First body paragraph" -m "Second body paragraph"
     ```
   - Commit Message Preview:
     ```text
     Subject

     First body paragraph

     Second body paragraph
     ```
   - Commit Scope:
     Included files:
     - `path/or/group`: reason included

     Not included:
     - <excluded dirty files with reasons, or "None">
   - Verification: <commands, checks, review gates, CI, manual verification, or "No verification evidence provided or run">
   - Caveats: <skipped checks, unrelated dirty files not included, uncertain grouping, shell-safety limits, or "None">
````

If groups are plausible but not safe enough to command, return candidate groups with caveats and recommend the safest default.

## Notes Shape

After the command, preview, and scope, include compact notes only when they prevent overclaiming or wrong-scope commits:

```markdown
Notes:
- Verification: <commands, checks, review gates, CI, manual verification, or "No verification evidence provided or run">
- Caveats: <skipped checks, unrelated changes, partial scope, assumptions, private-detail sanitization notes, or "None">
```

## Variant Checks

- START with the usable command or plan, not explanatory prose.
- INCLUDE `Commit Scope` for every command group.
- LIST excluded dirty files or say `None`; do not leave the user to infer scope.
- KEEP each command on one physical line without shell-specific line continuations.
- REPLACE every `<shell>` with the chosen label.
- REWRITE unsafe quote characters, shell metacharacters, or private details before output. Inside double quotes, reword to avoid `"`, curly double quotes, `$`, backticks, `\`, and `!`, which shells read differently.
