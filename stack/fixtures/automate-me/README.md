# Automate Me Fixtures

These fixtures pin the observable `automate-me` contract: a habit enters a
draft only when it appears in at least two separate slices of history,
nothing is written before the user approves, the drafted trust config
validates against `stack/schemas/trust-config.schema.json`, only the current
project's history is read, and the skill never writes a mode skill, a router,
or a project-level trust file.

Each fixture names one identifier whose `expected` values it must hold.
`scripts/validation/operations.py` also checks two things from the data:

- in `single-slice-habit-dropped`, `history.slices` lists at least two
  slices, each candidate's slices come from that list, and
  `expected.kept` and `expected.dropped` must equal the candidates seen in
  two or more slices and in one slice;
- in `drafted-config-validates`, `expected.drafted_config` names a file under
  `stack/fixtures/trust-config/`, which must exist and pass the schema.

Model names, paths, and habits are invented.
