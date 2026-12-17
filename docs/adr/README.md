# Architectural Decision Records

ADRs record accepted architecture or product-boundary decisions for GOATED AI Skills when future contributors would reasonably need the rationale.

Do not add ADRs until the relevant implementation decision is being made or accepted.

## Index

| ADR | Status | Decision |
| --- | --- | --- |
| [0001: V1 Runtime Bootstrap And Adapter Automation](0001-v1-runtime-bootstrap-and-adapter-automation.md) | Accepted on 2026-05-21 | V1 allows narrow compatibility notes for real caveats only; runtime bootstrap, hooks, manifests, installers, automatic loading, and adapter automation require future scoped work. |
| [0002: V2 Integrated Stack Foundation](0002-v2-integrated-stack-foundation.md) | Accepted on 2026-07-25; supersedes part of ADR 0001 | V2 recommends an integrated shared policy and registry while retaining compact standalone skill fallbacks; ADR 0001's runtime-automation exclusions remain in force. |
| [0003: Opt-In Framework Enforcement Adapters](0003-opt-in-framework-enforcement-adapters.md) | Accepted on 2026-11-15; supersedes the hook exclusions in ADRs 0001 and 0002 | GOATED may ship opt-in, framework-specific enforcement adapters that enforce portable skill contracts, never define them, allow no free bypass, and fail open visibly; all other runtime-automation exclusions remain. |
| [0004: A Portable Enforcement Core Behind One Event Model](0004-portable-enforcement-core.md) | Accepted on 2026-11-18 | One shared enforcement core with thin per-harness adapters, a versioned harness-neutral event model as the only seam, a Python import and a JSON command that give the same decision, and conformance scenarios that name no harness. |
| [0005: GOATED Builds A Local Software Factory](0005-local-software-factory.md) | Accepted on 2026-11-30; supersedes the executable-orchestration and installer exclusions in ADRs 0001 to 0003, for the opt-in factory layer and installed-copy sync only | GOATED builds a local software factory in this repo as an opt-in layer, harness-neutral with one first host, starting after Tickets 128 to 149 so the brakes land first; remote runs, remote trackers and daemons come later or stay excluded. |
| [0006: Deterministic, Hybrid And Judgment Skills](0006-deterministic-hybrid-and-judgment-skills.md) | Accepted on 2026-11-30 | Skill steps are script or judgment steps; the registry records each skill's kind and scripts, the validator checks them, golden tests pin script output, writing scripts dry-run by default, and enforcement starts advisory. |
| [0007: Model-Tiered Autonomy](0007-model-tiered-autonomy.md) | Accepted on 2026-12-17; supersedes the router's and the V2 spec's rule keeping model data out of the work envelope, for recording the trust tier and its basis only | A session's model sets a ceiling on consent: three trust tiers pick a default approval mode, including a new `autonomous` mode, from a user-level config that projects may only tighten; only an exact harness-stated model name reaches `trusted`; hard limits and harness rules hold at every tier. |
| [0008: The Router Is Measured Apart, With A Word Cap](0008-router-measured-apart-with-a-word-cap.md) | Accepted on 2026-12-17 | The V1/V2 route comparison leaves the router out of both sides of every route and holds the router file to its own enforced 1,600-word cap; the 10% route target and the four routes stay. |
