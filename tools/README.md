# Tools

`tools/` is GOATED's opt-in runnable layer
([ADR 0005](../docs/adr/0005-local-software-factory.md)). It serves people
who install and run GOATED from this repo. It is not a skill folder, and you
never need it to use a skill.

## Rules

Every tool here follows these rules:

- **Opt-in.** Nothing runs a tool for you: no hook, skill, or install step
  calls one. You run it yourself.
- **Dry run first.** A tool's default run shows what it would do and changes
  nothing. It acts only when you pass its flag.
- **Never required by a skill.** No skill may call, link to, or depend on
  anything here. Every skill keeps working when this folder is absent.
- **Tested here.** Each tool has unit tests under `tests/` that run with the
  repo's other checks.
- **Configured targets only.** A tool writes only to places your own config
  names, never to a place it found or guessed. Skill scripts follow a
  stricter rule and write only inside the project they run in
  ([ADR 0006](../docs/adr/0006-deterministic-hybrid-and-judgment-skills.md)).

## Installed-Copy Sync

`sync_installed_copies.py` brings your installed copies of skills, stack files
and the shared policy up to date with this checkout.

```powershell
uv run python tools/sync_installed_copies.py
```

That run lists, for each configured target, the files it would add, update or
delete, with a diff of every file that changed. It writes nothing. Then:

- `--write` copies new and changed files to the configured targets.
- `--write --delete` also deletes installed files this repo no longer has.
  Without `--delete`, those files are listed as "would delete" and kept.
- `--target NAME` limits a run to one target; repeat it for more.
- `--config PATH` reads another config file.

Exit code 0 means the plan was shown, and applied with `--write`. Exit code 2
means the config, the source, or a target was refused and nothing was
written.

### The Config

The config is a YAML file at `~/.goated/sync.yaml`, or at the path in
`GOATED_SYNC_CONFIG`, or at `--config`. Keep it outside this repo and outside
every target. [`sync.example.yaml`](sync.example.yaml) is a commented
example.

| Key | Meaning |
| --- | --- |
| `targets` | Required list. Each target has exactly `name`, `layout` and `path`. |
| `targets[].name` | A unique name, used by `--target` and in the output. |
| `targets[].layout` | What the target holds; see the table below. |
| `targets[].path` | An absolute path, or one starting with `~` for your home folder. |
| `skills` | Optional list of skill names to sync. Without it, every skill in the registry is synced. |

| Layout | What sync puts at `path` |
| --- | --- |
| `distribution` | `stack/` and `skills/<category>/<skill>/`, the registry's package paths, with `skills/README.md` and the `README.md` of each category that holds a selected skill |
| `stack` | The contents of `stack/` |
| `flat-skills` | One `<skill>/` folder per selected skill |
| `policy-file` | `stack/AGENTS.md`, written to `path` itself |

### What Sync Touches

- It copies files whose bytes differ, and never changes a file that is
  already the same. A second run after `--write` reports every target up to
  date.
- For a `distribution` target it also adds and updates `skills/README.md` and
  the `README.md` of each category that holds a selected skill. It never
  lists or touches any other file directly under `skills/` or a category
  folder, with `--delete` too, or the README of a category with no selected
  skill.
- It deletes only inside the folders it manages: each selected skill's
  folder, and `stack/`, which for a `stack` target is the whole target
  folder. Another folder at the target, such as a skill you wrote yourself,
  is never listed or touched. A deletion leaves empty folders in place.
- It skips `__pycache__` folders and `.pyc` files on both sides.
- It keeps no backup. Read the dry run's diff before you pass `--write`.

### What Sync Refuses

Sync checks every target before it writes anything, so one refusal stops the
whole run:

- a relative path;
- a target that is this repo, inside it, or holds it;
- two targets where one is the other or holds it;
- an unknown layout, target name, or skill name, or an unknown config key;
- a symlink or junction inside a target or inside a source folder, since
  copying through one could read or write outside the place you named. The
  configured `path` itself may be a link; you chose where it points.
- a file where a folder belongs, or a folder where a file belongs;
- for a `distribution` target, a category README missing from this repo, or
  `skills/README.md` missing.

Sync does not detect frameworks or guess install locations (ADR 0005 keeps
that out). It does not remove a skill folder whose skill was renamed or
dropped from the registry; delete that folder yourself.
