import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app  # noqa: E402


def yahoo_payload(price=7072.0):
    return {"chart": {"result": [{"meta": {
        "regularMarketPrice": price, "regularMarketChangePercent": -2.65,
        "regularMarketTime": 1796927465, "currency": "USD",
        "shortName": "E-Mini S&P 500 Dec 26"}}]}}


class FakeGitHub:
    def __init__(self, state):
        self.state = state
        self.rate_remaining = 42

    def get(self, path):
        if path.startswith("/actions/runs"):
            return {"workflow_runs": self.state["runs"]}
        if path.startswith("/pulls"):
            return self.state["pulls"]
        if path.startswith("/issues"):
            return self.state["issues"]
        if path.startswith("/commits"):
            return self.state["commits"]
        raise AssertionError(path)


def gh_state(failed_id=1, pr=10, issue=3, sha="a" * 40):
    return {
        "runs": [{"id": failed_id, "name": "ci", "conclusion": "failure",
                  "created_at": "2026-12-10T00:00:00Z", "html_url": "x"}],
        "pulls": [{"number": pr, "title": "PR", "draft": True, "updated_at": "t"}],
        "issues": [{"number": issue, "title": "Issue", "updated_at": "t"},
                   {"number": pr, "title": "PR as issue", "pull_request": {}}],
        "commits": [{"sha": sha, "commit": {"message": "msg\nbody",
                                             "committer": {"date": "t"}}}],
    }


class AppTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "test.sqlite3"
        self.conn = app.connect(self.db)
        self.config = app.load_config()

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def test_parse_yahoo(self):
        snap = app.parse_yahoo_chart(yahoo_payload(), self.config["symbols"][0])
        self.assertEqual(snap["symbol"], "ES")
        self.assertEqual(snap["price"], 7072.0)
        self.assertIn("front contract", snap["source_label"])

    def test_collect_once_with_fake_getter(self):
        def getter(url, **kw):
            return {}, yahoo_payload(123.5)
        ok, errors = app.collect_once(self.conn, self.config, getter=getter)
        self.assertEqual(len(ok), 8)
        self.assertEqual(errors, [])
        rows = self.conn.execute("SELECT COUNT(*) c FROM snapshots").fetchone()
        self.assertEqual(rows["c"], 8)

    def test_monitor_alerts_only_on_change(self):
        cfg = dict(self.config)
        _, created1 = app.monitor_once(self.conn, cfg, client=FakeGitHub(gh_state()))
        self.assertEqual(len(created1), 1)  # initialization only
        _, created2 = app.monitor_once(self.conn, cfg, client=FakeGitHub(gh_state()))
        self.assertEqual(created2, [])  # unchanged -> quiet
        _, created3 = app.monitor_once(
            self.conn, cfg,
            client=FakeGitHub(gh_state(failed_id=2, pr=11, issue=4, sha="b" * 40)))
        kinds = {r["kind"] for r in self.conn.execute("SELECT kind FROM alerts")}
        self.assertTrue({"workflow_failure", "new_pr", "new_issue", "new_commits"} <= kinds)
        self.assertEqual(len(created3), 4)

    def test_profit_parsers(self):
        self.assertEqual(
            app.parse_profit_content("date,daily_profit\n2026-12-09,125.50\n2026-12-10,-40\n"),
            [("2026-12-09", 125.5), ("2026-12-10", -40.0)])
        self.assertEqual(
            app.parse_profit_content(json.dumps([{"date": "2026-12-09", "pnl": "$1,000"}])),
            [("2026-12-09", 1000.0)])
        self.assertEqual(
            app.parse_profit_content('{"date":"2026-12-09","profit":5}\n{"date":"2026-12-10","profit":6}\n',
                                     fmt="jsonl"),
            [("2026-12-09", 5.0), ("2026-12-10", 6.0)])
        self.assertEqual(app.parse_profit_content("date,close\n2026-12-09,10\n"), [])

    def test_profit_no_source_is_honest_absence(self):
        rows, state = app.profit_once(self.conn, self.config)
        self.assertEqual((rows, state), ([], "no_source"))
        status = app.build_status(self.conn)
        self.assertEqual(status["profit"]["daily"], [])
        self.assertIn("No paper P", app.render_dashboard(status))

    def test_profit_configured_source(self):
        cfg = json.loads(json.dumps(self.config))
        cfg["paper_profit"]["repo_path"] = "data/paper_daily.csv"

        def getter(url):
            assert url.endswith("/data/paper_daily.csv")
            return 200, {}, b"date,daily_pnl\n2026-12-10,77.25\n"
        rows, state = app.profit_once(self.conn, cfg, getter=getter)
        self.assertEqual(state, "ok")
        self.assertEqual(rows, [("2026-12-10", 77.25)])

    def test_worker_report_job(self):
        job_id = app.enqueue_job(self.conn, "report")
        done = app.worker_once(self.conn, reports_dir=Path(self.tmp.name) / "reports")
        self.assertEqual(done, job_id)
        row = self.conn.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
        self.assertEqual(row["status"], "done")
        self.assertTrue(Path(row["result"]).exists())
        self.assertIsNone(app.worker_once(self.conn))

    def test_dashboard_serves_localhost(self):
        cfg = dict(self.config, dashboard_port=0)
        # serve() uses config port; bind ephemeral by monkeypatching port 0 support:
        server = app.serve(cfg, self.db)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=5) as r:
                payload = json.loads(r.read())
            self.assertTrue(payload["ok"])
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5) as r:
                self.assertIn("Icarus services", r.read().decode())
        finally:
            server.shutdown()


class FakeConnectorRunner:
    """Mock /opt/hatch/bin/github call-read-tool subprocess."""
    def __init__(self, payloads, returncode=0, stderr=""):
        self.payloads = payloads
        self.returncode = returncode
        self.stderr = stderr
        self.calls = []

    def __call__(self, argv, capture_output, text, timeout):
        self.calls.append(argv)
        tool = argv[argv.index("--name") + 1]
        payload = self.payloads.get(tool)
        envelope = {"ok": True, "tool_name": tool,
                    "result": {"content": [{"type": "text",
                                            "text": json.dumps(payload)}]}}
        class Proc:
            pass
        proc = Proc()
        proc.returncode = self.returncode
        proc.stdout = json.dumps(envelope) if self.returncode == 0 else ""
        proc.stderr = self.stderr
        return proc


def connector_payloads(pr=10, issue=3, sha="a" * 40):
    return {
        "list_pull_requests": [{"number": pr, "title": "PR", "draft": True,
                                "updated_at": "t"}],
        "list_issues": {"issues": [{"number": issue, "title": "Issue",
                                     "updated_at": "t"}],
                        "pageInfo": {"hasNextPage": False}, "totalCount": 1},
        "list_commits": [{"sha": sha, "commit": {"message": "msg\nbody",
                                                  "committer": {"date": "t"}}}],
    }


class RepoMonitorRepairTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "test.sqlite3"
        self.conn = app.connect(self.db)
        self.config = app.load_config()

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def _client(self, runner, rest_getter):
        return app.RepoMonitorClient(self.config, runner=runner,
                                     rest_getter=rest_getter)

    def test_connector_parsing_and_account_pinned(self):
        runner = FakeConnectorRunner(connector_payloads())
        client = self._client(runner, lambda url, **kw: ({}, {"workflow_runs": []}))
        summary, created = app.monitor_once(self.conn, self.config, client=client)
        self.assertEqual([p["number"] for p in summary["open_pulls"]], [10])
        self.assertEqual([i["number"] for i in summary["open_issues"]], [3])
        self.assertEqual(summary["latest_commits"][0]["sha"], "a" * 12)
        self.assertEqual(summary["workflow_status"], "ok")
        # Every connector call pinned to reppiks490's account id, nothing else.
        self.assertEqual(len(runner.calls), 3)
        for argv in runner.calls:
            self.assertEqual(argv[argv.index("--account") + 1],
                             "52796e9d0e2f4a70b3ce39227039c4f5")
            self.assertEqual(argv[1], "call-read-tool")

    def test_workflow_403_degraded_keeps_last_known(self):
        ok_getter = lambda url, **kw: ({"X-RateLimit-Remaining": "55"},
                                       {"workflow_runs": gh_state()["runs"]})
        client = self._client(FakeConnectorRunner(connector_payloads()), ok_getter)
        summary, _ = app.monitor_once(self.conn, self.config, client=client)
        self.assertEqual([r["id"] for r in summary["failed_runs"]], [1])

        def limited(url, **kw):
            raise urllib.error.HTTPError(
                url, 403, "rate limit exceeded",
                {"X-RateLimit-Remaining": "0", "X-RateLimit-Reset": "1893456000"},
                __import__("io").BytesIO(b'{"message":"API rate limit exceeded"}'))
        client2 = self._client(FakeConnectorRunner(connector_payloads()), limited)
        summary2, created2 = app.monitor_once(self.conn, self.config, client=client2)
        self.assertEqual(summary2["workflow_status"], "degraded")
        self.assertEqual([r["id"] for r in summary2["failed_runs"]], [1])  # last known
        self.assertIn("retry after 2030-01-01", summary2["degraded"][0])
        self.assertEqual(created2, [])  # no spurious alerts
        health = self.conn.execute(
            "SELECT * FROM health WHERE component='repo_monitor'").fetchone()
        self.assertIsNotNone(health["last_ok"])  # fresh, not stale
        self.assertIn("degraded", health["detail"])

    def test_backoff_skips_rest_until_reset(self):
        calls = []
        def counting(url, **kw):
            calls.append(url)
            return {}, {"workflow_runs": []}
        # Seed prior state with a future retry time.
        app.kv_set(self.conn, "repo_state", {
            "checked_at": "t", "failed_runs": [{"id": 9, "name": "ci"}],
            "open_pulls": [{"number": 10, "title": "PR", "draft": True, "updated_at": "t"}],
            "open_issues": [{"number": 3, "title": "Issue", "updated_at": "t"}],
            "latest_commits": [{"sha": "a" * 12, "message": "msg", "date": "t"}],
            "workflow_status": "degraded",
            "workflow_retry_after": "2999-01-01T00:00:00+00:00",
            "degraded": ["workflow runs rate limited"]})
        client = self._client(FakeConnectorRunner(connector_payloads()), counting)
        summary, created = app.monitor_once(self.conn, self.config, client=client)
        self.assertEqual(calls, [])  # REST not hammered during backoff
        self.assertEqual([r["id"] for r in summary["failed_runs"]], [9])
        self.assertEqual(created, [])

    def test_connector_rate_limit_degraded_no_state_overwrite(self):
        ok_getter = lambda url, **kw: ({}, {"workflow_runs": []})
        client = self._client(FakeConnectorRunner(connector_payloads()), ok_getter)
        app.monitor_once(self.conn, self.config, client=client)
        before = app.kv_get(self.conn, "repo_state")
        runner = FakeConnectorRunner({}, returncode=1,
                                     stderr="API rate limit exceeded for user")
        client2 = self._client(runner, ok_getter)
        summary, created = app.monitor_once(self.conn, self.config, client=client2)
        self.assertEqual(created, [])
        self.assertEqual(app.kv_get(self.conn, "repo_state"), before)
        health = self.conn.execute(
            "SELECT * FROM health WHERE component='repo_monitor'").fetchone()
        self.assertIn("degraded: rate limited", health["detail"])
        self.assertGreaterEqual(health["last_ok"], before["checked_at"])


if __name__ == "__main__":
    unittest.main()
