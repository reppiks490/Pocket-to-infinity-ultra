"""Synthetic offline tests. No repository body or credentials required."""
import hashlib
import io
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import source
from reconcile import audit, read_tables


def image(sql=""):
    db = sqlite3.connect(":memory:")
    try:
        db.executescript("""
            CREATE TABLE records(idx INTEGER, kind TEXT, name TEXT);
            CREATE TABLE invoke_registry(idx INTEGER, kind TEXT, name TEXT, invoke_status TEXT,
                blocker TEXT, entrypoint TEXT, installed_path TEXT, download_status TEXT);
            CREATE TABLE ref_install(idx INTEGER, installed_status TEXT);
            INSERT INTO records VALUES (1,'local','local.test'),(2,'remote','remote.test'),
                (3,'tool','example'),(4,'repository','EXAMPLE'),(5,'skill','watch'),
                (6,'skill','review'),(7,'tool','online'),(8,'plugin','plugin'),
                (9,'adapter','local_smoke'),(10,'frontier','future');
            INSERT INTO invoke_registry VALUES
                (3,'tool','example','invocable_now_muse_native_or_connected','private-marker',NULL,NULL,NULL),
                (4,'repository','EXAMPLE','invocable_now_activated_venv',NULL,
                  '{"type":"activated_venv","smoke":"s","venv_python":"p"}',NULL,NULL),
                (5,'skill','watch','injection_flagged_do_not_load','private-marker',NULL,NULL,NULL),
                (6,'skill','review','vetted_metadata_only',NULL,NULL,NULL,NULL),
                (7,'tool','online','public_api_no_key','implementation info',NULL,NULL,NULL),
                (8,'plugin','plugin','downloaded_quarantined_pending_vet_activation',NULL,NULL,NULL,NULL),
                (9,'adapter','local_smoke','invocable_now','pending vet',
                  '[{"type":"python_venv","smoke":"s","python":"p"}]',NULL,NULL),
                (10,'frontier','future','after_connect_or_api_key',NULL,NULL,NULL,NULL);
            INSERT INTO ref_install SELECT idx,'example' FROM records WHERE idx>=3;
        """ + sql)
        return db.serialize()
    finally:
        db.close()


def tar_bytes(members):
    out = io.BytesIO()
    with tarfile.open(mode="w", fileobj=out) as tar:
        for name, data in members:
            info = tarfile.TarInfo(name)
            if data is None:
                info.type = tarfile.SYMTYPE
                info.linkname = "other"
                tar.addfile(info)
            else:
                info.size = len(data)
                tar.addfile(info, io.BytesIO(data))
    return out.getvalue()


class Reconciliation(unittest.TestCase):
    def report(self, sql=""):
        return audit(image(sql), {"kind": "synthetic"})

    def test_arithmetic_and_scope(self):
        x = self.report()
        self.assertEqual(x["observed"]["declared_total"], 6)
        self.assertEqual(x["observed"]["unambiguous_references"], 8)
        self.assertEqual(x["identity_status"], "reconciled")
        self.assertEqual(x["observed"]["rows_with_repeated_name"], 2)
        self.assertEqual(x["observed"]["matched_reference_status"]["blocked_on_connection"], 1)
        self.assertEqual(x["health_metadata"], {"shapes": {"venv_metadata": 2}, "distinct_venv_pairs": 1})
        self.assertEqual(x["review"]["notes_on_declared_records"]["conflicting_language_review"], 1)
        self.assertEqual(x["review"]["identity_and_coverage"]["blocked_without_reason"], 2)
        self.assertIsNone(x["execution"]["verified_executable_count"])
        self.assertEqual(x["execution"]["dispatched"], 0)
        self.assertNotIn("private-marker", json.dumps(x))

    def test_ambiguous_evidence_is_not_counted_twice(self):
        x = self.report("""
          INSERT INTO ref_install SELECT * FROM ref_install WHERE idx=4;
          INSERT INTO invoke_registry SELECT * FROM invoke_registry WHERE idx=4;
        """)
        self.assertEqual(x["review"]["identity_and_coverage"]["extra_search_rows_if_joined"], 3)
        self.assertEqual(x["tables"]["invoke_registry"]["duplicate_ids"], 1)
        self.assertIsNone(x["observed"]["declared_total"])
        self.assertIsNone(x["board_comparison"]["delta"])

    def test_orphans_unknown_and_missing_ids(self):
        for sql in (
            "DELETE FROM invoke_registry WHERE idx=3",
            "UPDATE invoke_registry SET name='other' WHERE idx=9",
            "UPDATE invoke_registry SET kind='foreign' WHERE idx=6",
            "UPDATE invoke_registry SET idx=99 WHERE idx=4",
            "UPDATE records SET idx=NULL WHERE idx=3",
            "UPDATE records SET idx=-1 WHERE idx=4",
            "INSERT INTO records VALUES (2,'local','x')",
            "UPDATE invoke_registry SET idx=1 WHERE idx=5",
            "UPDATE records SET name='   ' WHERE idx=1",
        ):
            with self.subTest(sql=sql):
                self.assertIsNone(self.report(sql)["observed"]["declared_total"])

    def test_exact_states_and_redaction(self):
        x = self.report("UPDATE invoke_registry SET invoke_status='invocable_now_private-marker' WHERE idx=3")
        self.assertEqual(x["observed"]["declared_total"], 5)
        self.assertEqual(x["observed"]["registry_status_by_row"]["other_or_unrecognized"], 1)
        self.assertNotIn("private-marker", json.dumps(x))

    def test_policy_conflict_and_invalid_entry_are_distinct(self):
        x = self.report("""UPDATE invoke_registry SET installed_path='mlfinlab',entrypoint='bad json'
                           WHERE idx=4;""")
        self.assertEqual(x["review"]["policy"]["policy_held_declared_invocable"], 1)
        self.assertEqual(x["health_metadata"]["shapes"]["malformed"], 1)
        self.assertEqual(x["execution"]["activations"], 0)

    def test_refuse_invalid_or_nonordinary_schema(self):
        for raw in [b"broken", image()[:-5], image("DROP TABLE records"),
                    image("CREATE VIEW extra AS SELECT 1"), image("DROP TABLE ref_install"),
                    image("ALTER TABLE records DROP COLUMN name")]:
            with self.assertRaises(source.Refusal):
                read_tables(raw)

    def test_standalone_unchanged_and_sidecars_blocked(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "body #?.sqlite"
            raw = image()
            path.write_bytes(raw)
            self.assertEqual(source.local_catalog(path)[0], raw)
            run = [sys.executable, "-I", "-B", str(HERE / "audit.py"), "--catalog", str(path)]
            for extra, status in (([], 0), (["--expect-board"], 4)):
                res = subprocess.run(run + extra, capture_output=True, timeout=10)
                self.assertEqual(res.returncode, status, res.stderr)
                self.assertEqual(json.loads(res.stdout)["source"]["catalog_sha256"], hashlib.sha256(raw).hexdigest())
                self.assertNotIn(b"private-marker", res.stdout + res.stderr)
            self.assertEqual(path.read_bytes(), raw)
            link = path.with_suffix(".link")
            link.symlink_to(path)
            with self.assertRaises(source.Refusal):
                source.local_catalog(link)
            Path(str(path)+"-wal").touch()
            res = subprocess.run(run, capture_output=True, timeout=10)
            self.assertEqual(res.returncode, 2)
            self.assertNotIn(str(path).encode(), res.stderr)
            self.assertFalse(res.stdout)


class Snapshot(unittest.TestCase):
    def test_boundary_and_corruption(self):
        body = b"abcdefghij"
        sha = hashlib.sha256(body).hexdigest()
        parts = [hashlib.sha256(x).hexdigest() for x in (b"abcd", b"efgh", b"ij")]
        stats = source.verify_bytes(io.BytesIO(body), sha, 3, 4, parts)
        self.assertEqual(stats["final_slice_bytes"], 2)
        for bad in (b"", body[:-2], body + b"!" * 3, body[::-1], body.replace(b"e", b"E")):
            with self.assertRaises(source.Refusal):
                source.verify_bytes(io.BytesIO(bad), sha, 3, 4, parts)
        with self.assertRaises(source.Refusal):
            source.verify_bytes(io.BytesIO(body), "0"*64, 3, 4, parts)

    def test_fixed_target_and_no_link_following(self):
        path = "index/catalog.sqlite"
        member = (path, image())
        raw, stats = source.catalog_from_tar(io.BytesIO(tar_bytes([("other", b"ignore"), member])))
        self.assertEqual(raw, member[1])
        self.assertEqual(stats["members_seen"], 2)
        for invalid in ([(path, None)], [member, member], [member, (path+"-wal", b"data")],
                        [("index", None), member], [("index//catalog.sqlite", b"DB")],
                        [("tmp/catalog.sqlite", b"DB")]):
            with self.assertRaises(source.Refusal):
                source.catalog_from_tar(io.BytesIO(tar_bytes(invalid)))

    def test_manifest_constraints(self):
        with tempfile.TemporaryDirectory() as tmp:
            sums = Path(tmp) / "SHA256SUMS"
            lines = [source.ARCHIVE_SHA+"  "+source.FILE] + [
                f"{i:064x}  {source.FILE}.part{i:04d}" for i in range(501)]
            sums.write_text("\n".join(lines[::-1]))
            self.assertEqual(source.read_manifest(sums)[23], f"{23:064x}")
            for invalid in [lines[1:], lines[:-1], lines+[lines[1]], lines+["x"], ["0"*64+"  "+source.FILE]+lines[1:]]:
                sums.write_text("\n".join(invalid))
                with self.assertRaises(source.Refusal):
                    source.read_manifest(sums)

    def test_real_zstd_stream_and_hash_first(self):
        raw = image()
        stream = tar_bytes([("index/catalog.sqlite", raw)])
        data = subprocess.run(["zstd", "-q", "-c"], input=stream, capture_output=True, check=True).stdout
        with tempfile.TemporaryDirectory() as tmp, patch.object(source, "PART_COUNT", 1):
            path = Path(tmp) / "tiny.tar.zst"
            path.write_bytes(data)
            with patch.object(source.subprocess, "Popen", side_effect=AssertionError("decoder started before hash")):
                with self.assertRaisesRegex(source.Refusal, "digest mismatch"):
                    source.snapshot(path)
            with patch.object(source, "ARCHIVE_SHA", hashlib.sha256(data).hexdigest()):
                actual, stats = source.snapshot(path)
                self.assertEqual(actual, raw)
                self.assertEqual(stats["compressed_bytes"], len(data))


if __name__ == "__main__":
    unittest.main(verbosity=2)
