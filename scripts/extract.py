"""Read the pressure-difference curve out of the profiwetter.ch foehn diagram.

Usage: python3 scripts/extract.py DIAGRAM.png YYYY-MM-DD
The date is the first day shown in the diagram (the day of the check).
Prints JSON with the hourly series, valley/lowland periods and a per-day table.

Values are read from pixels: about +/-0.2 hPa and +/-1 hour. Times are as drawn
on the diagram's time axis (assumed local time, not verified against the source).
"""
import json, sys, statistics
from datetime import date, datetime, timedelta
from PIL import Image

VALLEY, LOWLAND = 4.0, 8.0
MARGIN = 0.5  # "borderline": peak within this many hPa below a level
LEVELS = ["none", "valleys_borderline", "valleys", "lowlands_borderline", "lowlands"]


def level(vmax):
    """One of LEVELS for a peak value: valleys above +4, lowlands from +8."""
    if vmax >= LOWLAND:
        return "lowlands"
    if vmax >= LOWLAND - MARGIN:
        return "lowlands_borderline"
    if vmax > VALLEY:
        return "valleys"
    if vmax >= VALLEY - MARGIN:
        return "valleys_borderline"
    return "none"
DAYS_DE = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def is_line(p):
    r, g, b = p
    return r < 90 and 130 <= g <= 210 and b >= 200


def is_dark_frame(p):
    return max(p) < 60


def is_navy(p):
    r, g, b = p
    return abs(r - 40) < 25 and abs(g - 78) < 25 and abs(b - 130) < 25


def is_grey(p):
    return all(205 <= c <= 230 for c in p) and max(p) - min(p) < 6


def calibrate(px, W, H):
    # plot frame: dark rows/columns
    rows = [y for y in range(H) if sum(is_dark_frame(px[x, y]) for x in range(0, W, 3)) > W / 3 * 0.8]
    top, bottom = min(rows), max(rows)
    mid = (top + bottom) // 2
    cols = [x for x in range(W) if sum(is_dark_frame(px[x, y]) for y in range(top, bottom, 3)) > (bottom - top) / 3 * 0.8]
    left, right = min(cols), max(cols)
    pw = right - left

    def bands(pred, minfrac):
        ys = [y for y in range(top + 3, bottom - 2)
              if sum(pred(px[x, y]) for x in range(left + 2, right - 1, 2)) > pw / 2 * minfrac]
        out, cur = [], []
        for y in ys:
            if cur and y != cur[-1] + 1:
                out.append(cur); cur = []
            cur.append(y)
        if cur:
            out.append(cur)
        return [sum(b) / len(b) for b in out]

    grey = bands(is_grey, 0.6)            # other gridlines, every 2 hPa
    dashed = bands(is_line, 0.45)         # +-4
    zero = bands(is_navy, 0.8)            # 0
    if len(grey) < 4 or len(dashed) != 2 or len(zero) != 1:
        raise SystemExit(f"calibration failed: grey={grey} dashed={dashed} zero={zero}")
    # the axis range varies (e.g. down to -10), so number the lines from the +-4 pair
    ys = sorted(grey + dashed + zero)
    y0, step = sum(dashed) / 2, (max(dashed) - min(dashed)) / 4
    ks = [(y0 - y) / step for y in ys]
    vals = [2 * round(k) for k in ks]
    if any(abs(k - round(k)) > 0.1 for k in ks) or any(u - v != 2 for u, v in zip(vals, vals[1:])):
        raise SystemExit(f"calibration failed: uneven gridlines {ys}")
    # least squares fit value = a*y + b
    my, mv = statistics.mean(ys), statistics.mean(vals)
    a = sum((y - my) * (v - mv) for y, v in zip(ys, vals)) / sum((y - my) ** 2 for y in ys)
    b = mv - a * my
    # vertical day separators (navy columns over most of the height)
    seps = []
    for x in range(left + 3, right - 2):
        n = sum(is_navy(px[x, y]) for y in range(top + 3, bottom - 2, 2))
        if n > (bottom - top) / 2 * 0.85:
            if seps and x - seps[-1][-1] <= 1:
                seps[-1].append(x)
            else:
                seps.append([x])
    seps = [sum(s) / len(s) for s in seps]
    if len(seps) < 3:
        raise SystemExit(f"calibration failed: day separators {seps}")
    dayw = statistics.mean(b2 - b1 for b1, b2 in zip(seps, seps[1:]))
    dashed_y = dashed
    return dict(top=top, bottom=bottom, left=left, right=right, a=a, b=b,
                seps=seps, dayw=dayw, dashed=dashed_y)


def extract(path, day0):
    im = Image.open(path).convert("RGB")
    W, H = im.size
    px = im.load()
    c = calibrate(px, W, H)
    start0 = c["seps"][0] - c["dayw"]  # x of midnight at the start of day0
    pts = []
    for x in range(c["left"] + 2, c["right"] - 1):
        ys = [y for y in range(c["top"] + 2, c["bottom"] - 1)
              if is_line(px[x, y]) and all(abs(y - d) > 4 for d in c["dashed"])]
        if not ys:
            continue
        # keep the largest cluster of line pixels in this column
        groups, cur = [], [ys[0]]
        for y in ys[1:]:
            if y - cur[-1] <= 3:
                cur.append(y)
            else:
                groups.append(cur); cur = [y]
        groups.append(cur)
        g = max(groups, key=len)
        y = (g[0] + g[-1]) / 2
        hours = (x - start0) / c["dayw"] * 24
        pts.append((hours, c["a"] * y + c["b"]))
    if len(pts) < 50:
        raise SystemExit("curve not found")
    # resample hourly, interpolating across gaps (e.g. where the curve crosses a dashed line)
    series = []
    h = int(pts[0][0]) + 1
    j = 0
    while h <= pts[-1][0]:
        while pts[j + 1][0] < h:
            j += 1
        (h1, v1), (h2, v2) = pts[j], pts[j + 1]
        v = v1 + (v2 - v1) * (h - h1) / (h2 - h1) if h2 > h1 else v1
        series.append((h, round(v, 1)))
        h += 1
    base = datetime.combine(day0, datetime.min.time())
    return [(base + timedelta(hours=h), v) for h, v in series], pts[0][1]


def fmt(t):
    return f"{DAYS_DE[t.weekday()]} {t.day} {t.strftime('%b')} {t:%H}:00"


def periods(series, test, gap=3):
    """Spans where test(v) holds; dips shorter than `gap` hours are bridged."""
    out, cur, miss = [], None, 0
    for t, v in series:
        if test(v):
            if cur is None:
                cur = dict(start=t, end=t, peak=v, peak_time=t, dips=0)
            cur["end"] = t
            cur["dips"] += miss
            miss = 0
            if v > cur["peak"]:
                cur["peak"], cur["peak_time"] = v, t
        elif cur:
            miss += 1
            if miss > gap:
                out.append(cur); cur = None; miss = 0
    if cur:
        out.append(cur)
    for p in out:
        p["hours"] = int((p["end"] - p["start"]).total_seconds() // 3600) + 1
    return out


def summary(series, day0):
    valley = periods(series, lambda v: v > VALLEY)
    lowland = periods(series, lambda v: v >= LOWLAND)
    vmax = max(v for _, v in series)
    vh = max([p["hours"] for p in valley], default=0)
    lh = max([p["hours"] for p in lowland], default=0)
    valley_status = "likely" if vh >= 6 else "possible" if (vh > 0 or vmax >= 3.5) else "unlikely"
    lowland_status = "possible" if lh >= 3 else "borderline" if vmax >= 7.5 else "unlikely"
    days = []
    for d in sorted({t.date() for t, _ in series}):
        vs = [(t, v) for t, v in series if t.date() == d]
        tmax, vmx = max(vs, key=lambda x: x[1])
        tmin, vmn = min(vs, key=lambda x: x[1])
        reach = level(vmx)
        days.append(dict(day=f"{DAYS_DE[d.weekday()]} {d.day} {d.strftime('%b')}", date=d.isoformat(),
                         max=vmx, max_time=f"{tmax:%H}:00", min=vmn, min_time=f"{tmin:%H}:00",
                         reach=reach, partial=len(vs) < 20))

    def ser(ps):
        return [dict(start=fmt(p["start"]), end=fmt(p["end"]), hours=p["hours"],
                     peak=p["peak"], peak_time=fmt(p["peak_time"]), dip_hours=p["dips"]) for p in ps]

    tpk, vpk = max(series, key=lambda x: x[1])
    return dict(reach=level(vpk), current=series[0][1], current_time=fmt(series[0][0]),
                peak=vpk, peak_time=fmt(tpk),
                valley=dict(status=valley_status, periods=ser(valley)),
                lowland=dict(status=lowland_status, periods=ser(lowland)),
                days=days)


if __name__ == "__main__":
    path, d = sys.argv[1], date.fromisoformat(sys.argv[2])
    series, first = extract(path, d)
    out = summary(series, d)
    if "--series" in sys.argv:
        out["series"] = [(t.isoformat(timespec="minutes"), v) for t, v in series]
    print(json.dumps(out, ensure_ascii=False, indent=1))
