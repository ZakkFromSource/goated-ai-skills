# Agent-Neutral Skills Delivery Order

Source: the maintainer's request of 2026-12-22 to make every skill, and what
it writes into a project, work with any agent. All skills were searched for
agent names, folders, tools and shells, and the places found were read.
Blockers are written as ticket paths.

1. `tickets/175-project-skills-go-where-every-agent-looks.md`
   - Status: Completed, merged and archived on 2026-12-22.
   - Blocked by: None
   - Overlaps: the registry with any ticket that adds a reference.
   - Enables: Ticket 178.
2. `tickets/176-inventories-know-every-agents-files.md`
   - Status: Completed, merged and archived on 2026-12-22.
   - Blocked by: `tickets/163-more-command-sources.md`, `tickets/164-wider-source-inventory.md`
   - Overlaps: none once 163 and 164 merge.
   - Enables: final delivery.
3. `tickets/177-commit-commands-fit-the-users-shell.md`
   - Status: Completed, merged and archived on 2026-12-22.
   - Blocked by: None
   - Overlaps: none.
   - Enables: final delivery.
4. `tickets/178-install-notes-for-every-common-agent.md`
   - Status: Completed, merged and archived on 2026-12-22.
   - Blocked by: `tickets/173-descriptions-use-the-words-people-use.md`, `tickets/175-project-skills-go-where-every-agent-looks.md`
   - Overlaps: none once 173 merges.
   - Enables: final delivery.

## Waves

- Wave 29: 175, 176 and 177, after Wave 28 merges.
- Then 178.

## Ready Frontier

- None. Every ticket here is completed and archived.

## Coverage

- Skills written into a project land in one agent's folder → 175
- Scripts that read agent folders as project code, or miss agents'
  instruction files → 176
- Commands written for one shell → 177
- Install and routing docs that name some agents only → 178
