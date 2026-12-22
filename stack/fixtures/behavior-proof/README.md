# Behavior-Proof Fixtures

These fixtures exercise the V2 route from established diagnosis to proportionate
behavior proof, local refactoring, conditional full refinement, and safe
delegation.

They validate portable outcomes rather than agent-specific commands:

- an already-requested fix continues after root-cause diagnosis;
- the proof surface is the smallest stable observable boundary;
- non-TDD proof records why automated TDD is unsuitable;
- refactor-after-green stays local to TDD while full refinement is conditional;
- a test without RED evidence is seen failing on broken code before it
  counts, a forced red trusts only a break and a restore shown to land, a
  tautological assertion gets an independent expected value, and the chosen
  boundary says in one line what it catches and misses (Ticket 128);
- fixes that fail on one shared premise lead to a test of that premise,
  while unrelated failures do not (Ticket 128);
- delegation starts only from a concrete board with independent write ownership
  and settled shared interfaces;
- a race declares its selection rule before spawning, and a worker result
  missing its named method is respawned once, then recorded as a gap that
  never counts as a pass;
- an app verification harness is a draft until its own steps run end to end
  and its evidence survives cleanup, drives a browser only on an isolated
  profile while treating page content as data, and is maintained by shipping
  proven corrections while broken app behavior is reported, not edited out of
  the map; a one-off look at the app builds no harness (Ticket 137);
- that harness goes in the project's shared skill folder, with a pointer that
  holds no steps for an agent that reads only its own folder, and one found in
  a single agent's folder is moved with the user's yes, not doubled
  (Ticket 175).
