# PRD: travel-harness

**Status**: Draft for Gordon's review · **Date**: 2026-12-12 · **Owner**: Gordon Ewart
**Pipeline**: `/a1prd` → `/a2scaffold` (this repository) → no `/a3init` (no hosting; personal shape)

## 1. Executive Summary

travel-harness is Gordon and Maria's travel planner and record. A trip starts as an outline in a
message ("Mollymook, then a puppy hunt, then Tasmania for Christmas") and becomes one folder: a
day-by-day plan, every stay and booking with who booked it and where the proof is, what is still to
book or decide and who it waits on, checklists, and drafts of the messages that arrange things.

It is a plug-in to the personal orchestrator in `health-harness`, which reads `upcoming.yaml` to plan
training and health routines around driving and flying days. It links to `vehicle-harness` for the
car and `pet-harness` for the pets and the puppy search, and never copies their records.

**MVP goal**: the Tasmania trip (13 to about 28 December 2026) is planned and tracked end to end in
this repository, with nothing missed: airport parking booked, puppy viewings arranged on the way down
and the pickup on the way back, and a dashboard Gordon and Maria can both read on a phone.

## 2. Mission

Every trip planned well enough that nothing is missed and nothing is a surprise.

Principles:
1. **One folder per trip** is the record; the dashboard is built from it (DR-T002).
2. **Unknown stays unknown**: no guessed times or bookings; every gap is an open item naming who it waits on.
3. **Draft, never send or pay**: Gordon or Maria sends every message and makes every booking.
4. **Link, never copy**: car, pets and health stay in their own harnesses (DR-T003).
5. **Built for two** from day one (DR-T005).

## 3. Target Users

| User | Tool | Comfort | Needs |
|---|---|---|---|
| Gordon | Claude Code (Mac), claude.ai project threads | Not an engineer; plain explanations | Plan from an outline; know what to book next; drafts to send |
| Maria | Codex (reads `AGENTS.md`) | Not an engineer | The same view of each trip; later run from her own harness |
| Companions (Ian and Hilary, others) | None | n/a | Never users; their bookings are recorded with them as `booked_by` |

First user and use: Gordon, the Tasmania trip, from 12 December 2026.

## 4. MVP Scope

**In scope**
- [x] `trips/<id>/trip.yaml`: days, stays, bookings, open items; `checklist.md`; `log.md`
- [x] `viewings.yaml`: visits to arrange on a trip, by pet-harness breeder id
- [x] `messages/`: drafts for Gordon or Maria to send
- [x] `upcoming.yaml` for the orchestrator, with travel days
- [x] Trip dashboard built by `scripts/build_dashboard.py`, checked in CI, published at a fixed address
- [x] `/tr-status`
- [ ] `/tr-viewings`: from the puppy list, group breeders by the route and day, draft first-contact messages, track replies (Phase 1)
- [ ] `/tr-new`, `/tr-plan`, `/tr-book`, `/tr-draft` (Phase 2)

**Out of scope for the MVP**
- [ ] Booking or paying anything (never, by rule)
- [ ] Reading `accounts@ventureharness.com` automatically (Airbnb forwards there; the claude.ai Gmail connector does not read it)
- [ ] Price tracking, loyalty points, expense totals (money belongs in harness-accounts)
- [ ] A hosted web app or login

## 5. User Stories

1. As Gordon, I want to paste a trip outline and get a day-by-day plan with drive times, so that I see the shape of the trip at once. *Example*: "13 to 15 Mollymook, 15 to 18 Tallangatta, fly Melbourne 18th" becomes 15 dated rows with legs and hours.
2. As Gordon, I want every gap listed with who it waits on, so that nothing is forgotten. *Example*: "Book Melbourne Airport parking, 18 Dec 18:00 to 26 Dec 13:30" at the top, marked urgent.
3. As Gordon, I want an itinerary someone else sent me read into the trip, so that I don't retype it. *Example*: Ian's PDF fills the flights, stays and rental car with `booked_by: ian`.
4. As Gordon, I want puppy viewings fitted to the route and messages drafted, so that we view on the way down and collect on the way back. *Example*: three breeders near Albury on 16 and 17 Dec, each with a first-contact draft.
5. As Maria, I want to open the same trip from Codex and see what is mine to do, so that we share the work.
6. As the health orchestrator, I want the travel days with modes and hours, so that the morning plan adapts. *Example*: 15 Dec, drive, 6 h: movement breaks every 2 hours.
7. As Gordon, I want one dashboard link on my phone during the trip, so that I can check the next leg and booking.

## 6. Core Architecture & Patterns

Files in git, built into one page. No database, no server.

```
travel-harness/
  CLAUDE.md  AGENTS.md -> CLAUDE.md  README.md
  upcoming.yaml                     read by health-harness (and later Maria's harness)
  trips/2026-12-tasmania/
    trip.yaml  checklist.md  log.md  viewings.yaml  messages/
  templates/trip.yaml
  scripts/build_dashboard.py  ->  dashboard/index.html  (artifact address in dashboard/artifact.json)
  docs/DR-Travel.md  docs/plans/PRD-travel-harness.md
  .claude/commands/ (tr-status + linked shared b-loop)  .claude/prime-local.md  .claude/settings.json
  .docs/knowledge-hub.json          Drive root and trip folders
  .github/workflows/ci.yml
```

Patterns taken from `policy-harness` (generated dashboard, protected-paths guard, CI parity check) and
`vehicle-harness` (`due.yaml`-style summary for the orchestrator, "unknown stays unknown").

## 7. Tools/Features

| Command | Purpose | Status |
|---|---|---|
| `/tr-status` | Read confirmations, update trips and `upcoming.yaml`, rebuild and republish, list what waits on whom | Built |
| `/tr-viewings <trip>` | Read the puppy list (Drive), match ids in pet-harness `selection/breeders.yaml`, place each on the route by day and detour, draft contact messages, record replies and slots | Phase 1 |
| `/tr-new <outline>` | Create a trip folder from an outline: days, legs with distance and hours, stays, open items | Phase 2 |
| `/tr-plan <trip>` | Fill gaps: drive times, overnight stops, what needs booking and by when | Phase 2 |
| `/tr-book <trip> <booking>` | Compare options and recommend one, with the exact details to book; records it when Gordon confirms | Phase 2 |
| `/tr-draft <trip> <to>` | Draft a message (email, SMS, marketplace) for Gordon or Maria to send | Phase 2 |

Puppy workflow (DR-T003): the list arrives in the trip folder → `/tr-viewings` matches each to its
pet-harness id (adding new ones there through `/puppy-shortlist`) → slots planned around Tallangatta
15 to 18 Dec → first-contact drafts in `messages/` → Gordon sends → replies recorded → visit notes and the
choice in pet-harness (`/puppy-visit`) → pickup arranged for 26 Dec on → `collected`.

## 8. Technology Stack

| Layer | Choice | Why |
|---|---|---|
| Records | YAML and Markdown in git | Both Claude and Codex read and edit them; history for free |
| Dashboard | Python 3.12 + PyYAML, static HTML | Same as policy-harness; nothing to host |
| Publishing | claude.ai Artifact at a fixed address | Readable on a phone; private until shared |
| Mail and Drive | claude.ai connectors in the cloud; `gws` (`gordon` profile) on the Macs | Ecosystem standard |
| CI | GitHub Actions: YAML parses, `--check`, dashboard parity, no media | Catches a broken file before it lands |

## 9. Security & Configuration

- Private repository. No secrets; no `.env` needed yet.
- Booking references, eTicket and passport numbers, door codes stay at the source (DR-T004).
- No addresses or references in GitHub issues or PRs.
- Dashboard artifact is private to Gordon until he shares it (for example with Maria).
- Personal data of companions is limited to names and their role in the trip.

## 10. API Specification

None. The interface to other harnesses is `upcoming.yaml`:

```yaml
trips:
  - id: 2026-12-tasmania
    start: 2026-12-13
    end: null
    travel_days: [{ date: 2026-12-15, modes: [drive], hours: 6 }]
    pets_away: [milky]
    vehicle: volvo
    open_items: 8
```

## 11. Success Criteria

- [ ] Tasmania trip: every booking `booked` or deliberately dropped before the day it is needed
- [ ] Airport parking booked by 13 Dec
- [ ] Puppy viewings arranged for 15 to 18 Dec within a day of the list arriving
- [ ] Gordon and Maria both use the dashboard during the trip
- [ ] CI green on every PR

## 12. Implementation Phases

| Phase | Goal | Deliverables | Validation | When |
|---|---|---|---|---|
| 0 Scaffold | Repo and first trip | This PR: layout, rules, DRs, Tasmania trip, dashboard, `/tr-status`, CI | Gordon reviews and merges | 12 Dec |
| 1 Puppy viewings | Viewings arranged on the way down | `/tr-viewings`, first drafts, pet-harness link | Viewings booked for 15 to 18 Dec | 12 to 15 Dec |
| 2 Planning commands | New trips from an outline | `/tr-new`, `/tr-plan`, `/tr-book`, `/tr-draft` via the b-loop | Next trip set up without hand-editing | January 2027 |
| 3 Maria | Maria runs it from Codex | Her GitHub access, a Codex test, her harness reads `upcoming.yaml` | Maria's Codex session passes `/tr-status` | When her harness starts |

## 13. Future Considerations

- A scheduled run that reads booking emails and updates trips.
- Shared view for companions (read-only page per trip).
- Calendar events for each leg.
- Packing lists by trip type (beach, cold, flying with one bag).

## 14. Risks & Mitigations

| Risk | Mitigation |
|---|---|
| A guessed date or time leads to a missed flight | Unknown stays unknown; itinerary read from the source; mismatches raised (the 18 vs 19 Dec flight) |
| A message sent to a breeder without approval | Drafts only; `status: draft` until Gordon or Maria sends |
| Puppy scam or poor breeder | Checks in pet-harness before any visit or payment; nothing paid by an agent |
| Dashboard out of date on the road | `/tr-status` after every change; CI parity check |
| Records drift between harnesses | Link by id, never copy (DR-T003) |

## 15. Cross-Harness Integration

| Harness | Direction | What |
|---|---|---|
| health-harness | reads `upcoming.yaml` | Travel days → `/hh-travel` routine |
| vehicle-harness | travel links to | `vehicles/volvo/checks/2026-12-tasmania.md` |
| pet-harness | travel links to | `selection/breeders.yaml` ids; Milky's minders |
| harness-accounts | travel links to | Trip costs as AP entries (Personal) |
| harness-shared | linked commands | b-loop, protected-paths guard |

No shared types needed; no hub integration (personal shape).

## 16. Appendix

- Discovery: Gordon's message of 12 Dec 2026 (project thread "Build travel harness and plan Tasmania trip").
  Answered from context: users (Gordon, Maria via Codex), first trip, Drive folders, Airbnb forwarding,
  puppy goal. Open questions asked in the thread: flight date, Milky's minders, parking, the return legs,
  Maria's access.
- Earlier draft scaffold (2 Dec): project files `harness-scaffolds/travel-harness/`, now superseded by this repository.
- Itinerary from Ian: Drive file `11JzSXo9v5SsGz6-ty6BlhXMZZT2XDj_m`.

---

*(c) 2026 WhisperLooms Pty Ltd. Licensed to Harness Impact Pty Ltd.*
