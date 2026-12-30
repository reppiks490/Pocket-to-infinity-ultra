"""Offline synthetic checks. No remote content or live download links required."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from orbit import parts as p


class Parts(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.root = Path(home.name)
        self.directory = self.root / "staging"
        self.directory.mkdir()
        self.access = self.root / "ACCESS.md"
        self.manifest = self.root / "snapshot" / "SHA256SUMS"
        self.manifest.parent.mkdir()
        self.chunks = [b'abcd', b'efgh', b'ij']
        mock = patch.multiple(p, COUNT=3, SIZE=4, PIN=sha256(b"abcdefghij").hexdigest())
        mock.start()
        self.addCleanup(mock.stop)
        self.lines = [f"- {p.ARCHIVE}.part{i:04} (expires 2099-02-03T04:05:06+00:00): "
                      "https:" f"//muse.ai/fixture-{i}?label=do-not-copy" for i in range(3)]
        self.write(self.lines)
        self.manifest.write_text(f"{p.PIN}  {p.ARCHIVE}\n" + "".join(
            f"{sha256(str(i).encode()).hexdigest()}  {p.ARCHIVE}.part{i:03}\n" for i in range(13)))
        for i in [2, 0, 1]:
            self.chunk(i).write_bytes(self.chunks[i])

    def chunk(self, i):
        return self.directory / f"{p.ARCHIVE}.part{i:04}"

    def write(self, rows):
        self.access.write_text(f"Snapshot {chr(96)}{p.SNAPSHOT}{chr(96)}, 3 chunks of 50MiB.\n"
                               f"Linked so far: {len(rows)}/3.\n"
                               f"Verify whole-archive SHA-256 = {chr(96)}{p.PIN}{chr(96)}\n"
                               + "\n".join(rows) + "\n")

    def check(self, status, *, local=True):
        report = p.inspect(self.root, self.directory if local else None)
        self.assertEqual(report["status"], status)
        text = json.dumps(report)
        for hidden in ("https", "fixture-", "do-not-copy", str(self.root), "muse.ai"):
            self.assertNotIn(hidden, text)
        self.assertEqual((report["restored"], report["executed"], report["network_calls"]), (False, False, 0))
        return report

    def test_whole_digest_and_no_download(self):
        with patch("socket.socket", side_effect=AssertionError("network forbidden")):
            report = self.check("READY_FOR_LOCAL_CHECK", local=False)
            self.assertIsNone(report["local"])
            self.assertEqual(report["links"]["latest_expiry_utc"], "2099-02-03T04:05:06Z")
            self.assertEqual(report["manifest"]["older_parts"], 13)
            self.assertEqual(report["manifest"]["usable_per_chunk_checksums"], 0)
            local = self.check("VERIFIED")["local"]
            self.assertTrue(local["verified"])
            self.assertEqual(local["bytes"], 10)
            self.assertEqual(local["observed_sha256"], sha256(b"abcdefghij").hexdigest())

    def test_partial_gap_and_empty(self):
        self.chunk(1).unlink()
        self.write([self.lines[0], self.lines[2]])
        report = self.check("INCOMPLETE")
        self.assertEqual(report["links"]["missing"], ["0001"])
        self.assertEqual(report["links"]["contiguous_prefix"], 1)
        self.assertEqual(report["local"]["missing"], ["0001"])
        self.assertEqual(report["local"]["observed_sha256"], sha256(b"abcdij").hexdigest())
        self.assertFalse(report["local"]["verified"])
        self.assertEqual(report["local"]["digest_scope"], "present_parts_in_order")
        self.chunk(0).unlink()
        self.chunk(2).unlink()
        empty = self.check("INCOMPLETE")["local"]
        self.assertEqual(empty["missing"], ["0000-0002"])
        self.assertIsNone(empty["observed_sha256"])

    def test_partial_digest_cannot_verify(self):
        self.chunk(1).unlink()
        with patch.object(p, "PIN", sha256(b"abcdij").hexdigest()):
            local = p.inspect(self.root, self.directory)["local"]
            self.assertEqual(local["observed_sha256"], p.PIN)
            self.assertFalse(local["verified"])

    def test_mismatch_and_sizes(self):
        self.chunk(1).write_bytes(b"xxxx")
        self.assertFalse(self.check("HASH_MISMATCH")["local"]["verified"])
        self.chunk(1).write_bytes(b"xyz")
        self.assertIn("local_invalid", self.check("INVALID")["issues"])
        self.chunk(1).write_bytes(b"efgh")
        for bad in (b"", b"12345"):
            self.chunk(2).write_bytes(bad)
            self.check("INVALID")
        self.chunk(2).write_bytes(b"ij")
        self.chunk(3).write_bytes(b"x")
        self.check("INVALID")

    def test_redacted_checkout(self):
        self.access.unlink()
        report = self.check("UNAVAILABLE", local=False)
        self.assertIsNone(report["links"])
        self.manifest.unlink()
        self.assertEqual(self.check("UNAVAILABLE", local=False)["issues"],
                         ["links_unavailable", "manifest_unavailable"])

    def test_mixed_snapshot_refs(self):
        for old in (p.PIN, p.SNAPSHOT, "3/3", "50MiB"):
            self.write(self.lines)
            self.access.write_text(self.access.read_text().replace(old, "incorrect"))
            self.assertIn("links_invalid", self.check("INVALID", local=False)["issues"])
        self.write(self.lines)
        text = self.manifest.read_text()
        for bad in (text.replace(p.PIN, "f"*64), text.replace("part012", "part001"),
                    text.replace("part012", "part0012"), text+"bad\n"):
            self.manifest.write_text(bad)
            self.assertIn("manifest_invalid", self.check("INVALID", local=False)["issues"])

    def test_expired_and_malformed_dates(self):
        self.write([self.lines[0].replace("2099", "2001"), *self.lines[1:]])
        self.assertEqual(self.check("INCOMPLETE", local=False)["links"]["expired"], 1)
        for old, new in (("2099-02", "2099-14"), ("muse.ai/", "muse.ai.bad/"), ("0000", "0050")):
            self.write([self.lines[0].replace(old, new), *self.lines[1:]])
            self.assertEqual(self.check("INVALID", local=False)["links"]["malformed"], 1)

    def test_duplicate_index_and_target(self):
        self.write(self.lines + self.lines[:1])
        self.assertEqual(self.check("INVALID")["links"]["duplicate_indices"], ["0000"])
        self.write([self.lines[0].replace("fixture-0", "fixture-2"), *self.lines[1:]])
        self.assertEqual(self.check("INVALID")["links"]["duplicate_targets"], [["0000", "0002"]])

    def test_symlink_hardlink_and_mixed_layout(self):
        for name in ("part000", "part0001.tmp"):
            bad = self.directory / (p.ARCHIVE + "." + name)
            bad.write_bytes(b"other")
            self.check("INVALID")
            bad.unlink()
        self.chunk(0).unlink()
        self.chunk(0).symlink_to(self.chunk(1))
        self.check("INVALID")
        self.chunk(0).unlink()
        os.link(self.chunk(1), self.chunk(0))
        self.check("INVALID")
        self.chunk(0).unlink()
        self.chunk(0).write_bytes(b"abcd")
        alias = self.root / "alias"
        alias.symlink_to(self.directory, target_is_directory=True)
        self.assertEqual(p.inspect(self.root, alias)["status"], "INVALID")
        self.access.unlink()
        self.access.symlink_to(self.manifest)
        self.check("INVALID", local=False)

    def test_change_during_read(self):
        original = os.read

        def changed(fd, size):
            result = original(fd, size)
            if result == b"efgh":
                self.chunk(0).write_bytes(b"mutated")
            return result

        with patch("os.read", side_effect=changed):
            report = self.check("INVALID")
            self.assertIsNone(report["local"])


if __name__ == "__main__":
    unittest.main()
