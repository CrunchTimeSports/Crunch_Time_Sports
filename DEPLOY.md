# Crunch Time: keeping rosters current online

Put these files at the root of the GitHub Pages repo (CrunchTimeSports/Crunch_Time):

    index.html
    .github/workflows/gm-rosters.yml
    scripts/gm_rosters.py
    scripts/sd_careers.py
    live/fixes.json

## One-time setup on GitHub
1. Settings > Actions > General > Workflow permissions: choose "Read and write permissions".
2. Actions tab > "GM rosters" > Run workflow (once, to create the `live-data` branch).
   After that it runs by itself twice a day (about 5:17 AM and 4:47 PM Eastern).

## How it updates
- The workflow pulls every team's ESPN roster, contracts, injuries, stats and standings
  and writes `live/rosters.json` to the `live-data` branch.
- The app reads that file (refreshing every 6 hours while open). If the file is missing or
  older than 40 hours it calls ESPN directly from the browser, then falls back to the last
  saved copy, then to the rosters bundled in index.html.
- Saved leagues only take real changes since the last sync. Trades, signings and waivers
  you or the AI made inside your league are not undone.
- Shot Clock accepts every player in those rosters, so new rookies and signings count.

## Fixing something the feed gets wrong
Edit `live/fixes.json` on GitHub (pencil icon, commit). The site picks it up within about
30 minutes, and Settings > "Update real rosters now" picks it up at once. The `_help` line
in the file shows every kind of entry: moving a player, releasing one, adding a new one,
overriding a rating or an injury, and moving a draft pick (ESPN doesn't publish picks).

