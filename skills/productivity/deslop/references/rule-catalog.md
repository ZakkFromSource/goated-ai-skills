# Deslop Rule Catalog

Read this for a rule's exceptions and examples, or when findings must cite
rule ids. The ids are stable: rename a rule only by adding a new id and
keeping the old one as an alias.

Every "after" example uses only facts its "before" text gives. A fix that
needs a fact the text lacks cuts the tell instead, or asks the author.

## Contents

- [Clarity Rules](#clarity-rules)
- [House-Style Profile](#house-style-profile)
- [Protected Items](#protected-items)

## Clarity Rules

These always apply.

### `stock-vocabulary`

The tell: inflated words that appear far more in generated text than in
careful human writing, such as delve, leverage, robust, seamless, crucial,
pivotal, landscape, tapestry, realm, elevate, and comprehensive.

Fix: use the plain word, or cut the word when the sentence already states
the fact it gestures at. Never supply a fact the text does not give.

- Before: "A robust retry layer that backs off three times, then fails the
  job."
- After: "A retry layer that backs off three times, then fails the job."
- Before, with no fact to lean on: "A robust, comprehensive retry layer."
- After: "A retry layer."

Keep the word when it is the field's precise term, such as "robust
statistics" or "leverage ratio", and note it under Kept on purpose.

### `not-just-but`

The tell: "not just X, but Y", "it's not X, it's Y", and "more than just X"
framings that invent a contrast to make Y sound bigger.

Fix: state Y. Keep X only when a reader would otherwise assume it.

- Before: "This isn't just a cache, it's what cuts page loads from 900 ms to
  200 ms."
- After: "The cache cuts page loads from 900 ms to 200 ms."

Keep a contrast the reader needs, such as correcting a stated misreading.

### `forced-three`

The tell: lists of three adjectives, clauses, or bullets where the third
item exists for rhythm, repeats another, or is not true.

Fix: keep the items that are true and distinct, whether that is one, two, or
five.

- Before: "Fast, reliable, and efficient."
- After: "Fast." (when reliability and efficiency are not shown)

### `filler`

The tell: openers, signposts, and throat-clearing that carry no content:
"It's worth noting that", "In today's fast-paced world", "Let's dive in",
"It is important to remember", "As mentioned above", "Great question".

Fix: cut the phrase and start the sentence at its point.

- Before: "It's worth noting that the flag is ignored on Windows."
- After: "The flag is ignored on Windows."

### `stacked-hedge`

The tell: more than one hedge on one claim, such as "might potentially",
"could possibly perhaps", or "generally tends to".

Fix: keep one hedge sized to the real uncertainty, or none when the claim is
verified. A hedge that carries real uncertainty is a protected caveat: reduce
the stack, never remove the uncertainty.

- Before: "This might potentially cause a timeout."
- After: "This may cause a timeout."

### `generic-ending`

The tell: a closing sentence that restates the paragraph, cheers, or promises
in general terms: "In summary, ...", "This ensures a smooth experience",
"Happy coding!", "By following these steps, you can ...".

Fix: end on the last fact, the next action, or the open question.

### `figurative-verb`

The tell: a metaphor where a literal verb exists: unlocks, empowers,
navigates, sheds light on, paves the way, dives into, harnesses.

Fix: use the literal verb that says what happens, as far as the text says
it.

- Before: "The index unlocks faster queries."
- After: "The index makes queries faster."

### `name-drift`

The tell: one thing under several names, such as "the worker", "the job
runner", and "the processor" for one component. Readers assume each name is
a different thing.

Fix: pick the name the code, the project glossary, or the first mention
uses, and use it throughout. Mention an alias once, if readers will meet it
elsewhere.

## House-Style Profile

These are taste, not clarity. The profile is on by default. The user can turn
the whole profile or one rule off, and a project style guide that uses the
construct turns its rule off.

### `no-dash`

No em dash or en dash as sentence punctuation. Use a comma, a full stop, or
parentheses. Hyphens in compound words, number ranges written with a hyphen,
command flags, and dashes inside code or quoted text stay.

- Profile on, before: "The check passes — but only on Linux."
- Profile on, after: "The check passes, but only on Linux."
- Profile off: leave every dash as written, and still apply the clarity
  rules to the same text.

### `no-colon-connector`

No colon joining two independent clauses inside a sentence. Split it into
two sentences. Colons that introduce a list, a label, a field, a code block,
a commit prefix, or a heading stay.

- Before: "The cause was simple: the cache never expired."
- After: "The cause was simple. The cache never expired." Better still: "The
  cache never expired."

## Protected Items

Mark these before rewording, and check them after:

| Kind | Examples |
| --- | --- |
| Names and terms | Product, module, file, and person names; defined glossary terms |
| Numbers and units | Counts, versions, limits, durations, percentages |
| Commands and paths | Shell commands, flags, file paths, URLs |
| Conditions | if, unless, only when, before, after, except |
| Caveats | may, not yet verified, untested on, known issue, requires approval |

A result that loses one of these, or turns a qualified claim into an
unqualified one, fails the compare step. Restore the item, even when the
sentence gets longer.
