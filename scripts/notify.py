"""Send an ntfy push for the newest foehn check if south foehn is likely or possible."""
import json, os, sys, urllib.request

runs = json.load(open("site/runs.json", encoding="utf-8"))
if not runs:
    sys.exit("runs.json is empty")
r = sorted(runs, key=lambda x: x["date"], reverse=True)[0]
level = r.get("level")
if level not in ("likely", "possible") and os.environ.get("FORCE") != "true":
    print(f"{r['date']}: level {level}, no notification")
    sys.exit(0)

topic = os.environ["NTFY_TOPIC"]
page = os.environ.get("PAGE_URL", "")
peak = r.get("peak")
title = {"likely": "South foehn likely", "possible": "South foehn possible"}.get(level, "South foehn check")
if r.get("onset"):
    title += f" from {r['onset']}"
body = r["headline"]
if peak is not None:
    body += f"\nPeak {peak:+} hPa (hectopascal)."
req = urllib.request.Request(
    f"https://ntfy.sh/{topic}",
    data=body.encode("utf-8"),
    method="POST",
    headers={
        "Title": title.encode("latin-1", "replace").decode("latin-1"),
        "Priority": "high" if level == "likely" else "default",
        "Tags": "wind,warning" if level == "likely" else "wind",
        "Click": page,
    },
)
with urllib.request.urlopen(req, timeout=20) as resp:
    print(r["date"], level, "sent, HTTP", resp.status)
