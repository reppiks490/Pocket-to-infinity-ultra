import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app  # noqa: E402
import profit_ingest  # noqa: E402

PAYLOAD = {
    "schema": "icarus.daily-paper-profit.v1",
    "date_local": "2026-12-10",
    "timezone": "America/Chicago",
    "as_of_utc": "2026-12-10T23:00:00+00:00",
    "paper_only": True,
    "execution_authorized": False,
    "epoch_total_pnl": 98962.40,
    "equity": 18690292,
    "daily_realized_utc": [
        {"date_utc": "2026-12-09", "realized_pnl": 500.25,
         "closed_pieces": 40, "partial_day": False},
        {"date_utc": "2026-12-10", "realized_pnl": 1000.0,
         "closed_pieces": 10, "partial_day": True},
    ],
}


class ProfitIngestTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.conn = app.connect(Path(self.tmp.name) / "test.sqlite3")
        self.config = app.load_config()

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def test_parse_payload(self):
        self.assertEqual(profit_ingest.parse_daily_profit_payload(PAYLOAD),
                         [("2026-12-09", 500.25), ("2026-12-10", 1000.0)])
        bad = dict(PAYLOAD, paper_only=False)
        with self.assertRaises(ValueError):
            profit_ingest.parse_daily_profit_payload(bad)
        bad = dict(PAYLOAD, schema="something-else")
        with self.assertRaises(ValueError):
            profit_ingest.parse_daily_profit_payload(bad)

    def test_profit_once_local_directory(self):
        repo = Path(self.tmp.name) / "icarus-profit-export"
        repo.mkdir()
        (repo / "latest.json").write_text(json.dumps(PAYLOAD))
        cfg = json.loads(json.dumps(self.config))
        cfg["paper_profit"]["repo_path"] = str(repo)
        rows, state = app.profit_once(self.conn, cfg)
        self.assertEqual(state, "ok")
        self.assertEqual(rows, [("2026-12-09", 500.25), ("2026-12-10", 1000.0)])
        stored = [dict(r) for r in self.conn.execute(
            "SELECT date, profit FROM profit_daily ORDER BY date")]
        self.assertEqual(stored, [{"date": "2026-12-09", "profit": 500.25},
                                  {"date": "2026-12-10", "profit": 1000.0}])
        status = app.build_status(self.conn)
        self.assertEqual(status["profit"]["state"]["epoch_total_pnl"], 98962.40)

    def test_profit_once_local_file(self):
        export_file = Path(self.tmp.name) / "latest.json"
        export_file.write_text(json.dumps(PAYLOAD))
        cfg = json.loads(json.dumps(self.config))
        cfg["paper_profit"]["repo_path"] = str(export_file)
        rows, state = app.profit_once(self.conn, cfg)
        self.assertEqual((len(rows), state), (2, "ok"))


if __name__ == "__main__":
    unittest.main()
