"""Offline end-to-end tests using only generated release parts."""
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def tar_bytes(members):
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode="w", format=tarfile.PAX_FORMAT) as archive:
        for path, value in members:
            info = tarfile.TarInfo(path)
            info.mode = 0o6777
            if isinstance(value, tuple):
                info.type, info.linkname = value
                archive.addfile(info)
            else:
                info.size = len(value)
                archive.addfile(info, io.BytesIO(value))
    return data.getvalue()


class RestoreTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.parts = self.root / "parts"
        self.parts.mkdir()
        self.dest = self.root / "body"
        self.sums = self.parts / "SHA256SUMS"

    def package(self, data, name="pocket.tar.gz", stem="part-", count=3):
        self.lines = [digest(data) + "  " + name]
        for i in reversed(range(count)):
            cell = data[i * len(data) // count:(i + 1) * len(data) // count]
            asset = f"{stem}{i}"
            (self.parts / asset).write_bytes(cell)
            self.lines.append(digest(cell) + " *" + asset)
        self.write_lines(self.lines)

    def write_lines(self, lines):
        self.sums.write_text("\n".join(lines) + "\n")

    def pack(self, *members):
        self.package(gzip.compress(tar_bytes(members)))

    def run_cli(self, *extra, fail=False, dry=False):
        proc = subprocess.run(
            [sys.executable, "-I", "-B", str(ROOT / "restore.py"),
             "--parts-dir", str(self.parts),
             *(["--verify-only"] if dry else ["--dest", str(self.dest)]), *extra],
            cwd=self.root, stdin=subprocess.DEVNULL, capture_output=True, timeout=15,
            env={"PATH": "/usr/bin:/bin", "HOME": str(self.root), "TMPDIR": str(self.root)})
        self.assertEqual(proc.returncode, int(fail), proc.stderr[:200])
        self.assertEqual(list(self.root.glob(".pocket-stage-*")), [])
        if fail:
            self.assertEqual(proc.stdout, b"")
            error = json.loads(proc.stderr)
            self.assertEqual(error["status"], "REFUSED")
            return error["reason"]
        result = json.loads(proc.stdout)
        self.assertFalse(result["executed"] or result["activated"])
        return result

    def rejected(self, *args):
        why = self.run_cli(*args, fail=True)
        self.assertFalse(os.path.lexists(self.dest))
        return why

    @unittest.skipUnless(Path("/usr/bin/zstd").is_file(), "requires the installed system zstd")
    def test_real_zstd_end_to_end_and_vanilla_venv_links(self):
        long_name = "references/" + "q" * 180
        py = "activated/sample/venv/bin/"
        payload = b"input" * 400000
        data = tar_bytes([
            ("./", (tarfile.DIRTYPE, "")),
            (py + "python", (tarfile.SYMTYPE, "python3")),
            (py + "python3", (tarfile.SYMTYPE, "/usr/bin/python3")),
            ("references/link", (tarfile.SYMTYPE, "../references/data")),
            ("references/data", payload),
            ("references/same", (tarfile.LNKTYPE, "references/data")),
            (long_name, b"long"),
            ("never.py", b"raise SystemExit(56)"),
        ])
        compressed = subprocess.check_output(["/usr/bin/zstd", "-cq"], input=data,
                                             env={"PATH": "/usr/bin:/bin"})
        self.package(compressed, "archive.tar.zst", "archive.tar.zst.part-", 12)
        report = self.run_cli("--manifest-sha256", digest(self.sums.read_bytes()))
        self.assertEqual(report["status"], "RESTORED_QUARANTINED")
        self.assertEqual(report["members"], 8)
        self.assertEqual(report["parts"], 12)
        self.assertEqual(report["links"], 4)
        self.assertEqual(report["symlink_readbacks"],3)
        self.assertEqual(report["hardlink_readbacks"],1)
        self.assertEqual(report["archive_bytes"], len(compressed))
        self.assertEqual((self.dest / "references/link").read_bytes(), payload)
        self.assertTrue((self.dest / "references/same").samefile(self.dest / "references/data"))
        self.assertEqual(os.readlink(self.dest / py / "python"), "python3")
        self.assertEqual((self.dest / long_name).read_bytes(), b"long")
        self.assertEqual((self.dest / "never.py").stat().st_mode & 0o7777, 0o700)
        self.assertFalse((self.parts / "archive.tar.zst").exists())

    def test_dry_run_only_hashes_preserves_previous_archive(self):
        data = b"integrity only, not an archive"
        self.package(data)
        old = self.parts / "pocket.tar.gz"
        old.write_bytes(b"keep")
        self.assertEqual(self.run_cli(dry=True)["status"], "VERIFIED_DIGESTS")
        self.assertFalse(self.dest.exists())
        self.rejected()
        self.assertEqual(old.read_bytes(), b"keep")

    def test_compressed_byte_budget_in_verify_and_restore(self):
        self.pack(("file", b"fixture"))
        size=sum((self.parts/f"part-{i}").stat().st_size for i in range(3))
        self.assertIn("archive byte budget",self.run_cli("--max-archive-bytes",str(size-1),dry=True,fail=True))
        self.assertIn("archive byte budget",self.rejected("--max-archive-bytes",str(size-1)))
        self.assertEqual(self.run_cli("--max-archive-bytes",str(size),dry=True)["archive_bytes"],size)
        self.assertEqual(self.run_cli("--max-archive-bytes",str(size))["archive_bytes"],size)
        self.assertEqual((self.dest/"file").read_bytes(),b"fixture")

    def test_corrupt_or_missing_part_named(self):
        self.pack(("data", b"x"))
        part = self.parts / "part-2"
        part.write_bytes(b"wrong")
        self.assertIn(part.name, self.rejected())
        part.unlink()
        self.assertIn(part.name, self.rejected())
        part.symlink_to(self.sums)
        self.assertIn(part.name, self.rejected())

    def test_both_digests_required_before_decompression(self):
        self.package(b"invalid archive")
        self.assertIn("manifest", self.rejected("--manifest-sha256", "0" * 64))
        self.write_lines([digest(b"no") + "  pocket.tar.gz", *self.lines[1:]])
        self.assertIn("whole-archive", self.rejected())
        self.write_lines(self.lines[1:])
        self.assertIn("exactly one", self.rejected())

    def test_swapped_parts_with_refreshed_part_hashes_cannot_match_whole(self):
        self.pack(("data", b"fixture"))
        first=self.parts/"part-0";second=self.parts/"part-1"
        a,b=first.read_bytes(),second.read_bytes()
        self.assertNotEqual(a,b)
        first.write_bytes(b);second.write_bytes(a)
        self.write_lines([self.lines[0],self.lines[1],digest(a)+" *part-1",digest(b)+" *part-0"])
        self.assertIn("whole-archive",self.run_cli(dry=True,fail=True))
        self.assertIn("whole-archive",self.rejected())

    def test_digest_receipt_does_not_qualify_truncated_archive(self):
        payload=gzip.compress(tar_bytes([("file",b"fixture")]))[:-5]
        self.package(payload)
        self.assertEqual(self.run_cli(dry=True)["status"],"VERIFIED_DIGESTS")
        self.rejected()
        self.pack(("file",b"fixture"))
        self.run_cli()
        self.assertEqual((self.dest/"file").read_bytes(),b"fixture")

    def test_manifest_pin_binds_exact_bytes_even_if_entries_equivalent(self):
        self.pack(("data",b"fixture"))
        initial=digest(self.sums.read_bytes())
        self.assertEqual(self.run_cli("--manifest-sha256",initial,dry=True)["manifest_sha256"],initial)
        self.write_lines([self.lines[0],*reversed(self.lines[1:])])
        replacement=digest(self.sums.read_bytes())
        self.assertNotEqual(initial,replacement)
        self.assertIn("manifest SHA-256 mismatch",self.run_cli("--manifest-sha256",initial,dry=True,fail=True))
        self.assertIn("manifest SHA-256 mismatch",self.rejected("--manifest-sha256",initial))
        report=self.run_cli("--manifest-sha256",replacement)
        self.assertTrue(report["manifest_pinned"])
        self.assertEqual(report["manifest_sha256"],replacement)
        self.assertEqual((self.dest/"data").read_bytes(),b"fixture")

    def test_malformed_or_ambiguous_manifest(self):
        self.pack(("data", b"x"))
        head, two, one, zero = self.lines
        for lines in ([head], [*self.lines, zero], [*self.lines, head.replace("pocket", "a")],
                      [head, zero, two], [head, one, two, zero.replace("part-", "x.part-")],
                      [*self.lines, zero.replace("part-0", "part-00")],
                      [head, zero.replace("part-0", "../part-0")],
                      [head, zero.replace("part-0", "/part-0")], [head, "h *part-0"]):
            with self.subTest(rows=len(lines)):
                self.write_lines(lines)
                self.rejected()
        self.rejected("--sums", "../SHA256SUMS")

    def test_refuse_overlay_or_symlink_destination(self):
        self.pack(("a", b"new"))
        self.dest.mkdir()
        old = self.dest / "a"
        old.write_bytes(b"keep")
        self.run_cli(fail=True)
        self.assertEqual(old.read_bytes(), b"keep")
        self.dest = self.root / "target"
        self.dest.symlink_to(old.parent)
        self.run_cli(fail=True)
        self.assertEqual(old.read_bytes(), b"keep")

    def test_unsafe_members_never_published(self):
        sym = tarfile.SYMTYPE
        for members in [
            [("../escape", b"x")], [("/abs", b"x")], [("p\\q", b"x")],
            [("same", b"x"), ("./same", b"replace")],
            [("a", (sym, "../escape"))],
            [("a", (sym, "b/../escape"))],
            [("a", (sym, "/usr/bin/python3"))],
            [("activated/a/venv/bin/python", (sym, "/usr/bin/other"))],
            [("a", (sym, "b")), ("a/input", b"overwrite")],
            [("a", (tarfile.LNKTYPE, "../escape"))],
            [("pipe", (tarfile.FIFOTYPE, ""))],
            [("dev", (tarfile.CHRTYPE, ""))],
        ]:
            with self.subTest(first=members[0][0]):
                self.pack(("normal", b"ok"), *members)
                self.rejected()
                self.assertFalse((self.root / "escape").exists())

    def test_bounds_and_untrusted_headers(self):
        self.pack(("a", b"012345"), ("b", b"1234"))
        self.assertIn("storage", self.rejected("--max-bytes", "9"))
        self.assertIn("members", self.rejected("--max-members", "1"))
        huge = tarfile.TarInfo("oversized")
        huge.type = tarfile.XHDTYPE
        huge.size = 2**30
        self.package(gzip.compress(huge.tobuf() + bytes(1024)))
        self.assertIn("metadata", self.rejected())

    def test_footer_and_decoder_failure_leave_no_output(self):
        tar = tar_bytes([("x", b"text")])
        for data in [gzip.compress(tar[:1024]), gzip.compress(tar[:1536]),
                     gzip.compress(tar + b"junk"), gzip.compress(tar)[:-5],
                     gzip.compress(tar[:1024] + bytes([1]) * 512 + bytes(1024))]:
            self.package(data)
            self.rejected()

    def test_concatenated_valid_gzip_archives_cannot_hide_second_body(self):
        first=gzip.compress(tar_bytes([("first",b"fixture")]))
        second=gzip.compress(tar_bytes([("second",b"fixture-two")]))
        self.package(first+second)
        self.assertEqual(self.run_cli(dry=True)["status"],"VERIFIED_DIGESTS")
        self.assertIn("tar padding",self.rejected())
        self.package(first)
        self.run_cli()
        self.assertEqual((self.dest/"first").read_bytes(),b"fixture")
        self.assertFalse((self.dest/"second").exists())

    def test_split_alpha_names(self):
        self.pack(("data", b"x"))
        for number, suffix in enumerate(("aa", "ab", "ac")):
            old = f"part-{number}"
            new = "pocket.tar.gz.part" + suffix
            (self.parts / old).rename(self.parts / new)
            self.lines = [line.replace(old, new) for line in self.lines]
        self.write_lines(self.lines)
        self.assertEqual(self.run_cli(dry=True)["parts"], 3)
        self.write_lines(self.lines[:-1])
        self.rejected()

    def test_optional_individual_file_verification(self):
        self.pack(("folder/data", b"x"), ("link", (tarfile.SYMTYPE, "folder/data")))
        files = self.parts / "files.sha256"
        entry = digest(b"x") + "  folder/data\n"
        for line in ("", entry.replace("folder/data", "../data"),
                     entry.replace("folder/data", "link"),
                     entry + entry, entry.replace(digest(b"x"), digest(b"y"))):
            files.write_text(line)
            self.rejected("--files-sums", files.name)
        files.write_text(entry)
        report = self.run_cli("--files-sums", files.name)
        self.assertEqual(report["listed_files"], 1)
        self.assertEqual(report["file_manifest_sha256"], digest(entry.encode()))

    def test_complete_regular_file_manifest_refuses_unlisted_file(self):
        self.pack(("folder/a",b"a"),("folder/b",b"b"),("alias",(tarfile.SYMTYPE,"folder/a")))
        f=self.parts/"files.sha256"
        f.write_text(digest(b"a")+"  folder/a\n")
        self.assertIn("unlisted regular file",self.rejected("--files-sums",f.name,"--require-complete-files"))
        f.write_text(digest(b"a")+"  folder/a\n"+digest(b"b")+"  folder/b\n")
        report=self.run_cli("--files-sums",f.name,"--require-complete-files",
                            "--files-manifest-sha256",digest(f.read_bytes()))
        self.assertEqual(report["listed_files"],2)
        self.assertEqual(report["regular_file_paths"],2)
        self.assertTrue(report["complete_regular_files"])
        self.assertTrue((self.dest/"alias").is_symlink())
        self.assertFalse(report["activated"] or report["executed"])

    def test_complete_file_manifest_checks_every_hardlink_path_without_rehashing_inode(self):
        self.pack(("file",b"same"),("alias",(tarfile.LNKTYPE,"file")))
        f=self.parts/"files.sha256"
        entry=digest(b"same")+"  file\n"
        f.write_text(entry+digest(b"wrong")+"  alias\n")
        self.assertIn("hash mismatch",self.rejected("--files-sums",f.name,"--require-complete-files"))
        f.write_text(entry+digest(b"same")+"  alias\n")
        report=self.run_cli("--files-sums",f.name,"--require-complete-files",
                            "--files-manifest-sha256",digest(f.read_bytes()),"--max-bytes","4")
        self.assertEqual(report["regular_file_paths"],2)
        self.assertEqual(report["hashed_regular_inodes"],1)
        self.assertEqual(report["hashed_file_bytes"],4)
        self.assertTrue(report["file_manifest_pinned"])
        self.assertEqual((self.dest/"file").stat().st_ino,(self.dest/"alias").stat().st_ino)

    def test_corrupt_registry_never_publishes_despite_correct_counts(self):
        path=self.root/"db"
        db=sqlite3.connect(path)
        try:
            db.executescript("CREATE TABLE records(idx,kind); INSERT INTO records VALUES(1,'local'); CREATE TABLE ancillary(x); INSERT INTO ancillary VALUES(1);")
            page_size=db.execute("PRAGMA page_size").fetchone()[0]
            page=db.execute("SELECT rootpage FROM sqlite_master WHERE name='ancillary'").fetchone()[0]
            db.commit()
        finally:db.close()
        with path.open("r+b") as f:
            f.seek((page-1)*page_size);f.write(b"\xff")
        self.pack(("index/catalog.sqlite",path.read_bytes()))
        self.assertIn("integrity",self.rejected("--expect-records","1","--expect-local","1","--expect-remote","0"))

    def test_declared_fk_violation_never_publishes_even_with_valid_hashes(self):
        path=self.root/"db"
        db=sqlite3.connect(path)
        try:
            db.executescript("CREATE TABLE records(idx,kind); INSERT INTO records VALUES(1,'local'); CREATE TABLE parent(id INTEGER PRIMARY KEY); CREATE TABLE ancillary(parent_id REFERENCES parent(id)); INSERT INTO ancillary VALUES(99);")
            db.commit()
            self.pack(("index/catalog.sqlite",path.read_bytes()))
            self.assertIn("foreign key",self.rejected("--expect-records","1","--expect-local","1"))
            db.execute("INSERT INTO parent VALUES(99)");db.commit()
        finally:db.close()
        self.pack(("index/catalog.sqlite",path.read_bytes()))
        result=self.run_cli("--expect-records","1","--expect-local","1")
        self.assertEqual(result["registry"]["total"],1)

    def test_inconsistent_index_never_publishes_even_with_valid_archive_hash(self):
        from contextlib import closing
        path=self.root/"db"
        with closing(sqlite3.connect(path)) as db,db:
            db.executescript("CREATE TABLE records(idx,kind); INSERT INTO records VALUES(1,'local'); CREATE TABLE ancillary(x TEXT); INSERT INTO ancillary VALUES('alpha'); CREATE INDEX ancillary_x ON ancillary(x);")
            page_size=db.execute("PRAGMA page_size").fetchone()[0]
            page=db.execute("SELECT rootpage FROM sqlite_master WHERE name='ancillary_x'").fetchone()[0]
        original=path.read_bytes()
        offset=(page-1)*page_size
        leaf=original[offset:offset+page_size]
        self.assertEqual(leaf.count(b"alpha"),1)
        path.write_bytes(original[:offset]+leaf.replace(b"alpha",b"omega")+original[offset+page_size:])
        with closing(sqlite3.connect(path)) as db:
            self.assertEqual(db.execute("PRAGMA quick_check(1)").fetchall(),[("ok",)])
            self.assertNotEqual(db.execute("PRAGMA integrity_check(1)").fetchall(),[("ok",)])
        self.pack(("index/catalog.sqlite",path.read_bytes()))
        self.assertIn("integrity",self.rejected("--expect-records","1","--expect-local","1"))
        self.pack(("index/catalog.sqlite",original))
        report=self.run_cli("--expect-records","1","--expect-local","1")
        self.assertEqual(report["registry"]["total"],1)
        self.assertEqual((self.dest/"index/catalog.sqlite").read_bytes(),original)

    def test_restore_receipt_discloses_registry_check_scope(self):
        from contextlib import closing
        path=self.root/"db"
        with closing(sqlite3.connect(path)) as db,db:
            db.executescript("CREATE TABLE records(idx,kind); INSERT INTO records VALUES(1,'local'); CREATE TABLE ancillary(x INTEGER CHECK(x>0)); PRAGMA ignore_check_constraints=ON; INSERT INTO ancillary VALUES(-1);")
        self.pack(("index/catalog.sqlite",path.read_bytes()))
        result=self.run_cli("--expect-records","1")
        self.assertEqual(result["status"],"RESTORED_QUARANTINED")
        self.assertEqual(result["registry_checks"],{"integrity_check":"ok","foreign_key_check":"ok","check_constraints":"not_verified"})
        self.assertEqual((self.dest/"index/catalog.sqlite").read_bytes(),path.read_bytes())
        self.dest=self.root/"alternate"
        result=self.run_cli()
        self.assertEqual(result["registry_checks"],{"integrity_check":"not_verified","foreign_key_check":"not_verified","check_constraints":"not_verified"})

    def test_invalid_registry_expectations_refuse_before_archive_read(self):
        # No archive manifest exists: invalid expected counts must fail first.
        for args in [("--expect-records","-1"),("--expect-local","-1"),("--expect-remote","-1"),
                     ("--expect-records","2","--expect-local","3"),
                     ("--expect-records","2","--expect-local","2","--expect-remote","1")]:
            with self.subTest(args=args):
                self.assertIn("registry expectation",self.rejected(*args))
        self.pack(("file",b"fixture"))
        self.assertEqual(self.run_cli()["status"],"RESTORED_QUARANTINED")

    def test_registry_counts_and_id_integrity(self):
        path = self.root / "db"
        db = sqlite3.connect(path)
        db.execute("CREATE TABLE records (idx,kind)")
        db.executemany("INSERT INTO records VALUES (?,?)", [(1, "local"), (2, "remote"), (2, "skill")])
        db.commit()
        self.pack(("index/catalog.sqlite", path.read_bytes()))
        self.assertIn("duplicate", self.rejected("--expect-records", "3"))
        db.execute("UPDATE records SET idx=3 WHERE kind='skill'")
        db.commit()
        db.close()
        self.pack(("index/catalog.sqlite", path.read_bytes()), ("index/catalog.sqlite-wal", b"dirty"))
        self.assertIn("checkpointed", self.rejected("--expect-records", "3"))
        self.pack(("index/catalog.sqlite", path.read_bytes()))
        self.assertIn("local", self.rejected("--expect-local", "2"))
        result = self.run_cli("--expect-records", "3", "--expect-local", "1", "--expect-remote", "1")
        self.assertEqual(result["registry"], {"total": 3, "local": 1, "remote": 1})
        self.assertEqual((self.dest / "index/catalog.sqlite").read_bytes(), path.read_bytes())


    def test_earlier_readback_mutation_is_refused_before_coverage_receipt(self):
        from unittest.mock import patch
        sys.path.insert(0,str(ROOT))
        import restore
        stage=self.root/"stage";stage.mkdir()
        (stage/"a").write_bytes(b"first")
        (stage/"b").write_bytes(b"second")
        manifest=self.parts/"files.sha256"
        manifest.write_text(digest(b"first")+"  a\n"+digest(b"second")+"  b\n")
        real=restore.regular
        def changing(path):
            if path==stage/"b":
                (stage/"a").write_bytes(b"other")
            return real(path)
        with patch.object(restore,"regular",side_effect=changing):
            with self.assertRaises(restore.Refusal) as err:
                restore.check_files(self.parts,manifest.name,stage,10,require_complete=True)
            self.assertIn("changed",str(err.exception))
        self.assertEqual((stage/"a").read_bytes(),b"other")


    def test_direct_restore_mode_does_not_ignore_unperformed_verification(self):
        from unittest.mock import patch
        from types import SimpleNamespace
        sys.path.insert(0,str(ROOT))
        import restore
        base=dict(max_archive_bytes=100,max_bytes=100,max_members=10,expect_records=None,expect_local=None,
                  expect_remote=None,parts_dir=self.parts,sums="SHA256SUMS",manifest_sha256=None,verify_only=True,
                  dest=None,files_sums=None,files_manifest_sha256=None,require_complete_files=False)
        for bad in ({"expect_records":1},{"files_sums":"files.sha256"},{"require_complete_files":True},
                    {"files_manifest_sha256":"0"*64},{"dest":self.dest},{"max_members":True},{"verify_only":"false"}):
            with self.subTest(fields=tuple(bad)),patch.object(restore,"manifest") as manifest:
                with self.assertRaises(restore.Refusal):restore.restore(SimpleNamespace(**(base|bad)))
                manifest.assert_not_called()
        self.pack(("file",b"fixture"))
        base.update(max_archive_bytes=100000)
        r=restore.restore(SimpleNamespace(**base))
        self.assertEqual(r["status"],"VERIFIED_DIGESTS")
        self.assertNotIn("registry",r)
        self.assertFalse(self.dest.exists())

if __name__ == "__main__":
    unittest.main()
