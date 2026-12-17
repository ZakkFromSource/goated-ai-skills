# Alpha Delivery Order

Source spec: `docs/specs/alpha.md`

1. `tickets/archive/001-done.md`
   - Status: Completed and archived.
   - Blocked by: None
2. `tickets/002-open.md`
   - Blocked by: `tickets/001-done.md`
   - Enables: Ticket 003.
3. `tickets/003-next.md`
   - Blocked by: `tickets/002-open.md`,
     `tickets/004-other.md`
   - Enables: final delivery.

## Ready Frontier

- `tickets/002-open.md`

## Coverage

- AC1 → `tickets/003-next.md`
