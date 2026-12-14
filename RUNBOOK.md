# Daily south foehn check: runbook

Goal (from Ray): daily check of https://www.rheintalmeteo.ch/prognosen/foehnprognose, analyse the south foehn trend for the coming days, save and show the latest 3 diagrams, notify prominently when south foehn is likely to start soon. Style: no apologies, blunt and honest, expand every abbreviation in parentheses, e.g. hPa (hectopascal).

Background: the diagram plots the pressure difference Lugano minus Zürich in hPa for about 6 days, from DWD (Deutscher Wetterdienst) MOS (Model Output Statistics), drawn by profiwetter.ch. Rule of thumb from the site: >= +4 hPa south foehn reaches the Alpine valleys, > +8 hPa it usually reaches the lowlands. Negative values mean north overpressure.

## Steps
1. Download: `mkdir -p /tmp/f && curl -fsSL -o /tmp/f/today.png https://profiwetter.ch/wind_foehn_ch_de.png`. If that fails, fetch the rheintalmeteo page and take the <img> whose alt is "Föhndiagramm gerade nicht verfügbar". If both fail, say so and stop. Never invent a forecast.
2. Open the PNG with the Read tool. Note: current value, when it crosses +4 and +8 hPa, how long it stays above, peak value and time, dips. Compare with the newest entry in site/runs.json: earlier/later, stronger/weaker.
3. Level: likely = >= +4 hPa sustained several hours within the next 3 days; possible = touches +3 to +4, or >= +4 only briefly or only beyond 3 days; otherwise unlikely.
4. Save JPEG (Pillow, quality 85) as site/d-YYYY-MM-DD.jpg (Europe/Zurich date) and the PNG as diagrams/YYYY-MM-DD_foehn.png. Prepend an entry to site/runs.json with fields date, checked ("YYYY-MM-DD HH:MM" Zurich), level, onset (e.g. "Wednesday 16 Dec, around midday", or "" if none), headline, detail (3 to 5 sentences), peak (number), img. Keep only the 3 newest entries.
5. Republish artifact 59fba03d-3ab3-499b-8ef6-61023edaab60: get_artifact for base_version, publish_files in patch mode with runs.json and the new jpg, and remove jpgs no longer referenced. Do not change index.html. If /mnt/project-files/foehn/ is missing, get runs.json from the artifact with list_files/read_file.
6. Final message (shown in the push notification): if level is likely and the start is within 72 hours, first line "SOUTH FOEHN LIKELY from <day, time>, peak <x> hPa (hectopascal)". Otherwise one status line such as "No south foehn expected in the next days (peak +2 hPa)". Then 2 to 3 sentences on the trend and the link https://claude.ai/artifact/C7TzsybfwUcfzJDDfH3BgK. Under 90 words.
7. Also message the thread "Watch daily for south foehn" (cmsg_01J34gP9GEhQhjhhnyiuLKUMNWZwxZxMnaaSh21JxiubCH) with the same text if a tool for that is available.
8. Repository: if blocen/south_foehn is available in the session (clone it), copy site/ and the new diagrams/ PNG into it, commit "Foehn check YYYY-MM-DD" and push to main. The repository is the long-term archive; diagrams/ keeps every day, site/ keeps the latest 3.
9. Notifications go out from GitHub Actions (notify.yml, ntfy topic) when site/runs.json changes on main, so step 8 must push for the ntfy push to happen.
