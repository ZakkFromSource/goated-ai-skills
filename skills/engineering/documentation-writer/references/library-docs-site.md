# Library Docs Site

## Contents

- [When This Applies](#when-this-applies)
- [Sections Mapped Onto Diátaxis](#sections-mapped-onto-diátaxis)
- [One Home Per Fact](#one-home-per-fact)
- [Learning-Graph Order](#learning-graph-order)
- [Reference Entries](#reference-entries)
- [Five Candidate Checks](#five-candidate-checks)
- [What Only A Review Can Judge](#what-only-a-review-can-judge)
- [Source](#source)

## When This Applies

Read this reference when the work writes, restructures, or audits the public
docs site of a library: the pages its users read to install it, learn it, and
look up its exports. Ordinary project docs, such as a README, a runbook, or
an internal guide, follow the main workflow and
[Manual Patterns And QA](manual-patterns-and-qa.md) without it.

This reference shapes the site's content and structure. Building, hosting, or
publishing the site still needs the separate approved scope that the
`documentation-writer` guardrails require.

Treat the target below as a direction. Each gap you find is a finding, and
each change moves the site toward the target. The target holds for any
language and any docs tool; tools named here are examples only.

## Sections Mapped Onto Diátaxis

A library docs site keeps the one-mode-per-document rule. Its sections map
onto the four Diátaxis modes:

| Site section | Diátaxis mode | Owns |
| --- | --- | --- |
| Quick start, one per mode of use | Tutorial | The shortest path from install to working code |
| Learn | Explanation | What each concept is, why it exists, and the order to learn it |
| Guides | How-to | The steps and choices of one task |
| Reference | Reference | What each public export does |

A mode of use is a distinct way to use the library, such as a command-line
tool and a library API, or one framework among several. Each mode gets its
own quick start, placed first in the navigation.

Learn follows a problem-first arc in each section:

1. The problem, in the reader's words, ideally as code that hurts without
   the concept.
2. The concept, introduced as the answer, with links to the concepts it
   builds on.
3. The concept working, as a short example.
4. What it unlocks: a line that points to the sections that build on it.

The short example in step 3 stays inside an explanation page. It shows the
concept; it does not turn the page into a tutorial.

A Guide is titled the way a developer searches for the task. Take Guide
topics from real questions, such as issues, discussions, and search terms. A
topic found by walking the API belongs in Reference instead.

The quick starts, Learn, and Reference must be complete: every mode has a
quick start, every concept has a home in Learn, and every public export has
an entry in Reference. Guides are optional extras.

## One Home Per Fact

Each fact lives in exactly one place, its home. Every other page that needs
the fact links to the home, with at most a one-line gloss. A behavior change
is then a one-place edit, and the site cannot contradict itself.

- A concept's home is a heading in Learn, with a stable anchor.
- An export's home is its entry in Reference.
- A quick start or a Guide teaches no concept. It links each concept to Learn
  and each export mention to Reference.

## Learning-Graph Order

Before you write or reorder Learn, sketch the learning graph in working
notes. Each concept is a node. Draw an edge from A to B when B makes sense
only after A. Keep the graph in notes; do not commit it.

- Use no concept before its home in Learn.
- A forward mention uses a concept before its home. Reorder the sections to
  remove it. If a forward mention survives every ordering, keep it to the
  concept's name and a link, and record it as a cost to remove later.
- Go broad first: early sections show several concepts at a shallow depth.
  Later sections return to a concept for detail.
- Teach a concept in depth early when it unlocks most of the others.
- Put depth that a first-time reader can skip in a collapsible block, closed
  by default, where the docs tool supports one.

## Reference Entries

Write Reference by hand, as native pages. Do not generate it from doc
comments. Give each public export one entry, a heading whose anchor is the
export's name. An entry holds:

1. the signature, as a checked code block;
2. what the export does: parameters, return value, and errors;
3. at least one link to the Learn concept behind the export.

Configuration files, command-line flags, and environment variables also get
entries, each checked against the place where its options are defined.

## Five Candidate Checks

These checks keep the site true to the code. They are candidates: the
project decides which to adopt, which tool runs each, and where each runs.

| Check | What it guarantees |
| --- | --- |
| Examples | Every code block is type-checked or compiled against the current source, so a rename fails the docs build, not the reader. |
| Export coverage | Both directions hold: every public export has an entry, and every entry names a public export, so no export goes undocumented and no stale entry survives a rename or removal. |
| Export cross-links | Every export mention in Learn, quick starts, and Guides links to its entry, and every entry links to Learn. |
| Links and anchors | Every internal link resolves to a page that exists, and every anchor to a heading that exists. |
| Redirects | Every page or anchor that leaves a committed list of published URLs has a redirect or an alias, so old links keep working. |

Notes on the checks:

- A code block meets the examples check when the docs tool extracts and
  checks it, or when it is a region of a repo file that is already checked
  or tested. Blocks marked explicitly as shell commands, output, or
  pseudo-code are skipped. Folded setup lines are still checked.
- Export coverage reads the package's real exports with the language's own
  tooling, such as the compiler or a module graph, never its comments.
- For the redirects check, the build regenerates the URL list, so a rename
  shows up as a diff in review. A moved page gets a redirect. A moved anchor
  gets an alias on its new heading, because a server cannot redirect a URL
  fragment. A page with no new home redirects to its nearest parent page.

**Where each check runs.** When `quality-gates` is installed, use it to set
each adopted check's bar, its placement (after an edit, at task end, or in
CI), and its proof by a planted violation. Without `quality-gates`, run each
adopted check as a project command in CI, plant one known violation to see
it fail before you call it enforced, and record any check left unadopted or
unproven as a gap in the closeout.

Building these checks is project work with its own approval. Proposing them
is part of the docs work; installing tools or writing CI configuration
needs the user's yes.

## What Only A Review Can Judge

No check judges reading order, the problem each Learn section opens with, or
the prose. Review each changed page for:

- a fact restated where it should link to its home;
- a forward mention that a different order would remove;
- a Learn section that skips its problem;
- a term used outside its glossary sense, or a synonym where the project has
  a term;
- selling outside Learn's first section, which names the problems the
  library solves.

## Source

Adapted from the beta `perfect-docs` skill in `mattpocock/skills`
(MIT, commit adadb05), restated in GOATED's words and mapped onto Diátaxis.
