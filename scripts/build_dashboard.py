#!/usr/bin/env python3
"""Build the trip dashboard from every trip folder (DR-T002).

For each trip that has not ended it shows: what is waiting on whom (urgent first), the route,
every day with its travel, the stays, the bookings and their status, and any visits to arrange
(viewings.yaml, by pet-harness id).

Usage: python3 scripts/build_dashboard.py            writes dashboard/index.html
       python3 scripts/build_dashboard.py --check    exits 1 if a trip's files are inconsistent
"""
from __future__ import annotations

import datetime as dt
import html
import pathlib
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
TRIP_STATUS = ["idea", "planning", "confirmed", "under_way", "done"]
BOOKING_STATUS = ["to_book", "to_confirm", "booked", "cancelled"]
STAY_STATUS = BOOKING_STATUS + ["arranged"]
VIEW_STATUS = ["to_contact", "message_drafted", "message_sent", "slot_offered", "booked", "viewed",
               "chosen", "declined", "collected"]
STATUS_LABEL = {"to_book": "To book", "to_confirm": "To confirm", "booked": "Booked", "cancelled": "Cancelled",
                "arranged": "Arranged"}
WHO = {"gordon": "Gordon", "maria": "Maria", "claude": "Claude", "nobody": "Nobody"}
MODE = {"drive": "Drive", "fly": "Fly", "ferry": "Ferry", "train": "Train"}
REQUIRED = ["id", "title", "status", "travellers", "start", "updated", "days"]


def esc(x) -> str:
    return html.escape("" if x is None else str(x))


def day_label(d) -> str:
    if not d:
        return "Date to set"
    d = d if isinstance(d, dt.date) else dt.date.fromisoformat(str(d))
    return d.strftime("%a %-d %b")


def load() -> tuple[list[dict], list[str]]:
    trips, errors = [], []
    for f in sorted(ROOT.glob("trips/*/trip.yaml")):
        t = yaml.safe_load(f.read_text()) or {}
        name = f.parent.name
        for k in REQUIRED:
            if t.get(k) in (None, ""):
                errors.append(f"{name}/trip.yaml has no {k}")
        if t.get("id") != name:
            errors.append(f"{name}/trip.yaml id {t.get('id')!r} does not match its folder")
        if t.get("status") not in TRIP_STATUS:
            errors.append(f"{name}: status {t.get('status')!r} is not one of {TRIP_STATUS}")
        for b in t.get("bookings", []) or []:
            if b.get("status") not in BOOKING_STATUS:
                errors.append(f"{name}: booking {b.get('id')} has status {b.get('status')!r}")
            if b.get("status") == "booked" and not b.get("source"):
                errors.append(f"{name}: booking {b.get('id')} is booked but names no source (CLAUDE.md Rules)")
        for s in t.get("stays", []) or []:
            if s.get("status") not in STAY_STATUS:
                errors.append(f"{name}: stay at {s.get('place')} has status {s.get('status')!r}")
        for o in t.get("open", []) or []:
            if not o.get("ask") or not o.get("waiting_on"):
                errors.append(f"{name}: open item {o.get('id')} needs ask and waiting_on")
        vf = f.parent / "viewings.yaml"
        t["_viewings"] = (yaml.safe_load(vf.read_text()) or {}) if vf.exists() else None
        for v in (t["_viewings"] or {}).get("viewings", []) or []:
            if v.get("status") not in VIEW_STATUS:
                errors.append(f"{name}: viewing {v.get('breeder')} has status {v.get('status')!r}")
        if t.get("status") != "done":
            trips.append(t)
    return trips, errors


def link(breeder) -> str:
    b = str(breeder or "")
    if b.startswith("gumtree-"):
        return f'<a href="https://www.gumtree.com.au/web/listing/dogs-puppies/{esc(b[8:])}">Gumtree ad</a>'
    return esc(b)


def route(t: dict) -> list[str]:
    stops: list[str] = []
    for d in t.get("days", []):
        for part in str(d.get("where", "")).replace(", then ", " to ").split(" to "):
            p = part.split(",")[0].strip()
            if p and (not stops or stops[-1] != p):
                stops.append(p)
    return stops


def render_trip(t: dict) -> str:
    opens = sorted(t.get("open", []) or [], key=lambda o: (not o.get("urgent"), o.get("waiting_on") != "gordon"))
    wait = "".join(
        f'<li class="{"urg" if o.get("urgent") else ""}"><b>{esc(WHO.get(o["waiting_on"], o["waiting_on"]))}</b>'
        f'<span>{esc(o["ask"])}{" <em>Urgent</em>" if o.get("urgent") else ""}'
        f'{"<small>" + esc(o["note"]) + "</small>" if o.get("note") else ""}</span></li>' for o in opens)
    stops = route(t)
    rt = "".join(f'<li><i></i><span>{esc(s)}</span></li>' for s in stops)
    days = "".join(
        f'<tr><th><span class="n">{esc(day_label(d.get("date")).split(" ")[1] if d.get("date") else "?")}</span>'
        f'<span class="w">{esc(day_label(d.get("date")))}</span></th>'
        f'<td><b>{esc(d.get("where"))}</b><p>{esc(d.get("plan"))}</p></td>'
        f'<td class="m">{esc(" + ".join(MODE.get(m, m) for m in ([d["travel"]] if isinstance(d.get("travel"), str) else d.get("travel") or [])))}</td></tr>'
        for d in t.get("days", []))
    books = "".join(
        f'<tr><td><span class="pill {esc(b["status"])}">{esc(STATUS_LABEL.get(b["status"], b["status"]))}</span></td>'
        f'<td>{esc(b["what"])}{"<p class=adv>" + esc(b["advice"]) + "</p>" if b.get("advice") else ""}</td>'
        f'<td>{esc((b.get("booked_by") or "nobody yet").capitalize())}</td></tr>' for b in t.get("bookings", []))
    stays = "".join(
        f'<tr><td>{esc(day_label(s.get("from")))} to {esc(day_label(s.get("to")))}</td>'
        f'<td><b>{esc(s.get("place"))}</b>{" · " + esc(s.get("name")) if s.get("name") else ""}'
        f'{" · with " + esc(s.get("host")) if s.get("host") else ""}</td>'
        f'<td><span class="pill {esc(s.get("status"))}">{esc(STATUS_LABEL.get(s.get("status"), s.get("status")))}</span></td></tr>'
        for s in t.get("stays", []))
    v = t.get("_viewings")
    if v is None:
        views = ""
    else:
        rows = "".join(
            f'<tr><td><b>{esc(day_label((x.get("slot") or {}).get("date")))}</b><br>{esc((x.get("slot") or {}).get("time") or "")}</td>'
            f'<td><b>{esc(x.get("town"))}</b><p class="adv">{esc(x.get("detour"))}</p></td>'
            f'<td>{link(x.get("breeder"))}</td><td>{esc(str(x.get("status", "")).replace("_", " ").capitalize())}</td></tr>'
            for x in v.get("viewings", []) or [])
        body = (f'<table class="stack"><thead><tr><th>When</th><th>Where</th><th>Listing</th><th>Status</th></tr></thead>'
                f'<tbody>{rows}</tbody></table>') if rows else (
            '<p class="empty">No viewings yet. They are scheduled here as soon as the puppy list is in the trip folder: '
            'Claude groups them by the route, drafts each message for you to send, and tracks the replies.</p>')
        wd, wb = v.get("window_down") or {}, v.get("window_back") or {}
        views = (f'<section class="band"><h2>Puppy viewings</h2><p class="sub">View and confirm {esc(day_label(wd.get("from")))} '
                 f'to {esc(day_label(wd.get("to")))} around {esc(wd.get("base"))}; collect from {esc(day_label(wb.get("from")))}. '
                 f'Breeder checks and the choice are kept in pet-harness.</p>{body}</section>')
    return f"""
<header class="band hero">
  <p class="kick">Trip · {esc(t['status'].replace('_', ' '))} · updated {esc(day_label(t.get('updated')))}</p>
  <h1>{esc(t['title'])}</h1>
  <p class="dates">{esc(day_label(t.get('start')))} to {esc(day_label(t.get('end')) if t.get('end') else 'home late December')}
   · {esc(' and '.join(WHO.get(x, x) for x in t.get('travellers', [])))}</p>
  <ol class="route">{rt}</ol>
</header>
<section class="band wait"><h2>Waiting on someone</h2><ul>{wait or '<li><span>Nothing open.</span></li>'}</ul></section>
<section class="band"><h2>Day by day</h2><div class="scroll"><table class="days">{days}</table></div></section>
<section class="band"><h2>Bookings</h2><table class="stack"><thead><tr><th>Status</th><th>What</th><th>Booked by</th></tr></thead><tbody>{books}</tbody></table></section>
<section class="band"><h2>Where we sleep</h2><table class="stack"><thead><tr><th>Nights</th><th>Where</th><th>Status</th></tr></thead><tbody>{stays}</tbody></table></section>
{views}"""


CSS = """
:root{color-scheme:light dark;--bg:light-dark(#fff,#0e0e0e);--ink:light-dark(#111,#f2f2f2);--mut:light-dark(#5c5c5c,#a8a8a8);--line:light-dark(#d9d9d9,#2e2e2e);--red:#e4002b;--soft:light-dark(#f3f3f3,#1a1a1a)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Archivo,system-ui,sans-serif;overflow-x:clip}
.band{padding-block:clamp(24px,3.5vw,52px);padding-inline:max(5vw,16px);max-width:1240px;margin-inline:auto}
h1{font:800 clamp(32px,5.5vw,52px)/1.05 Archivo,system-ui,sans-serif;font-stretch:112%;margin:.2em 0;max-width:22ch}
h2{font-size:22px;margin:0 0 16px;padding-top:12px;border-top:4px solid var(--ink)}
.kick,.dates,.sub{color:var(--mut);margin:0}.dates{font-size:18px;color:var(--ink)}
.hero{padding-bottom:12px}
.route{list-style:none;padding:0;margin:32px 0 0;display:flex;flex-wrap:wrap;row-gap:22px}
.route li{flex:1 1 92px;position:relative;padding-top:20px;font-weight:700;font-size:14px}
.route li::before{content:"";position:absolute;top:6px;left:0;right:0;height:3px;background:var(--ink)}
.route li:last-child::before{right:auto;width:12px}
.route i{position:absolute;top:0;left:0;width:15px;height:15px;border-radius:50%;background:var(--bg);border:3px solid var(--red)}
.route span{display:block;padding-right:8px}
.wait ul{list-style:none;padding:0;margin:0;display:grid;gap:2px}
.wait li{display:grid;grid-template-columns:7em minmax(0,1fr);gap:12px;padding:12px 14px;background:var(--soft)}
.wait li.urg{background:var(--red);color:#fff}.wait em{font-style:normal;font-weight:700;margin-left:8px;text-decoration:underline}
.wait small{display:block;opacity:.8}
table{border-collapse:collapse;width:100%}td,th{text-align:left;vertical-align:top;padding:12px 10px;border-bottom:1px solid var(--line)}
thead th{font-size:13px;color:var(--mut);font-weight:600}
.days th{width:8.5em;white-space:nowrap}.days .n{display:block;font:800 40px/1 Archivo,sans-serif;font-stretch:112%}
.days .w{font-size:13px;color:var(--mut);font-weight:500}.days p{margin:4px 0 0;color:var(--mut)}.days .m{font-weight:700;color:var(--red);white-space:nowrap}
.pill{display:inline-block;padding:2px 10px;border:2px solid var(--ink);font-size:13px;font-weight:700;white-space:nowrap}
.pill.to_book,.pill.to_confirm{background:var(--red);border-color:var(--red);color:#fff}
.adv{margin:6px 0 0;color:var(--mut);font-size:15px}.empty{padding:16px;background:var(--soft)}
.scroll{overflow-x:auto}a{color:inherit;text-decoration-color:var(--red);text-decoration-thickness:2px}footer{color:var(--mut);font-size:13px}
@media(max-width:600px){table{font-size:14px}.days th{width:5.5em}.days .n{font-size:30px}.days .m{white-space:normal}.wait li{grid-template-columns:1fr;gap:2px}
.stack thead{display:none}.stack tr{display:grid;padding-block:10px}.stack td{display:flow-root;border:0;padding:3px 0;padding-inline-start:8em}
.stack td::before{content:attr(data-l);float:inline-start;width:7.5em;margin-inline-start:-8em;color:var(--mut)}.stack td:empty{display:none}}
"""

LABEL_JS = ("new MutationObserver(()=>{for(const c of document.querySelectorAll('.stack td:not([data-l])')){let i=0,p=c;"
            "while(p=p.previousElementSibling)i+=p.colSpan;c.dataset.l=c.closest('table').rows[0].cells[i]?.textContent||''}})"
            ".observe(document,{childList:true,subtree:true})")


def build(trips: list[dict]) -> str:
    body = "".join(render_trip(t) for t in trips) or '<section class="band"><h1>No trips coming up</h1></section>'
    return f"""<!DOCTYPE html>
<html lang="en-AU"><head><meta charset="utf-8">
<title>Trip dashboard</title>
<meta name="claude:search" content="A travel dashboard for upcoming trips. It shows what is still to book or decide and who it waits on, the route, a day-by-day timetable, bookings, places to stay and visits to arrange. Laid out like a bold railway timetable in black, white and signal red.">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@100..125,400..800&display=swap" rel="stylesheet">
<style>{CSS}</style><script>{LABEL_JS}</script></head><body>
{body}
<footer class="band">Built from travel-harness trip files by scripts/build_dashboard.py. Booking references stay in the source documents.</footer>
</body></html>
"""


def main() -> int:
    trips, errors = load()
    if errors:
        print("\n".join(errors))
        return 1
    if "--check" in sys.argv:
        print(f"{len(trips)} trip(s) valid")
        return 0
    out = ROOT / "dashboard" / "index.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(build(trips))
    print(f"wrote {out.relative_to(ROOT)} ({len(trips)} trip(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())
