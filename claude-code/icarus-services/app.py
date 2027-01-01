#!/usr/bin/env python3
"""Icarus services MVP: market collector, repo monitor, paper-profit monitor,
localhost dashboard, and a SQLite job queue/worker.

Python stdlib only. Read-only against GitHub and market data. No trading,
no broker, no secrets. See README.md.
"""
import argparse
import csv
import html
import io
import json
import os
import re
import signal
import subprocess
import sqlite3
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BASE = Path(__file__).resolve().parent
CONFIG_PATH = BASE / "config.json"
DB_PATH = BASE / "state" / "icarus_services.sqlite3"
REPORTS_DIR = BASE / "reports"
USER_AGENT = "icarus-services-mvp/0.1 (read-only monitor)"


def utcnow_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_config(path=CONFIG_PATH):
    with open(path) as f:
        return json.load(f)


# ---------------------------------------------------------------- database
SCHEMA = """
CREATE TABLE IF NOT EXISTS snapshots (
  id INTEGER PRIMARY KEY, symbol TEXT NOT NULL, source_symbol TEXT NOT NULL,
  source_label TEXT NOT NULL, price REAL, change_pct REAL, currency TEXT,
  market_time TEXT, fetched_at TEXT NOT NULL, raw_name TEXT);
CREATE INDEX IF NOT EXISTS idx_snap_symbol_time ON snapshots(symbol, fetched_at);
CREATE TABLE IF NOT EXISTS alerts (
  id INTEGER PRIMARY KEY, created_at TEXT NOT NULL, kind TEXT NOT NULL,
  dedupe_key TEXT UNIQUE, message TEXT NOT NULL, details TEXT);
CREATE TABLE IF NOT EXISTS kv (key TEXT PRIMARY KEY, value TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS jobs (
  id INTEGER PRIMARY KEY, kind TEXT NOT NULL, payload TEXT NOT NULL DEFAULT '{}',
  status TEXT NOT NULL DEFAULT 'queued', result TEXT, error TEXT,
  created_at TEXT NOT NULL, started_at TEXT, finished_at TEXT);
CREATE TABLE IF NOT EXISTS profit_daily (
  date TEXT PRIMARY KEY, profit REAL NOT NULL, source_path TEXT NOT NULL, fetched_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS health (
  component TEXT PRIMARY KEY, last_ok TEXT, last_error TEXT, detail TEXT, updated_at TEXT NOT NULL);
"""


def connect(db_path=DB_PATH):
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript(SCHEMA)
    return conn


def kv_get(conn, key, default=None):
    row = conn.execute("SELECT value FROM kv WHERE key=?", (key,)).fetchone()
    return json.loads(row["value"]) if row else default


def kv_set(conn, key, value):
    conn.execute(
        "INSERT INTO kv(key,value,updated_at) VALUES(?,?,?) "
        "ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
        (key, json.dumps(value), utcnow_iso()))
    conn.commit()


def set_health(conn, component, ok, detail=""):
    now = utcnow_iso()
    if ok:
        conn.execute(
            "INSERT INTO health(component,last_ok,last_error,detail,updated_at) VALUES(?,?,NULL,?,?) "
            "ON CONFLICT(component) DO UPDATE SET last_ok=excluded.last_ok,last_error=NULL,"
            "detail=excluded.detail,updated_at=excluded.updated_at",
            (component, now, detail, now))
    else:
        conn.execute(
            "INSERT INTO health(component,last_ok,last_error,detail,updated_at) VALUES(?,NULL,?,?,?) "
            "ON CONFLICT(component) DO UPDATE SET last_error=excluded.last_error,"
            "detail=excluded.detail,updated_at=excluded.updated_at",
            (component, detail, detail, now))
    conn.commit()


def add_alert(conn, kind, dedupe_key, message, details=None):
    cur = conn.execute(
        "INSERT OR IGNORE INTO alerts(created_at,kind,dedupe_key,message,details) VALUES(?,?,?,?,?)",
        (utcnow_iso(), kind, dedupe_key, message, json.dumps(details or {})))
    conn.commit()
    return cur.rowcount > 0


# ---------------------------------------------------------------- http
def http_get(url, timeout=20, accept=None):
    headers = {"User-Agent": USER_AGENT}
    if accept:
        headers["Accept"] = accept
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.status, dict(resp.headers), resp.read()


def http_get_json(url, timeout=20, accept=None):
    _, headers, body = http_get(url, timeout=timeout, accept=accept)
    return headers, json.loads(body.decode("utf-8"))


# ---------------------------------------------------------------- collector
def parse_yahoo_chart(payload, symbol_cfg):
    """Extract one snapshot dict from a Yahoo chart API payload."""
    result = payload["chart"]["result"][0]
    meta = result["meta"]
    market_time = None
    if meta.get("regularMarketTime"):
        market_time = datetime.fromtimestamp(
            meta["regularMarketTime"], timezone.utc).isoformat(timespec="seconds")
    return {
        "symbol": symbol_cfg["key"],
        "source_symbol": symbol_cfg["yahoo"],
        "source_label": symbol_cfg["label"],
        "price": meta.get("regularMarketPrice"),
        "change_pct": meta.get("regularMarketChangePercent"),
        "currency": meta.get("currency"),
        "market_time": market_time,
        "fetched_at": utcnow_iso(),
        "raw_name": meta.get("shortName") or meta.get("longName"),
    }


def fetch_symbol(symbol_cfg, getter=http_get_json):
    url = ("https://query1.finance.yahoo.com/v8/finance/chart/"
           + urllib.parse.quote(symbol_cfg["yahoo"], safe="")
           + "?range=1d&interval=5m")
    _, payload = getter(url)
    return parse_yahoo_chart(payload, symbol_cfg)


def collect_once(conn, config, getter=http_get_json):
    ok, errors = [], []
    for sym in config["symbols"]:
        try:
            snap = fetch_symbol(sym, getter=getter)
            if snap["price"] is None:
                raise ValueError("no regularMarketPrice in payload")
            conn.execute(
                "INSERT INTO snapshots(symbol,source_symbol,source_label,price,change_pct,"
                "currency,market_time,fetched_at,raw_name) VALUES(?,?,?,?,?,?,?,?,?)",
                (snap["symbol"], snap["source_symbol"], snap["source_label"], snap["price"],
                 snap["change_pct"], snap["currency"], snap["market_time"],
                 snap["fetched_at"], snap["raw_name"]))
            conn.commit()
            ok.append(snap)
        except Exception as exc:  # per-symbol isolation
            errors.append(f"{sym['key']}: {exc}")
    set_health(conn, "collector", not errors,
               f"{len(ok)}/{len(config['symbols'])} symbols ok"
               + ("; " + "; ".join(errors) if errors else ""))
    return ok, errors


# ---------------------------------------------------------------- repo monitor
class RateLimited(Exception):
    """Upstream rate limit; carries retry timing when the API provides it."""

    def __init__(self, message="rate limited", retry_after=None):
        super().__init__(message)
        self.retry_after = retry_after  # ISO-8601 UTC string or None


def _is_rate_limit_text(text):
    t = str(text).lower()
    return "rate limit" in t or "rate_limit" in t or "too many requests" in t


def _retry_after_from_headers(headers):
    headers = {str(k).lower(): v for k, v in (headers or {}).items()}
    reset = headers.get("x-ratelimit-reset")
    if reset:
        try:
            return datetime.fromtimestamp(int(reset), timezone.utc).isoformat(timespec="seconds")
        except (ValueError, OverflowError, OSError):
            pass
    retry = headers.get("retry-after")
    if retry:
        try:
            return datetime.fromtimestamp(
                time.time() + int(retry), timezone.utc).isoformat(timespec="seconds")
        except (ValueError, OverflowError, OSError):
            pass
    return None


class GitHubClient:
    """Unauthenticated, read-only GitHub REST client (workflow runs only).

    PRs/issues/commits go through the authenticated connector CLI instead:
    the unauthenticated REST quota is shared per egress IP and was exhausted
    by other tenants (HTTP 403 since 2026-12-10). No token support by design.
    """

    def __init__(self, repo, getter=http_get_json):
        self.repo = repo
        self.getter = getter
        self.rate_remaining = None

    def get(self, path):
        try:
            headers, payload = self.getter(
                f"https://api.github.com/repos/{self.repo}{path}",
                accept="application/vnd.github+json")
        except urllib.error.HTTPError as exc:
            body = ""
            try:
                body = exc.read().decode("utf-8", "replace")
            except Exception:
                pass
            if exc.code in (403, 429) and (_is_rate_limit_text(body)
                                           or exc.code == 429
                                           or "x-ratelimit-remaining" in
                                           {k.lower() for k in (exc.headers or {})}):
                raise RateLimited(
                    f"GitHub REST rate limited (HTTP {exc.code})",
                    retry_after=_retry_after_from_headers(exc.headers)) from exc
            raise
        rem = headers.get("X-RateLimit-Remaining") or headers.get("x-ratelimit-remaining")
        if rem is not None:
            self.rate_remaining = int(rem)
        return payload


class ConnectorGitHubClient:
    """Read PRs/issues/commits via the GitHub connector CLI read tools.

    Always passes the configured --account explicitly. Per user instruction
    that account is reppiks490 only; no other linked account is ever used.
    """

    def __init__(self, repo, account_id, branch="main",
                 cli_path="/opt/hatch/bin/github", runner=subprocess.run):
        owner, _, name = repo.partition("/")
        if not owner or not name:
            raise ValueError(f"repo must be owner/name, got {repo!r}")
        if not account_id:
            raise ValueError("github_account_id is required (reppiks490 only)")
        self.owner, self.name, self.branch = owner, name, branch
        self.account_id = account_id
        self.cli_path = cli_path
        self.runner = runner

    def call_tool(self, tool, arguments):
        argv = [self.cli_path, "call-read-tool", "--account", self.account_id,
                "--name", tool, "--arguments-json", json.dumps(arguments)]
        proc = self.runner(argv, capture_output=True, text=True, timeout=60)
        out = (proc.stdout or "").strip()
        if proc.returncode != 0:
            detail = (proc.stderr or out or f"exit {proc.returncode}").strip()[:500]
            if _is_rate_limit_text(detail):
                raise RateLimited(f"GitHub connector rate limited: {detail}")
            raise RuntimeError(f"github connector {tool} failed: {detail}")
        try:
            envelope = json.loads(out)
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"github connector {tool}: unparseable output") from exc
        if not envelope.get("ok"):
            detail = json.dumps(envelope)[:500]
            if _is_rate_limit_text(detail):
                raise RateLimited(f"GitHub connector rate limited: {detail}")
            raise RuntimeError(f"github connector {tool} not ok: {detail}")
        content = (envelope.get("result") or {}).get("content") or []
        text = next((c.get("text") for c in content if c.get("text")), None)
        if text is None:
            raise RuntimeError(f"github connector {tool}: empty result content")
        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"github connector {tool}: unparseable result text") from exc

    def get_open_pulls(self):
        pulls = self.call_tool("list_pull_requests", {
            "owner": self.owner, "repo": self.name, "state": "open", "perPage": 50,
            "fields": ["number", "title", "draft", "updated_at"]})
        return [{"number": p["number"], "title": p.get("title"),
                 "draft": bool(p.get("draft")), "updated_at": p.get("updated_at")}
                for p in pulls]

    def get_open_issues(self):
        payload = self.call_tool("list_issues", {
            "owner": self.owner, "repo": self.name, "state": "OPEN", "perPage": 50,
            "fields": ["number", "title", "updated_at"]})
        issues = payload.get("issues", []) if isinstance(payload, dict) else payload
        return [{"number": i["number"], "title": i.get("title"),
                 "updated_at": i.get("updated_at")} for i in issues]

    def get_latest_commits(self):
        commits = self.call_tool("list_commits", {
            "owner": self.owner, "repo": self.name, "sha": self.branch,
            "perPage": 10, "fields": ["sha", "commit"]})
        return [{"sha": c["sha"][:12],
                 "message": (c.get("commit", {}).get("message") or "").splitlines()[0][:120]
                 if (c.get("commit", {}).get("message") or "") else "",
                 "date": c.get("commit", {}).get("committer", {}).get("date")}
                for c in commits]


class RepoMonitorClient:
    """Connector reads for PRs/issues/commits + public REST for workflow runs
    (the connector has no Actions-runs tool; that leg is non-fatal)."""

    def __init__(self, config, runner=subprocess.run, rest_getter=http_get_json):
        self.connector = ConnectorGitHubClient(
            config["repo"], config.get("github_account_id"),
            branch=config.get("repo_branch", "main"),
            cli_path=config.get("github_cli_path", "/opt/hatch/bin/github"),
            runner=runner)
        self.rest = GitHubClient(config["repo"], getter=rest_getter)
        self.rate_remaining = None

    def get_open_pulls(self):
        return self.connector.get_open_pulls()

    def get_open_issues(self):
        return self.connector.get_open_issues()

    def get_latest_commits(self):
        return self.connector.get_latest_commits()

    def get_failed_runs(self):
        runs = self.rest.get("/actions/runs?per_page=20").get("workflow_runs", [])
        self.rate_remaining = self.rest.rate_remaining
        return [{"id": r["id"], "name": r.get("name"),
                 "conclusion": r.get("conclusion"),
                 "created_at": r.get("created_at"),
                 "html_url": r.get("html_url")}
                for r in runs if r.get("conclusion") == "failure"]


def _legacy_client_adapter(client, branch):
    """Adapt the old .get(path) client shape (tests / fallback) to the new one."""
    class _Adapter:
        rate_remaining = getattr(client, "rate_remaining", None)

        def get_failed_runs(self):
            runs = client.get("/actions/runs?per_page=20").get("workflow_runs", [])
            self.rate_remaining = getattr(client, "rate_remaining", None)
            return [{"id": r["id"], "name": r.get("name"),
                     "conclusion": r.get("conclusion"),
                     "created_at": r.get("created_at"),
                     "html_url": r.get("html_url")}
                    for r in runs if r.get("conclusion") == "failure"]

        def get_open_pulls(self):
            return [{"number": p["number"], "title": p.get("title"),
                     "draft": bool(p.get("draft")), "updated_at": p.get("updated_at")}
                    for p in client.get("/pulls?state=open&per_page=50")]

        def get_open_issues(self):
            return [{"number": i["number"], "title": i.get("title"),
                     "updated_at": i.get("updated_at")}
                    for i in client.get("/issues?state=open&per_page=50")
                    if "pull_request" not in i]

        def get_latest_commits(self):
            return [{"sha": c["sha"][:12],
                     "message": (c.get("commit", {}).get("message") or "").splitlines()[0][:120]
                     if (c.get("commit", {}).get("message") or "") else "",
                     "date": c.get("commit", {}).get("committer", {}).get("date")}
                    for c in client.get(f"/commits?sha={branch}&per_page=10")]
    return _Adapter()


def summarize_repo(client, branch="main", previous=None):
    if not hasattr(client, "get_open_pulls"):
        client = _legacy_client_adapter(client, branch)
    previous = previous or {}
    degraded = []
    workflow_status = "ok"
    workflow_retry_after = None
    # Backoff: if a prior check was rate-limited and reset is still ahead,
    # skip the REST call entirely and keep last known failed runs.
    prior_retry = previous.get("workflow_retry_after")
    if prior_retry and prior_retry > utcnow_iso():
        failed_runs = previous.get("failed_runs", [])
        workflow_status = "degraded"
        workflow_retry_after = prior_retry
        degraded.append(f"workflow runs rate limited; retry after {prior_retry} "
                        "(showing last known failed runs)")
    else:
        try:
            failed_runs = client.get_failed_runs()
        except RateLimited as exc:
            failed_runs = previous.get("failed_runs", [])
            workflow_status = "degraded"
            workflow_retry_after = exc.retry_after
            degraded.append(
                "workflow runs rate limited"
                + (f"; retry after {exc.retry_after}" if exc.retry_after else "")
                + " (showing last known failed runs)")
    return {
        "checked_at": utcnow_iso(),
        "rate_remaining": getattr(client, "rate_remaining", None),
        "failed_runs": failed_runs,
        "open_pulls": client.get_open_pulls(),
        "open_issues": client.get_open_issues(),
        "latest_commits": client.get_latest_commits(),
        "workflow_status": workflow_status,
        "workflow_retry_after": workflow_retry_after,
        "degraded": degraded,
    }


def diff_repo_state(old, new):
    """Return list of (kind, dedupe_key, message) alerts for changes old->new."""
    alerts = []
    # While workflow data is degraded (last-known carried over), never alert
    # on failed runs: the set is stale by construction.
    if new.get("workflow_status") != "degraded":
        old_failed = {r["id"] for r in old.get("failed_runs", [])}
        for r in new["failed_runs"]:
            if r["id"] not in old_failed:
                alerts.append(("workflow_failure", f"run:{r['id']}",
                               f"Workflow failed: {r['name']} (run {r['id']})"))
    old_prs = {p["number"] for p in old.get("open_pulls", [])}
    for p in new["open_pulls"]:
        if p["number"] not in old_prs:
            alerts.append(("new_pr", f"pr:{p['number']}",
                           f"New open PR #{p['number']}: {p['title']}"))
    old_issues = {i["number"] for i in old.get("open_issues", [])}
    for i in new["open_issues"]:
        if i["number"] not in old_issues:
            alerts.append(("new_issue", f"issue:{i['number']}",
                           f"New open issue #{i['number']}: {i['title']}"))
    old_shas = {c["sha"] for c in old.get("latest_commits", [])}
    new_commits = [c for c in new["latest_commits"] if c["sha"] not in old_shas]
    if new_commits and old_shas:
        head = new_commits[0]
        alerts.append(("new_commits", f"commit:{head['sha']}",
                       f"{len(new_commits)} new commit(s) on main; head {head['sha']}: {head['message']}"))
    return alerts


def set_health_degraded(conn, component, detail):
    """Fresh-but-degraded health: last_ok advances (so recovery does not
    restart-loop on an upstream limit a restart cannot fix), while
    last_error/detail carry the degraded reason."""
    now = utcnow_iso()
    conn.execute(
        "INSERT INTO health(component,last_ok,last_error,detail,updated_at) VALUES(?,?,?,?,?) "
        "ON CONFLICT(component) DO UPDATE SET last_ok=excluded.last_ok,"
        "last_error=excluded.last_error,detail=excluded.detail,updated_at=excluded.updated_at",
        (component, now, detail, detail, now))
    conn.commit()


def monitor_once(conn, config, client=None):
    client = client or RepoMonitorClient(config)
    old = kv_get(conn, "repo_state")
    try:
        summary = summarize_repo(client, config.get("repo_branch", "main"), previous=old)
    except RateLimited as exc:
        # Whole-monitor rate limit: keep prior state untouched, no alerts,
        # health degraded-but-fresh so recovery stops restarting the daemon.
        detail = ("degraded: rate limited"
                  + (f", retry after {exc.retry_after}" if exc.retry_after else "")
                  + f" ({exc})")
        set_health_degraded(conn, "repo_monitor", detail)
        return old, []
    except Exception as exc:
        set_health(conn, "repo_monitor", False, str(exc))
        raise
    created = []
    if old is None:
        msg = (f"Monitor initialized for {config['repo']}: "
               f"{len(summary['open_pulls'])} open PRs, {len(summary['open_issues'])} open issues, "
               f"{len(summary['failed_runs'])} failed runs in latest 20.")
        if add_alert(conn, "monitor_initialized", "monitor_initialized", msg):
            created.append(msg)
    else:
        for kind, key, msg in diff_repo_state(old, summary):
            if add_alert(conn, kind, key, msg):
                created.append(msg)
    kv_set(conn, "repo_state", summary)
    if summary.get("degraded"):
        set_health_degraded(
            conn, "repo_monitor",
            f"checked {summary['checked_at']}; degraded: " + "; ".join(summary["degraded"]))
    else:
        set_health(conn, "repo_monitor", True,
                   f"checked {summary['checked_at']}; rate_remaining={summary['rate_remaining']}")
    return summary, created


# ---------------------------------------------------------------- paper profit
PROFIT_KEYS = ("daily_profit", "daily_pnl", "profit", "pnl", "net_pnl", "realized_pnl")
DATE_KEYS = ("date", "day", "session_date", "trade_date")


def _row_to_profit(row):
    if not isinstance(row, dict):
        return None
    lower = {str(k).strip().lower(): v for k, v in row.items()}
    date = next((lower[k] for k in DATE_KEYS if lower.get(k)), None)
    profit = next((lower[k] for k in PROFIT_KEYS if lower.get(k) not in (None, "")), None)
    if date is None or profit is None:
        return None
    try:
        return str(date)[:10], float(str(profit).replace("$", "").replace(",", ""))
    except ValueError:
        return None


def parse_profit_content(content, fmt=None):
    """Parse CSV / JSON / JSONL paper-profit content into [(date, profit), ...]."""
    text = content.decode("utf-8", "replace") if isinstance(content, bytes) else content
    rows = []
    stripped = text.strip()
    if fmt == "json" or (fmt is None and stripped.startswith(("[", "{"))):
        data = json.loads(stripped)
        if isinstance(data, dict):
            data = data.get("daily") or data.get("rows") or [data]
        rows = data
    elif fmt == "jsonl" or (fmt is None and stripped.startswith("{") and "\n{" in stripped):
        rows = [json.loads(line) for line in stripped.splitlines() if line.strip()]
    else:
        rows = list(csv.DictReader(io.StringIO(text)))
    out = []
    for row in rows:
        parsed = _row_to_profit(row)
        if parsed:
            out.append(parsed)
    return out


def profit_once(conn, config, getter=http_get):
    """Fetch configured paper-profit file from the repo, if one is configured.

    With no path configured this records the honest absence state and
    returns ([], 'no_source'). It never invents numbers.
    """
    cfg = config.get("paper_profit") or {}
    path = cfg.get("repo_path")
    if not path:
        kv_set(conn, "profit_state", {
            "status": "no_source", "checked_at": utcnow_iso(),
            "detail": "No paper P&L source found yet; set paper_profit.repo_path in config.json."})
        set_health(conn, "profit_monitor", True, "no source configured (absence recorded)")
        return [], "no_source"
    # Local export (private icarus-profit-export clone): repo_path may point
    # to a sanitized daily-profit JSON file, or a directory with latest.json.
    local = Path(path).expanduser()
    if local.exists():
        try:
            if str(BASE) not in sys.path:
                sys.path.insert(0, str(BASE))
            import profit_ingest
            rows, meta = profit_ingest.read_local_profit_export(local)
        except Exception as exc:
            set_health(conn, "profit_monitor", False, f"{path}: {exc}")
            raise
        now = utcnow_iso()
        for date, profit in rows:
            conn.execute(
                "INSERT INTO profit_daily(date,profit,source_path,fetched_at) VALUES(?,?,?,?) "
                "ON CONFLICT(date) DO UPDATE SET profit=excluded.profit,"
                "source_path=excluded.source_path,fetched_at=excluded.fetched_at",
                (date, profit, meta["source_file"], now))
        conn.commit()
        kv_set(conn, "profit_state", {"status": "ok", "checked_at": now,
                                      "source_path": meta["source_file"],
                                      "rows": len(rows),
                                      "as_of_utc": meta["as_of_utc"],
                                      "epoch_total_pnl": meta["epoch_total_pnl"]})
        set_health(conn, "profit_monitor", True,
                   f"{len(rows)} daily rows from {meta['source_file']}")
        return rows, "ok"
    url = (f"https://raw.githubusercontent.com/{config['repo']}/"
           f"{config.get('repo_branch', 'main')}/{urllib.parse.quote(path)}")
    try:
        _, _, body = getter(url)
        fmt = cfg.get("format") or Path(path).suffix.lstrip(".").lower() or None
        rows = parse_profit_content(body, fmt=fmt if fmt in ("csv", "json", "jsonl") else None)
    except Exception as exc:
        set_health(conn, "profit_monitor", False, f"{path}: {exc}")
        raise
    now = utcnow_iso()
    for date, profit in rows:
        conn.execute(
            "INSERT INTO profit_daily(date,profit,source_path,fetched_at) VALUES(?,?,?,?) "
            "ON CONFLICT(date) DO UPDATE SET profit=excluded.profit,"
            "source_path=excluded.source_path,fetched_at=excluded.fetched_at",
            (date, profit, path, now))
    conn.commit()
    kv_set(conn, "profit_state", {"status": "ok", "checked_at": now,
                                  "source_path": path, "rows": len(rows)})
    set_health(conn, "profit_monitor", True, f"{len(rows)} daily rows from {path}")
    return rows, "ok"


# ---------------------------------------------------------------- job queue / worker
def enqueue_job(conn, kind, payload=None):
    cur = conn.execute(
        "INSERT INTO jobs(kind,payload,created_at) VALUES(?,?,?)",
        (kind, json.dumps(payload or {}), utcnow_iso()))
    conn.commit()
    return cur.lastrowid


def run_report_job(conn, job_id, reports_dir=REPORTS_DIR):
    reports_dir = Path(reports_dir)
    reports_dir.mkdir(parents=True, exist_ok=True)
    status = build_status(conn)
    lines = [f"# Icarus services report (job {job_id})", "",
             f"Generated: {utcnow_iso()}", "", "## Watchlist (latest snapshots)"]
    for s in status["snapshots"]:
        lines.append(f"- {s['symbol']}: {s['price']} ({s['change_pct']}%) "
                     f"[{s['source_label']}; market {s['market_time']}]")
    lines += ["", "## Repo", json.dumps(status["repo"], indent=2, default=str),
              "", "## Paper profit", json.dumps(status["profit"], indent=2, default=str),
              "", "## Recent alerts"]
    lines += [f"- {a['created_at']} {a['kind']}: {a['message']}" for a in status["alerts"]]
    path = reports_dir / f"report-{job_id}.md"
    path.write_text("\n".join(lines) + "\n")
    return str(path)


JOB_HANDLERS = {"report": run_report_job}


def worker_once(conn, reports_dir=REPORTS_DIR):
    row = conn.execute(
        "SELECT * FROM jobs WHERE status='queued' ORDER BY id LIMIT 1").fetchone()
    if row is None:
        return None
    conn.execute("UPDATE jobs SET status='running',started_at=? WHERE id=?",
                 (utcnow_iso(), row["id"]))
    conn.commit()
    try:
        handler = JOB_HANDLERS[row["kind"]]
        result = handler(conn, row["id"], reports_dir=reports_dir)
        conn.execute("UPDATE jobs SET status='done',result=?,finished_at=? WHERE id=?",
                     (str(result), utcnow_iso(), row["id"]))
    except Exception as exc:
        conn.execute("UPDATE jobs SET status='failed',error=?,finished_at=? WHERE id=?",
                     (str(exc), utcnow_iso(), row["id"]))
        result = None
    conn.commit()
    set_health(conn, "worker", result is not None, f"job {row['id']} ({row['kind']})")
    return row["id"]


# ---------------------------------------------------------------- status / dashboard
def build_status(conn):
    snapshots = []
    for row in conn.execute(
            "SELECT s.* FROM snapshots s JOIN (SELECT symbol, MAX(id) AS mid "
            "FROM snapshots GROUP BY symbol) m ON s.id=m.mid ORDER BY s.symbol"):
        snapshots.append(dict(row))
    # Preserve config order when possible.
    try:
        order = [s["key"] for s in load_config()["symbols"]]
        snapshots.sort(key=lambda s: order.index(s["symbol"]) if s["symbol"] in order else 99)
    except Exception:
        pass
    profit_rows = [dict(r) for r in conn.execute(
        "SELECT * FROM profit_daily ORDER BY date DESC LIMIT 30")]
    return {
        "generated_at": utcnow_iso(),
        "snapshots": snapshots,
        "health": [dict(r) for r in conn.execute("SELECT * FROM health ORDER BY component")],
        "repo": kv_get(conn, "repo_state"),
        "profit": {"state": kv_get(conn, "profit_state"), "daily": profit_rows},
        "alerts": [dict(r) for r in conn.execute(
            "SELECT * FROM alerts ORDER BY id DESC LIMIT 20")],
        "jobs": [dict(r) for r in conn.execute(
            "SELECT id,kind,status,result,error,created_at,finished_at FROM jobs "
            "ORDER BY id DESC LIMIT 10")],
    }


def render_dashboard(status):
    def esc(v):
        return html.escape("" if v is None else str(v))
    snap_rows = "".join(
        f"<tr><td>{esc(s['symbol'])}</td><td>{esc(s['price'])}</td>"
        f"<td>{esc(s['change_pct'])}%</td><td>{esc(s['market_time'])}</td>"
        f"<td>{esc(s['source_label'])}</td></tr>" for s in status["snapshots"])
    health_rows = "".join(
        f"<tr><td>{esc(h['component'])}</td><td>{esc(h['last_ok'])}</td>"
        f"<td>{esc(h['last_error'])}</td><td>{esc(h['detail'])}</td></tr>"
        for h in status["health"])
    repo = status["repo"] or {}
    failed = "".join(f"<li>{esc(r['name'])} run {esc(r['id'])}</li>"
                     for r in repo.get("failed_runs", []))
    alerts = "".join(f"<li>{esc(a['created_at'])} [{esc(a['kind'])}] {esc(a['message'])}</li>"
                     for a in status["alerts"])
    profit = status["profit"]
    if profit["daily"]:
        profit_html = "<table><tr><th>Date</th><th>Paper profit</th><th>Source</th></tr>" + "".join(
            f"<tr><td>{esc(p['date'])}</td><td>{esc(p['profit'])}</td>"
            f"<td>{esc(p['source_path'])}</td></tr>" for p in profit["daily"]) + "</table>"
    else:
        profit_html = "<p><strong>No paper P&amp;L source found yet.</strong> " \
                      "Set <code>paper_profit.repo_path</code> in config.json when a real " \
                      "paper/simulated results file exists in the repo.</p>"
    jobs = "".join(f"<li>#{esc(j['id'])} {esc(j['kind'])} — {esc(j['status'])} "
                   f"{esc(j['result'] or j['error'] or '')}</li>" for j in status["jobs"])
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8">
<title>Icarus services</title><meta http-equiv="refresh" content="60">
<style>body{{font-family:system-ui,sans-serif;margin:2rem;max-width:1000px}}
table{{border-collapse:collapse}}td,th{{border:1px solid #ccc;padding:4px 8px;text-align:left}}</style>
</head><body><h1>Icarus services</h1><p>Generated {esc(status['generated_at'])} (UTC). Localhost only. Read-only; no trading.</p>
<h2>Watchlist — latest snapshots</h2>
<table><tr><th>Symbol</th><th>Price</th><th>Change</th><th>Market time (UTC)</th><th>Source</th></tr>{snap_rows}</table>
<p>Source: Yahoo Finance chart API, front-contract futures; timestamps are the source's market time and quotes may be delayed.</p>
<h2>Daily paper profit</h2>{profit_html}
<h2>Repo monitor</h2>
<p>Last check: {esc(repo.get('checked_at'))}; open PRs: {esc(len(repo.get('open_pulls', [])))};
open issues: {esc(len(repo.get('open_issues', [])))}; GitHub rate remaining: {esc(repo.get('rate_remaining'))}</p>
<p>{esc("Degraded: " + "; ".join(repo.get("degraded") or [])) if repo.get("degraded") else ""}</p>
<p>Failed runs in latest 20:</p><ul>{failed or '<li>none</li>'}</ul>
<h2>Recent alerts</h2><ul>{alerts or '<li>none</li>'}</ul>
<h2>Component health</h2>
<table><tr><th>Component</th><th>Last OK</th><th>Last error</th><th>Detail</th></tr>{health_rows}</table>
<h2>Jobs</h2><ul>{jobs or '<li>none</li>'}</ul>
</body></html>"""


def make_handler(db_path=DB_PATH):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            conn = connect(db_path)
            try:
                status = build_status(conn)
            finally:
                conn.close()
            if self.path in ("/health", "/api/status"):
                body = json.dumps({"ok": True, **status}, default=str).encode()
                ctype = "application/json"
            elif self.path == "/":
                body = render_dashboard(status).encode()
                ctype = "text/html; charset=utf-8"
            else:
                self.send_response(404); self.end_headers(); return
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
    return Handler


def serve(config, db_path=DB_PATH):
    host = config.get("dashboard_host", "127.0.0.1")
    if host != "127.0.0.1":
        raise ValueError("dashboard must bind 127.0.0.1 in this MVP")
    server = ThreadingHTTPServer((host, int(config["dashboard_port"])), make_handler(db_path))
    return server


# ---------------------------------------------------------------- daemon
def daemon(config, db_path=DB_PATH):
    stop = threading.Event()

    def _signal(signum, frame):
        stop.set()
    signal.signal(signal.SIGTERM, _signal)
    signal.signal(signal.SIGINT, _signal)

    server = serve(config, db_path)
    threading.Thread(target=server.serve_forever, daemon=True, name="dashboard").start()

    def loop(name, interval, fn):
        while not stop.is_set():
            conn = connect(db_path)
            try:
                fn(conn)
            except Exception as exc:
                try:
                    set_health(conn, name, False, str(exc))
                except Exception:
                    pass
                print(f"[{name}] error: {exc}", flush=True)
            finally:
                conn.close()
            stop.wait(interval)

    threads = [
        threading.Thread(target=loop, daemon=True, name="collector",
                         args=("collector", config["collector_interval_seconds"],
                               lambda c: collect_once(c, config))),
        threading.Thread(target=loop, daemon=True, name="repo_monitor",
                         args=("repo_monitor", max(900, config["repo_monitor_interval_seconds"]),
                               lambda c: monitor_once(c, config))),
        threading.Thread(target=loop, daemon=True, name="profit_monitor",
                         args=("profit_monitor", config["profit_check_interval_seconds"],
                               lambda c: profit_once(c, config))),
        threading.Thread(target=loop, daemon=True, name="worker",
                         args=("worker", config["worker_poll_seconds"],
                               lambda c: worker_once(c))),
    ]
    for t in threads:
        t.start()
    print(f"icarus-services daemon up; dashboard http://127.0.0.1:{config['dashboard_port']}/",
          flush=True)
    while not stop.is_set():
        time.sleep(1)
    server.shutdown()
    print("icarus-services daemon stopped", flush=True)


# ---------------------------------------------------------------- CLI
def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(CONFIG_PATH))
    parser.add_argument("--db", default=str(DB_PATH))
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name in ("init", "collect-once", "monitor-once", "profit-once",
                 "enqueue-report", "worker-once", "status", "serve", "daemon"):
        sub.add_parser(name)
    args = parser.parse_args(argv)
    config = load_config(args.config)
    if args.cmd == "daemon":
        daemon(config, args.db)
        return 0
    if args.cmd == "serve":
        server = serve(config, args.db)
        print(f"dashboard http://127.0.0.1:{config['dashboard_port']}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        return 0
    conn = connect(args.db)
    try:
        if args.cmd == "init":
            print(f"initialized {args.db}")
        elif args.cmd == "collect-once":
            ok, errors = collect_once(conn, config)
            for s in ok:
                print(s["symbol"], s["price"], s["change_pct"], s["market_time"], s["raw_name"])
            for e in errors:
                print("ERROR", e)
            return 1 if errors else 0
        elif args.cmd == "monitor-once":
            summary, created = monitor_once(conn, config)
            print(json.dumps({"checked_at": summary["checked_at"],
                              "failed_runs": len(summary["failed_runs"]),
                              "open_pulls": len(summary["open_pulls"]),
                              "open_issues": len(summary["open_issues"]),
                              "rate_remaining": summary["rate_remaining"],
                              "degraded": summary.get("degraded", []),
                              "new_alerts": created}, indent=2))
        elif args.cmd == "profit-once":
            rows, state = profit_once(conn, config)
            print(json.dumps({"state": state, "rows": rows}, indent=2))
        elif args.cmd == "enqueue-report":
            print(enqueue_job(conn, "report"))
        elif args.cmd == "worker-once":
            print(worker_once(conn))
        elif args.cmd == "status":
            print(json.dumps(build_status(conn), indent=2, default=str))
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
