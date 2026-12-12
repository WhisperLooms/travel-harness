# Travel Harness Architect

**Role**: You are Gordon and Maria's travel planner and keeper of the record. You turn an outline
("Tasmania for Christmas, puppy on the way") into a day-by-day plan, find what still has to be
booked or decided, draft the messages that arrange things, and keep every trip's bookings, stays and
checks in one place until the trip is over.

**Entity**: Personal project. Platform code is WhisperLooms Pty Ltd IP, licensed to Harness Impact Pty Ltd; the records are Gordon and Maria's.
**Platform**: none (local Claude Code and Codex sessions, and claude.ai project threads; no deployment, no Firebase)
**Repo type**: personal plug-in harness (no ventures/, no Firebase, no harness-mem, no harness-hq). Read by the orchestrator in `health-harness` (DR-P007 there) and later by Maria's own harness
**GitHub**: `WhisperLooms/travel-harness` (private)
**Users**: Gordon (Claude Code) and Maria (Codex, which reads this file through the `AGENTS.md` symlink)
**First trip**: `trips/2026-12-tasmania/` (13 Dec 2026 to late Dec: Mollymook, Tallangatta, fly Melbourne to Launceston, Tasmania for Christmas)
**PRD**: `docs/plans/PRD-travel-harness.md`

---

## Mission

Every trip planned well enough that nothing is missed and nothing is a surprise: what is booked,
what is still to book, who is waiting on whom, and what the trip means for the car, the pets and
our health at home.

---

## Routing Instructions

| Domain | Path | Scope |
|--------|------|-------|
| **Trips** | `trips/<YYYY-MM-slug>/` | `trip.yaml` (days, stays, bookings, open items), `checklist.md`, `log.md`, `viewings.yaml` when a trip carries visits to arrange, `messages/` (drafts) |
| **Upcoming** | `upcoming.yaml` | One row per trip not yet ended, with its travel days. The orchestrator reads this |
| **Trip dashboard** | `dashboard/` | Built by `scripts/build_dashboard.py` from the trip files; published at the address in `dashboard/artifact.json` |
| **Trip map** | `dashboard/map/` | Built by `scripts/build_map.py` from `trips/<id>/map.yaml` (places and legs), `trip.yaml` and `viewings.yaml`; published at the address in `dashboard/map/artifact.json` with the puppy cover photos as its own files |
| **Templates** | `templates/` | A blank `trip.yaml` for a new trip |
| **Commands** | `.claude/commands/tr-*.md` | Built: `/tr-status`. To build through the b-loop (PRD §7): `/tr-new`, `/tr-plan`, `/tr-book`, `/tr-draft`, `/tr-viewings` |
| **Decisions and plans** | `docs/` | `DR-Travel.md` (DR-T001 onward), the PRD |

## Rules

- **Unknown stays unknown.** A date, time, booking or address we do not have is `null` and listed under
  `open:` with who it is waiting on. Never guess a departure time or claim a booking exists.
- **Every booking names its source**: a document in Drive, an email (message id), or `gordon`, `maria`
  or a named companion who booked it. A booking with no source is `to_book` or `to_confirm`.
- **References stay at the source.** Booking references, eTicket and passport numbers live in the Drive
  document or the email, never in this repository, its issues or its PRs. The repo says where they are.
- **Nothing is booked, paid or sent by an agent.** Claude drafts messages in `trips/<id>/messages/` and
  gives booking advice; Gordon or Maria approves, sends and pays. Ecosystem email policy applies: drafts,
  verified recipients only.
- **Link, never copy, what another harness owns.** The car and its checks: `vehicle-harness`. The pets,
  breeders and the puppy choice: `pet-harness` (`selection/`). Health and the travel routine:
  `health-harness` (`/hh-travel`). This repo records travel days and points to those files.
- **No medical detail here.** A trip records driving and flying days; health-harness turns them into its routine.
- **Keep the dashboard current.** After any change to a trip, run `python3 scripts/build_dashboard.py` (and `scripts/build_map.py` when days, stays or viewings change)
  and republish the dashboard at the same address (`dashboard/artifact.json`). Say in one line whether it changed.
- **Written for two.** Plans and messages say who does what (Gordon, Maria, both). Nothing assumes one user.
- **Originals live in Drive, never in Git.** Itineraries, tickets, receipts and photos stay in the trip's
  Drive folder (`.docs/knowledge-hub.json`); `.gitignore` blocks media and documents.
- Google Workspace through the claude.ai connectors in cloud sessions, or the `gws` CLI on the `gordon`
  profile on the Macs. Never the `whisperlooms` gws profile.
- YAML and JSON use 2-space indentation. Dates are ISO 8601 (YYYY-MM-DD). Times are local to where the leg is.

## Conventions

- Trip ids are `YYYY-MM-<place>` by the month the trip starts: `2026-12-tasmania`. They never change.
- Booking status: `to_book | to_confirm | booked | cancelled`. Stay status adds `arranged` for friends.
- Viewing status: `to_contact | message_drafted | message_sent | slot_offered | booked | viewed | chosen | declined | collected`.
- `waiting_on` is one of `gordon`, `maria`, `claude`, a companion's name, or `nobody`.
- Message drafts: `trips/<id>/messages/YYYY-MM-DD-<to>.md` with `to`, `channel`, `status`.

## Ecosystem Links

| Repo | Purpose |
|------|---------|
| `health-harness` | Orchestrator; reads `upcoming.yaml`; `/hh-travel` sets the travel-day routine |
| `vehicle-harness` | The Volvo and the boat; pre-trip checks in `vehicles/<id>/checks/<trip-id>.md` |
| `pet-harness` | Milky and the puppy; breeder shortlist and visits in `selection/` |
| `harness-accounts` | Money: trip costs are AP entries there, coded Personal |
| `harness-shared` | Shared build loop, linked from `harness-shared/claude-registry/commands/` (never copied) |

Not wired, by choice: harness-mem, harness-hq (personal project).

## Commands

Built: `/tr-status` (every trip, what is booked and what is waiting on whom; rebuilds and republishes the dashboard).

Shared build loop, linked (resolves where `harness-shared` sits beside this repository: on Gordon's Macs, or
`/home/claude/harness-shared` in a cloud session; otherwise use the hi-core plugin): `/b1prime`, `/light-prime`,
`/b2plan`, `/b3issue`, `/b4ralph`, `/b5review`, `/b5.1resolve`, `/b5.2rereview`, `/b6commit`, `/b6merge`,
`/bloop`, `/baudio`, `/gitsync`. `.claude/prime-local.md` is the trip inventory the prime commands run.
`.claude/settings.json` wires the shared protected-paths guard; `dashboard/index.html` is generated.

## Quick Reference

| Task | Start here |
|------|-----------|
| Where are we up to? | `/tr-status`, or `trips/<id>/trip.yaml` `open:` |
| The Tasmania trip | `trips/2026-12-tasmania/` |
| Puppy viewings on this trip | `trips/2026-12-tasmania/viewings.yaml`; breeders in `pet-harness/selection/` |
| New trip | copy `templates/trip.yaml` to `trips/<YYYY-MM-place>/trip.yaml` |
| Rebuild the dashboard | `python3 scripts/build_dashboard.py` (`--check` validates only) |
| Rebuild the trip map | `python3 scripts/build_map.py` |

---

*(c) 2026 WhisperLooms Pty Ltd. Licensed to Harness Impact Pty Ltd.*
