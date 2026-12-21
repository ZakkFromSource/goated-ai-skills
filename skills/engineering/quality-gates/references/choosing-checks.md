# Choosing Checks

Read at workflow step 3, before choosing tools or circularity ranks. Every
tool named here is an example: pick the one the project's ecosystem already
uses, and prefer a tool the project has over a new one.

## The Floor And Beyond

The floor applies to most code projects. Add a dimension beyond it only when
the bar (step 2) asks for it.

| Dimension | What it catches | Example tools |
| --- | --- | --- |
| Tests | Behavior the project specified | `pytest`, `npm test`, `go test`, `cargo test`, `dotnet test`, Pester |
| Formatting | Layout drift and noisy diffs | Prettier, Black or Ruff format, `gofmt`, `rustfmt`, `dotnet format` |
| Lint | Likely bugs and banned patterns | ESLint, Ruff, `go vet`, Clippy, PSScriptAnalyzer |
| Type check | Wrong shapes passed between modules | `tsc --noEmit`, mypy or Pyright, the compiler itself |
| Dependency audit | Known-vulnerable dependencies | `npm audit`, `pip-audit`, `govulncheck`, `cargo audit`, `dotnet list package --vulnerable` |
| Coverage | Code no test reaches | The test runner's coverage option |
| Secrets scan | Credentials committed by mistake | gitleaks, detect-secrets |
| Size or speed budget | Bundles or hot paths growing | a bundle-size checker, a benchmark run |
| Accessibility | Pages a screen-reader user cannot use | axe, Lighthouse |
| Architecture rules | Imports across declared layers | dependency-cruiser, import-linter, ArchUnit |

A script that runs on Windows, such as PowerShell, gets the same dimensions:
Pester for tests and PSScriptAnalyzer for lint and formatting rules.

## Circularity

Ask of each check whether broken code could still satisfy it.

- **external**: its verdict comes from outside the project, such as a
  vulnerability database, a published accessibility standard, or a real
  browser's measurement. The dependency audit is the usual one.
- **project**: rules a person owns in a project file, such as lint
  configuration, a type system's settings, or declared layer boundaries.
- **suite**: the project's own tests. The only circular rank: the same wrong
  assumption can shape both the code and the test the agent wrote for it.

A bar made only of `suite` checks lets one mistaken belief pass every gate.
Include at least one `external` check where the ecosystem has one; when none
exists, record that as an open question in the standards profile.

## Placement By Cost

| Placement | Budget | Suits | Scope |
| --- | --- | --- | --- |
| After an edit | seconds | formatting, lint, a type check of the changed file | the changed files |
| At task end | a few minutes | the test suite, the full type check, the ratchet check | the changed area, or all |
| In CI | longer | everything above, the dependency audit, slow suites, cross-platform runs | the whole project |

- Run the cheapest checks first, so a formatting slip fails in seconds rather
  than after the suite.
- Scope to the diff where the tool supports it (changed-files lint, a test
  runner's related-tests mode); run the whole set in CI.
- Each check has one placement in the profile; CI also runs the earlier ones,
  as a backstop.

## Targets And Ratchets

- With an agreed target, the gate checks the target. Never record a target
  the project fails today as enforced: start with a ratchet at today's value
  and record the target as the goal.
- With no target, record today's value as a ratchet. It holds that value and
  only moves the better way.
- Measure a ratchet with a command whose output is stable from run to run.
  A value that jitters, such as a timing, needs a fixed margin in its
  command, or it fails at random.
