import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import export_daily_profit as exporter  # noqa: E402

NOW = datetime(2026, 12, 10, 18, 52, 0, tzinfo=timezone.utc)  # 12:52 CST


def status_payload(**overrides):
    payload = {
        "now": NOW.isoformat(),
        "uptime_sec": 28.0 * 3600,
        "equity": 18690292,
        "capital": 17500000,
        "net": 1190292,
        "live_profit": 86563.40,
        "open_profit": 12399.00,
        "positions": 12,
        "equity_epoch": {"id": "epoch-1", "started_at": "2026-12-09T04:52:00Z",
                         "symbols": ["NQ", "ES"]},
        "equity_series": [[1, 17500000], [2, 18690292]],
        "assets": [{"symbol": f"A{i}"} for i in range(35)],
    }
    payload.update(overrides)
    return payload


def performance_payload(**overrides):
    payload = {
        "realized_pnl": 86563.40,
        "closed_pieces": 109,
        "last_close_ts": NOW.isoformat(),
        "win_rate": 0.55,
        "max_drawdown": -12000.0,
        "daily_activity": [
            {"date": f"2026-12-{day:02d}", "realized_pnl": day * 100.0,
             "closed_pieces": day, "partial_day": day == 10}
            for day in range(1, 11)
        ],
    }
    payload.update(overrides)
    return payload


def fake_getter(status=None, performance=None, fail_status=False):
    def getter(url, token=None, timeout=15):
        if url.endswith("/healthz"):
            assert token is None
            return {"ok": True}
        assert token == "test-token"
        if url.endswith("/status/public"):
            if fail_status:
                raise exporter.ExportError(f"GET {url} failed: HTTP 401")
            return status if status is not None else status_payload()
        if url.endswith("/api/performance"):
            return performance if performance is not None else performance_payload()
        raise AssertionError(url)
    return getter


class ExporterTests(unittest.TestCase):
    def make_args(self, tmp, **overrides):
        argv = ["--repo-dir", str(Path(tmp) / "repo"),
                "--log-file", str(Path(tmp) / "export.log")]
        args = exporter.parse_args(argv)
        for key, value in overrides.items():
            setattr(args, key, value)
        return args

    def run_exporter(self, args, getter):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = exporter.run(args, getter=getter, now_utc=NOW,
                                environ={"ICARUS_EXPORT_TOKEN": "test-token"})
        return code, out.getvalue(), err.getvalue()

    def test_schema_mapping_from_photo_numbers(self):
        payload = exporter.build_payload(status_payload(), performance_payload(),
                                         now_utc=NOW)
        self.assertEqual(payload["schema"], "icarus.daily-paper-profit.v1")
        self.assertEqual(payload["date_local"], "2026-12-10")
        self.assertTrue(payload["paper_only"])
        self.assertFalse(payload["execution_authorized"])
        self.assertEqual(payload["equity"], 18690292)
        self.assertEqual(payload["capital"], 17500000)
        self.assertEqual(payload["epoch_closed_pnl"], 86563.40)
        self.assertEqual(payload["open_pnl"], 12399.00)
        self.assertEqual(payload["epoch_total_pnl"], 98962.40)
        self.assertEqual(payload["positions"], 12)
        self.assertEqual(payload["assets_count"], 35)
        self.assertEqual(payload["realized_pnl_all_runs"], 86563.40)
        self.assertEqual(payload["closed_pieces_all_runs"], 109)
        # Last 7 UTC days only, oldest first, partial flag preserved.
        self.assertEqual(len(payload["daily_realized_utc"]), 7)
        self.assertEqual(payload["daily_realized_utc"][0]["date_utc"], "2026-12-04")
        self.assertEqual(payload["daily_realized_utc"][-1],
                         {"date_utc": "2026-12-10", "realized_pnl": 1000.0,
                          "closed_pieces": 10, "partial_day": True})
        # Aggregate-only: no symbols / position detail anywhere.
        blob = json.dumps(payload)
        self.assertNotIn("NQ", blob)
        self.assertNotIn("symbols", blob)
        self.assertNotIn("equity_series", blob)

    def test_writes_daily_and_latest(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            code, _, _ = self.run_exporter(self.make_args(tmp), fake_getter())
            self.assertEqual(code, 0)
            daily = repo / "daily" / "2026-12-10.json"
            latest = repo / "latest.json"
            self.assertTrue(daily.is_file())
            self.assertEqual(daily.read_text(), latest.read_text())
            self.assertEqual(json.loads(latest.read_text())["epoch_total_pnl"],
                             98962.40)

    def test_fail_closed_on_401_writes_no_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            code, _, err = self.run_exporter(
                self.make_args(tmp), fake_getter(fail_status=True))
            self.assertEqual(code, 1)
            self.assertIn("401", err)
            self.assertFalse((repo / "latest.json").exists())
            self.assertFalse((repo / "daily").exists())

    def test_fail_closed_on_missing_field_and_stale(self):
        bad = status_payload()
        del bad["live_profit"]
        with self.assertRaises(exporter.ExportError):
            exporter.build_payload(bad, performance_payload(), now_utc=NOW)
        stale = status_payload(
            now=(NOW - timedelta(hours=2)).isoformat())
        with self.assertRaises(exporter.ExportError):
            exporter.build_payload(stale, performance_payload(), now_utc=NOW)
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            code, _, _ = self.run_exporter(self.make_args(tmp),
                                           fake_getter(status=bad))
            self.assertEqual(code, 1)
            self.assertFalse((repo / "latest.json").exists())

    def test_missing_token_and_non_loopback_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            args = self.make_args(tmp)
            with redirect_stderr(io.StringIO()):
                code = exporter.run(args, getter=fake_getter(), now_utc=NOW,
                                    environ={})
            self.assertEqual(code, 1)
            args = self.make_args(tmp, base_url="http://example.com:8791")
            code, _, err = self.run_exporter(args, fake_getter())
            self.assertEqual(code, 1)
            self.assertIn("non-loopback", err)

    def test_dry_run_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            args = self.make_args(tmp, dry_run=True, push=True)
            code, out, _ = self.run_exporter(args, fake_getter())
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out)["epoch_total_pnl"], 98962.40)
            self.assertEqual(list(repo.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
