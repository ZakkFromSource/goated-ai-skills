# Ticket 177: Commit Commands Fit The User's Shell

## Parent Spec

None. Found by the agent-neutrality check of 2026-12-22, which the
maintainer asked for.

## Type

AFK.

## What To Build

When a user asks `commit-message` for commands, its Commit Output Variants
reference shows them only in blocks marked `powershell`. On macOS and Linux
that is the wrong label. One example also joins two commands with `&&`,
which Windows PowerShell 5.1, the version that ships with Windows, rejects
as a syntax error. So the examples suit neither group fully.

Make the reference fit any shell:

- The block's label is the user's shell, taken from the environment or the
  request, with a plain default when it isn't known.
- Staging and committing are two commands, so no joining operator is needed.
- A message body with several paragraphs still works in each shell named.

The default result stays message text without commands.

## Recommended First Reads

- `skills/engineering/commit-message/references/commit-output-variants.md`.
- `skills/engineering/commit-message/SKILL.md`, steps 5 and 7 and its
  guardrail on quoting and shell-specific continuations.

## Results

- **Label:** the examples mark command blocks `<shell>`. The reference says to
  replace it with the shell the user names, then the one the environment
  states, and to use `text` when neither says.
- **Commands:** staging and committing are separate blocks with no joining
  operator. The subject and each body paragraph have their own `-m`.
- **Quoting:** the reference now names the characters to avoid inside double
  quotes, because shells read them differently.
- **Proof:** a script took the commands out of the edited reference and ran
  them in two scratch repositories, one in Windows PowerShell 5.1.22621 and
  one in Bash 5.3.15. The logged messages were byte-identical, each with a
  subject and two body paragraphs.
- **Not run:** `zsh` and `fish`, which the reference lists as common labels.
- **Checks:** `validate_skills.py`, `compare_v1_v2_context.py` and
  `test_validator_compatibility.py` pass. The full suite is deferred to the
  merge.
- **Hook decision:** none. The skill's triggers, route and gates are
  unchanged. The registry keeps this reference advisory, since no tool call
  shows that a user asked for commands.

## Acceptance Criteria

- [x] No example assumes one shell, and none uses `&&`.
- [x] The reference says how to choose the label and what to use when the
      shell is unknown.
- [x] The example commands were run in a scratch repository in Windows
      PowerShell 5.1 and in Bash, and gave the same commit message.
- [x] The hook decision is recorded here (expected: none).
- [x] The repo checks pass, as `AGENTS.md` scopes them for a wave ticket.

## Expected Proof

- The two scratch runs, and the validator.

## Blocked By

- None

## Scope Exclusions

- When the skill offers commands at all.
- The Bash-first rule in `setup-scribe`, which is a recorded decision.
