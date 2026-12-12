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


def options(b: dict) -> str:
    ops = b.get("options") or []
    if not ops:
        return ""
    items = "".join(f'<li><a href="{esc(o["url"])}"><b>{esc(o["name"])}</b></a><span>{esc(o.get("how"))}</span></li>' for o in ops)
    return f'<ol class="opts">{items}</ol>'


def link(breeder) -> str:
    b = str(breeder or "")
    if b.startswith("gumtree-"):
        return f'<a href="https://www.gumtree.com.au/web/listing/dogs-puppies/{esc(b[8:])}">Gumtree ad</a>'
    return esc(b)


COATS = ["#e8a46b", "#7a4a2e", "#f1d6a8", "#b5651d", "#3b2a20", "#d98b5f", "#c9a27a", "#8c5a3c", "#f0c48a"]
FIT = {"ok": ("Right size", "ok"), "over": ("May be over 20 kg", "warn"), "under": ("May be under 10 kg", "warn"),
       "ask": ("Size to ask", "ask")}
STAGE = {"to_contact": "Not contacted", "message_drafted": "Message ready to send", "message_sent": "Message sent",
         "slot_offered": "Time offered", "booked": "Viewing booked", "viewed": "Seen", "chosen": "Chosen!",
         "declined": "Not for us", "collected": "Home with us"}


def pup_svg(color: str) -> str:
    return (f'<svg viewBox="0 0 120 100" aria-hidden="true"><ellipse cx="60" cy="96" rx="40" ry="4" fill="#0002"/>'
            f'<path d="M22 30c-12 6-14 34-2 44 6 4 12-6 12-18" fill="{color}" filter="brightness(.8)"/>'
            f'<path d="M98 30c12 6 14 34 2 44-6 4-12-6-12-18" fill="{color}" filter="brightness(.8)"/>'
            f'<circle cx="60" cy="52" r="34" fill="{color}"/><circle cx="44" cy="28" r="12" fill="{color}"/>'
            f'<circle cx="60" cy="22" r="13" fill="{color}"/><circle cx="76" cy="28" r="12" fill="{color}"/>'
            f'<ellipse cx="60" cy="66" rx="18" ry="13" fill="#fff6" /><circle cx="47" cy="50" r="4.5" fill="#1b120c"/>'
            f'<circle cx="73" cy="50" r="4.5" fill="#1b120c"/><circle cx="48.5" cy="48.5" r="1.4" fill="#fff"/>'
            f'<circle cx="74.5" cy="48.5" r="1.4" fill="#fff"/><ellipse cx="60" cy="62" rx="6" ry="4.5" fill="#1b120c"/>'
            f'<path d="M54 70q6 6 12 0" stroke="#1b120c" stroke-width="2.5" fill="none" stroke-linecap="round"/></svg>')


def sex_badge(x: dict) -> str:
    ps = x.get("photo_shows") or {}
    label = {"girl": "Girl in this photo", "boy": "Boy in this photo: girls' photos asked for",
             "likely_girl": "Probably a girl",
             "unknown": "Photo may not be a girl"}.get(ps.get("sex"), "")
    return f'<span class="sex {esc(ps.get("sex", "unknown"))}">{esc(label)}</span>' if label else ""


def photo_links(x: dict) -> str:
    ps = x.get("photos") or []
    if not ps:
        return ""
    gp = set(x.get("girl_photos") or [])
    links = "".join(f'<a{" class=g title=Girl" if i in gp else ""} href="{esc(u)}">{i}</a>' for i, u in enumerate(ps, 1))
    if gp:
        links += '<em class="gkey">pink = girl</em>'
    girls = f'<span>{esc(x["girls_in_photos"])}</span>' if x.get("girls_in_photos") else ""
    return f'<p class="photos"><b>Photos</b>{links}{girls}</p>'


def render_viewings(v) -> str:
    if v is None:
        return ""
    vs = [x for x in v.get("viewings", []) or [] if x.get("status") != "declined"]
    if not vs:
        return ('<section class="pups band"><h2>Puppy viewings</h2><p class="empty">No viewings yet. They are scheduled '
                'here once the puppy list is in the trip folder.</p></section>')
    color = {x["breeder"]: COATS[i % len(COATS)] for i, x in enumerate(vs)}
    days = sorted({str(s["date"]) for x in vs for s in (x.get("slot"), x.get("slot_b")) if s and s.get("date")})
    plans = v.get("plans") or {"a": {"name": "Plan"}}
    chosen = v.get("chosen_plan")
    strip = ""
    for key, plan in plans.items():
        slot_key = "slot" if key == "a" else f"slot_{key}"
        cells = ""
        for d in days:
            here = [x for x in vs if (x.get(slot_key) or {}).get("date") and str(x[slot_key]["date"]) == d]
            dots = "".join(
                f'<span class="dot{" opt" if x[slot_key].get("optional") else ""}" style="--c:{color[x["breeder"]]}" '
                f'title="{esc(x.get("town"))}">{esc(str(x.get("town")).split(" ")[0])}</span>' for x in here)
            cells += f'<div class="cell"><b>{esc(day_label(d))}</b>{dots or "<i>No viewing</i>"}</div>'
        tag = " (chosen)" if chosen == key else ""
        strip += (f'<div class="plan{" on" if chosen == key else ""}"><h3>{esc(plan["name"])}{tag}</h3>'
                  f'<p>{esc(plan.get("summary", ""))}</p><div class="cells">{cells}</div></div>')
    cards = ""
    for x in vs:
        fit_label, fit_cls = FIT.get(x.get("size_fit"), ("Size to ask", "ask"))
        dna = {True: ("Parents DNA tested", "ok"), False: ("No DNA testing", "warn")}.get(x.get("dna"), ("DNA to ask", "ask"))
        a, b = x.get("slot") or {}, x.get("slot_b") or {}
        when = (f'{day_label(a.get("date"))}{" " + str(a.get("time")) if a.get("time") else ""}' if a else "Plan B only")
        if b and a and b.get("date") != a.get("date"):
            when += f' · plan B: {day_label(b.get("date"))}'
        chips = (f'<span class="chip {fit_cls}">{esc(x.get("size"))}: {esc(fit_label)}</span>'
                 f'<span class="chip {dna[1]}">{esc(dna[0])}</span>'
                 + (f'<span class="chip ok">{esc(x["coat"])}</span>' if x.get("coat") else '<span class="chip ask">Coat to ask</span>'))
        ready = x.get("ready")
        ready_txt = "Ready now" if str(ready) == "now" else f"Ready {day_label(ready)}" if ready else ""
        shows = x.get("photo_shows") or {}
        cover = esc(f"photos/{x['breeder']}-{int(shows.get('photo', 1))}.jpg")
        cards += f"""<article class="pup{' best' if x.get('best_fit') else ''}" style="--c:{color[x['breeder']]}">
<div class="face">{pup_svg(color[x['breeder']])}<img class="blur" src="{cover}" alt="" onerror="this.remove()"><img class="{esc(shows.get('sex', 'unknown'))}" src="{cover}" alt="Photo from the ad" onerror="this.remove()">{sex_badge(x)}{'<span class="ribbon">Best fit</span>' if x.get('best_fit') else ''}</div>
<div class="info"><p class="when">{esc(when)}</p><h3>{esc(x.get('name') + ', ' if x.get('name') else '')}{esc(x.get('breed'))}</h3>
<p class="town">{esc(x.get('town'))} · ${esc(f"{x['price_aud']:,}" if x.get('price_aud') else '?')} · {esc(ready_txt)}</p>
<div class="chips">{chips}</div><p class="det">{esc(x.get('detour'))}. Pickup: {esc(x.get('pickup_on_way_home'))}.</p>
{'<p class="det"><b>Meet at:</b> ' + esc(x['meet_at']) + '</p>' if x.get('meet_at') else ''}{'<p class="caution">' + esc(x['caution']) + '</p>' if x.get('caution') else ''}
{photo_links(x)}
<p class="foot"><span class="stage">{esc(STAGE.get(x.get('status'), x.get('status')))}</span>{link(x.get('breeder'))}</p></div></article>"""
    return f"""<section class="pups"><div class="band">
<h2>Puppy viewings</h2><p class="sub">{esc(v.get('want', ''))}. View on the way down, choose, collect on the way home from {esc(day_label((v.get('window_back') or {}).get('from')))}. Checks and the choice are kept in pet-harness.</p>
<div class="plans">{strip}</div><div class="cards">{cards}</div></div></section>"""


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
        f'<td>{esc(b["what"])}{"<p class=adv>" + esc(b["advice"]) + "</p>" if b.get("advice") else ""}{options(b)}</td>'
        f'<td>{esc((b.get("booked_by") or "nobody yet").capitalize())}</td></tr>' for b in t.get("bookings", []))
    stays = "".join(
        f'<tr><td>{esc(day_label(s.get("from")))} to {esc(day_label(s.get("to")))}</td>'
        f'<td><b>{esc(s.get("place"))}</b>{" · " + esc(s.get("name")) if s.get("name") else ""}'
        f'{" · with " + esc(s.get("host")) if s.get("host") else ""}</td>'
        f'<td><span class="pill {esc(s.get("status"))}">{esc(STATUS_LABEL.get(s.get("status"), s.get("status")))}</span></td></tr>'
        for s in t.get("stays", []))
    views = render_viewings(t.get("_viewings"))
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
.opts{margin:10px 0 0;padding-left:20px;display:grid;gap:8px}.opts span{display:block;color:var(--mut);font-size:15px}
.adv{margin:6px 0 0;color:var(--mut);font-size:15px}.empty{padding:16px;background:var(--soft)}
.pups{background:light-dark(#fff1e4,#24170f);border-top:4px solid var(--ink)}.pups h2{border:0;padding:0;font-size:32px;font-stretch:112%;font-weight:800}
.plans{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:16px;margin:20px 0 28px}
.plan{background:var(--bg);padding:16px;border:2px solid var(--line)}.plan.on{border-color:var(--red)}.plan h3{margin:0;font-size:18px}.plan>p{margin:4px 0 12px;color:var(--mut);font-size:15px}
.cells{display:grid;grid-template-columns:repeat(auto-fit,minmax(78px,1fr));gap:6px}.cell{background:var(--soft);padding:8px;display:flex;flex-direction:column;gap:6px;font-size:13px}
.cell i{color:var(--mut);font-style:normal}.dot{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;background:var(--c);color:#fff;font-weight:700;padding:4px 8px;border-radius:99px;text-shadow:0 1px 2px #0008;font-size:13px}
.dot.opt{background:transparent;color:var(--ink);border:2px dashed var(--c);text-shadow:none}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,340px),1fr));gap:18px}
.pup{background:var(--bg);border-radius:18px;overflow:hidden;display:flex;flex-direction:column;box-shadow:0 2px 0 var(--line)}
.pup.best{outline:4px solid var(--red)}.face{background:var(--c);position:relative;padding:14px 0 4px;display:flex;justify-content:center}
.sex{position:absolute;left:12px;bottom:12px;z-index:1;padding:4px 12px;border-radius:99px;font-size:13px;font-weight:800;background:#fff;color:#111}.sex.girl{background:#d6247a;color:#fff}.sex.boy{background:#111;color:#fff}.sex.likely_girl{background:#f7c6dd;color:#7a0f45}
.face img.boy{filter:grayscale(1) opacity(.45)}.face{overflow:hidden}.face img{position:absolute;inset:0;width:100%;height:100%;object-fit:contain}.face img.blur{object-fit:cover;filter:blur(18px) brightness(.85);transform:scale(1.15)}.face{min-height:260px;align-items:center}
.photos{margin:0;display:flex;flex-wrap:wrap;gap:6px;align-items:center;font-size:14px}.photos a{display:inline-grid;place-items:center;min-width:32px;height:32px;border-radius:99px;background:var(--ink);color:var(--bg);text-decoration:none;font-weight:700}.photos a.g{background:#d6247a;color:#fff}.photos .gkey{font-style:normal;font-size:12px;font-weight:700;color:#d6247a;margin-left:4px}.photos span{flex-basis:100%;color:var(--mut);font-size:13px}
.face svg{width:120px;height:100px;filter:drop-shadow(0 2px 0 #0003)}.face svg circle,.face svg path{stroke:#00000014}
.ribbon{position:absolute;top:12px;right:12px;background:var(--red);color:#fff;font-weight:800;padding:4px 12px;border-radius:99px;font-size:13px}
.info{padding:14px 16px 16px;display:flex;flex-direction:column;gap:6px;flex:1}.info h3{margin:0;font-size:21px;line-height:1.15}
.when{margin:0;font-weight:800;color:var(--red)}.town{margin:0;color:var(--mut)}.det{margin:0;font-size:14px;color:var(--mut)}
.chips{display:flex;flex-wrap:wrap;gap:6px}.chip{font-size:13px;padding:3px 10px;border-radius:99px;font-weight:600}
.chip.ok{background:light-dark(#d8f3dc,#173b22);color:light-dark(#14532d,#bbf7d0)}.chip.warn{background:light-dark(#ffe1c2,#4a2a10);color:light-dark(#8a3b00,#ffd3a8)}
.chip.ask{background:var(--soft);color:var(--mut)}.caution{margin:0;font-size:14px;background:light-dark(#fff4c2,#3d3410);padding:8px 10px;border-radius:8px}
.foot{margin:auto 0 0;padding-top:8px;display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;font-weight:700}.stage{color:var(--ink)}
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
<footer class="band"><a href="https://claude.ai/artifact/Y7oLTgQkMgCP1mZqLxbic2">Open the trip map</a>. Built from travel-harness trip files by scripts/build_dashboard.py. Booking references stay in the source documents.</footer>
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
