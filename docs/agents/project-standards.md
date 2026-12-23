# Project Standards

## Purpose

Use this profile with `docs/agents/context-matrix.md` to apply GOATED AI Skills repo standards without rediscovering them. Treat documented standards as stronger than inferred conventions, and avoid promoting preferences into rules without source evidence.

## Documented Standards

| Standard | Enforcement | Source | Notes |
| --- | --- | --- | --- |
| Read root `AGENTS.md` before planning, editing, reviewing, or automation in this repo. | review-enforced | `AGENTS.md` | Root `AGENTS.md` is the maintainer contract; `stack/AGENTS.md` is the separate installable shared policy. |
| Read `CONTEXT.md` and the relevant spec or ticket before changing files in this repo. | review-enforced | `AGENTS.md`, `docs/agents/context-matrix.md` | For non-trivial docs, product model, skill, or issue changes, load the narrow task-specific source after root context. |
| Preserve the distinction between source repo, installed skills, and target projects. | review-enforced | `AGENTS.md`, `CONTEXT.md`, `README.md` | Do not make installed skills depend on root repo guidance. |
| Keep public main public-safe. | review-enforced | `AGENTS.md`, `CONTEXT.md`, `README.md`, `issues/prd-goated-ai-skills-v1-public-core.md` | No private names, handles, credentials, client data, sensitive personal domains, or private workflow assumptions. |
| Use verified-ignored `.local/goated/` for resumable envelopes and handoffs; use OS temp `goated-handoffs/<project-name>/` when project-local state is inappropriate or unsafe. Do not make public behavior depend on either. | review-enforced | `.gitignore`, `CONTEXT.md`, `docs/install.md`, `stack/AGENTS.md`, `skills/agent-workflows/handoff/SKILL.md` | Verify ignore behavior before project-local writes. OS temp may be cleaned by the operating system. |
| Add new skill folders and `SKILL.md` files only for a specific approved implementation ticket. | review-enforced | `AGENTS.md`, `README.md`, `skills/README.md` | Category indexes alone are not approval to create a skill. |
| Recommend the docs-first V2 integrated stack while preserving individual installation; runtime automation remains out of scope except the opt-in layers ADR 0003 and ADR 0005 allow, such as installed-copy sync in `tools/`. | review-enforced | `docs/install.md`, `stack/AGENTS.md`, `docs/adr/0002-v2-integrated-stack-foundation.md`, `docs/adr/0005-local-software-factory.md`, `tools/README.md` | Integrated installs preserve a common distribution root for `stack/` and `skills/`. ADR 0001 remains historical; ADR 0005 supersedes its installer exclusion for installed-copy sync only, which runs as a dry run by default and writes only to targets the user configures. Runtime bootstrap and automatic activation stay excluded. |
| Keep individually installed skills usable through compact standalone fallbacks. | review-enforced | `AGENTS.md`, `CONTEXT.md`, `README.md`, `skills/README.md`, `docs/install.md` | A copied skill can reference its own folder, not the shared registry or this repo's root files. |
| Use the lean skill schema for implemented `SKILL.md` files. | tooling-enforced | `skills/README.md`, `scripts/validate_skills.py`, `issues/prd-goated-ai-skills-v1-public-core.md`, implemented skill inventory | Required frontmatter includes top-level `name`, top-level `description`, and `metadata.goated-category`. The local validator checks mechanical schema, required sections, forbidden files, relative links, and narrow public-boundary leaks; description quality remains review-enforced. |
| Use only current public catalog categories unless a future public-safe category is intentionally added. | review-enforced | `CONTEXT.md`, `skills/README.md`, `README.md` | Current public categories are `agent-workflows`, `engineering`, and `productivity`. |
| Keep `SKILL.md` lean and move detailed examples, prompt templates, anti-pattern catalogs, rationalization tables, stack-specific notes, scripts, and reusable assets into directly linked support files. | review-enforced | `AGENTS.md`, `CONTEXT.md`, `skills/README.md`, `issues/prd-goated-ai-skills-v1-public-core.md` | The 300-line threshold is a soft review threshold, not an automated check. `references/`, `scripts/`, and `assets/` are first-class support files when they improve skill capability or keep the main workflow lean. |
| Split a `SKILL.md` that would pass 1,500 words into a directly linked reference; never justify the extra words. Make room under the limit by moving a section to a reference, not by trimming rules: a change that removes a rule names where that rule still lives. | review-enforced | Maintainer decision of 2026-12-21 (Ticket 168) | Only the router, `using-goated-ai-skills`, may go higher, up to 1,600 words, and it is pinned on the validator's over-threshold list. Skills already on that list stay as they are. This replaces the "recorded justification" option the V2 spec once gave, which ADR 0008 still mentions. `scripts/validate_skills.py` also names skills within 25 words of the limit, report-only, so a ticket can plan a split before it writes. |
| Make dependency behavior explicit. | review-enforced | `AGENTS.md`, `skills/README.md` | Name hard dependencies, soft dependencies, and graceful fallbacks when relevant. |
| Keep root `AGENTS.md` the single root instruction file. | review-enforced | `AGENTS.md` | Add a tool-specific root file only when a tool cannot read `AGENTS.md`, and make it import the contract instead of copying it. |
| Use explicit discipline gates where workflow pressure makes shortcuts likely. | review-enforced | `CONTEXT.md`, `skills/README.md`, `issues/prd-goated-ai-skills-v1-superpowers-absorption.md` | Discipline-heavy skills may use stop rules, proof gates, rationalization counters, red flags, or anti-pattern references. |
| Make workflows subagent-aware and single-agent-compatible. | review-enforced | `AGENTS.md`, `skills/README.md`, `issues/prd-goated-ai-skills-v1-public-core.md` | Subagents must return evidence; the main agent owns final judgment. Delegated workflows should use status enums such as `DONE`, `DONE_WITH_CONCERNS`, `NEEDS_CONTEXT`, and `BLOCKED` when subagent results can change the controller's next action; simple evidence scans can use lighter evidence, assumption, uncertainty, and inspected-path requirements. |
| Use progressive disclosure instead of broad context loading. | review-enforced | `AGENTS.md`, `skills/README.md`, `docs/agents/context-matrix.md` | Load root guidance, then relevant issue/category/skill sources only as needed. |
| Treat onboarding intensity as an artifact budget: create or refresh only artifacts with demonstrated retrieval, terminology, standards, architecture, routing, or continuity value. | review-enforced | `docs/specs/2026-07-25-goated-ai-skills-v2.md`, `stack/AGENTS.md`, onboarding skills and fixtures | Lightweight projects may stop after thin policy/routing. Existing artifacts are refreshed incrementally from one shared evidence bundle. |
| Store durable target-project facts in selected tracked artifacts; keep resumable state under verified-ignored `.local/goated/` with OS temp fallback. | review-enforced | `.gitignore`, `CONTEXT.md`, `docs/install.md`, `skills/agent-workflows/handoff/SKILL.md` | Context, source-map, and standards artifacts are optional and selected by demonstrated need. |
| Keep descriptive architecture mapping, prescriptive architecture design, and review-only architecture assessment as separate routes. Use the smallest useful representation instead of defaulting to Mermaid. | review-enforced | `docs/specs/2026-07-25-goated-ai-skills-v2.md`, architecture skill bodies, `stack/fixtures/architecture-planning/`, `scripts/validate_skills.py` | Canonical V2 skills are `architecture-design-map`, `design-codebase-architecture`, and `review-codebase-architecture`; old design/review names remain registry aliases only. Fixtures and validator checks enforce the mechanical route contract. |
| Use inline implementation plans for focused single-session work and durable tracked plans for resumable, delegated, architectural, or multi-surface work. Promote by reusing fresh evidence and settled decisions. | review-enforced | `docs/specs/2026-07-25-goated-ai-skills-v2.md`, `skills/engineering/writing-plans/SKILL.md`, `stack/fixtures/architecture-planning/` | Each plan emits one justified next-step signal rather than duplicating the downstream pipeline. Fixtures and validator checks enforce the mechanical mode and promotion contract. |
| Slice delivery tickets vertically by default; use expand-migrate-contract only for broad mechanical changes that cannot land as independently green vertical slices. | tooling-and-review-enforced | `docs/specs/2026-07-26-selective-upstream-skill-adoption.md`, `skills/engineering/spec-to-tickets/`, `stack/fixtures/planning/`, `scripts/validate_skills.py` | Migration batches use evidence-backed blast-radius boundaries, contract waits for every batch and proves no old caller remains, and multi-ticket order output reports the computed ready frontier. Integration branches require evidence that batches cannot stay green independently. |
| Prove behavior at the smallest stable observable boundary; record why equivalent non-TDD proof is needed; activate full refinement only by explicit request or concrete debt; and parallelize delegated implementation only from a concrete non-overlapping task board with settled interfaces. | tooling-and-review-enforced | `docs/specs/2026-07-25-goated-ai-skills-v2.md`, diagnosis/TDD/refinement/delegation skill bodies, `stack/fixtures/behavior-proof/`, `scripts/validate_skills.py` | Unit, property, component, contract, integration, and end-to-end surfaces are all valid when they are the smallest stable boundary. Local refactor-after-green remains inside TDD. |
| Keep fresh claim-scoped evidence universal while loading full verification, standards/spec review, and security review only for matching complexity, risk, uncertainty, delegation, audit, trust-boundary, or sensitive-surface conditions. | tooling-and-review-enforced | `docs/specs/2026-07-25-goated-ai-skills-v2.md`, `stack/AGENTS.md`, review/verification skill bodies, `stack/fixtures/review-verification/`, `scripts/validate_skills.py` | Narrow work verifies directly. Specialists reuse envelope evidence and return findings, classifications, proof gaps, or route deltas to one consolidated closeout. |
| Use Wayfinder only for branching uncertainty that exceeds one focused session. Approve the destination, location, visible frontier, action reach, and initial write scope before chart creation; keep production execution outside the map. | review-enforced | `docs/specs/2026-07-25-goated-ai-skills-v2.md`, `skills/agent-workflows/wayfinder/SKILL.md`, `stack/fixtures/wayfinding/` | Session-sized discussion and already-specified large implementation route elsewhere. Local maps use `docs/wayfinding/<effort-slug>/` when no configured tracker is used; decision type and `AFK`/`HITL` mode are independent. |
| Retrieve durable project knowledge progressively and read-only; rank it for the exact claim and report stale or conflicting sources instead of mutating or silently merging them. | tooling-and-review-enforced | `skills/productivity/knowledge-retrieval/SKILL.md`, `stack/fixtures/knowledge-retrieval/`, `scripts/validate_skills.py` | Ordinary files are the portable fallback. Note nurturing belongs to a separate `learning-capture` run; external web research is out of scope. |
| Research current external questions against a question-specific source hierarchy; prefer primary sources, preserve claim-scoped provenance and freshness, distinguish findings from inference and uncertainty, and keep durable capture optional. | tooling-and-review-enforced | `docs/specs/2026-07-26-selective-upstream-skill-adoption.md`, `skills/engineering/source-grounded-research/`, `stack/fixtures/source-grounded-research/`, `scripts/validate_skills.py` | Inline read-only output is complete. Durable capture reuses a project-owned convention or the external-doc lookup-note convention; local project retrieval remains with `knowledge-retrieval`. |
| Preserve project setup through one ordered current recipe with per-step evidence states; reference declarative sources, select the gate only on reproducibility impact, and separate automation creation from execution. | tooling-and-review-enforced | `skills/productivity/setup-scribe/SKILL.md`, `stack/fixtures/setup-scribe/`, `stack/goated-stack.yaml`, `scripts/validate_skills.py` | Scribe is project-first and Bash-first. Machine-wide, external, sensitive, or unsafe actions retain approval and security gates. |
| Resolve active Git conflicts from operation-aware, two-sided intent evidence; preserve compatible intent, surface incompatible decisions, allow safe stop or abort, and keep lifecycle authority separate from skill loading. | tooling-and-review-enforced | `docs/specs/2026-07-26-selective-upstream-skill-adoption.md`, `skills/engineering/resolving-merge-conflicts/`, `stack/fixtures/merge-conflicts/`, `scripts/validate_skills.py` | Applies to in-progress merges, rebases, cherry-picks, and reverts. Static fixtures enforce the portable contract; live RED/GREEN pressure evaluation supplies behavioral evidence. |

## Releases

- Versioning: semantic, MAJOR.MINOR.PATCH, one library-wide version, tags
  `v<version>` as annotated tags. No version exists yet: the first release,
  `v2.0.0`, is tagged at the merge that completes every active ticket
  except the held 084 and 085, and version tracking starts there.
- Breaking: a removed skill, including removing a renamed skill's stub, or a
  changed format that adapters or user configs read, such as the registry
  and its schema, the enforcement contract and event model, the route and
  skip lines, the trust config, and adapter configuration files. A behavior
  shift users can adopt without changes is minor; a fix is a patch. A skill
  rename ships in a minor with a stub.
- Changelog closeout item: off until `v2.0.0`, because this profile lists
  no user-facing paths yet. The change that cuts `v2.0.0` adds that line,
  listing `skills/`, `stack/` and `adapters/`, in the form the
  `release-versioning` skill gives.
- Version fields: none follow the tag. `pyproject.toml` is the maintenance
  tooling's own version; the skill-usage plugin's `plugin.json` keeps its own
  version, which each release states in `CHANGELOG.md`. The registry's
  `stack_version` and `schema_version` are format versions, not the release.
- Changelog: `CHANGELOG.md`, Keep a Changelog. From `v2.0.0`, a change to
  `skills/`, `stack/` or `adapters/` that users can observe adds its
  `Unreleased` line in the same change, as `AGENTS.md` says. An internal
  change there, such as a refactor, test or tooling change, gets no line and
  clears the closeout item with
  `goated-skip: release-versioning: <reason>`.
- Pushing a tag and publishing a hosted release need the maintainer's yes.
- Source: `docs/specs/2026-11-30-agent-skills-selective-adoption.md` (R6, D2
  to D8, D11, D13), `skills/engineering/release-versioning/SKILL.md`.

## Test Speed

- One command runs every check: `uv run python scripts/run_checks.py`. It
  hands whole test files to at most four workers (`WORKERS`), the maintainer's
  limit; raising it needs the maintainer's yes. When other sessions may be
  running heavy work, start it through `tools/check_turn.py`, as Validation in
  `AGENTS.md` shows.
- A test that needs the repository's `stack/` or `skills/` to change borrows
  them with `shared_tree.borrowed_tree()` instead of copying some 1,500 files.
  The tree is put back after each use, and a borrower fails when it cannot be.
- A test that needs a Git branch to measure gets it from
  `git_branch_with_change` in `tests/claude_code_adapter_support.py`, which
  builds each kind once and copies it.
- Do not process the same full data set again in another test; share the
  result, or run only the part the test is about.
- No needless waits: wait for a condition, not a time, unless the wait is what
  the test proves.
- No forced writes (`fsync`) in tests, unless a test proves the product asks
  for one.
- A single test, or class set-up, may take 300 seconds
  (`TEST_LIMIT_SECONDS`); the command then ends it and shows where it stood.
  Shorten the test instead of raising the limit.
- When a test file becomes one of the slowest, add it to `SLOWEST_FIRST` in
  `scripts/run_checks.py`.

## Inferred Conventions

| Convention | Enforcement | Evidence | Confidence |
| --- | --- | --- | --- |
| Markdown is the primary artifact format. | review-enforced | Root docs, issue files, category READMEs, implemented skills, and `docs/agents/context-matrix.md` | High |
| Use ATX headings, concise paragraphs, bullet lists, and fenced code blocks for examples or directory layouts. | review-enforced | `README.md`, `docs/install.md`, `skills/README.md`, `issues/prd-goated-ai-skills-v1-public-core.md` | High |
| Use kebab-case names for skill folders and implemented skill names. | review-enforced | Implemented skill folders under `skills/agent-workflows/`, `skills/engineering/`, and `skills/productivity/` | High |
| Implemented skills live at `skills/<category>/<skill-name>/SKILL.md`. | review-enforced | `skills/README.md`, implemented skill inventory across all three categories | High |
| Existing implemented skills use body `## Dependencies` sections with hard, soft, and fallback entries where relevant. | review-enforced | Implemented `SKILL.md` bodies across all three categories | High |
| Generic adapter maps are intentionally absent from implemented skill frontmatter. | review-enforced | Implemented `SKILL.md` frontmatter across all three categories; issue `059` schema decision | High |
| Skill bodies commonly include Purpose, Inputs, Workflow, Output Contract, Delegation, Guardrails, and References. | review-enforced | Implemented `SKILL.md` headings across all three categories | High |
| V2 ticket handoffs use numbered filenames and stable scope, acceptance, proof, blocker, route, and exclusion sections. | review-enforced | `tickets/*.md`, `tickets/goated-ai-skills-v2-order.md` | High |
| Completed implementation issues move under `issues/archive/` only after acceptance criteria are checked and any required user, maintainer, PR, or project-defined review is complete. | review-enforced | `CONTEXT.md`; archived issues `001` through `060`; no active numbered implementation handoffs currently | High |
| Docs-only changes still require manual markdown review outside validator-covered skill, registry, and fixture-contract checks; GitHub Actions runs the repository acceptance commands but no formatter or linter is configured. | review-enforced | Root `pyproject.toml`, `uv.lock`, `.github/workflows/validate.yml`, `scripts/validate_skills.py`, and `tests/`. | High |

## User-Confirmed Preferences

| Preference | Enforcement | Confirmed by | Notes |
| --- | --- | --- | --- |
| None captured as durable project preferences in this pass. | preference-only | Not applicable | The user permitted use of installed onboarding skills for this session, but that is not recorded here as a permanent repo standard. |

## Unresolved Questions

| Question | Why it matters | Current default | Needed before |
| --- | --- | --- | --- |
| Should the repo add markdown linting or formatting tools later? | Tooling would change which docs standards can be called tooling-enforced. | Manual markdown review, plus `scripts/validate_skills.py` for skill schema checks. | Adding automated docs checks, CI, or formatter expectations. |
| Should category README files list planned skills before implementation? | Planned-skill catalog entries can make incomplete work look installable. | List implemented skills only; avoid making planned issues look complete. | Expanding category indexes or generated catalog docs. |
| Should future generated indexes be public docs, local-only artifacts, or both? | Generated indexes could affect install docs and repo maintenance. | The hand-maintained V2 registry is the current catalog; no generated indexes. | Designing any generated index workflow. |
| Should installer automation live in this repo or framework-specific adapters later? | It affects the current out-of-scope boundary and future ownership. | No installer tooling in V2 beyond the opt-in installed-copy sync in `tools/` (ADR 0005), which refreshes targets the user configures and does not choose them. | Starting installer automation work beyond installed-copy sync. |

## Commands And Checks

| Command | Purpose | Enforcement | Source |
| --- | --- | --- | --- |
| `.gitignore` patterns for `.local/`, `.scratch/`, `tmp/`, `temp/`, logs, and temp files | Keep local, scratch, and private workspace artifacts out of normal tracked work. | tooling-enforced | `.gitignore` |
| `git status --short` | Check worktree state before and after edits. | review-enforced | Used during context and standards creation. |
| `rg --files` | Discover source files without bulk-reading. | review-enforced | Used by `docs/agents/context-matrix.md` and this pass. |
| `rg -n` targeted scans | Find headings, schema references, and documented standards. | review-enforced | Used for issue and standards discovery. |
| Manifest/config discovery with `rg --files -g ...` | Check whether build, test, lint, format, or CI entrypoints exist. | review-enforced | Root `pyproject.toml`, `uv.lock`, `.github/workflows/validate.yml`, and `tests/` support local and CI validation; no formatter or linter config is present. |
| `uv run python scripts/run_checks.py` | Run every check: the two scripts below and the whole test suite, four test files at a time, with a time limit on each test. | tooling-enforced | `tests/test_run_checks.py`; see Test Speed. CI runs the parts one by one. |
| `uv run python -m unittest discover -s tests -v` | The test suite alone, one file after the other; add `-p <file>` for one module. Exercise registry, canonical-reference, focused-fixture, end-to-end fixture, and V1/V2 context-comparison behavior. | tooling-enforced | Added by Ticket 001 and extended through Tickets 012, 014, 018, and 019. The `code-migrations` golden cases run `ast-grep`, pinned as a `dev` dependency that `uv` installs (Ticket 155). |
| `uv run python scripts/validate_skills.py` | Validate implemented skills, links, canonical references, registry and aliases, signals, focused and end-to-end fixture contracts, public-boundary checks, word budgets, and report-only drift. | tooling-enforced | Extended by Tickets 001-012, 014, 018, and 019; uses `pyyaml` and `jsonschema` through `uv`. |
| `uv run python tools/sync_installed_copies.py` (dry run, not a check) | Show, with `--write` apply, the changes that bring the install targets in the user's sync config up to date with this checkout. Run it against real install locations only by choice; tests use temporary folders. | opt-in tool | Ticket 158; `tools/README.md`. |
| `python tools/check_turn.py -- <command>` | Run a heavy check, never a commit, a push or other work, when it is this session's turn, one at a time on the computer; without a command, show who holds the turn and who waits. Nothing calls it by itself. Tests use their own queue folder and never load the processor. | opt-in tool | Ticket 186; `tools/README.md`. |
| `uv run python scripts/compare_v1_v2_context.py` | Compare four representative V2 route-specific instruction sets with the preserved `v1-baseline` tag, leaving the router out of both sides; report shared-policy cost separately and hold the router to its 1,600-word cap (ADR 0008). | tooling-enforced | Ticket 012 release-conformance proof. |
| Manual markdown review | Validate docs-only changes while no automated docs tooling exists. | review-enforced | Current practical default. |

## Enforcement Levels

- `tooling-enforced`: checked by named project tooling, CI, tests, schemas, hooks, generated checks, or Git ignore behavior.
- `review-enforced`: documented or strongly expected but requires human or agent review.
- `preference-only`: user-confirmed or locally preferred, with little or no project evidence.

## Last Updated

- Date: 2026-07-26
- Updated by: Codex
- Evidence used: prior standards evidence; V2 spec and Tickets 001-012 and 014;
  ADR
  0002; `stack/`, including routing, onboarding, clarification,
  specification/ticket, architecture, implementation-planning, behavior-proof,
  review/verification, merge-conflict, Wayfinding, knowledge-retrieval,
  source-grounded-research, Setup Scribe, and end-to-end
  fixtures; context-comparison tooling; local validator and tests; migration
  and acceptance docs; targeted catalog, docs-drift, and ticket-state scans.
- 2026-12-23: `Test Speed` section and the `run_checks.py` row added with that
  command.
- 2026-12-17: `Releases` section added by Ticket 144 from the agent-skills
  adoption spec (R6, D2 to D8 as amended, D11, D13).
