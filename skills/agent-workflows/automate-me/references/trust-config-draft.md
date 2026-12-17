# Trust Config Draft

Read this before drafting or changing a trust config.

## Where It Lives

The user-level config is `~/.goated/trust.yaml`, or the path in the
`GOATED_TRUST_CONFIG` environment variable when it is set. It is the same
file for every framework, and it lives outside every project. Never draft it
into a project's tracked files, and never draft a project-level trust file:
a project file may only tighten the user's values, and that is the project's
choice, not this skill's.

## Fields

```yaml
schema_version: 1.0.0      # exactly this value
scope: user                # exactly this value
models:                    # optional list
  - name: <exact model name>     # no `*`; exactly one of name or family
    tier: trusted                # trusted | balanced | guarded
  - family: <pattern with *>     # must contain `*`
    tier: balanced
projects:                  # optional list
  - path: <project path>         # path, remote, or both
    remote: <remote URL>
    max_tier: balanced           # optional; trusted | balanced | guarded
    push_guard: true             # optional; on when absent
    protected_branches: [release]  # optional; unique, non-empty names
    grants: [tracker-changes]    # optional; unique values from the list below
```

No other keys are allowed at any level.

- **Tiers:** `trusted` defaults to the `autonomous` approval mode,
  `balanced` to risk-adaptive approval, and `guarded` to `approve-batch`.
  Only an exact model name the harness states can reach `trusted`; a
  family-only match caps at `balanced`. A model with no entry is `guarded`.
- **Grants:** `public-push`, `messages`, `tracker-changes`, and
  `external-actions`. A grant lets `autonomous` mode take that external
  action in that project without asking. A grant never covers a hard limit,
  such as a force-push to a shared branch or a push to a protected branch.
- **Push guard:** the secret and privacy check before each push in
  `autonomous` mode. Leave it on unless the user turns it off for a named
  project.

## Example

A drafted config for a user who answered: their exact frontier model is
`trusted`, other models in that family are `balanced`, local models are
`guarded`, and one project may open tracker changes and keep a `release`
branch protected.

```yaml
schema_version: 1.0.0
scope: user
models:
  - name: example-frontier-4.1
    tier: trusted
  - family: example-frontier-*
    tier: balanced
  - family: example-local-*
    tier: guarded
projects:
  - path: /srv/projects/example-app
    protected_branches: [release]
    grants: [tracker-changes]
```

## Checklist Before Approval

- `schema_version` is `1.0.0` and `scope` is `user`.
- Each model entry has `tier` and exactly one of `name` (no `*`) or
  `family` (with `*`).
- Each project entry has `path` or `remote`, and only the fields above.
- Every tier, grant, and guard value came from the user's answer or the
  existing config, never from history alone.
- Every loosening change is marked: a higher tier, a project's `max_tier`
  raised or removed, a new grant, the push guard turned off, or a protected
  branch removed.
- Every unchanged value from the existing config is kept.
- The draft holds no secret, token, or private note.
- If a schema validator for the trust config is available, run it on the
  draft and show the result; otherwise say the check was done by hand.
