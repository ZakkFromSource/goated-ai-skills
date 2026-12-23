# Tools

`tools/` is GOATED's opt-in runnable layer
([ADR 0005](../docs/adr/0005-local-software-factory.md)). It serves people
who install and run GOATED from this repo. It is not a skill folder, and you
never need it to use a skill.

## Rules

Every tool here follows these rules:

- **Opt-in.** Nothing runs a tool for you: no hook, skill, or install step
  calls one. You run it yourself.
- **Dry run first.** A tool's default run shows what it would do, or how things
  stand, and changes nothing. It acts only when you pass its flag, or, for
  [turns for heavy runs](#turns-for-heavy-runs), a command to run.
- **Never required by a skill.** No skill may call, link to, or depend on
  anything here. Every skill keeps working when this folder is absent.
- **Tested here.** Each tool has unit tests under `tests/` that run with the
  repo's other checks.
- **Configured targets only.** A tool writes only to places your own config
  names, never to a place it found or guessed. There is one exception: a tool
  may keep its own state in a default folder under your home folder, if a
  setting can move that folder. Skill scripts follow a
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

## Turns For Heavy Runs

`check_turn.py` lets several sessions on one computer run heavy commands, such
as a whole test suite, one at a time. Put it in front of the command:

```powershell
python tools/check_turn.py -- npm test
```

It waits for a turn, runs the command, shows its output as it appears, and
returns its exit code. It is one file that needs only Python 3.11 or later, so
you can copy it elsewhere. Keep `check` in its name: by that word the
enforcement adapters recognize a test run started through it as a check.

Put only heavy checks through it, never a commit, a push or other work. The
enforcement hooks cannot see what a wrapped command does, so a rule that would
hold a commit or a push does not hold a wrapped one.

Run it in the foreground, and give the call a time limit that holds the wait
of up to 4 minutes and the command itself.

### Who Runs When

- **One at a time.** Only one command started through the helper runs at once,
  for all sessions of one user on one computer.
- **In order of arrival.** A caller that stops waiting keeps its place for 3
  minutes and meanwhile holds up nobody. To return to that place, run the same
  command in the same folder.
- **Only on a quiet processor.** The first in line starts when the processor was
  less than 60% busy over the last 5 seconds. So even with no one waiting, a
  command starts about 5 seconds late.
- **A command that calls the helper again** runs at once, since it already has
  the turn.

These limits are constants at the top of the file, not settings.

### What It Says

The helper's own lines start with `check_turn:`. They tell its exit codes apart
from the same codes returned by your command.

| Message | Exit code | What to do |
| --- | --- | --- |
| `it is your turn; the command starts.` | The command's | Read the command's result. If it fails, a last line gives its exit code. |
| `not your turn yet. The command was not run.` | 75, or as for `cancelled` if you cancelled the wait | Run the same command again now. The message names who holds the turn and since when, your place, and the load if that is the reason. |
| `This has taken long. Tell the user …`, added to the one above | 75 | You have waited 20 minutes in all. Tell the user, and ask whether to go on. |
| `this call lost its place: …` | None yet | Nothing. The call joined the line again, at the end. |
| `nothing was run: …` | 2 | Correct the call. The rest of the line says what is wrong. |
| `cancelled; …` | 128 plus the signal's number | The command and what it started were ended before the turn passed on. |
| `warning: … cannot be read or written: …` | The command's | The run goes on, but the order is not kept. See the reset below. |

### See And Reset The Queue

With no command, the helper shows who holds the turn and who waits, and changes
nothing:

```powershell
python tools/check_turn.py
```

The queue is in `~/.goated/check-turn`. To move it, set
`GOATED_CHECK_TURN_FOLDER` to a full path, the same one for every session, in a
folder that only you can write to. The folder holds:

- `queue.json`: for each caller, its folder's name, times, its state, and codes
  that identify the call. It never holds the command, which could contain a
  password.
- `turn.lock` and `queue.lock`: empty files that the system locks. That they
  exist means nothing.

A crash or a killed session leaves nothing to clean up: the system frees the
lock, and the next caller runs. To reset the queue, delete `queue.json` alone;
callers that still wait join again. Do not delete the lock files while
something runs, since two commands could then run together.

### Limits

- If the helper itself is killed outright, its command may run on while the next
  one starts. Only the check of the processor's load then stands between them.
- It sees runs started without it only through the processor's load.
- On Windows, cancelling misses a process whose own parent has already ended.
- On Windows, Task Manager often shows a higher load than the helper's message,
  because it also counts how far the processor runs above its normal speed.
- On macOS the load is an average over a minute, so the next command can wait
  about that long after a heavy run. The tests do not run on macOS.
- For a program installed as a `.cmd` file on Windows, such as `npm`, an argument
  with `"`, `%` or a line break in it is refused, since Windows would change it.
- On Windows, a program in the current folder is found before one of the same
  name elsewhere, as in the Command Prompt.
