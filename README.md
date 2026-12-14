# dwarfBoard

Dwarven Realms leaderboard snapshots in Git, with a static React viewer. SSF opens first. Select a league, then a UTC capture. Switching leagues selects that league's newest capture. Search preserves the ranks returned by the game.

| League | fellowship | hardcore | ssf | API ladder |
| --- | --- | --- | --- | --- |
| Regular | false | false | false | Normal |
| Hardcore | false | true | false | Hardcore |
| SSF | false | false | true | Solo Self-Found |

## Capture and publish

Run from the repo root with Python 3.11 and Node 22. The first command below contacts the public scores endpoint and can be skipped to browse existing data offline.

```sh
export PYTHONPATH=etl/src
python -m dwarfboard_etl.archive
python -m unittest discover -s etl/tests
python etl/scripts/generate_pages_payload.py
cd client
npm ci
npm run dev
```

On PowerShell use `$env:PYTHONPATH='etl/src'` instead of export. For Pages run `npm run build`. Vite uses /dwarfBoard/ as the production base.

The Capture leaderboards workflow runs at minutes 29 and 59 UTC each hour on main, on changes to its workflow file, or manually. It needs Actions write access to repository contents and a branch that allows the bot to push. A successful run triggers the Pages workflow via workflow_run. Select GitHub Actions as the Pages source. Deployments also run on relevant main pushes. Check the Actions logs for failed polls. No bot token beyond GITHUB_TOKEN or database is needed.

## What the archive means

- The public load balancer responded over plain HTTP on December 14, 2026. HTTPS did not connect. HTTP provides no transport integrity. Send no credentials. Treat data as untrusted. The viewer serves static files from its own origin.
- All three ladders must agree on seasonId and match their expected labels. A missing or empty league, invalid identity or mixed reset aborts the entire poll. An empty league at season start delays capture until all three have players.
- Each new season starts with a complete batch under etl/data/seasons/<seasonId>/. Further files contain changed entries and any new ranking order. Omitted IDs in a replacement order drop out. Each file references its predecessor. Keep the whole chain. Identical polls retain a small timestamped batch to support online time estimates.
- IDs are scoped to a league and season. The same account can have multiple characters. A player falling off the returned board remains visible at earlier timestamps. These are sampled standings, not a census or guaranteed season finals. Online means online at capture. Dungeon timestamps are first observations within this archive.
- The viewer publishes only the season with the newest successful scan. Season resets start fresh. Coverage begins at the first saved poll and may start mid-season.
- Estimated online minutes use the elapsed time between consecutive scans where the same ID has boolean isOnline values on both ends. Two online samples count the full interval, one counts half, two offline count zero. Gaps over 45 minutes and missing observations are excluded. This is a sampled estimate, not a measure of active gameplay.
- New builds show stance, subclass and available sigils. The legacy CSV aggregate and general-purpose fetch CLI are separate utilities and do not feed the site.
