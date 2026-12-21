# Skills

This folder contains the accepted V2 public skill catalog while preserving
compact standalone installation and the historical V1 baseline.

Skill folders and `SKILL.md` files are added only when a specific approved implementation issue calls for them.

Implemented skill folders may be installed individually or as part of the
integrated stack described in [`../docs/install.md`](../docs/install.md). A
skill folder remains useful after individual installation without depending on
the shared registry or this repo's root files.

## Categories

- `agent-workflows/` - operating patterns for installed skills, target-project onboarding, context calibration, handoffs, and skill creation and porting.
- `engineering/` - software delivery, review, testing, docs, and architecture workflows.
- `productivity/` - portable productivity workflows.

## Lean Schema

Every implemented `SKILL.md` must use YAML frontmatter with this required shape:

```yaml
---
name: <skill-name>
description: <discovery-focused description>
metadata:
  goated-category: <agent-workflows | engineering | productivity>
---
```

`description` is for skill discovery only. It should say when to load the skill by naming user requests, task conditions, symptoms, or project context. Put workflow steps, proof gates, outputs, review loops, and implementation detail in the body, not in `description`. Before changing one, read [Skill Descriptions](../docs/agents/skill-descriptions.md), which lists the edits already rejected. Give a new skill sample prompts, as `stack/fixtures/routing/trigger-prompts/README.md` describes.

Valid `metadata.goated-category` values for the public catalog are:

- `agent-workflows`
- `engineering`
- `productivity`

Do not add GOATED-only top-level fields such as `category`, `classification`, `status`, `triggers`, `outputs`, `depends_on`, or `adapters`. Treat `metadata` as public, scalar, and non-behavioral. Keep routing behavior, output behavior, dependency semantics, and guardrails in Markdown body sections.

Use standard optional frontmatter only when the skill has a real need. `compatibility` may describe an actual per-skill environment or framework constraint. Do not add VS Code-only fields, Codex `agents/openai.yaml`, or experimental tool controls unless a future approved issue explicitly calls for that work.

Dependencies should name hard dependencies, soft dependencies, and graceful fallbacks explicitly in a body `## Dependencies` section. Adapter or compatibility notes should appear only when a specific skill has a real framework caveat; do not recreate generic "usable everywhere" maps.

Before committing skill or integrated-registry changes, run the local validator
from the repo root:

```bash
uv run python scripts/validate_skills.py
```

The validator enforces current skill checks, the integrated registry's JSON
Schema and source cross-references, focused fixtures, and the four end-to-end
release scenarios. It reports docs/example schema drift separately without
failing the command when implemented skills pass. Run
`uv run python scripts/compare_v1_v2_context.py` for the reproducible
route-specific V1/V2 instruction comparison.

## Body Sections

Prefer:

- `# Skill Name`
- `## Purpose`
- `## Inputs`
- `## Dependencies`
- `## Workflow`
- `## Output Contract`
- `## Delegation`
- `## Guardrails`
- `## References`

Omit sections that add no value. Keep `SKILL.md` under a soft 300-line cap.

Installed skills must retain the task-critical guidance needed when invoked
alone. They can reference files inside their own skill folder, but they must
not require the integrated registry or this source repo's root `AGENTS.md`,
`README.md`, or `CONTEXT.md` at runtime.

## Progressive Disclosure Contract

`SKILL.md` is the router and operating procedure, not the whole knowledge base. Treat `references/`, `scripts/`, and `assets/` as first-class support files when they keep `SKILL.md` lean or make the installed skill more capable.

Put detailed examples, checklists, stack-specific notes, long decision guides, reusable prompt templates, and anti-pattern catalogs in directly linked `references/`. Use `scripts/` for maintained executable helpers and `assets/` for reusable fixtures, templates, images, or packaged materials.

When a skill has support files:

- keep support files one level down from `SKILL.md`;
- link each support file directly from `SKILL.md`;
- tell the agent when to read or use each support file;
- avoid duplicating the same guidance in both places.

### Reference Declarations

The registry, `stack/goated-stack.yaml`, declares every file under each
skill's `references/` folder in that skill's `references` list. Each entry has
either a `signal`, which makes its read enforced by an adapter, or `advisory`
with a short reason no signal kind fits the skill's "read when" sentence.
`stack/fixtures/reference-reads/README.md` lists the signal kinds. A signal
asks for the read before the edit, but a file edit of any size lands and owes
its reads: they may follow it, before the work is reported done, and the
edit is revised after them.

Adding, renaming, or removing a reference file updates its registry entry in
the same change. `SKILL.md` keeps the "read when" sentence and stays the owner
of when to read; the entry is its enforceable form. The validator fails when
a reference file is undeclared, a declared file is missing, a kind is
unknown, an advisory entry has no reason, `SKILL.md` links a reference the
registry lacks, or the registry declares one `SKILL.md` never links. Installed
skills never read the registry.

### Script Steps

A script step is a skill step where a tool does the work and the agent runs
it and reads the result; a judgment step needs the agent's reasoning
([ADR 0006](../docs/adr/0006-deterministic-hybrid-and-judgment-skills.md)).
Each skill's registry entry has a `kind`: `deterministic` (all script
steps), `hybrid` (a script core with judgment steps around it), or
`judgment` (no script steps). A skill with script steps lists every file
under its `scripts/` folder in its `scripts` list, each with its `path`
(relative to the skill folder), its `tier`, whether it `writes`, and its
`golden` folder. When writing a script step:

- Mark it in the `SKILL.md` workflow with its written fallback, the steps to
  follow when the script cannot run. The result says when the fallback was
  used and why.
- Give the script a help text, plain-text or JSON output, and exit codes: 0
  for success, 1 for a finding, 2 for misuse.
- Keep its output stable on every machine: sorted where order carries no
  meaning, relative paths, no timestamps or machine-specific values, UTF-8
  with LF line endings.
- Make a writing script a dry run by default. It writes only with an
  explicit flag, only inside the project, under the project's covering
  consent, and is safe to rerun on its own output. Existing approval rules
  for destructive or external actions still apply.
- Keep a `goated`-tier script, a GOATED-owned helper, to Python's standard
  library and modules beside it, on the Python version this repo's tooling
  requires. A `toolchain`-tier script drives the target project's own tool or
  a language-agnostic syntax-tree tool, names that tool in its entry
  (`tool`), and sets `ci: false` when the tool cannot run in CI. Tool names in
  skill text are examples, never requirements.
- Never let a `toolchain`-tier script run a tool found in the project root or
  any folder inside it, even one that is on PATH: the project may be
  untrusted, so a tool there counts as missing. Each script carries its own
  lookup code, and `tests/test_toolchain_planted_tools.py` checks them all; a
  new script needs an entry there.

Golden cases live outside skill folders, under
`stack/fixtures/scripts/<skill>/<script>/`, one folder per case: `case.yaml`
(`args`, an optional `exit`, and `dry_run: true` on a dry-run case), an
optional `input/` folder the script runs in (Git keeps no empty folder, so
any folder a case needs holds a placeholder file), `expected.txt` for its exact
output, and an optional `expected-tree/` for the files after a writing run.
`scripts/validation/golden.py` owns the format. The unit tests run every
case; an expected output changes only through
`uv run python scripts/update_golden.py <skill>`, and reviews read the golden
diff. The validator fails a listed script that is missing, a file under
`scripts/` that is not listed, a script with no golden cases, a kind that
does not match the list, a `goated`-tier script importing outside the
standard library, and a writing script with no dry-run case.

## Discipline Contract

Discipline-heavy skills should include concrete stop rules, proof gates, rationalization counters or tables, red flags, or anti-pattern references when generic reminders would be easy to rationalize away.

## Delegation Contract

Every skill should be subagent-aware and single-agent-compatible.

The main agent owns user intent, orchestration, final judgment, and final communication. Subagents may handle bounded independent work when available, but they must return evidence such as file paths, commands, source docs, diff handles, or explicit assumptions. If subagents are unavailable, the main agent should run the same workflow sequentially with a narrower context budget.

Delegated workflows should define explicit status enums such as `DONE`, `DONE_WITH_CONCERNS`, `NEEDS_CONTEXT`, and `BLOCKED` when a subagent result can change the controller's next action, such as implementation, review, verification, blocking, re-dispatch, or competing design paths. Simple evidence scans can keep lighter requirements: evidence, assumptions, uncertainty, and paths or commands inspected.

Each delegated status must say what the controller does next. Longer implementer, reviewer, or controller prompt templates belong in directly linked `references/` files, with `SKILL.md` explaining when to use them.

## Implementation Boundary

Do not create skill folders or `SKILL.md` files from this category index alone. Create them only when working an approved implementation issue for that specific skill.
