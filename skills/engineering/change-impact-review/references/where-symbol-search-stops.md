# Where A Symbol Search Stops

Read at step 3 of `change-impact-review` for what to check on each surface a
change reaches, and at step 6 for the expand/contract phases.

A symbol search finds callers in the same language and repository. Each
surface below is one it misses. Check only the surfaces the change reaches,
and record a surface you could not reach as unchecked, not as cleared.

## Surfaces

| Surface | What breaks | What to check |
| --- | --- | --- |
| Wire formats | A field renamed, retyped, made required, or dropped in a payload another program parses | The serializer and every consumer's parser; schema files such as OpenAPI, protobuf, Avro, or JSON Schema; whether consumers deploy with this change |
| Stored data | Rows, documents, or cache entries written by older code that the new code cannot read, or new rows older code cannot read during a rollout | Migrations, column types and defaults, nullability, existing rows, cache keys and their lifetime, and whether old and new code run side by side |
| Feature flags and configuration | A path that is off today and turns on later, or behaves differently per environment | Every flag the changed code reads, its default and per-environment values, and the code under the other branch |
| Other readers of the same bytes | A script, report, job, or service in another language or repository reading the same file, table, queue, or log line | Searches by column, key, topic, file path, and log text, not by symbol name; ask where the data goes next |
| Pinned library internals | Behavior the change relies on that the library's documentation does not promise | The library's source at the version in the lockfile, any local patch or vendored copy, and whether a range allows a newer version |
| Timing | Code that now runs earlier, later, more than once, or concurrently | Startup and teardown order, async scheduling and event-loop turns, retries and redelivery, and locks |
| Downstream consumers | A changed output that is correct locally but wrong for code a few hops away | Follow the value through each hop until it is stored, sent, or shown |

A search that finds nothing is a result. Report the search and its empty
result in the cleared list, so a reviewer can judge whether it was the right
search.

## Grading A Risk

- **Likelihood:** low when it needs an unusual input or order, medium when a
  normal path can reach it, high when the default path reaches it.
- **Cost:** say what breaks and for whom, such as "old mobile clients fail to
  parse the profile response" or "nightly export drops rows". Data loss and
  silent corruption cost more than a loud error.
- **Check:** the command, query, or script that would confirm the risk.

## Climbing To `run`

The usual cheapest proof is a short script or test that:

1. imports the same library, at the same version, that the app ships;
2. calls the exact function or path the safety fact is about, with the case
   that would break it;
3. fails loudly, with a non-zero exit or a failed assertion, when the fact is
   false;
4. runs against local or test data only.

Paste the command and its output. A run with no assertion, or one that would
pass whatever the code did, does not count; fix it before trusting it.

## Expand/Contract

Use when the safety fact concerns stored data or a wire format and its readers
and writers do not all ship in one change: another service, a mobile client,
a job on its own schedule, old rows already stored, or messages already in a
queue.

1. **Expand:** add the new shape beside the old one. Nothing reads it yet.
2. **Write both:** writers write the old and the new shape.
3. **Move existing data:** backfill stored rows or documents to the new shape.
4. **Switch readers:** readers use the new shape, with the old one still
   present.
5. **Stop writing the old shape.**
6. **Contract:** remove the old shape, in a later release, alone.

Each phase ships on its own and has a tested way back. The destructive step,
removing the old shape, comes last and alone.

Example: renaming the column `user.email` to `user.login_email`, read by a
reporting job that deploys on its own schedule. A single change that renames
the column breaks the job until it redeploys, and breaks rollback once the
old column is gone. The safety fact "every reader moves in this deploy" is
false here, so the remedy is expand/contract: add `login_email`, write both,
backfill, move the app and the job to `login_email`, stop writing `email`,
then drop `email` in a later release.

When every reader and writer ships in the same change, such as a function
renamed inside one service with no stored or sent form, migrate every caller
and delete the old name in that change; phases add risk without benefit.
