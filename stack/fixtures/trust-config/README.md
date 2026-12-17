# Trust Config Fixtures

Synthetic examples of the trust config that
`stack/schemas/trust-config.schema.json` defines (ADR 0007). Model names,
paths, and remotes are invented.

- `user-config.yaml`: a user-level config, as `~/.goated/trust.yaml` or the
  path in `GOATED_TRUST_CONFIG` would hold it.
- `project-tightens.yaml`: a project-level file that only tightens, so it is
  applied.
- `project-loosens.yaml`: a project-level file that turns the push guard off
  and adds a grant, so it is rejected whole.
- `automate-me-draft.yaml`: a user-level config as `automate-me` drafts it
  from the user's answers; `stack/fixtures/automate-me/` names it.

`scripts/validate_skills.py` checks every file here against the schema.
`tests/test_trust_config.py` covers what each project file does to the user
values, and the `trust-tier-*` routing fixtures resolve tiers against
`user-config.yaml`.
