#!/usr/bin/env python3
"""Export sanitized daily paper-profit aggregates from the local Icarus engine.

Runs on Dà's Windows laptop (Python 3.11+, stdlib only). Reads the dashboard
token from the ICARUS_EXPORT_TOKEN environment variable -- never hard-coded,
never accepted as a CLI argument (arguments are visible in process lists).

Fail-closed contract:
  * Any auth failure, stale data, or missing/invalid field -> non-zero exit,
    a log line, and NO export JSON written. Missing data is never replaced
    with zeros.
  * The payload is aggregate-only: no symbols, no position detail, no trade
    rows. It is meant for a NEW PRIVATE GitHub repo, never a public one.

Usage:
  python export_daily_profit.py --dry-run
  python export_daily_profit.py --repo-dir C:\\path\\to\\icarus-profit-export --push
"""
import argparse
import json
import math
import os
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = "icarus.daily-paper-profit.v1"
DEFAULT_BASE_URL = "http://127.0.0.1:8791"
TIMEZONE_NAME = "America/Chicago"
TOKEN_ENV = "ICARUS_EXPORT_TOKEN"
REPO_DIR_ENV = "ICARUS_EXPORT_REPO_DIR"
EPOCH_KEYS = ("id", "epoch_id", "label", "name", "started_at", "start_ts",
              "start_time", "capital")


class ExportError(Exception):
    """Any condition that must abort the export without writing a file."""


# ------------------------------------------------------------------ helpers
def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) \
        and math.isfinite(value)


def _require_number(obj, key, where):
    value = obj.get(key) if isinstance(obj, dict) else None
    if not _is_number(value):
        raise ExportError(f"{where}: missing/invalid numeric field {key!r}")
    return float(value)


def _require_int(obj, key, where):
    value = obj.get(key) if isinstance(obj, dict) else None
    if isinstance(value, bool) or not isinstance(value, int):
        # Accept integral floats (JSON producers sometimes emit 12.0).
        if _is_number(value) and float(value).is_integer():
            return int(value)
        raise ExportError(f"{where}: missing/invalid integer field {key!r}")
    return value


def parse_ts(value, where):
    """Parse an ISO-8601 timestamp (or epoch seconds) into aware UTC."""
    if _is_number(value):
        return datetime.fromtimestamp(float(value), tz=timezone.utc)
    if isinstance(value, str) and value.strip():
        text = value.strip().replace("Z", "+00:00")
        try:
            dt = datetime.fromisoformat(text)
        except ValueError:
            raise ExportError(f"{where}: unparseable timestamp {value!r}")
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    raise ExportError(f"{where}: missing timestamp")


def local_date(now_utc):
    """Chicago calendar date for an aware UTC datetime.

    zoneinfo needs the tzdata package on Windows; if it is unavailable, fall
    back to the laptop's local timezone (expected to be Central). Returns
    (date_iso, timezone_label).
    """
    try:
        from zoneinfo import ZoneInfo
        return now_utc.astimezone(ZoneInfo(TIMEZONE_NAME)).date().isoformat(), TIMEZONE_NAME
    except Exception:
        local = now_utc.astimezone()
        return local.date().isoformat(), str(local.tzinfo or "local")


def sanitize_epoch(value):
    """Keep only harmless scalar epoch identifiers; drop everything else."""
    if value is None:
        return None
    if isinstance(value, (str, int, float)) and not isinstance(value, bool):
        return value
    if isinstance(value, dict):
        out = {}
        for key in EPOCH_KEYS:
            v = value.get(key)
            if isinstance(v, (str, int, float)) and not isinstance(v, bool):
                out[key] = v
        return out or None
    return None


# ------------------------------------------------------------------- fetch
def http_get_json(url, token=None, timeout=15):
    headers = {"Accept": "application/json", "User-Agent": "icarus-profit-exporter/1.0"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read()
    except urllib.error.HTTPError as exc:
        raise ExportError(f"GET {url} failed: HTTP {exc.code}")
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise ExportError(f"GET {url} failed: {exc}")
    try:
        data = json.loads(body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        raise ExportError(f"GET {url}: response is not JSON")
    return data


def validate_base_url(base_url):
    parsed = urllib.parse.urlparse(base_url)
    if parsed.scheme != "http" or parsed.hostname not in ("127.0.0.1", "localhost", "::1"):
        raise ExportError(
            f"refusing non-loopback base URL {base_url!r}: the token must "
            "never leave this machine")
    return base_url.rstrip("/")


def fetch_all(base_url, token, timeout=15, getter=http_get_json):
    health = getter(f"{base_url}/healthz", token=None, timeout=timeout)
    if isinstance(health, dict) and health.get("ok") is False:
        raise ExportError("/healthz reports not ok")
    status = getter(f"{base_url}/status/public", token=token, timeout=timeout)
    performance = getter(f"{base_url}/api/performance", token=token, timeout=timeout)
    if not isinstance(status, dict):
        raise ExportError("/status/public: expected a JSON object")
    if not isinstance(performance, dict):
        raise ExportError("/api/performance: expected a JSON object")
    return status, performance


# ------------------------------------------------------------------ payload
def build_payload(status, performance, now_utc=None, max_age_seconds=900):
    """Validate raw endpoint payloads and build the sanitized export dict."""
    now_utc = now_utc or datetime.now(timezone.utc)

    server_now = parse_ts(status.get("now"), "/status/public.now")
    age = (now_utc - server_now).total_seconds()
    if age > max_age_seconds:
        raise ExportError(
            f"stale data: engine clock is {int(age)}s behind "
            f"(limit {max_age_seconds}s); refusing to export")
    if age < -300:
        raise ExportError("engine clock is >5m ahead of this machine; refusing")

    uptime = _require_number(status, "uptime_sec", "/status/public")
    equity = _require_number(status, "equity", "/status/public")
    capital = _require_number(status, "capital", "/status/public")
    net = _require_number(status, "net", "/status/public")
    live_profit = _require_number(status, "live_profit", "/status/public")
    open_profit = _require_number(status, "open_profit", "/status/public")
    positions = _require_int(status, "positions", "/status/public")
    assets = status.get("assets")
    if not isinstance(assets, list):
        raise ExportError("/status/public: missing/invalid list field 'assets'")
    if "equity_epoch" not in status:
        raise ExportError("/status/public: missing field 'equity_epoch'")

    realized_all = _require_number(performance, "realized_pnl", "/api/performance")
    closed_all = _require_int(performance, "closed_pieces", "/api/performance")
    daily_raw = performance.get("daily_activity")
    if not isinstance(daily_raw, list):
        raise ExportError("/api/performance: missing/invalid list field 'daily_activity'")

    daily = []
    for entry in daily_raw:
        if not isinstance(entry, dict):
            raise ExportError("/api/performance.daily_activity: entry is not an object")
        date = entry.get("date")
        if not isinstance(date, str) or len(date) != 10:
            raise ExportError("/api/performance.daily_activity: bad/missing date")
        try:
            datetime.strptime(date, "%Y-%m-%d")
        except ValueError:
            raise ExportError(f"/api/performance.daily_activity: bad date {date!r}")
        daily.append({
            "date_utc": date,
            "realized_pnl": round(_require_number(
                entry, "realized_pnl", "/api/performance.daily_activity"), 2),
            "closed_pieces": _require_int(
                entry, "closed_pieces", "/api/performance.daily_activity"),
            "partial_day": bool(entry.get("partial_day", False)),
        })
    daily.sort(key=lambda d: d["date_utc"])
    daily = daily[-7:]

    date_local, tz_label = local_date(now_utc)
    return {
        "schema": SCHEMA,
        "date_local": date_local,
        "timezone": tz_label,
        "as_of_utc": now_utc.astimezone(timezone.utc).isoformat(timespec="seconds"),
        "paper_only": True,
        "execution_authorized": False,
        "epoch": sanitize_epoch(status.get("equity_epoch")),
        "uptime_sec": round(uptime, 1),
        "capital": round(capital, 2),
        "equity": round(equity, 2),
        "net": round(net, 2),
        "epoch_closed_pnl": round(live_profit, 2),
        "open_pnl": round(open_profit, 2),
        "epoch_total_pnl": round(live_profit + open_profit, 2),
        "positions": positions,
        "assets_count": len(assets),
        "daily_realized_utc": daily,
        "realized_pnl_all_runs": round(realized_all, 2),
        "closed_pieces_all_runs": closed_all,
    }


# -------------------------------------------------------------------- write
def write_payload(payload, repo_dir):
    """Atomically write daily/YYYY-MM-DD.json and latest.json. Returns paths."""
    repo_dir = Path(repo_dir)
    daily_dir = repo_dir / "daily"
    daily_dir.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    targets = [daily_dir / f"{payload['date_local']}.json", repo_dir / "latest.json"]
    for target in targets:
        tmp = target.with_suffix(target.suffix + ".tmp")
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, target)
    return targets


def git_commit_push(repo_dir, date_local, runner=subprocess.run):
    """Commit+push only if the export files changed. Auth is left entirely
    to Git Credential Manager; no credentials appear here."""
    repo_dir = str(repo_dir)
    rel_paths = [f"daily/{date_local}.json", "latest.json"]

    def git(*args):
        result = runner(["git", "-C", repo_dir, *args],
                        capture_output=True, text=True, timeout=120)
        if result.returncode != 0:
            raise ExportError(
                f"git {' '.join(args)} failed: {(result.stderr or result.stdout).strip()}")
        return result.stdout

    git("add", "--", *rel_paths)
    staged = runner(["git", "-C", repo_dir, "diff", "--cached", "--quiet"],
                    capture_output=True, text=True, timeout=60)
    if staged.returncode == 0:
        return "no changes; nothing to commit"
    git("commit", "-m", f"paper profit {date_local}")
    git("push")
    return "committed and pushed"


def log_line(message, log_file=None):
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    line = f"{stamp} {message}"
    print(line, file=sys.stderr)
    if log_file:
        try:
            Path(log_file).parent.mkdir(parents=True, exist_ok=True)
            with open(log_file, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
        except OSError:
            pass  # stderr already carries it; logging must not mask the result


# ---------------------------------------------------------------------- main
def run(args, getter=http_get_json, now_utc=None, environ=None, runner=subprocess.run):
    environ = os.environ if environ is None else environ
    log_file = args.log_file
    try:
        token = environ.get(TOKEN_ENV, "").strip()
        if not token:
            raise ExportError(
                f"{TOKEN_ENV} is not set; set it as a user environment "
                "variable (viewer token preferred). Refusing to export.")
        base_url = validate_base_url(args.base_url)
        status, performance = fetch_all(base_url, token, timeout=args.timeout,
                                        getter=getter)
        payload = build_payload(status, performance, now_utc=now_utc,
                                max_age_seconds=args.max_age_seconds)
        if args.dry_run:
            print(json.dumps(payload, indent=2, sort_keys=True))
            return 0
        repo_dir = args.repo_dir or environ.get(REPO_DIR_ENV, "").strip()
        if not repo_dir:
            raise ExportError(
                f"no target directory: pass --repo-dir or set {REPO_DIR_ENV} "
                "to your local clone of the PRIVATE icarus-profit-export repo")
        if not Path(repo_dir).is_dir():
            raise ExportError(f"repo dir does not exist: {repo_dir}")
        targets = write_payload(payload, repo_dir)
        message = (f"exported {payload['date_local']} epoch_total_pnl="
                   f"{payload['epoch_total_pnl']} -> "
                   + ", ".join(str(t) for t in targets))
        if args.push:
            message += "; " + git_commit_push(repo_dir, payload["date_local"],
                                              runner=runner)
        log_line("OK " + message, log_file)
        return 0
    except ExportError as exc:
        log_line(f"FAIL {exc}", log_file)
        return 1


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Export sanitized daily paper-profit aggregates (fail-closed).")
    parser.add_argument("--repo-dir", default=None,
                        help=f"local clone of the PRIVATE export repo "
                             f"(or set {REPO_DIR_ENV})")
    parser.add_argument("--push", action="store_true",
                        help="git add/commit/push if the export changed")
    parser.add_argument("--dry-run", action="store_true",
                        help="print the JSON; write and push nothing")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL,
                        help=f"loopback dashboard URL (default {DEFAULT_BASE_URL})")
    parser.add_argument("--timeout", type=float, default=15)
    parser.add_argument("--max-age-seconds", type=int, default=900,
                        help="refuse to export if the engine clock is older than this")
    parser.add_argument("--log-file",
                        default=str(Path(__file__).resolve().parent / "export.log"),
                        help="local log file (default: export.log beside this script)")
    return parser.parse_args(argv)


def main(argv=None):
    return run(parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
