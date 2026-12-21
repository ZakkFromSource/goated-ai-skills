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
each change moves the site toward the target. The target does not depend on
the programming language or the site generator; tools named here are
examples only.

## Sections Mapped Onto Diátaxis

A library docs site keeps the one-mode-per-document rule. Its sections map
onto the four Diátaxis modes:

| Site section | Diátaxis mode | Owns |
| --- | --- | --- |
| Quick start, one per mode of use | Tutorial | The fastest route from installing the library to code that runs |
| Learn | Explanation | Each concept: its meaning, its reason to exist, and where it sits in the learning order |
| Guides | How-to | One task, with its steps and the decisions along the way |
| Reference | Reference | The behavior of each public export |

A mode of use is one separate way of working with the library. Examples are
a command-line tool next to a programmatic API, or support for several
frameworks. Every mode gets a quick start of its own, listed first in the
navigation.

Each Learn section opens with a problem and follows this arc:

1. The problem, told as the reader would tell it, ideally with code that is
   painful without the concept.
2. The concept, presented as the answer, linked to the earlier concepts it
   depends on.
3. A short example that shows the concept solving the problem.
4. A closing line that names the later sections this concept makes possible.

The short example in step 3 stays inside an explanation page. It shows the
concept; it does not turn the page into a tutorial.

Name each Guide with the words a developer would type into a search box.
Find Guide topics in questions people actually ask, such as issues,
discussion threads, and search queries. A topic that comes from listing the
API is Reference material, not a Guide.

Three parts must be complete, and Guides are optional extras:

- a quick start exists for each mode of use;
- each concept is taught under its own Learn heading;
- each public export is described by its own Reference entry.

## One Home Per Fact

Each fact is written down in a single place, called its home. A page that
needs the fact elsewhere links to that home and adds no more than one line
of summary. When behavior changes, the edit happens once, and no two pages
can disagree.

- A concept lives under a Learn heading whose anchor does not change.
- An export lives in its Reference entry.
- Quick starts and Guides do not teach concepts. They link each concept to
  Learn and each export mention to Reference.

## Learning-Graph Order

Before you write or reorder Learn, map out the learning graph in scratch
notes, with one node per concept. A concept points to another concept when the
second one is hard to follow without the first. The graph is a planning aid;
do not commit it.

- Teach every concept in Learn before any page uses it.
- A forward mention is a use of a concept before Learn teaches it. Reorder
  the sections to remove it. When no order removes it, reduce the mention to
  the concept's name plus a link, and note it as debt to pay down.
- Start wide: the first sections introduce several concepts lightly. The
  next sections come back to each concept and go deeper.
- When one concept makes most of the others possible, cover it thoroughly
  near the start.
- Move material a new reader can safely skip into a collapsed block that
  opens on request, if the site generator offers one.

## Reference Entries

Write Reference pages by hand as ordinary site pages. Do not generate them
from doc comments. Every public export gets a single entry, whose heading
anchor matches the export's name. Each entry contains:

1. the signature, in a code block that the examples check covers;
2. the export's behavior: its parameters, what it returns, and the errors
   it can raise;
3. a link to at least one Learn concept that explains the export.

Configuration files, command-line flags, and environment variables also get
entries. Check each of those against the code that defines its options.

## Five Candidate Checks

These checks keep the site true to the code. They are candidates: the
project decides which to adopt, which tool runs each, and where each runs.

| Check | What it guarantees |
| --- | --- |
| Examples | The current source type-checks or compiles every code sample, so a renamed symbol breaks the docs build before it misleads a reader. |
| Export coverage | It runs in both directions: no public export lacks an entry, and no entry describes something that is not a public export. A rename or removal cannot leave a stale entry. |
| Export cross-links | In Learn, quick starts, and Guides, each mention of an export links to that export's entry. Each entry links back to Learn. |
| Links and anchors | No internal link points to a missing page, and no anchor points to a missing heading. |
| Redirects | Each page or anchor dropped from the committed list of published URLs gets a redirect or an alias, so existing links stay valid. |

Notes on the checks:

- A code sample passes the examples check in one of two ways: the site
  generator pulls it out and checks it, or the sample is a region of a repo
  file that tests or checks already cover. Samples labeled explicitly as
  shell commands, output, or pseudo-code are exempt. Lines folded out of
  view are still checked.
- Export coverage finds the real exports with the language's own tools, such
  as the compiler or a module graph. It never reads comments to find them.
- For the redirects check, the build rewrites the URL list each time, so a
  renamed page or heading appears as a diff that a reviewer sees. A moved
  page gets a redirect. A moved anchor gets an alias on the heading where it
  now lives, since a server never sees the fragment part of a URL. A page
  that no longer has a home redirects to its closest parent page.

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

No check can judge the reading order, the problem that opens each Learn
section, or the quality of the prose. Review each changed page for:

- a fact written out again instead of linked to its home;
- a forward mention that reordering the sections would remove;
- a Learn section that never states its problem;
- a term that drifts from its glossary meaning, or a synonym used in place
  of the project's term;
- persuasion anywhere except the first Learn section, whose job is to say
  which problems the library solves.

## Source

Adapted from the beta `perfect-docs` skill in `mattpocock/skills`
(MIT, commit adadb05), restated in GOATED's words and mapped onto Diátaxis.
