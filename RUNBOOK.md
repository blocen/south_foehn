# Daily south foehn check: runbook

Goal (from Ray): daily check of https://www.rheintalmeteo.ch/prognosen/foehnprognose, analyse the south foehn trend for the coming days, keep and show the latest 3 diagrams, and send a short daily ntfy push. Style: no apologies, blunt and honest, expand every abbreviation in parentheses, e.g. hPa (hectopascal).

Background: the diagram plots the pressure difference Lugano minus Zürich in hPa for about 6 days (DWD (Deutscher Wetterdienst) MOS (Model Output Statistics), drawn by profiwetter.ch). Two levels:
- Valleys: above +4 hPa, south foehn likely reaches the northern Alpine valleys (Rhine valley).
- Lowlands: +8 hPa or more, foehn can reach the lowlands north of the Alps. Word it as possible, never certain: a cold air pool under an inversion often blocks it, especially in winter.
- Level (per day and overall, from the peak): none, valleys borderline (+3.5 to +4), valleys (above +4), lowlands borderline (+7.5 to under +8), lowlands (+8 or more). extract.py computes it as `reach`. Report only these levels; no north foehn.

## Steps (run inside a clone of blocen/south_foehn)
1. Download: `mkdir -p /tmp/f && curl -fsSL -o /tmp/f/today.png https://profiwetter.ch/wind_foehn_ch_de.png`. If it fails, fetch the rheintalmeteo page and take the <img> whose alt is "Föhndiagramm gerade nicht verfügbar". If both fail, say so and stop. Never invent a forecast.
2. Numbers: `python3 scripts/extract.py /tmp/f/today.png YYYY-MM-DD` (Europe/Zurich date). It reads the curve from the pixels and prints valley/lowland status, periods (start/end), peak and a per-day low/high table. Open the PNG with the Read tool and check the numbers roughly match what you see. If extract.py fails (layout changed), read the values by eye, say so in the final message, and fix the script later.
3. Write a short headline (under 90 characters) and a detail of 1 to 2 short sentences: only the +4 and +8 hPa levels (start and end above +4, peak, lowland verdict) and the trend versus the previous entry (earlier/later, stronger/weaker).
4. Save: `python3 scripts/update.py /tmp/f/today.png YYYY-MM-DD HH:MM --headline "..." --detail "..."`. It writes site/d-DATE.jpg, diagrams/DATE_foehn.png, prepends the entry to site/runs.json, keeps the 3 newest entries and removes old jpgs.
5. Commit "Foehn check YYYY-MM-DD" and push to main. GitHub Actions then deploys the page (https://blocen.github.io/south_foehn/) and sends the daily ntfy push (topic in README). The push only happens if this commit changes site/runs.json.
6. Optional mirror: if /mnt/project-files/foehn/ exists, copy site/ and the new PNG there and republish artifact 59fba03d-3ab3-499b-8ef6-61023edaab60 (publish_files, patch mode, runs.json, index.html and the new jpg; remove dropped jpgs). Skip silently if not available.
7. Final message: first line "Foehn level: <level>, above 4 hPa (hectopascal) <start>-<end>, peak <x> hPa." Then the trend in 1 to 2 sentences and https://blocen.github.io/south_foehn/. Under 80 words.
