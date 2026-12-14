# ADR 0003: Idempotency keys for money and bookings

## Context
Mobile networks fail halfway. A client that retries a payment or a booking must
never be charged twice, and a booking that cannot be paid must not exist.

## Decision
- The client sends an `Idempotency-Key` header with top-ups, bookings and
  extensions, and keeps the same key while the request content is unchanged.
- Wallet ledger entries and bookings have a unique constraint on
  `(owner, idempotency_key)`. Repeating a request returns the first result.
- Every wallet change is a row in a ledger (`WalletTransaction`) and the wallet row
  is locked with `select_for_update`. A balance can never go negative (database check).
- Booking creation, charging and the deposit hold run in one transaction: if the
  wallet is short, the booking is rolled back.

## Consequences
- Safe retries and double taps.
- The ledger is the source of truth: a test checks that every wallet balance equals
  the sum of its transactions, including the demo data.
- The simulated payment gateway can later be replaced without changing this logic.
