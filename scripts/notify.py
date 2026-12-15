"""Send the daily ntfy push for the newest foehn check in site/runs.json."""
import json, os, sys, urllib.request
from datetime import datetime, timedelta, timezone

runs = json.load(open("site/runs.json", encoding="utf-8"))
if not runs:
    sys.exit("runs.json is empty")
r = sorted(runs, key=lambda x: x["date"], reverse=True)[0]
v, l = r["valley"], r["lowland"]
REACH = {"lowlands": "lowlands", "lowlands_borderline": "lowlands borderline",
         "valleys": "valleys", "valleys_borderline": "valleys borderline", "none": ""}


def short(t):  # "Wed 16 Dec 17:00" -> "Wed 17h"
    p = t.split()
    return f"{p[0]} {p[3][:2]}h"


def span(ps):
    return f"{short(ps[0]['start'])}-{short(ps[-1]['end'])}" if ps else ""


title = f"Foehn: {REACH[r['reach']] or 'none'}"
if v["periods"]:
    title += f", from {short(v['periods'][0]['start'])}"
lines = []
if v["periods"]:
    lines.append(f">4 hPa: {span(v['periods'])}")
if l["periods"]:
    lines.append(f"8+ hPa: {span(l['periods'])}")
lines.append(f"Peak {r['peak']:+.1f} hPa {short(r['peak_time'])}")
for d in r["days"]:
    lines.append(f"{d['day'][:6]}  {d['min']:+.1f} / {d['max']:+.1f}  {REACH.get(d['reach'], '')}".rstrip())
body = "\n".join(lines)

# high priority when foehn (above 4 hPa for 6+ hours) starts within about 72 hours
prio = "default"
if v["status"] == "likely":
    prio = "high"
    first = v["periods"][0]["start"]  # e.g. "Wed 16 Dec 17:00"
    d0 = datetime.fromisoformat(r["date"])
    try:
        start = datetime.strptime(f"{first.split(' ', 1)[1]} {d0.year}", "%d %b %H:%M %Y")
        if start < d0 - timedelta(days=200):
            start = start.replace(year=d0.year + 1)
        if start - d0 > timedelta(hours=72 + 8):
            prio = "default"
    except ValueError:
        pass
elif r["reach"] == "none":
    prio = "low"

req = urllib.request.Request(
    f"https://ntfy.sh/{os.environ['NTFY_TOPIC']}",
    data=body.encode("utf-8"),
    method="POST",
    headers={
        "Title": title.encode("latin-1", "replace").decode("latin-1"),
        "Priority": prio,
        "Tags": "wind" + (",warning" if prio == "high" else ""),
        "Click": os.environ.get("PAGE_URL", ""),
    },
)
print(title); print(body); print("priority", prio)
if os.environ.get("DRY_RUN") == "true":
    sys.exit(0)
with urllib.request.urlopen(req, timeout=20) as resp:
    print(r["date"], "sent, HTTP", resp.status)
