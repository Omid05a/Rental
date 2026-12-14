# ADR 0001: Modular monolith instead of microservices

## Context
Rental is built by one developer in a few weeks. It needs transactions that span
several domains (a booking charges a wallet, creates notifications and may later
settle a deposit). Operating many services would cost more time than the product
needs.

## Decision
One Django project with independent apps (`users`, `vehicles`, `bookings`,
`payments`, `reviews`, `notifications`). Apps talk through plain Python calls and
Django signals. Money is only changed through `payments.services.apply_transaction`.

## Consequences
- A single database transaction can cover a whole booking, so failures roll back cleanly.
- Deployment is one backend and one frontend.
- Boundaries between apps stay clean enough to split a module into its own service
  later (for example payments or notifications) if scale ever requires it.
- Scaling is vertical first; this is acceptable for the expected load.
