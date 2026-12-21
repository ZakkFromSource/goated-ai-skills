# Scanner Step

Read this before running `scripts/run_scanners.py`, the skill's script step,
or when reading its report. The script gathers evidence; judging it stays
with the review.

## What It Runs

The script runs whichever secret scanner and dependency auditor the project
already has, and reports their findings in one format. The scanners it knows
how to read are examples, never requirements:

| Category | Scanner | When it runs |
| --- | --- | --- |
| secrets | gitleaks (`gitleaks dir`) | on PATH |
| secrets | detect-secrets (`detect-secrets scan`) | on PATH |
| dependencies | osv-scanner | on PATH |
| dependencies | `npm audit` | `npm` on PATH and a `package-lock.json` in the root |

It installs nothing and writes nothing: each scanner prints its report to
standard output. It prints a secret's file, line and rule, never its value.
`npm audit` and osv-scanner query an advisory database over the network, so
they need network access and send the project's package names and versions.
A scanner reads its own settings from the project, such as a
`.gitleaks.toml` or an `.npmrc`, which can point `npm audit` at another
registry. The script treats the project as untrusted: it looks for scanners
only in absolute PATH folders outside the scanned folder, so a program the
project ships under a scanner's name is never run.

## Running It

```text
python scripts/run_scanners.py <project-root>
python scripts/run_scanners.py <project-root> --json
python scripts/run_scanners.py <project-root> --recorded <folder>
```

`--recorded` reads output saved earlier, one file per scanner named
`<scanner>.json`, such as a CI job's report, instead of running anything. A
scanner with no saved file counts as missing.

Exit codes: 0 when every scanner that ran found nothing, 1 for a finding or a
scanner that failed, 2 for misuse. Exit 0 can still list gaps: read the
report, not only the code.

## Reading The Report

- **Tools** gives each scanner's status: `ran` with its finding count,
  `missing`, `not applicable`, or `failed` with the reason.
- **Findings** lists one line per finding: category, scanner, location, the
  package and version for a dependency, the rule or advisory ids, and a
  severity where the scanner gives one.
- **Gaps** names a category where no scanner ran.

Treat each finding as triage, as the skill's guardrails say. A secret
finding needs a check that the value is real, reachable, and not a test
fixture; a dependency finding needs a vulnerable code path or version path
the project uses. Promote a finding only through the skill's evidence path
and confidence gates. Report a missing or failed scanner as residual risk,
not as a clean result.

## Fallback

When the script cannot run (no Python), or a category has no scanner that
ran, review that category by reading: search the diff and changed files for
keys, tokens, and credential-shaped strings, and read changed manifests and
lockfiles for added or changed packages and their versions. Say in the
result that the fallback was used and why. Do not install a scanner to fill
the gap; recommending one is a separate decision for the project.
