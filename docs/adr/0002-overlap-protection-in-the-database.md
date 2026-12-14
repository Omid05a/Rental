# ADR 0002: Prevent double booking in PostgreSQL

## Context
Two renters can try to book the same vehicle at the same moment. Checking for a
free slot in application code is not enough: both requests can pass the check
before either one is saved.

## Decision
`Booking` has a PostgreSQL exclusion constraint on the time range
`[start_at, blocked_until)` per vehicle (using `btree_gist`). `blocked_until` is
`end_at` plus a 30-minute buffer, so the buffer is enforced by the database too.
The constraint only applies to bookings that block the vehicle (confirmed or
active). The booking service also locks the vehicle row and checks availability
first, to return a friendly error before the constraint is ever hit.

## Consequences
- Overlaps are impossible even with concurrent requests or future code paths.
- Cancelled and completed bookings do not block, so slots are reusable.
- Tests assert the rule at both levels: the API response and the raw database error.
- The extension `btree_gist` must exist (a migration creates it).
