# Code-Style Posture

Read at workflow step 6, before asking about code style or recording a
preference for it.

- For code style, first decide whether contributor docs, style guides, stronger project instructions, formatter or linter configuration, or clearly consistent inferred conventions already settle the style. If they do, record that source instead of asking a preference question.
- When code style remains materially undecided, ask one posture-focused question with `Balanced/intermediate` as the recommended default because it preserves readability while still allowing idiomatic local patterns. Offer these choices:
  - `Beginner-friendly`: clear names, straightforward structure, and helpful comments, useful when newer contributors or future agents need code that explains itself.
  - `Balanced/intermediate`: readable first, idiomatic local patterns, and abstractions when they reduce real repetition or complexity.
  - `Advanced/terse`: denser abstractions allowed when justified, fewer comments, and stronger reliance on local conventions.
  - `No durable preference`: follow documented standards, tooling, and inferred conventions case by case.
- Store a selected code-style posture under `User-Confirmed Preferences` with `preference-only` enforcement. If the user chooses `No durable preference`, record that opt-out as a `preference-only` preference so future agents do not keep re-asking.
- If the user skips the code-style question or cannot answer, record an unresolved question instead of assuming a posture.
- Use programming level or stack familiarity only as conversational context for choosing a posture, never as a stored durable label.
