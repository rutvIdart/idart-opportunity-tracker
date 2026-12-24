# iDART Global Awards & Events Tracker

- **Dashboard:** `docs/index.html` (one page, reads `docs/data.json`).
- **Auto-update:** `.github/workflows/update.yml` runs daily at 7:00 AM IST on GitHub's servers.
- **Manual refresh:** Actions → *Daily update* → **Run workflow**.
- **Add an award/event to track:** edit `sources.json` → `opportunities`.
- **Change discovery searches:** edit `sources.json` → `discovery_queries`.

Details shown (deadline, fee, eligibility, requirements) are pulled from the organizer's own page each day. If the page doesn't publish something, the dashboard says so.
