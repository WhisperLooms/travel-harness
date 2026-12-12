#!/usr/bin/env python3
"""Build the trip map from a trip's map.yaml, trip.yaml and viewings.yaml (DR-T006).

The page draws the coastline (dashboard/map/coast.json, Natural Earth, public domain), every leg
of the trip, the stays, and a pin for each puppy viewing that shows the ad's photo on hover or tap.
The day list beside it highlights that day's legs and places.

Usage: python3 scripts/build_map.py [trip-id]     writes dashboard/map/index.html
Photos are served as the artifact's own files (photos/<breeder>-<n>.jpg) and never committed.
"""
from __future__ import annotations

import json
import pathlib
import sys

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build_dashboard import ROOT, day_label  # noqa: E402

SEX = {"girl": "Girl in this photo", "likely_girl": "Probably a girl", "boy": "Boy in this photo",
       "unknown": "Photo may not be a girl"}


def project(coast: dict, lat: float, lon: float) -> tuple[float, float]:
    l0, _, _, b1 = coast["bbox"]
    return round((lon - l0) * coast["cos"] * coast["k"], 1), round((b1 - lat) * coast["k"], 1)


def when(slot) -> str | None:
    if not slot or not slot.get("date"):
        return None
    return day_label(slot["date"]) + (f", {slot['time']}" if slot.get("time") else "") + (" (optional)" if slot.get("optional") else "")


def data(trip_id: str) -> dict:
    d = ROOT / "trips" / trip_id
    m = yaml.safe_load((d / "map.yaml").read_text())
    t = yaml.safe_load((d / "trip.yaml").read_text())
    v = yaml.safe_load((d / "viewings.yaml").read_text()) if (d / "viewings.yaml").exists() else {}
    coast = json.loads((ROOT / "dashboard" / "map" / "coast.json").read_text())
    places = {k: {"id": k, "name": p["name"], "kind": p["kind"], "label": p.get("label", "right"),
                  "xy": project(coast, p["lat"], p["lon"])} for k, p in m["places"].items()}
    for p in m["legs"]:
        for k in p["path"]:
            if k not in places:
                raise SystemExit(f"map.yaml: leg names unknown place {k}")
    legs = [{"date": str(x["date"]) if x.get("date") else None, "mode": x["mode"], "optional": bool(x.get("optional")),
             "pts": [places[k]["xy"] for k in x["path"]], "places": x["path"]} for x in m["legs"]]
    stays = []
    for s in t.get("stays", []) or []:
        pid = m["stays"].get(s["place"])
        if pid:
            to = day_label(s["to"]) if s.get("to") else "date open"
            stays.append({"place": pid, "text": f"{day_label(s['from'])} to {to}",
                          "who": s.get("host") or s.get("name") or ("Airbnb" if s.get("kind") == "airbnb" else "")})
    chosen = v.get("chosen_plan", "a")
    pups = []
    for x in v.get("viewings", []) or []:
        if x.get("status") == "declined":
            continue
        pid = m["viewings"].get(x["breeder"])
        if not pid:
            raise SystemExit(f"map.yaml: no place for viewing {x['breeder']}")
        shows = x.get("photo_shows") or {}
        slot = x.get("slot") if chosen == "a" else x.get(f"slot_{chosen}")
        pups.append({"place": pid, "title": (x["name"] + ", " if x.get("name") else "") + x.get("breed", ""),
                     "town": x.get("town"), "price": x.get("price_aud"), "when": when(slot) or "Fallback only",
                     "date": str(slot["date"]) if slot and slot.get("date") else None,
                     "sex": shows.get("sex", "unknown"), "sexLabel": SEX.get(shows.get("sex", "unknown"), ""),
                     "photo": f"photos/{x['breeder']}-{int(shows.get('photo', 1))}.jpg",
                     "url": f"https://www.gumtree.com.au/web/listing/dogs-puppies/{x['breeder'][8:]}" if x["breeder"].startswith("gumtree-") else None,
                     "best": bool(x.get("best_fit")), "girls": x.get("girls_in_photos")})
    days = []
    for day in t["days"]:
        ds = str(day["date"]) if day.get("date") else None
        ids = []
        for leg in m["legs"]:
            if (str(leg["date"]) if leg.get("date") else None) == ds and (ds or leg.get("note")):
                ids += [k for k in leg["path"] if places[k]["kind"] != "via" or k == "lst-airport"]
        ids += [str(k) for k in (m.get("day_places") or {}).get(day.get("date"), [])]
        ids += [p["place"] for p in pups if p["date"] == ds and ds]
        days.append({"date": ds, "label": day_label(day.get("date")), "where": day["where"], "plan": day.get("plan", ""),
                     "places": sorted(set(ids))})
    return {"title": t["title"], "w": coast["w"], "h": coast["h"], "coast": coast["path"], "places": list(places.values()),
            "legs": legs, "stays": stays, "pups": pups, "days": days}


PAGE = r"""<!DOCTYPE html>
<html lang="en-AU"><head><meta charset="utf-8">
<title>Trip map</title>
<meta name="claude:search" content="A map of a road trip and flights in south-east Australia and Tasmania. Each leg is drawn day by day, the places to stay are marked, and pins show puppies to view, with the ad photo on hover. A day list beside the map highlights each day's route.">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@100..125,400..800&display=swap" rel="stylesheet">
<style>
:root{color-scheme:light dark;--bg:light-dark(#fff,#111);--ink:light-dark(#111,#f3f3f3);--mut:light-dark(#555,#aaa);--red:#e4002b;--pink:#d6247a;--sea:light-dark(#bfe0ea,#0e2a35);--land:light-dark(#fff8ee,#232a2d);--shore:light-dark(#8fb7c4,#3a5560)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 Archivo,system-ui,sans-serif;overflow-x:clip}
header{padding:20px 20px 12px;max-width:1240px;margin:auto}
h1{font-size:clamp(30px,5vw,46px);line-height:1.05;margin:0;font-stretch:115%;font-weight:800}
header p{margin:6px 0 0;color:var(--mut)}
.key{display:flex;flex-wrap:wrap;gap:6px 16px;margin-top:10px;font-size:14px}.key span{display:inline-flex;align-items:center;gap:6px}
.key i{display:inline-block;width:26px;height:0;border-top:4px solid var(--red)}.key i.fly{border-top:3px dashed var(--ink)}.key i.opt{border-top:3px dotted var(--red)}
.key b{display:inline-block;width:14px;height:14px;border-radius:50%;background:var(--pink)}.key b.u{background:#f39a3d}.key b.s{background:var(--bg);border:3px solid var(--ink)}
main{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(0,1fr);gap:0;max-width:1240px;margin:auto;align-items:start}
@media(max-width:820px){main{grid-template-columns:minmax(0,1fr)}}
.mapw{position:relative;background:var(--sea)}
svg{display:block;width:100%;height:auto}
.land{fill:var(--land);stroke:var(--shore);stroke-width:1.2}
.leg{fill:none;stroke:var(--red);stroke-width:4;stroke-linejoin:round;stroke-linecap:round;transition:opacity .2s}
.leg.fly{stroke:var(--ink);stroke-width:2.5;stroke-dasharray:8 7}.leg.opt{stroke-dasharray:2 7;stroke-width:3.5}
.dim .leg{opacity:.18}.dim .leg.on{opacity:1;stroke-width:6}
.pl text{font:700 15px Archivo,sans-serif;fill:var(--ink);paint-order:stroke;stroke:var(--land);stroke-width:4px}
.pl text.sub{font-weight:500;font-size:12.5px;fill:var(--mut)}
.pl circle{fill:var(--bg);stroke:var(--ink);stroke-width:3}.pl.home rect{fill:var(--red)}
.dim .pl,.dim .pin{opacity:.35}.dim .pl.on,.dim .pin.on{opacity:1}
.pl.on circle{stroke:var(--red);stroke-width:5}
.pin{cursor:pointer}.pin circle{stroke:#fff;stroke-width:2.5}.pin text{font:800 11px Archivo,sans-serif;fill:#fff;pointer-events:none}
.pin:hover circle,.pin:focus circle,.pin.open circle{stroke:var(--ink);stroke-width:3.5}.pin:focus{outline:none}
.tip{position:absolute;z-index:2;width:250px;background:var(--bg);color:var(--ink);border-radius:14px;box-shadow:0 8px 30px #0005;overflow:hidden;pointer-events:auto;display:none}
.tip.show{display:block}.tip .ph{position:relative;height:180px;background:#333}
.tip img{position:absolute;inset:0;width:100%;height:100%;object-fit:contain}.tip img.bk{object-fit:cover;filter:blur(14px) brightness(.8);transform:scale(1.15)}
.tip .sx{position:absolute;left:8px;bottom:8px;padding:3px 10px;border-radius:99px;font-size:12px;font-weight:800;background:#fff;color:#111}
.tip .sx.girl{background:var(--pink);color:#fff}.tip .sx.likely_girl{background:#f7c6dd;color:#7a0f45}.tip .sx.boy{background:#111;color:#fff}
.tip .bd{padding:10px 12px 12px}.tip h3{margin:0;font-size:17px;line-height:1.2}.tip p{margin:3px 0 0;font-size:13.5px;color:var(--mut)}
.tip .w{color:var(--red);font-weight:800;font-size:14px;margin:0 0 2px}.tip a{color:var(--ink);font-weight:700;font-size:14px}
.tip .best{position:absolute;right:8px;top:8px;background:var(--red);color:#fff;font-weight:800;font-size:12px;padding:3px 10px;border-radius:99px}
.days{padding:14px 20px 30px}.days h2{font-size:22px;margin:4px 0 8px}
.days button{display:grid;grid-template-columns:5.6em minmax(0,1fr);gap:2px 10px;width:100%;text-align:left;font:inherit;color:inherit;background:none;border:0;border-top:1px solid light-dark(#ddd,#333);padding:10px 6px;cursor:pointer;min-height:44px}
.days button:hover{background:light-dark(#fff1e4,#2a2018)}.days button.on{background:var(--red);color:#fff}.days button.on .p{color:#fffd}
.days button:focus-visible{outline:3px solid var(--red);outline-offset:-3px}
.days .d{font-weight:800}.days .wh{font-weight:700}.days .p{grid-column:2;font-size:13.5px;color:var(--mut);line-height:1.4}
.days .all{font-weight:700;border:2px solid var(--ink);border-radius:99px;display:inline-block;width:auto;padding:6px 16px;min-height:0;margin-bottom:8px}
footer{max-width:1240px;margin:auto;padding:10px 20px 30px;color:var(--mut);font-size:13px}
@media(prefers-reduced-motion:reduce){.leg{transition:none}}
</style></head><body>
<header><h1>Trip map</h1><p id="sub"></p>
<div class="key"><span><i></i>Drive</span><span><i class="fly"></i>Fly</span><span><i class="opt"></i>Optional or date open</span><span><b class="s"></b>Stay</span><span><b></b>Puppy, girl in photo</span><span><b class="u"></b>Puppy, girl not confirmed</span></div></header>
<main><div class="mapw" id="mw"><svg id="map" role="img" aria-label="Map of the trip"></svg><div class="tip" id="tip" role="dialog"></div></div>
<section class="days"><h2>Day by day</h2><button class="all" id="all" type="button">Show the whole trip</button><div id="days"></div></section></main>
<footer>Hover or tap a puppy pin for its photo. Tap a day to see its route. Coastline: Natural Earth (public domain). Built from the travel-harness trip files by scripts/build_map.py.</footer>
<script id="data" type="application/json">__DATA__</script>
<script>{
const D=JSON.parse(document.getElementById('data').textContent);
const svg=document.getElementById('map'),tip=document.getElementById('tip'),mw=document.getElementById('mw');
const E=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
document.getElementById('sub').textContent=D.title;
svg.setAttribute('viewBox',`0 0 ${D.w} ${D.h}`);
const P=Object.fromEntries(D.places.map(p=>[p.id,p]));
const legPath=l=>{if(l.mode==='fly'){const[a,b]=l.pts;const mx=(a[0]+b[0])/2+(b[1]-a[1])*.18,my=(a[1]+b[1])/2-(b[0]-a[0])*.18;return`M${a}Q${mx},${my} ${b}`}return'M'+l.pts.join('L')};
let g=`<path class="land" d="${D.coast}"/><g id="legs">`+D.legs.map((l,i)=>`<path class="leg ${l.mode==='fly'?'fly':''} ${l.optional?'opt':''}" data-date="${E(l.date)}" d="${legPath(l)}"/>`).join('')+'</g>';
const stayText={};D.stays.forEach(s=>{(stayText[s.place]=stayText[s.place]||[]).push(s.text)});
g+=D.places.filter(p=>p.kind==='stay'||p.kind==='home'||p.kind==='airport').map(p=>{const[x,y]=p.xy,L=p.label==='left',tx=L?x-14:x+14,an=L?'end':'start';
const mark=p.kind==='home'?`<rect x="${x-9}" y="${y-9}" width="18" height="18" rx="3"/>`:`<circle cx="${x}" cy="${y}" r="${p.kind==='airport'?6:9}"/>`;
const sub=(stayText[p.id]||[]).join(' · ')||(p.kind==='home'?'Home':'');
return`<g class="pl ${p.kind}" data-id="${p.id}">${mark}<text x="${tx}" y="${y+1}" text-anchor="${an}">${E(p.name)}</text>${sub?`<text class="sub" x="${tx}" y="${y+16}" text-anchor="${an}">${E(sub)}</text>`:''}</g>`}).join('');
const byPlace={};D.pups.forEach((p,i)=>{(byPlace[p.place]=byPlace[p.place]||[]).push(i)});
g+=Object.entries(byPlace).map(([pid,ix])=>ix.map((i,k)=>{const p=D.pups[i],[x,y]=P[pid].xy,dx=(k-(ix.length-1)/2)*24;const girl=p.sex==='girl'||p.sex==='likely_girl';
return`<g class="pin" tabindex="0" role="button" aria-label="${E(p.title)}, ${E(p.town)}" data-i="${i}" data-place="${pid}"><circle cx="${x+dx}" cy="${y}" r="11" fill="${girl?'#d6247a':'#f39a3d'}"/><text x="${x+dx}" y="${y+4}" text-anchor="middle">${i+1}</text></g>`}).join('')).join('');
svg.innerHTML=g;
let pinned=null;
const show=(el)=>{const p=D.pups[+el.dataset.i];
tip.innerHTML=`<div class="ph"><img class="bk" alt="" src="${E(p.photo)}"><img alt="Photo from the ad" src="${E(p.photo)}">${p.sexLabel?`<span class="sx ${E(p.sex)}">${E(p.sexLabel)}</span>`:''}${p.best?'<span class="best">Best fit</span>':''}</div><div class="bd"><p class="w">${E(p.when)}</p><h3>${E(p.title)}</h3><p>${E(p.town)}${p.price?' · $'+Number(p.price).toLocaleString('en-AU'):''}</p>${p.girls?`<p>${E(p.girls)}</p>`:''}${p.url?`<p><a href="${E(p.url)}">Gumtree ad</a></p>`:''}</div>`;
tip.querySelectorAll('img').forEach(im=>im.onerror=()=>im.remove());
const r=el.getBoundingClientRect(),m=mw.getBoundingClientRect();let x=r.left-m.left+r.width/2-125,y=r.top-m.top+r.height+8;
x=Math.max(6,Math.min(x,m.width-256));if(y+330>m.height)y=Math.max(6,r.top-m.top-330);tip.style.left=x+'px';tip.style.top=y+'px';tip.classList.add('show');
svg.querySelectorAll('.pin').forEach(n=>n.classList.toggle('open',n===el))};
const hide=()=>{if(pinned)return;tip.classList.remove('show');svg.querySelectorAll('.pin.open').forEach(n=>n.classList.remove('open'))};
svg.querySelectorAll('.pin').forEach(el=>{el.addEventListener('mouseenter',()=>{if(!pinned)show(el)});el.addEventListener('mouseleave',hide);
el.addEventListener('click',e=>{e.stopPropagation();if(pinned===el){pinned=null;hide()}else{pinned=el;show(el)}});
el.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();el.dispatchEvent(new MouseEvent('click'))}if(e.key==='Escape'){pinned=null;hide()}});el.addEventListener('focus',()=>show(el));el.addEventListener('blur',hide)});
document.addEventListener('click',e=>{if(pinned&&!tip.contains(e.target)){pinned=null;hide()}});
tip.addEventListener('mouseleave',hide);
const daysEl=document.getElementById('days');
daysEl.innerHTML=D.days.map((d,i)=>`<button type="button" data-i="${i}"><span class="d">${E(d.label)}</span><span class="wh">${E(d.where)}</span><span class="p">${E(d.plan)}</span></button>`).join('');
const pick=i=>{daysEl.querySelectorAll('button').forEach(b=>b.classList.toggle('on',+b.dataset.i===i));
if(i==null){svg.classList.remove('dim');return}const d=D.days[i];svg.classList.add('dim');
svg.querySelectorAll('.leg').forEach(l=>l.classList.toggle('on',d.date?l.dataset.date===d.date:(l.dataset.date===''&&d.where.includes('Tascott'))));
const ids=new Set(d.places);svg.querySelectorAll('.pl').forEach(n=>n.classList.toggle('on',ids.has(n.dataset.id)));
svg.querySelectorAll('.pin').forEach(n=>{const p=D.pups[+n.dataset.i];n.classList.toggle('on',!!d.date&&p.date===d.date)})};
daysEl.addEventListener('click',e=>{const b=e.target.closest('button');if(b)pick(b.classList.contains('on')?null:+b.dataset.i)});
document.getElementById('all').addEventListener('click',()=>pick(null));
}</script>
</body></html>
"""


def main() -> int:
    trip_id = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else "2026-12-tasmania"
    d = data(trip_id)
    out = ROOT / "dashboard" / "map" / "index.html"
    out.write_text(PAGE.replace("__DATA__", json.dumps(d, separators=(",", ":")).replace("</", "<\\/")))
    print(f"wrote {out.relative_to(ROOT)}: {len(d['legs'])} legs, {len(d['pups'])} puppies, {len(d['days'])} days")
    return 0


if __name__ == "__main__":
    sys.exit(main())
