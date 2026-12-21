# Trigger Prompts

`prompts.yaml` holds sample prompts for every skill. The trigger-collision
check in `scripts/validation/trigger_prompts.py` scores them against each
skill's name and description. `scripts/validate_skills.py` counts the prompts
that fit the wrong skill, and lists them with `--trigger-warnings`. A skill
with no prompts, or a fault in the file, is always listed. None of these
changes the exit code. How to read them, and why the check exists, is in
`docs/agents/skill-descriptions.md`.

These are not route scenarios. The YAML files one folder up are, which is why
the prompts have a folder of their own.

## Adding A Skill

Add an entry under `skills`, in alphabetical order:

- `positive`: about three requests that should pick this skill.
- `negative`: about two requests that sound close but belong to another
  skill, each with that skill as its `owner`.

Write each prompt the way a person would ask, without copying the
description's words; a prompt that echoes the description proves nothing. Do
not reword a prompt to clear a warning. Use invented, public-safe details.
