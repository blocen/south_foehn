# South foehn watch

Daily check (7:50 Europe/Zurich) of the south foehn forecast for the Rhine valley (Rheintal), based on the Lugano minus Zürich pressure difference diagram shown on [rheintalmeteo.ch](https://www.rheintalmeteo.ch/prognosen/foehnprognose) (diagram by profiwetter.ch, data from DWD (Deutscher Wetterdienst) MOS (Model Output Statistics)).

- `site/` is the web app, deployed to GitHub Pages by `.github/workflows/pages.yml` on every push to main that changes it. It is a static page: `index.html` reads `runs.json`, which keeps the latest 3 checks and their diagrams.
- `diagrams/` archives every day's original diagram.
- `RUNBOOK.md` is what the scheduled check follows.

Rule of thumb: at least +4 hPa (hectopascal) for south foehn in the Alpine valleys, above +8 hPa for foehn reaching the lowlands.

## How it works

- `scripts/extract.py` reads the curve out of the diagram's pixels (about ±0.3 hPa, ±1 hour) and works out two levels: valleys (above +4 hPa) and lowlands (+8 hPa or more), with start and end times and a day-by-day table of lows and highs.
- `scripts/update.py` adds the day's check to `site/runs.json` (keeps the latest 3) and saves the diagram.

## Notifications

`.github/workflows/notify.yml` runs when a daily check updates `site/runs.json` and sends a short push through [ntfy](https://ntfy.sh) every day: valley and lowland verdict with times, the peak, and one line per day with low and high. The push carries the same text as a monospace table image (`scripts/fonts/`, DejaVu Sans Mono), because phone notifications can't use a fixed font. Priority is high when valley foehn is likely to start within about 72 hours. The topic is `south-foehn-07ac3e0c669f`; set a repository variable `NTFY_TOPIC` to change it. Anyone who knows the topic name can read the messages.
