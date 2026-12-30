"""Local, generated tar streams only. No code from an archive is executed."""
from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import restore


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pack(records, fmt=tarfile.PAX_FORMAT):
    b = io.BytesIO()
    with tarfile.open(fileobj=b, mode="w", format=fmt) as tar:
        for name, data, kind in records:
            member = tarfile.TarInfo(name)
            member.mode = 0o7777
            member.type = kind
            if kind == tarfile.REGTYPE:
                member.size = len(data)
                tar.addfile(member, io.BytesIO(data))
            else:
                member.linkname = data
                tar.addfile(member)
    return b.getvalue()


FILE, DIR, LINK = tarfile.REGTYPE, tarfile.DIRTYPE, tarfile.SYMTYPE
DATA = [("./", "", DIR), ("./assets/one", b"one", FILE), ("assets/", "", DIR),
        ("bin/two", b"two", FILE), ("bin/alias", "../assets/one", LINK),
        ("app/a.py", b"raise AssertionError('never run me')\n", FILE)]


@unittest.skipUnless(sys.platform.startswith("linux") and Path(restore.ZSTD).is_file(),
                     "Linux with host zstd required")
class RestoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()
        self.parts = self.base / "parts"
        self.parts.mkdir()
        self.dest = self.base / "restored"
        self.sums = self.parts / "SHA256SUMS"
        self.install(pack(DATA))

    def install(self, raw, prefix="part-", bad_zstd=False):
        compressed = (raw if bad_zstd else subprocess.run(
            [restore.ZSTD, "-q", "-c"], input=raw, capture_output=True, check=True,
            env=restore.ENV, cwd="/", timeout=10).stdout)
        lines = [sha(compressed)+"  pocket.tar.zst"]
        width = len(compressed)//3
        for i, body in enumerate([compressed[:width], compressed[width:2*width], compressed[2*width:]]):
            name = prefix+str(i).zfill(3)
            (self.parts / name).write_bytes(body)
            lines.append(sha(body)+" *"+name)
        self.sums.write_text("\n".join(reversed(lines))+"\n")
        self.lines = lines
        self.expected = sha(compressed)

    def restore(self):
        return restore.restore(self.parts, self.dest)

    def check_private(self):
        self.assertFalse(os.path.lexists(self.dest))
        for parent in (self.base, self.parts):
            self.assertEqual(list(parent.glob(".pocket-restore-*")), [])

    def refused(self):
        with self.assertRaises((restore.Refused, tarfile.TarError, UnicodeError, OSError)):
            self.restore()
        self.check_private()

    def test_verify_only_and_private_restore(self):
        before = sorted(p.name for p in self.parts.iterdir())
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = restore.main(["--parts-dir", str(self.parts), "--verify-only"])
        self.assertEqual(code, 0)
        verified = json.loads(buf.getvalue())
        self.assertEqual(verified["status"], "VERIFIED")
        self.assertEqual(verified["sha256"], self.expected)
        self.assertEqual(verified["parts"], 3)
        self.assertEqual(verified["files"], 3)
        self.assertEqual(verified["symlinks"], 1)
        self.assertFalse(verified["executed"])
        self.check_private()
        result = self.restore()
        self.assertEqual(result["status"], "RESTORED_QUARANTINED")
        self.assertEqual((self.dest / "bin/alias").read_bytes(), b"one")
        self.assertEqual((self.dest / "bin/two").read_bytes(), b"two")
        self.assertEqual((self.dest / "app/a.py").stat().st_mode & 0o7777, 0o600)
        self.assertEqual((self.dest / "bin").stat().st_mode & 0o7777, 0o700)
        self.assertEqual(before, sorted(p.name for p in self.parts.iterdir()))

    def test_prefixed_numeric_stream_and_long_pax_name(self):
        name = "large/" + "x"*120
        data = bytes(range(256))*5000
        self.install(pack([(name, data, FILE)]), "pocket.tar.zst.part")
        with patch.object(restore, "CHUNK", 1024):
            self.assertEqual(self.restore()["payload_bytes"], len(data))
        self.assertEqual((self.dest / name).read_bytes(), data)

    def test_long_gnu_name(self):
        name = "y"*130
        self.install(pack([(name, b"value", FILE)], tarfile.GNU_FORMAT))
        self.restore()
        self.assertEqual((self.dest / name).read_bytes(), b"value")

    def test_bad_whole_or_part_blocks_before_decoder(self):
        with patch.object(restore, "decode", side_effect=AssertionError):
            self.sums.write_text(self.sums.read_text().replace(self.expected,"f"*64))
            with self.assertRaisesRegex(restore.Refused, "whole-archive hash mismatch"):
                self.restore()
            (self.parts / "part-001").write_bytes(b"bad")
            with self.assertRaisesRegex(restore.Refused, "hash mismatch for part part-001"):
                self.restore()
        self.check_private()

    def test_malformed_manifest_fails_closed(self):
        whole, first, second, third = self.lines
        cases = [[first], [whole], self.lines+[whole], self.lines+[first],
                 self.lines+[sha(b"x")+"  other.tar.zst"], [whole, first, third],
                 [whole, "bad  part-001"], [whole, first.replace("part-000","../part-000")],
                 [whole, first.replace("part-000","/part-000")],
                 self.lines+[sha(b"x")+"  part-0000"]]
        for index, entries in enumerate(cases):
            with self.subTest(index=index):
                self.sums.write_text("\n".join(entries))
                self.refused()

    def test_path_traversal_and_special_members(self):
        cases = [[("../escape", b"x", FILE)], [("/absolute", b"x", FILE)],
                 [("C:/drive", b"x", FILE)], [("a\\b", b"x", FILE)],
                 [("a", "b", tarfile.LNKTYPE)], [("fifo", "", tarfile.FIFOTYPE)],
                 [("d", "", tarfile.CHRTYPE)], [("a", b"x", FILE), ("./a", b"y", FILE)],
                 [("d/a", b"x", FILE), ("d", b"y", FILE)],
                 [("d", b"x", FILE), ("d/a", b"y", FILE)],
                 [("x"*140+"/../../escape", b"y", FILE)]]
        for i, entries in enumerate(cases):
            with self.subTest(index=i):
                self.install(pack([("first", b"before", FILE), *entries]))
                self.refused()
        self.assertFalse((self.base / "escape").exists())

    def test_links_and_link_ancestors(self):
        for entries in [[("a", "../outside", LINK)], [("a", "/outside", LINK)],
                        [("a", "missing", LINK)], [("a", "b", LINK), ("b", "a", LINK)],
                        [("a", "first", LINK), ("a/x", b"y", FILE)],
                        [("a", "b", LINK), ("b", "", DIR)]]:
            self.install(pack([("first", b"x", FILE), *entries]))
            self.refused()

    def test_corrupt_or_ambiguous_stream(self):
        raw = pack(DATA)
        for damaged in (raw[:1024], raw + b"extra", raw + raw, b"x"*512 + raw[512:],
                        bytes(10240), raw[:-1]):
            self.install(damaged)
            self.refused()
        self.install(b"not a compressed archive", bad_zstd=True)
        self.refused()

    def test_budgets(self):
        for name in ("MAX_FILE", "MAX_PART", "MAX_MANIFEST", "MAX_PARTS", "MAX_COMPRESSED",
                     "MAX_EXPANDED", "MAX_NAMES", "MAX_ENTRIES"):
            with self.subTest(name=name), patch.object(restore, name, 1):
                self.refused()

    def test_input_links(self):
        alias = self.base / "alias"
        alias.symlink_to(self.parts, target_is_directory=True)
        with self.assertRaises(OSError):
            restore.restore(alias, self.dest)
        item = self.parts / "part-002"
        target = item.rename(self.parts / "saved")
        item.symlink_to(target)
        self.refused()

    def test_existing_and_racing_destination(self):
        self.dest.mkdir()
        with self.assertRaisesRegex(restore.Refused, "destination exists"):
            self.restore()
        self.dest.rmdir()
        publish = restore.publish

        def race(src, dst):
            self.dest.mkdir()
            (self.dest / "existing").write_text("untouched")
            publish(src, dst)

        with patch.object(restore, "publish", side_effect=race):
            with self.assertRaises(restore.Refused):
                self.restore()
        self.assertEqual((self.dest / "existing").read_text(), "untouched")
        self.assertFalse((self.dest / "bin").exists())

    def test_interrupted_staging(self):
        with patch.object(restore, "publish", side_effect=KeyboardInterrupt), redirect_stderr(io.StringIO()):
            code = restore.main(["--parts-dir", str(self.parts), "--dest", str(self.dest)])
        self.assertEqual(code, 130)
        self.check_private()

    def test_optional_out_of_band_pin(self):
        with patch.object(restore, "assemble", side_effect=AssertionError):
            with self.assertRaisesRegex(restore.Refused, "independent pin"):
                restore.restore(self.parts, self.dest, expected_sha256="0"*64)
        verified = restore.restore(self.parts, expected_sha256=self.expected.upper(), verify_only=True)
        self.assertEqual(verified["sha256"], self.expected)
        self.check_private()

    def test_child_failure_after_valid_output_and_scrubbed_environment(self):
        real_child = subprocess.Popen

        class Failed:
            def __init__(self, *args, **kwargs):
                self.process = real_child(*args, **kwargs)
                self.stdout = self.process.stdout
                self.poll = self.process.poll
                self.kill = self.process.kill

            def wait(self, timeout):
                self.process.wait(timeout=timeout)
                return 1

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return self.process.__exit__(*args)

        with patch.object(restore.subprocess, "Popen", side_effect=Failed) as child:
            self.refused()
        self.assertEqual(child.call_args.kwargs["env"], restore.ENV)
        self.assertEqual(child.call_args.args[0][0], "/usr/bin/zstd")

    def test_empty_destination_race_and_symlink_parent(self):
        alias = self.base / "link"
        alias.symlink_to(self.base, target_is_directory=True)
        with self.assertRaises(OSError):
            restore.restore(self.parts, alias / "restored")
        self.check_private()
        original = restore.publish

        def race(stage, dest):
            self.dest.mkdir()
            original(stage, dest)

        with patch.object(restore, "publish", side_effect=race):
            with self.assertRaises(restore.Refused):
                self.restore()
        self.assertEqual(list(self.dest.iterdir()), [])

    def test_broken_inputs_are_never_decoded(self):
        with patch.object(restore, "decode", side_effect=AssertionError):
            self.install(b"not-zstd-at-all", bad_zstd=True)
            self.refused()
            (self.parts / "part-000").unlink()
            os.mkfifo(self.parts / "part-000")
            self.refused()

    def test_cli_requires_dest_and_no_parent_sums(self):
        with redirect_stderr(io.StringIO()):
            self.assertEqual(restore.main(["--parts-dir", str(self.parts)]), 1)
            self.assertEqual(restore.main(["--parts-dir", str(self.parts), "--verify-only",
                                           "--sums", "../unsafe"]), 1)
        self.check_private()


if __name__ == "__main__":
    unittest.main()
