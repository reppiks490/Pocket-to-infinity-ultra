"""Exercise local acceptance with synthetic inputs and temporary workspaces."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pocket_foundry.catalog import Catalog
from pocket_foundry.delivery import deliver
from pocket_foundry.engine import Engine
from pocket_foundry.store import Store


class LocalInbox(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = Catalog()

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "workspace.sqlite3"
        self.engine = Engine(self.path, self.catalog)
        self.addCleanup(self.engine.close)
        self.store = self.engine.store
        self.task = {"tool": "verify.equal", "args": {"actual": 56, "expected": 56}}
        self.q = {"id": self.engine.execute(self.task)["id"], "destination": "Test",
                  "audience": "Staff", "cost": 0}
        self.q["fingerprint"] = self.engine.dispatch(dict(self.q, action="preview"))["fingerprint"]

    def test_requires_current_approval_even_on_retry(self):
        with self.assertRaisesRegex(ValueError, "approval"):
            deliver(self.store, self.q)
        self.engine.dispatch(dict(self.q, action="approve"))
        result = deliver(self.store, self.q)
        self.assertFalse(result["duplicate"] or result["reconciled"] or result["sent"])
        for change in ({"destination": "Other"}, {"audience": "Public"}, {"cost": 1},
                       {"id": self.engine.execute(self.task)["id"]}, {"fingerprint": "wrong"},
                       {"simulate_timeout": "false"}):
            with self.assertRaises(ValueError):
                deliver(self.store, {**self.q, **change})
        with self.store.db:
            self.store.db.execute("DELETE FROM approvals")
        with self.assertRaisesRegex(ValueError, "approval"):
            deliver(self.store, self.q)

    def test_reconcile_after_lost_response_and_reopen(self):
        self.engine.dispatch(dict(self.q, action="approve"))
        reply = deliver(self.store, dict(self.q, simulate_timeout=True))
        self.assertTrue(reply["local_only"] and reply["reconciled"])
        self.assertFalse(reply["duplicate"] or reply["sent"])
        self.assertEqual(reply["run_id"], self.q["id"])
        self.engine.close()
        reopened = Store(self.path)
        with closing(reopened.db):
            retry = deliver(reopened, self.q)
            self.assertTrue(retry["duplicate"])
            self.assertEqual(retry["receipt"], reply["receipt"])
            self.assertEqual(reopened.db.execute("SELECT COUNT(*) FROM local_inbox").fetchone()[0], 1)
            self.assertEqual(reopened.db.execute(
                "SELECT COUNT(*) FROM events WHERE kind='local_delivery'").fetchone()[0], 1)

    def test_concurrent_delivery(self):
        self.engine.dispatch(dict(self.q, action="approve"))

        def attempt(n):
            store = Store(self.path)
            with closing(store.db):
                return deliver(store, dict(self.q, simulate_timeout=bool(n % 2)))

        with ThreadPoolExecutor(max_workers=4) as pool:
            replies = list(pool.map(attempt, range(8)))
        self.assertEqual(len({r["receipt"] for r in replies}), 1)
        self.assertEqual(sum(not r["duplicate"] for r in replies), 1)


if __name__ == "__main__":
    unittest.main()
