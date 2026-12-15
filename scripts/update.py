"""Add a daily check to site/runs.json from a downloaded diagram.

Usage:
  python3 scripts/update.py PNG YYYY-MM-DD "HH:MM" --headline "..." --detail "..."
  python3 scripts/update.py --refresh   # recompute numbers for entries already in runs.json

Writes site/d-DATE.jpg and diagrams/DATE_foehn.png, prepends the entry to
site/runs.json, keeps the 3 newest entries and deletes jpgs no longer listed.
"""
import argparse, json, os, shutil, sys
from datetime import date
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import extract  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE, DIAG = os.path.join(ROOT, "site"), os.path.join(ROOT, "diagrams")
RUNS = os.path.join(SITE, "runs.json")
KEEP = 3


def numbers(png, d):
    series, _ = extract.extract(png, d)
    s = extract.summary(series, d)
    vp = s["valley"]["periods"]
    s["level"] = s["valley"]["status"]  # kept for older readers of runs.json
    s["onset"] = vp[0]["start"] if vp else ""
    return s


def save(runs):
    runs.sort(key=lambda r: r["date"], reverse=True)
    runs = runs[:KEEP]
    with open(RUNS, "w", encoding="utf-8") as f:
        json.dump(runs, f, ensure_ascii=False, indent=1)
        f.write("\n")
    keep = {r["img"] for r in runs}
    for n in os.listdir(SITE):
        if n.startswith("d-") and n.endswith(".jpg") and n not in keep:
            os.remove(os.path.join(SITE, n))
    return runs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("png", nargs="?")
    ap.add_argument("date", nargs="?")
    ap.add_argument("time", nargs="?", default="07:50")
    ap.add_argument("--headline", default="")
    ap.add_argument("--detail", default="")
    ap.add_argument("--refresh", action="store_true")
    a = ap.parse_args()
    runs = json.load(open(RUNS, encoding="utf-8")) if os.path.exists(RUNS) else []

    if a.refresh:
        for r in runs:
            png = os.path.join(DIAG, f"{r['date']}_foehn.png")
            r.update(numbers(png, date.fromisoformat(r["date"])))
        save(runs)
        return

    d = date.fromisoformat(a.date)
    png = os.path.join(DIAG, f"{d}_foehn.png")
    if os.path.abspath(a.png) != os.path.abspath(png):
        shutil.copyfile(a.png, png)
    img = f"d-{d}.jpg"
    Image.open(png).convert("RGB").save(os.path.join(SITE, img), quality=85)
    entry = dict(date=str(d), checked=f"{d} {a.time}", headline=a.headline,
                 detail=a.detail, img=img, **numbers(png, d))
    runs = [r for r in runs if r["date"] != str(d)] + [entry]
    save(runs)
    print(json.dumps({k: entry[k] for k in ("valley", "lowland", "peak", "peak_time")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
