# Skill Descriptions: Evidence And Rejected Edits

Read this before changing a skill's `description`. It records which agent
frameworks choose a skill from its description, how to read the
trigger-collision warnings, and which description edits were already tried and
rejected.

## Which Frameworks Route From Descriptions

**Question (Ticket 149):** does any framework that `docs/install.md` covers
choose a skill from its description alone, before it reads the body?

**Answer: yes, Claude Code and OpenCode by default.** Both put each skill's
name and description in front of the model and nothing from the body, and the
model picks from that list. The name is always listed too, so "alone" here
means "without the skill body". The check is therefore built, and it scores
the name with the description.

Sources are first-party pages read on 2026-12-21; the Codex and Hermes rows
were checked again on 2026-12-22. None shows a page date.

| Framework | What the model sees before it picks a skill | Routes from descriptions? | Source |
| --- | --- | --- | --- |
| Claude Code | Name and description. The body loads on use. When the list passes 1% of the context window, descriptions are dropped, least-used skills first; names stay. | Yes | [Extend Claude with skills](https://code.claude.com/docs/en/skills) |
| OpenCode | ID, name and description, "not the full Markdown body". A skill without a description is not listed. | Yes | [Skills](https://opencode.ai/docs/skills/) |
| Codex | From CLI 0.176.0, name and location only. `omit_skill_descriptions = false` under `[features]` in `~/.codex/config.toml` brings descriptions back; 0.175.0 listed them by default. | Not by default; by name | [Build skills](https://learn.chatgpt.com/docs/build-skills) |
| Hermes | Name and the first 60 characters of the description. `skills.index_desc_limit` raises that to at most 1,024. | Only from the first 60 characters | [Skills System](https://hermesagent.com/docs/user-guide/features/skills) |

What follows from this for a description (inference, not from the sources):

- Put the words that tell a skill from its neighbours first. Hermes cuts the
  rest by default, and "Use when" already takes nine of its 60 characters.
- On current Codex defaults the skill's name carries the routing, so the
  check says little about Codex there.
- A person can also name a skill outright in all four, and the shared policy,
  the router and the Claude Code adapter steer the choice as well. A warning
  is a reason to look, not proof that a request goes wrong.

Check the table again when a framework changes how it lists skills. It
replaces the Codex row of the dated host table in
`docs/invocation-topology-decision-report.md` for this question; that report
stays as it was accepted.

## Reading The Warnings

`uv run python scripts/validate_skills.py` prints two groups last. Neither
changes the exit code.

**Trigger-prompt setup faults** are always listed in full. Fix each one: a
skill "has no sample prompts", or
`stack/fixtures/routing/trigger-prompts/prompts.yaml` is missing or malformed.

**Trigger-collision warnings** are only counted. To list them, each with its
skill and sample prompt, run:

```
uv run python scripts/validate_skills.py --trigger-warnings
```

- **"misses its own prompt"**: another skill scores at least as high, or no
  description shares a word with the prompt.
- **"outranks"**: the skill scores above the one the prompt belongs to.

The score counts shared words and cannot judge meaning. A warning may mean the
description lacks a word people use, that two descriptions overlap, or only
that the wording happened to match elsewhere, which was so for 13 of the 17
warnings sampled in Ticket 149's review. When it is the last, leave both the
description and the prompt as they are.

List the warnings before and after changing a `description`, and compare the
lines for that skill and its neighbours.

Before keeping a description edit, evaluate it as
`skills/agent-workflows/framework-agnostic-skill-creator/references/skill-evaluation.md`
describes. A better word score alone is not evidence that an agent picks the
skill more often.

## Rejected Description Edits

Add a row when evaluation evidence turns a description edit down, so the same
wording is not tried again. Leave accepted edits out; Git has them. Keep old
rows. Name the framework and model version in the evidence, because the same
wording can score differently after an update.

| Date | Skill | Rejected wording | Evidence, before and after | Why it was rejected | Ticket or commit |
| --- | --- | --- | --- | --- | --- |
| 2026-12-22 | `receiving-code-review` | "Use when PR comments, review feedback, or a reviewer's findings need a verdict on each point, accept, reject, unclear, or ask the user, before any fix or reply." | Runs below: own requests 24 of 24 before, 48 of 48 after across both new lists. Neighbours' requests 48 of 48 before, 95 of 96 after across both new lists. | No gain. The old wording already found the skill every time. | Ticket 173 |
| 2026-12-22 | `write-a-spec` | "Use when asked to write a spec, PRD, or requirements, or when fuzzy product or delivery intent needs one before architecture, ticket slicing, or implementation." | Runs below: own requests 24 of 24 before, 24 of 24 after. Neighbours' requests 48 of 48 before, 47 of 48 after. | No gain. One `grill-with-docs` request went to `grill-me` in one run, which may be chance. | Ticket 173 |
| 2026-12-22 | `write-a-spec` | "Use when asked for a spec or PRD, or when fuzzy product or delivery intent needs one before architecture, ticket slicing, or implementation." | Runs below: own requests 24 of 24 before, 24 of 24 after. Neighbours' requests 48 of 48 before and after. | No gain. | Ticket 173 |

**The Ticket 173 runs.** Twelve fresh Claude Code 2.1.325 runs on Opus 5.6
(`claude-opus-5-6`, medium effort), with no tools or installed skills. Each
got all 50 names and descriptions, in full or cut to 60 characters, and named
a skill for the same 24 requests: six for each of the two skills and 12 for
their neighbours. There were three lists: today's; the new
`receiving-code-review` with the "spec, PRD, or requirements" `write-a-spec`;
and the new `receiving-code-review` with the "spec or PRD" `write-a-spec`.
Both skills changed together in the two new lists, so the single miss can't be
pinned on one description. Each list and length ran twice. This was a choice
from a list, not a live session. The old wording scored full marks, so the runs could
show harm but no gain; a harder set of requests, or a smaller model, still
could.

The word-based check and the idea of this ledger come from agent-skills (MIT,
commit e997ac5), restated in GOATED's words.
