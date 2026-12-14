# ADR 0004: Identity documents live outside the public media folder

## Context
National cards, driving licences and selfies are sensitive. Django's normal media
folder is served publicly in development.

## Decision
Documents are saved in `PRIVATE_MEDIA_ROOT`, which no URL serves. Staff view them
through a single login-protected view (`/admin/documents/<id>/file/`) that sends
`Cache-Control: no-store`. The folder is excluded from Git. Users cannot change
documents while a review is pending or after approval.

## Consequences
- A leaked file URL is useless to an outsider; tests cover anonymous and non-staff access.
- Reviewing means opening images in the admin, which is slow for staff. A planned
  pre-check step (image quality and duplicate detection) will reduce that work
  without making identity decisions automatically.
- Production needs encrypted storage and a retention policy (documents deleted
  after a decision) before real users are onboarded.
