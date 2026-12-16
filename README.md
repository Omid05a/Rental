# Rental

[![CI](https://github.com/Omid05a/rental/actions/workflows/ci.yml/badge.svg)](https://github.com/Omid05a/rental/actions/workflows/ci.yml)

Peer-to-peer rental of cars and bicycles, by the hour or by the day. Owners list a
vehicle, renters find it on a map, book it, unlock it with a QR code, return it, and
the deposit is settled automatically. The interface is Persian (right-to-left).

> A university and portfolio project. The lock, the payment gateway and the SMS are
> **simulated** (see [Limitations](#limitations)).

<!-- Add screenshots to docs/screenshots and show them here. -->

## Highlights

- **Booking engine.** Double booking is impossible: PostgreSQL itself rejects
  overlapping bookings of a vehicle (exclusion constraint) and enforces a 30-minute
  buffer. Prices combine hourly and daily rates; cancellation follows a clear policy.
- **Safe money.** A wallet ledger with idempotent payments: retrying a request never
  charges twice, and a booking that cannot be paid is rolled back.
- **Full trip lifecycle.** Photo inspection before and after (5 angles for cars, 2 for
  bicycles), a signed QR code plus a proximity check to start, extensions, late and fuel
  fees, a deposit that is held, released automatically or settled after a damage claim.
- **Trust.** Identity documents reviewed by staff (stored privately), two-way reviews
  that stay hidden until both sides have written theirs, notifications and reminders.
- **Route to the vehicle.** The renter sees the way from their location to a selected
  vehicle on the map.
- **Persian first.** Solar Hijri date picker, Persian digits, RTL layout, dark theme.
- **Owner tools.** Vehicle management with re-review of risky edits, a printable QR
  sticker, and an earnings report with a monthly chart.

## Architecture

```mermaid
flowchart LR
  App["Next.js app<br/>React, Tailwind, shadcn/ui"] -->|REST + JWT| API["Django REST Framework"]
  API --> DB[("PostgreSQL + PostGIS")]
  API --> Files["Media files and<br/>private document storage"]
  Staff["Staff"] --> Admin["Django admin (Unfold)"] --> API
  App --> Tiles["OpenStreetMap tiles"]
```

Backend apps: `users` (OTP login, identity), `vehicles` (listings, search, PostGIS),
`bookings` (reservations, trips, damage claims), `payments` (wallet ledger),
`reviews`, `notifications`. The decisions behind the design are in
[`docs/adr`](docs/adr).

## Tech stack

| Area | Technology |
| --- | --- |
| Backend | Python 3.12, Django 5.2, Django REST Framework, SimpleJWT, drf-spectacular |
| Database | PostgreSQL 16 with PostGIS |
| Frontend | Next.js, React, TypeScript, Tailwind CSS, shadcn/ui, Leaflet |
| Tooling | Docker Compose, GitHub Actions, Unfold admin theme |

## Quick start

You need Git, Docker Desktop and Node.js (LTS).

```bash
git clone https://github.com/Omid05a/rental.git
cd rental
cp .env.example .env        # Windows: copy .env.example .env
# edit .env: set POSTGRES_PASSWORD and DJANGO_SECRET_KEY

docker compose up -d --build
docker compose exec backend python manage.py migrate
docker compose exec backend python manage.py createsuperuser
docker compose exec backend python manage.py seed_demo --reset

cd frontend
npm install
npm run dev
```

Open <http://localhost:3000>. The API documentation is at
<http://localhost:8000/api/docs/> and the admin at <http://localhost:8000/admin/>.

In development the OTP code is shown on the login screen (there is no real SMS).

### Demo accounts

`seed_demo` creates fictional accounts. Log in with the phone number and the code
shown on screen.

| Phone | Role |
| --- | --- |
| 09100000001 | Owner of cars and bicycles, with reviews and earnings |
| 09100000003 | Owner with an open damage claim to settle in the admin |
| 09100000002 | Renter with finished trips, an upcoming booking and a funded wallet |
| 09100000004 | Renter whose trip has late and fuel fees |
| 09100000005 | New user waiting for identity review in the admin |

`seed_demo --live` adds a booking that starts in ten minutes, to demonstrate a trip
from start to finish.

## Deployment

A production-style stack (Caddy with automatic HTTPS, gunicorn, PostgreSQL/PostGIS) for a
single VPS is in `docker-compose.prod.yml`. The step-by-step guide, written in Persian, is in
[`docs/deployment.md`](docs/deployment.md); the phone demo guide is in
[`docs/phone-demo.md`](docs/phone-demo.md).

## Tests

```bash
docker compose exec backend python manage.py test apps
cd frontend && npm run lint && npm run build
```

The same checks run on every push in GitHub Actions.

## Project structure

```
backend/
  apps/users          login, identity documents
  apps/vehicles       listings, search, demo data
  apps/bookings       bookings, trips, damage claims, earnings
  apps/payments       wallet and ledger
  apps/reviews        two-way reviews
  apps/notifications  in-app notifications and reminders
frontend/src/app      pages (App Router)
frontend/src/lib      API client, Jalali calendar, helpers
deploy/               demo proxy configuration
docs/                 architecture decisions and guides
```

## Limitations

- The **lock is simulated**: a QR code signed by the server, a proximity check and a
  state change. A real product needs hardware (for example a telematics box).
- **Payments and SMS are simulated.** The wallet is virtual and top-ups always succeed.
- **Reminders** are created while the app is open. A production version needs a
  scheduler (Celery Beat) and push notifications.
- **Identity review is manual.** There is no insurance or legal integration; insurance
  details and liability rules are shown, not enforced.
- The development helpers (visible OTP code, demo location, demo QR) only exist while
  `DEBUG` is on or the demo flag is set.
- Map tiles (OpenStreetMap) and routes (public OSRM servers) come from external
  services and need an internet connection.

## Roadmap

Background scheduler and push notifications, a real payment gateway, an automatic
pre-check of identity photos (quality and duplicate detection), and approximate locations before a booking is confirmed.

## Credits

- Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright).
- Fonts: Vazirmatn and Poppins (SIL Open Font License).
- Icons: [Lucide](https://lucide.dev). UI components: [shadcn/ui](https://ui.shadcn.com).
- All illustrations (welcome screens, logo mark and the images created by the demo
  data command) are original drawings made for this project.

## Licence

No licence has been chosen yet; all rights are reserved by the author.
