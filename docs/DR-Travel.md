# Decision Records - Travel

## Index

| ID | Title | Date | Status |
|----|-------|------|--------|
| DR-T001 | A travel plug-in harness, read by the health-harness orchestrator | 2026-12-02 | Accepted |
| DR-T002 | One folder per trip; trip.yaml is the record, the dashboard is built from it | 2026-12-12 | Proposed |
| DR-T003 | Visits on a trip live here; who and what is chosen lives in the owning harness | 2026-12-12 | Proposed |
| DR-T004 | Booking references stay at their source | 2026-12-12 | Proposed |
| DR-T005 | Built for Gordon and Maria from day one | 2026-12-12 | Proposed |

---

## DR-T001 - A travel plug-in harness, read by the health-harness orchestrator

- **Date**: 2026-12-02
- **Status**: Accepted (Gordon, 2026-12-02, Life Dashboard plan; repository created by Gordon 2026-12-12)
- **Context**: Trips affect health (driving and flying days, training on the road), the car and the pets.
- **Decision**: One private repository for trips. `upcoming.yaml` is what the orchestrator in `health-harness` reads (DR-P007 there). Medical detail stays in health-harness; this repo records only travel days.
- **Consequences**: One place for each trip. Bookings arrive by email and need recording until a scheduled run reads them.

## DR-T002 - One folder per trip; trip.yaml is the record

- **Date**: 2026-12-12
- **Status**: Proposed
- **Context**: The policy-harness lesson: work scattered across artifacts and threads gets lost. Gordon wants deliverables made inside the harness and tracked on a dashboard.
- **Decision**: `trips/<YYYY-MM-place>/trip.yaml` holds days, stays, bookings and open items, each open item naming who it waits on. `scripts/build_dashboard.py` turns every trip into one dashboard page, republished at a fixed address. CI checks that the files are valid and that the committed dashboard matches a fresh build.
- **Consequences**: Plain files both Claude and Codex can read and edit; one dashboard link that never changes. The dashboard is a snapshot, current only when rebuilt (`/tr-status`).

## DR-T003 - Visits on a trip live here; the choice lives in the owning harness

- **Date**: 2026-12-12
- **Status**: Proposed
- **Context**: The Tasmania trip includes viewing puppies on the way down and collecting one on the way back. pet-harness already keeps the breeder shortlist, the registration checks and visit notes (`selection/`).
- **Decision**: travel-harness keeps the logistics: which breeder (by pet-harness id), the time slot, the detour, the message drafts that arrange the visit and the pickup. pet-harness keeps who the breeder is, the checks, the visit notes and the decision. Neither copies the other.
- **Consequences**: No double entry and no conflicting records. A viewing needs both repos open; the trip dashboard shows the pet-harness status by id.

## DR-T004 - Booking references stay at their source

- **Date**: 2026-12-12
- **Status**: Proposed
- **Decision**: Booking references, eTicket numbers, passport numbers and door codes stay in the Drive document or the email. trip.yaml records what is booked, by whom, and where the proof is. None of it appears in GitHub issues or PRs.
- **Consequences**: A leaked repository or a shared dashboard exposes no reference that can change a booking. One extra click to find a reference.

## DR-T005 - Built for Gordon and Maria from day one

- **Date**: 2026-12-12
- **Status**: Proposed
- **Context**: Gordon plans a harness for Maria, run through Codex, that orchestrates her travel and pet harnesses.
- **Decision**: `AGENTS.md` is a symlink to `CLAUDE.md`; no rule depends on Claude-only features; every open item and message says who it waits on (`gordon`, `maria`, or both); commands are plain markdown either agent can follow.
- **Consequences**: Maria can use the repository without a rewrite once she has access (a GitHub account added to the repo, or through Gordon's Mac).

---

## DR-T006: A separate trip map, drawn from the trip files

- **Date**: 2026-12-12
- **Status**: Accepted (Gordon asked for it in the project thread)
- **Decision**: Each trip can have a map page, built by `scripts/build_map.py` from `map.yaml` (places with approximate town-centre coordinates, legs in travel order, and which stay and viewing sits where) plus `trip.yaml` and `viewings.yaml`. The coastline is Natural Earth 1:50m land (public domain), cut to the trip's area and kept in `dashboard/map/coast.json`. Puppy pins show the cover photo named in `photo_shows` on hover or tap.
- **Why drawn, not map tiles**: the artifact page cannot load images from other hosts, so street-map tiles would not show. A drawn coastline loads everywhere and keeps the page small.
- **Consequences**: coordinates are for drawing only; addresses never go in `map.yaml`. A new place on a trip needs a row in `map.yaml` before the map builds.

---

*(c) 2026 WhisperLooms Pty Ltd. Licensed to Harness Impact Pty Ltd.*
