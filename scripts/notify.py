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
FIG = "\u2007"  # figure space: same width as a digit in most phone fonts


def num(v):
    t = f"{v:+.1f}".replace("-", "\u2212")
    return FIG * (5 - len(t)) + t


rows = []
for d in r["days"]:
    rows.append((d["day"][:6], d["min"], d["max"], REACH.get(d["reach"], "")))
    lines.append(f"{d['day'][:6]}  {num(d['min'])} / {num(d['max'])}  {REACH.get(d['reach'], '')}".rstrip())
body = "\n".join(lines)


def render_png():
    """Draw the push text as a monospace table, so phones show it aligned."""
    from io import BytesIO
    from PIL import Image, ImageDraw, ImageFont
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
    f = ImageFont.truetype(os.path.join(here, "DejaVuSansMono.ttf"), 30)
    fb = ImageFont.truetype(os.path.join(here, "DejaVuSansMono-Bold.ttf"), 30)
    colour = {"lowlands": "#ff7a33", "lowlands borderline": "#ffa36b",
              "valleys": "#f2c230", "valleys borderline": "#d9be7a", "": "#9aa7b5"}
    head = [x for x in lines if not any(x.startswith(rw[0]) for rw in rows)]
    table = [("Day", "Low", "High", "Level")] + [(a, f"{b:+.1f}", f"{c:+.1f}", e) for a, b, c, e in rows]
    lh, pad, cw = 44, 28, f.getlength("0")
    widths = [max(len(t[i]) for t in table) for i in range(4)]
    W = int(pad * 2 + max([cw * (sum(widths) + 6)] + [fb.getlength(x) for x in head]))
    H = pad * 2 + lh * (len(head) + 1 + len(table)) - 10
    im = Image.new("RGB", (max(W, 560), H), "#101820")
    d = ImageDraw.Draw(im)
    y = pad
    for x in head:
        d.text((pad, y), x, font=fb if x is head[0] else f, fill="#e8eef6")
        y += lh
    y += lh // 2
    for i, t in enumerate(table):
        xx = pad
        for j, cell in enumerate(t):
            txt = cell.rjust(widths[j]) if j in (1, 2) else cell.ljust(widths[j])
            fill = "#9aa7b5" if i == 0 else colour.get(t[3], "#e8eef6") if j == 3 else "#e8eef6"
            d.text((xx, y), txt, font=fb if i == 0 else f, fill=fill)
            xx += cw * (widths[j] + 2)
        y += lh
    buf = BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()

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

lines.insert(0, title)  # the image repeats the title as its first line
png = render_png()
if os.environ.get("DRY_RUN") == "true":
    open("/tmp/foehn-push.png", "wb").write(png)
# The text goes in the message parameter, the table image as the attachment,
# which phones show in the expanded notification.
from urllib.parse import quote
req = urllib.request.Request(
    f"https://ntfy.sh/{os.environ['NTFY_TOPIC']}?message={quote(body)}",
    data=png,
    method="PUT",
    headers={
        "Filename": "foehn.png",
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
