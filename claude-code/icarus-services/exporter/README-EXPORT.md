# Daily paper-profit export — setup for Dà

Your Icarus dashboard (127.0.0.1:8791) and its profit data live only on your
laptop. This exporter copies a **sanitized, aggregate-only** daily snapshot
into a **new private** GitHub repo, so Muse can monitor daily paper profit
without ever touching your engine, positions, or trade detail.

Payload (`icarus.daily-paper-profit.v1`): date, equity, capital, net, epoch
closed/open/total P&L, position count, asset count, last 7 days of realized
P&L (UTC days), all-runs realized P&L and closed pieces. **No symbols, no
position detail, no trade rows.** It asserts `paper_only: true` and
`execution_authorized: false`, and Muse's ingest refuses anything else.

The exporter **fails closed**: auth failure, stale engine clock, or a
missing field means a non-zero exit, a log line, and *no file written* —
never zeros standing in for missing data.

## 1. Create the PRIVATE repo

On GitHub, create a new repository named **`icarus-profit-export`** and set
visibility to **Private**. Do not reuse `Icarus` or `Icarus-engine` — those
are public, and profit data must never land in them.

Clone it on your laptop, e.g.:

```powershell
git clone https://github.com/reppiks490/icarus-profit-export.git "$env:USERPROFILE\icarus-profit-export"
```

Make one initial commit if the repo is empty (a README is fine), and confirm
`git push` works once by hand — that primes Git Credential Manager, which is
the only git auth the exporter uses. No credentials live in any script.

## 2. Set the token (viewer token preferred)

The exporter reads the dashboard token from the `ICARUS_EXPORT_TOKEN` **user
environment variable**. It is never hard-coded and never passed as an
argument.

> ⚠️ The public Icarus CLI code contains a hard-coded default token. If your
> engine still uses that default, **change the engine's token first** —
> anyone who read the public code knows the default. Use a viewer/read-only
> token for the exporter if your engine supports one.

```powershell
[Environment]::SetEnvironmentVariable("ICARUS_EXPORT_TOKEN", "<your viewer token>", "User")
[Environment]::SetEnvironmentVariable("ICARUS_EXPORT_REPO_DIR", "$env:USERPROFILE\icarus-profit-export", "User")
```

Open a **new** PowerShell window afterwards so the variables are picked up.

## 3. Dry-run test (writes nothing)

With the engine/dashboard running:

```powershell
python .\export_daily_profit.py --dry-run
```

You should see the JSON payload with your real numbers. If you get a `FAIL`
line instead, fix that first — common causes: engine not running, token
mismatch (HTTP 401), or `ICARUS_EXPORT_TOKEN` not set in this window.

Optional but recommended on Windows: `pip install tzdata` so the exporter
uses exact America/Chicago dates. Without it, it falls back to your laptop's
local timezone date (fine if the laptop is set to Central).

## 4. First real export

```powershell
python .\export_daily_profit.py --push
```

This writes `daily\YYYY-MM-DD.json` and `latest.json` into the private repo
clone and commits/pushes only if they changed. Verify on GitHub that
`latest.json` appeared **in the private repo**.

## 5. Schedule it

```powershell
powershell -ExecutionPolicy Bypass -File .\register-task.ps1 -RepoDir "$env:USERPROFILE\icarus-profit-export"
Start-ScheduledTask -TaskName "Icarus Daily Paper Profit Export"
```

The task runs daily at **17:00 local** and **at logon**, starts as soon as
possible after a missed start (laptop asleep), and waits for a network so
the push can succeed. Check `export.log` beside the script if a run fails.

## 6. Connect GitHub in Muse

In Muse, connect GitHub and, when choosing repositories, select **only**
`icarus-profit-export` (add others later only if you decide to). Then tell
Muse it's connected — the profit monitor will point at the private repo's
`latest.json` and daily paper profit will show on the dashboard and in
alerts.

## Security notes

- **Private repo only.** Never point `--repo-dir` at `Icarus` or
  `Icarus-engine`; both are public.
- The exporter refuses any non-loopback `--base-url`, so the token can never
  be sent off your machine.
- Aggregate-only payload: even if the private repo leaked, it contains no
  symbols, positions, or trade rows — just daily P&L totals.
- **UTC vs Chicago days:** `daily_realized_utc` uses UTC calendar days (how
  the engine buckets activity), while `date_local` is your Chicago date. A
  trade closed at 7 PM Chicago counts toward the *next* UTC day. The
  `partial_day` flag marks the still-open current UTC day.
- The 17:00 export captures the day so far; the at-logon run refreshes it.
  `latest.json` always holds the most recent snapshot.
