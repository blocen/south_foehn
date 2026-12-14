# South foehn watch

Daily check (7:50 Europe/Zurich) of the south foehn forecast for the Rhine valley (Rheintal), based on the Lugano minus Zürich pressure difference diagram shown on [rheintalmeteo.ch](https://www.rheintalmeteo.ch/prognosen/foehnprognose) (diagram by profiwetter.ch, data from DWD (Deutscher Wetterdienst) MOS (Model Output Statistics)).

- `site/` is the web app, deployed to GitHub Pages by `.github/workflows/pages.yml` on every push to main that changes it. It is a static page: `index.html` reads `runs.json`, which keeps the latest 3 checks and their diagrams.
- `diagrams/` archives every day's original diagram.
- `RUNBOOK.md` is what the scheduled check follows.

Rule of thumb: at least +4 hPa (hectopascal) for south foehn in the Alpine valleys, above +8 hPa for foehn reaching the lowlands.
