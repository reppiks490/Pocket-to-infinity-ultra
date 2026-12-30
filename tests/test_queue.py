"""Local evidence only. No provider, package or inventory access."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ultra import queue


class QueueTests(unittest.TestCase):
    def current(self):
        with patch("socket.socket", side_effect=AssertionError), \
                patch("subprocess.Popen", side_effect=AssertionError):
            result = queue.report(ROOT)
        self.assertTrue(result["ok"])
        self.assertFalse(any(v for k, v in result["policy"].items() if k.endswith("_allowed")))
        data = json.dumps(result, allow_nan=False)
        for forbidden in ("https://", "API_KEY", "Signup", "manifest ", str(ROOT)):
            self.assertNotIn(forbidden, data)
        return result

    def test_phase2(self):
        gateway = self.current()["phase2"]
        self.assertEqual(sum(gateway["reported_keyless"].values()), 13)
        self.assertEqual([i["potential_tools"] for i in gateway["free_key_priorities"]], [28, 14, 4, 41])
        self.assertEqual((gateway["potential_tools"], gateway["verified_here"]), (87, 0))

    def test_activation_crosswalk(self):
        data = self.current()
        batch = data["u2"]
        self.assertEqual((batch["phase1_count"], batch["phase3_count"]), (15, 5))
        self.assertEqual(batch["phase1_reported_records"], 106)
        items = {i["repo"]: i for i in batch["items"]}
        self.assertEqual(len(items), 20)
        self.assertEqual(sum(i["status"] == "reported_pass" for i in items.values()),17)
        self.assertEqual(batch["reported_registry_flips"],107)
        self.assertEqual(batch["activated_here"],0)
        self.assertEqual(items["microsoft/rd-agent"]["status"],"reported_fail")
        self.assertEqual(items["microsoft/autogen"]["license_gate"], "unverified_hold")
        self.assertEqual(data["phase1"]["exclusions"]["evilginx2"], "never_activate")
        self.assertIn("wheel_only", items["mem0ai/mem0"]["gates"])
        self.assertEqual({i["repo"] for i in data["phase3"]["items"] if "u2_outcome" in i},
                         {r for r, i in items.items() if i["source"] == "phase3"})

    def test_frontier(self):
        wave = self.current()["phase3"]
        rows = wave["items"]
        self.assertEqual([i["rank"] for i in rows], list(range(1, 51)))
        self.assertEqual(sum(i["reported_downloaded"] for i in rows), 50)
        self.assertEqual((wave["reported_quarantined"], wave["outside_downloaded_wave"]), (47, 0))
        self.assertEqual(wave["remaining_by_license_gate"],
                         dict(verify_before_reuse=0, unverified_hold=0, copyleft_study_only=0))
        self.assertEqual(sum(i["license_gate"] == "copyleft_study_only" for i in rows), 7)

    def test_disk_boundary(self):
        for delta in (-1, 0, 1):
            with patch.object(shutil, "disk_usage") as usage:
                usage.return_value.free = 40 * 1024**3 + delta
                self.assertEqual(self.current()["disk"]["stop_for_review"], delta <= 0)
                usage.assert_called_once_with(ROOT)
        with patch.object(shutil, "disk_usage", side_effect=OSError("marker")):
            self.refused(ROOT)

    def refused(self, root):
        result = queue.report(root)
        self.assertFalse(result["ok"])
        self.assertFalse(result["policy"]["activation_allowed"])
        self.assertNotIn("marker", json.dumps(result))
        self.assertTrue(set(result).isdisjoint({"u2", "phase1", "phase2", "phase3"}))

    def fixture(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name).resolve()
        for name in queue._PINS:
            path = root / name
            path.parent.mkdir(exist_ok=True)
            shutil.copyfile(ROOT / name, path)
        return root

    def test_tamper_missing_and_oversize(self):
        root = self.fixture()
        self.assertTrue(queue.report(root)["ok"])
        for name in queue._PINS:
            path = root / name
            original = path.read_bytes()
            for payload in (original + b"marker", b"\xff", b"x"*65537):
                path.write_bytes(payload)
                self.refused(root)
            path.unlink()
            self.refused(root)
            path.write_bytes(original)

    def test_linked_report(self):
        root = self.fixture()
        path = root / queue._U2
        path.unlink()
        try:
            path.symlink_to(ROOT / queue._U2)
        except OSError:
            self.skipTest("cannot create symlinks on this platform")
        self.refused(root)

    def test_inconsistency_even_if_repinned(self):
        root = self.fixture()
        for name, old, new in [(queue._FRONTIER, "NEW; wave-cloned quarantined", "NEW vs Pocket 9,326"),
                               (queue._GATEWAYS, "(41 remaining)", "(42 remaining)"),
                               (queue._U2, "0/0/47/56/0", "0/0/47/55/0"),
                               (queue._U2, "| 31 | microsoft/autogen", "| 30 | microsoft/autogen")]:
            path = root / name
            original = path.read_bytes()
            payload = original.replace(old.encode(), new.encode(), 1)
            self.assertNotEqual(original, payload)
            path.write_bytes(payload)
            with patch.dict(queue._PINS, {name: hashlib.sha256(payload).hexdigest()}):
                self.refused(root)
            path.write_bytes(original)


if __name__ == "__main__":
    unittest.main()
