# Ticket 132: Sharper Writing And Clarification Rules

## Parent Spec

`docs/specs/2026-11-29-pstack-selective-adoption.md` (R6, R7; AC6, AC7,
AC10)

Also `docs/specs/2026-11-30-agent-skills-selective-adoption.md` (R4; AC4), for the agent-skills addition at the end of What To Build.

Also `docs/specs/2026-11-30-pocock-round-3-adoption.md` (R1 item 3; AC1),
for the Pocock addition at the end of What To Build.

## Type

AFK. Decision D1 (the maintainer, 2026-11-29).

## What To Build

Rule upgrades for the skills that write documents and the skills that
clarify intent. All are text changes in skills Ticket 131 also touches, so
this ticket follows it.

- **`documentation-writer`**: one Diátaxis mode per document (tutorial,
  how-to, reference, explanation), split and linked rather than mixed;
  sentence limits from Simplified Technical English, about 20 words per
  instruction; Global English rules for unambiguous pronouns and modifiers.
  The current skill and its reference have no Diátaxis coverage.
- **`pr-description`** and **`commit-message`**: a pull request body is a
  briefing a reviewer reads in under a minute, so logs and long tables are
  linked, not pasted.
- **`goated-prompt`**: before rewriting a prompt, ask what a top
  professional would add, what raw material they would start from, which
  methods they would use, and what outside check would show the result is
  right.
- **`grill-me`, `grill-with-docs` and `write-a-spec`**: when a description
  could name more than one problem, list the two or three candidates with
  the sign that tells each apart, before going deeper on the likeliest.

Record the R7 enforcement decision for each changed skill.

**Added by the agent-skills spec (R4):** the grill skills open with a one-line hypothesis and a confidence number, naming the missing pieces when it is below about 70%; probe answers that sound like what one should want (buzzwords, deference to convention) by asking what the user would want without having to justify it; and treat "whatever you think", "sounds good" and silence as not yet a yes. Source: agent-skills (MIT, commit `e997ac5`), `interview-me`.

**Added by the Pocock round-3 spec (R1):** in `grill-me` and
`grill-with-docs`, word each question so a plain "yes" accepts the
recommended option. It fits the rule above: a precise question makes "yes" a
real decision, while a vague reply still is not one. Source:
`mattpocock/skills` (MIT, commit `adadb05`), `grilling`.

## Recommended First Reads

- The parent spec: R6's rows for these skills.
- `skills/engineering/documentation-writer/SKILL.md` and
  `references/manual-patterns-and-qa.md`.
- `skills/engineering/pr-description/SKILL.md` and
  `skills/engineering/commit-message/SKILL.md`.
- `skills/productivity/goated-prompt/SKILL.md`.
- `skills/productivity/grill-me/SKILL.md`,
  `skills/engineering/grill-with-docs/SKILL.md` and
  `skills/engineering/write-a-spec/SKILL.md`.
- In Pstack (`cursor/plugins` at commit `4d5593e`, under `pstack/`):
  `skills/technical-writing/SKILL.md`, `skills/sharpen/SKILL.md` and
  `skills/reframe/SKILL.md`.

## Acceptance Criteria

- [ ] `documentation-writer` carries the Diátaxis, sentence-length and
      Global English rules, with a fixture showing a mixed tutorial and
      reference split in two.
- [ ] `pr-description` and `commit-message` carry the briefing rule.
- [ ] `goated-prompt` carries the four questions.
- [ ] The three clarification skills carry the candidate-problems step,
      with a fixture showing an ambiguous description answered with
      candidates and a near miss where the problem is clear.
- [ ] `grill-me` and `grill-with-docs` word questions so "yes" accepts the
      recommendation, with a fixture or a recorded reason for none (Pocock
      round-3 R1).
- [ ] The R7 decisions are recorded, and each skill stays under the soft
      line cap.
- [ ] The repo checks in `AGENTS.md` pass.

## Expected Proof

- The repo checks in `AGENTS.md`, and the new fixtures.

## Hook Support Decision (R7)

Recorded at implementation. No skill's triggers, router gate, place in a
route, ticket order, or script steps changed, so the core's skill list is
unchanged. One reference was added: `grill-me/references/opening-and-answers.md`,
registered as advisory (below).

- **`documentation-writer`: none.** One Diátaxis mode per document, the
  sentence limits and the Global English rules are judgements made while
  writing prose. A word count per sentence on doc writes would hold on
  quoted text, tables and code, and no tool call shows which mode a page
  serves. The rules live in the existing `manual-patterns-and-qa.md`
  reference, whose advisory registry entry still fits.
- **`pr-description` and `commit-message`: none.** "Readable in under a
  minute" needs judgement: a long body can be necessary, and a short one can
  still paste a log. The `pull-request` gate has no body check, so adding
  one is a new rule, and Decision D1 keeps Ticket 131's choice not to widen
  the `commit` content check closed.
- **`goated-prompt`: none.** The four questions shape a draft before it is
  returned; no tool call marks them.
- **`grill-me`, `grill-with-docs` and `write-a-spec`: none.** The
  hypothesis line, the candidate problems, the yes-accepts-the-recommendation
  wording, and treating a vague reply as not yet a yes are conversation
  shapes no tool call shows. They are covered by fixtures instead:
  `stack/fixtures/clarification/candidate-problems-ambiguous.yaml`,
  `candidate-problems-near-miss.yaml` and `vague-reply-not-a-yes.yaml`,
  which `validate_grill_rules` in `scripts/validation/onboarding.py` checks
  against per-fixture contracts. To keep `grill-me` under the 1,500-word
  threshold, its detail moved to `references/opening-and-answers.md`, whose
  registry entry is advisory for the same reason: the read is a conversation
  judgement no tool call marks. `documentation-diataxis-split.yaml`
  under `stack/fixtures/output-communication/` covers the split, with its
  contract in `scripts/validation/behavior_proof.py`.
- **Usage log.** Nothing to add: loads are logged from the registry name.

## Blocked By

- `tickets/131-add-deslop-for-the-writing-skills.md`.

## Scope Exclusions

- Pstack's expert-vocabulary list with link-checked examples, beyond the
  candidate-problems step.
- Syncing installed copies: the lead does that after merging.
