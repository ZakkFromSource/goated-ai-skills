---
name: deslop
description: Use when prose meant for people, such as docs, commit or pull request text, handoffs, or prompts, should lose AI writing tells like stock phrasing, filler, stacked hedges, or forced threes. It edits prose, not code.
metadata:
  goated-category: productivity
---

# Deslop

## Purpose

Remove the habits that make prose read as machine-written, so the reader gets
the same facts in fewer, plainer words.

`deslop` edits prose only. It never changes what the text claims: every name,
number, command, condition, and caveat in the original is still there after
the edit. It splits its rules in two:

- **Clarity rules** remove tells that cost the reader time or hide meaning.
  They always apply.
- **House-style rules** are taste. They form the `house-style` profile, which
  is on by default and which the user or the project can turn off.

Each rule has a stable id, so other skills and reviewers can cite it, such as
"`deslop` rule `stacked-hedge`".

## Inputs

- The prose to edit, or the draft a calling skill is about to return.
- Whether to rewrite in place or only report findings.
- Profile choices: `house-style` on or off, and any single house rule turned
  off. The user's word, then project instructions, then the default.
- Format the text must keep: a template, a commit convention, a required
  heading, or an output contract.

## Dependencies

Hard: None.

Soft: None. Writing skills such as `documentation-writer`, `pr-description`,
`commit-message`, `handoff`, `retrospective`, and `goated-prompt` call it on
their drafts.

Fallback: Not needed; the rule table below and
[Rule Catalog](references/rule-catalog.md) carry the whole method.

## Workflow

1. **Fix the scope and profile.**
   - Edit prose only. Leave code blocks, commands, paths, identifiers, quoted
     text, error messages, and user-supplied wording exactly as they are.
   - Keep any required format. A template heading, a `type(scope): subject`
     commit prefix, or a required field label is format, not a tell.
   - Decide whether `house-style` is on. It is on unless the user or the
     project's instructions turn it, or one of its rules, off; a project
     style guide that uses dashes or colons turns those rules off.
   - Done when the editable spans and the active profile are known.

2. **Mark what must survive.** Before changing a word, list the protected
   items in the original: names and terms, numbers and units, commands and
   paths, conditions (if, unless, only when, before), and caveats (may, not
   yet verified, except). Hedges count as caveats when they carry real
   uncertainty. Done when the list exists, in working notes or the report.

3. **Apply the clarity rules.** Work through the table below. Read
   [Rule Catalog](references/rule-catalog.md) for a rule's exceptions and
   examples when a case is unclear, or when the user wants findings cited.

   | Id | The tell | The fix |
   | --- | --- | --- |
   | `stock-vocabulary` | Inflated stock words (delve, leverage, robust, seamless, crucial, landscape, tapestry) | The plain word, or cut it when the sentence already gives the fact |
   | `not-just-but` | "Not just X, but Y" and "it's not X, it's Y" framings | State Y; keep X only if a reader would assume it |
   | `forced-three` | Lists padded to three items for rhythm | Keep only the items that are true and distinct |
   | `filler` | Openers and signposts that say nothing ("It's worth noting that", "In today's world", "Let's dive in") | Cut them and start with the point |
   | `stacked-hedge` | Several hedges on one claim ("might potentially possibly") | One hedge sized to the real uncertainty, or none |
   | `generic-ending` | A closing line that restates or cheers ("In summary", "This ensures a smooth experience") | End on the last fact or the next action |
   | `figurative-verb` | Metaphor where a literal verb exists (unlocks, empowers, navigates, sheds light) | The literal verb |
   | `name-drift` | One thing under several names | Pick one name and use it throughout |

   Done when each finding is fixed, or kept with a reason, such as a stock
   word that is the field's precise term.

4. **Apply the house-style profile, when on.**

   | Id | Rule |
   | --- | --- |
   | `no-dash` | No em or en dashes as sentence punctuation; use a comma, a full stop, or parentheses |
   | `no-colon-connector` | No colon joining two clauses inside a sentence; split into two sentences. Colons before a list, a label, or a code block stay |

   When the profile or a single rule is off, skip it and leave that
   punctuation as written. Done when each active house rule is applied or the
   profile is recorded as off.

5. **Compare and restore.** Check the result against the protected list from
   step 2. Restore any lost name, number, command, condition, or caveat, and
   any qualifier whose removal made a claim stronger than the original. Done
   when every protected item appears in the result with its meaning intact.

6. **Return the result** in the shape the Output Contract gives.

## Output Contract

Rewrite mode returns the edited prose first, in the format it arrived in.
When the caller or user wants findings, or the edit is large, follow it with:

```markdown
## Deslop Report

- Profile: house-style <on | off | on except <rule-id>>
- Protected items: <count, or the list when short>
- Restored after compare: <items, or "None">
- Findings: <rule-id>: <before> -> <after>, one line each
- Kept on purpose: <rule-id>: <text>: <reason>, or "None"
```

Review mode returns only the findings, each with its rule id, and edits
nothing. A calling skill applies the edit to its own draft and reports
nothing unless a protected item had to be restored.

## Delegation

Main owns the text, the profile choice, and the final wording. Delegate only
a second read of a long document for findings by rule id, or a check that
every protected item survived. Delegates return findings with locations and
rule ids, items they believe were lost, and confidence; main decides each
edit.

## Guardrails

- Keep meaning. Shorter text that drops a condition or caveat is a regression,
  not a cleanup.
- Leave code, commands, quoted text, identifiers, and required formats as
  they are, whatever the rules say.
- Treat house-style rules as taste. When the user, the project, or the
  surrounding document uses dashes or colons on purpose, keep them.
- Fix the tell, then stop. Rewriting the author's voice, structure, or
  argument is outside this skill.
- Add no new claims, examples, or enthusiasm while rewording.

## References

- [Rule Catalog](references/rule-catalog.md): read for a rule's exceptions
  and before/after examples when a case is unclear, or when findings must be
  cited.
