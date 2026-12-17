# ADR 0008: The Router Is Measured Apart, With A Word Cap

## Status

Accepted on 2026-12-17 by the maintainer, in a grill-with-docs session.

This ADR changes how the V2 acceptance measure is computed: the
[V2 spec](../specs/2026-07-25-goated-ai-skills-v2.md) criterion "High-frequency
integrated routes load materially less instruction text than their V1
equivalents", as the [V2 acceptance report](../v2-acceptance-report.md)
defines it in Representative Instruction Comparison. It keeps the 10% target
and the four routes. It does not change any skill.

## Context

`scripts/compare_v1_v2_context.py` and `test_compare_v1_v2_context`, one of
the three required repo checks, sum the skill words on each of four sample
routes in `stack/fixtures/end-to-end/` and require each route to be at least
10% smaller than at the `v1-baseline` tag.

At acceptance (commit `ce43225`, 2026-07-25), the narrowest route, product
idea to vertical slice, had a 12.0% margin. By 2026-12-17 it had 10.0%,
with one word left before the target. Most of the loss came from the router,
`using-goated-ai-skills`, which grew from 1,266 to 1,425 words as the catalog
grew. Every queued ticket that adds router text (139, 141, 146, 147, 155,
159, about 200 to 400 words in all) would fail the check.

The router loads on every route, like the shared policy, which is already
reported apart. But the fixtures counted it unevenly. Three V2 routes
include it, while their V1 lists do not include the V1 router, which was
1,541 words. Only the onboarding route counts it on both sides. So the
product-idea route paid the whole V2 router against a V1 route that never
paid for one, even though today's router is smaller than V1's.

## Decision

- **The router is left out of every route on both sides.** The comparison
  skips `using-goated-ai-skills` in the V1 and V2 lists. The fixtures keep
  naming it, since they describe route membership, not the measure.
- **The router has its own enforced cap of 1,600 words.** The script fails,
  and the test fails, when the router file exceeds it. The report prints
  the router's size against the cap next to the shared policy's.
- **The route target stays at 10% against `v1-baseline`.** The integrated
  column (route plus router plus shared policy) stays in the report, so the
  full per-route cost remains visible.

Figures on 2026-12-17 under this method: route reductions of 59.0% (bug
report), 18.7% (onboarding), 53.0% (feature brief) and 30.8% (product idea);
router 1,425 of 1,600 words.

## Considered Options

- **Keep the check as it was.** This keeps the measure exactly as accepted,
  but leaves one word of room and makes six queued tickets cut words
  elsewhere, all paid from one route's accidental margin. Rejected.
- **Re-measure against `ce43225` with a growth budget.** This gives room,
  but the "smaller than V1" claim would only be reported, not enforced.
  Rejected.
- **Lower the target to 5%.** This gives 343 words of room on the
  narrowest route, but keeps the uneven router counting and only defers
  the same failure. Rejected.
- **Cap values.** At 1,541 words, V1's router size, the router could never
  grow past V1's, but there would be only 116 words of room. At 1,800
  words there would be room for the whole queue, but nothing would push
  back. The maintainer chose 1,600, which leaves 175 words.

## Consequences

- A router addition is paid from the router's own budget, which the check
  names: a ticket that would pass 1,600 words trims the router in the same
  change or brings the cap back to the maintainer.
- The cap may let the router grow past V1's 1,541 words. That is accepted.
  The V2 spec's soft budgets still apply as report-only targets: above
  1,500 words the router needs the decomposition or recorded justification
  the spec's Compression Policy asks for.
- Route margins now track specialist skill text alone, so they show what
  compression in the specialist skills achieves, independent of catalog growth.
- Raising the cap or changing the target is a new decision that supersedes
  this ADR.
