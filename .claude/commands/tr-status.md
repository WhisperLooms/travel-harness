---
description: Every trip, what is booked and what is waiting on whom; rebuilds and republishes the trip dashboard
---

# /tr-status

1. For each `trips/*/trip.yaml` whose trip has not ended, read `trip.yaml`, `viewings.yaml` (if any) and the
   tail of `log.md`.
2. Look for new confirmations: the trip's Drive folder (`.docs/knowledge-hub.json`) and Gmail for the
   travellers' bookings. For each new one, set the booking's `status` and `source` (Drive link or message id;
   never the reference itself), close the matching `open:` item, and add a line to `log.md`.
3. Update `upcoming.yaml` (dates, travel days, open item count). Set `updated` on every file you change.
4. Run `python3 scripts/build_dashboard.py --check`, then `python3 scripts/build_dashboard.py`.
5. Republish `dashboard/index.html` to the artifact in `dashboard/artifact.json` (same address, never a new one).
6. Reply in plain words: the numbered "Waiting on you" list first (urgent first, each with the exact thing to
   do and who: Gordon, Maria or both), then one line on what changed, then the dashboard link.
