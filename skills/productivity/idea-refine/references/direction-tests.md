# Direction Tests

Use these in Workflow steps 4 and 5 when two directions look close, or when a
test needs sharper questions. Not every question fits every idea; pick the
ones that would change the choice.

## User Value

The test that matters most. A painkiller solves a frequent problem people
already feel and work around; a vitamin makes something slightly nicer and
rarely changes behavior.

Ask:

- Who, specifically, has this problem now? Can the user name a few people?
- What do they do today instead? That workaround is the real competitor.
- How often does the problem come up, and what would make them switch?
- Are people asking for this, or do we only think they should want it?

Red flags: "everyone could use this"; "like X but better" with no reason
people would switch; a real problem that comes up too rarely to matter.

## Feasibility

Ask:

- What is the hardest part, and is it a known problem or a new one?
- What does it depend on that nobody involved controls, such as another
  service, data source, or approval?
- What is the smallest team and time that could put a first version in front
  of people?
- Are there legal, regulatory, or compliance steps on the critical path?

Red flags: a hard research problem must be solved first; several dependencies
must all work at once; the smallest version still takes months.

## Difference

Ask what this does that the current workaround does not, and whether people
would care about that difference or only the builders would.

Kinds of difference, from strongest to weakest: a new capability; a large
improvement on one dimension that changes behavior; an existing capability
for people who were left out; a situation where current options fail; a much
simpler experience; a lower price. Lower price alone is easy to copy.

## Choosing Between Directions

Place each direction on value and feasibility:

| | Feasible | Hard |
| --- | --- | --- |
| High value | Do first | Worth the risk if the value holds |
| Low value | Only if nearly free | Drop |

Use difference to break a tie within one cell.

## Grading Assumptions

Sort each direction's assumptions so the check effort goes where it counts:

- **Must be true:** if wrong, the direction dies. Check these before building;
  each one carries a kill condition.
- **Should be true:** if wrong, the approach changes but the direction lives.
- **Might be true:** about later features. Leave these until the core holds.

## Smallest First Version

The first version does one job well and tests the riskiest must-be-true
assumption. Scope it by time ("what can we try in two weeks?") rather than by a
feature list, and put what it leaves out in the brief's Not Doing list.
