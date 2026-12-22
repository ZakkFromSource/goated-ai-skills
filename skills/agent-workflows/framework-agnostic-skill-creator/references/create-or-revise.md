# Create Or Revise A Skill

Read for a new skill or a revision based on clarified reusable behavior. For
an existing source package, use the Port procedure first when its behavior
must be understood before designing the result.

Use the agreed contract and relevant current evidence. A narrow revision may
need only a focused edit and validation; do not redesign the whole package.
Identify realistic requests that should and should not activate the skill,
including nearby skills with similar names or subjects.

Choose support files for concrete value:

- Prose carries judgment, decisions, and non-obvious operational constraints.
- References hold substantial branch procedures, examples, templates, or
  checklists that a run needs only conditionally.
- Scripts suit maintained, repeatable mechanics that are safer or clearer
  than generating the operation each time.
- Assets supply reusable inputs, fixtures, or templates needed by the task.

This branch is ready for drafting when the behavior, selection boundary,
acceptance evidence, and justified file shape are clear. Reuse existing
resources and preserve valid constraints during revision.

## A Project's Own Skill

Read this in either mode when the skill belongs to the target project rather
than to a skill library. Keep one real copy where most agents look:
`.agents/skills/<name>/`, from the project root, or the place the user or the
project's instructions name instead.

- If the project already has the skill in one agent's own folder, offer to
  move it rather than writing a second copy.
- Write paths and commands from the project root, and leave out frontmatter,
  variables, and tool names that only one agent knows.
- Check that version control will track it. In Git,
  `git check-ignore -v .agents/skills/<name>/SKILL.md` prints nothing, or the
  rule that decides; a rule starting with `!` keeps the path tracked. If the
  path is ignored, say so and ask before changing the rule.
- Check the docs of the agent in use. If it reads only its own folder, as
  Claude Code's docs say of `.claude/skills/` (checked 2026-12-22), add a
  pointer there: a skill of the same name that holds only the text below.
  Otherwise add none. Check that the pointer is tracked too, and if it cannot
  be written, report that this agent is not offered the skill yet.

```markdown
---
name: <name>
description: <the real skill's description, word for word>
---

Read `.agents/skills/<name>/SKILL.md`, from the project root, and follow it.
```

The pointer holds no copied steps, so only a new description is ever copied
over. Do not use a symlink: a Windows checkout often cannot create one. Run
`scripts/check.py` on the real skill, not on the pointer, which has no
sections to check.
