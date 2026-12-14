# South foehn watch

Daily check (7:50 Europe/Zurich) of the south foehn forecast for the Rhine valley (Rheintal), based on the Lugano minus Zürich pressure difference diagram shown on [rheintalmeteo.ch](https://www.rheintalmeteo.ch/prognosen/foehnprognose) (diagram by profiwetter.ch, data from DWD (Deutscher Wetterdienst) MOS (Model Output Statistics)).

- `site/` is the web app, deployed to GitHub Pages by `.github/workflows/pages.yml` on every push to main that changes it. It is a static page: `index.html` reads `runs.json`, which keeps the latest 3 checks and their diagrams.
- `diagrams/` archives every day's original diagram.
- `RUNBOOK.md` is what the scheduled check follows.

Rule of thumb: at least +4 hPa (hectopascal) for south foehn in the Alpine valleys, above +8 hPa for foehn reaching the lowlands.

## Notifications

`.github/workflows/notify.yml` runs when a daily check updates `site/runs.json`. If the newest check says south foehn is likely (high priority) or possible (normal priority), it sends a push through [ntfy](https://ntfy.sh) to the topic `south-foehn-07ac3e0c669f`. Subscribe to that topic in the ntfy app. To change the topic, set a repository variable `NTFY_TOPIC`. Anyone who knows the topic name can read the messages, so keep it to yourself.
