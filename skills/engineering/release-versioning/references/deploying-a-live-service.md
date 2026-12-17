# Deploying A Live Service

Read only when the release deploys a running service, such as a web app, an
API, or a worker, before the deploy. A library, CLI, or skill pack that users
install themselves does not need it.

Deploying is an external change: ask before each deploy step that reaches a
shared or production environment, as the skill asks before a push.

## Before Deploying

- **Rollback triggers, written first.** Before the deploy starts, write down
  the signals that mean roll back, such as an error rate, a latency
  percentile, a failed health check, or a business metric, each with its
  threshold. Deciding during an incident is slower and biased toward hoping.
- **The rollback path.** Name the previous release, how to return to it, and
  how long that takes. A database change that cannot run backward needs the
  expand-and-contract phases in [Deprecation](deprecation.md) instead of a
  rollback.
- **Error budget gate.** If the service has already spent its error budget
  for the period, ship only fixes and reliability work until it recovers.

## Feature Flags

Ship risky behavior dark behind a flag, then turn it on separately from the
deploy. Each flag has an owner and an expiry date; remove the flag and its
dead branch once the behavior is fully on. A flag past its expiry is debt to
report.

## Staged Rollout

Roll out in stages, such as internal users, a small percentage, half, then
all, with a hold at each stage long enough to see the triggers. For each
stage, state in advance:

- **Advance** when every trigger stays under its threshold for the hold.
- **Hold** when a signal is near a threshold or data is too thin to judge.
- **Roll back** when any trigger crosses its threshold.

## The First Hour

Watch the triggers for the first hour after full rollout: error rate,
latency, saturation, and the main user path checked by hand or by a smoke
test. Report what was watched, what it showed, and whether the release
stands.
