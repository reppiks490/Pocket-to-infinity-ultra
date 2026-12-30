"""Synthetic, disposable catalog snapshots only."""
import hashlib
import pathlib
import sqlite3
import tempfile
import unittest
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import registry_audit as audit

class RegistryAudit(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = pathlib.Path(temp.name)
        self.db = self.root / "catalog.sqlite"
        self.write("""CREATE TABLE records(idx,kind,name);
        CREATE TABLE invoke_registry(idx,kind,name);
        CREATE TABLE ref_install(idx);
        INSERT INTO records VALUES(1,'local','one'),(2,'remote','two');
        INSERT INTO invoke_registry VALUES(1,'local','one'),(2,'remote','two');
        INSERT INTO ref_install VALUES(2);""")
    def write(self, sql):
        db = sqlite3.connect(self.db)
        try:
            db.executescript(sql)
            db.commit()
        finally:
            db.close()
    def test_clean_and_unchanged_bytes(self):
        before = hashlib.sha256(self.db.read_bytes()).digest()
        r = audit.audit(self.db)
        self.assertEqual(r["status"], "CONSISTENT")
        self.assertEqual(r["tables"]["records"]["rows"], 2)
        self.assertEqual(r["relations"]["invoke_matched_ids"], 2)
        self.assertFalse(r["execution_verified"])
        self.assertEqual(hashlib.sha256(self.db.read_bytes()).digest(), before)
        self.assertEqual(list(self.root.iterdir()), [self.db])
    def test_duplicates_orphan_mismatch(self):
        self.write("""INSERT INTO ref_install VALUES(2),(77);
        INSERT INTO invoke_registry VALUES(1,'local','different'),(99,'remote','orphan');
        DELETE FROM invoke_registry WHERE idx=2;""")
        r = audit.audit(self.db)
        self.assertEqual(r["status"], "REVIEW")
        self.assertEqual(r["tables"]["invoke_registry"]["duplicate_ids"], 1)
        self.assertEqual(r["tables"]["ref_install"]["duplicate_ids"], 1)
        self.assertEqual(r["relations"]["invoke_orphan_ids"], 1)
        self.assertEqual(r["relations"]["ref_orphan_ids"], 1)
        self.assertEqual(r["relations"]["records_without_invoke_ids"], 1)
        self.assertEqual(r["relations"]["invoke_identity_mismatch_ids"], 1)
    def test_invalid_ids_and_identity(self):
        self.write("INSERT INTO records VALUES(NULL,'local','x'),('1','local','y'),(-2,'local','z'),(4,NULL,'');")
        r = audit.audit(self.db)
        self.assertEqual(r["status"], "REVIEW")
        self.assertEqual(r["tables"]["records"]["invalid_id_rows"], 3)
        self.assertEqual(r["tables"]["records"]["invalid_identity_rows"], 1)
    def test_missing_table_refused(self):
        self.write("DROP TABLE invoke_registry;")
        with self.assertRaises(audit.AuditRefusal): audit.audit(self.db)
    def test_view_refused(self):
        self.write("DROP TABLE invoke_registry; CREATE VIEW invoke_registry AS SELECT * FROM records;")
        with self.assertRaises(audit.AuditRefusal): audit.audit(self.db)
    def test_symlink_and_sidecar_refused(self):
        link = self.root / "alias.sqlite"
        link.symlink_to(self.db)
        with self.assertRaises(audit.AuditRefusal): audit.audit(link)
        (self.root / "catalog.sqlite-wal").write_bytes(b"synthetic")
        with self.assertRaises(audit.AuditRefusal): audit.audit(self.db)
    def test_missing_file_not_created(self):
        missing = self.root / "missing.sqlite"
        with self.assertRaises(audit.AuditRefusal): audit.audit(missing)
        self.assertFalse(missing.exists())
    def test_empty_catalog_not_consistent(self):
        self.write("DELETE FROM records; DELETE FROM invoke_registry; DELETE FROM ref_install;")
        self.assertEqual(audit.audit(self.db)["status"], "REVIEW")
    def test_case_sensitive_identity(self):
        self.write("UPDATE invoke_registry SET name='ONE' WHERE idx=1;")
        self.assertEqual(audit.audit(self.db)["relations"]["invoke_identity_mismatch_ids"], 1)

    def test_invisible_or_control_only_identity(self):
        self.write("UPDATE records SET name=char(9) WHERE idx=1;"
                   "UPDATE invoke_registry SET name=char(9) WHERE idx=1;"
                   "UPDATE records SET kind=char(160) WHERE idx=2;"
                   "UPDATE invoke_registry SET kind=char(160) WHERE idx=2;")
        r = audit.audit(self.db)
        self.assertEqual(r["status"], "REVIEW")
        self.assertEqual(r["tables"]["records"]["invalid_identity_rows"], 2)
        self.assertEqual(r["tables"]["invoke_registry"]["invalid_identity_rows"], 2)

    def test_embedded_nul_and_controls_refused_as_identity(self):
        self.write("UPDATE records SET name='test'||char(0)||'suffix' WHERE idx=1;"
                   "UPDATE invoke_registry SET name='test'||char(0)||'suffix' WHERE idx=1;")
        r = audit.audit(self.db)
        self.assertEqual(r["status"], "REVIEW")
        self.assertEqual(r["tables"]["records"]["invalid_identity_rows"], 1)
        self.assertEqual(r["tables"]["invoke_registry"]["invalid_identity_rows"], 1)

    def test_exact_name_ambiguity_counts_without_disclosing_names(self):
        self.write("ALTER TABLE records RENAME TO previous_records;"
                   "CREATE TABLE records(idx,kind,name COLLATE NOCASE);"
                   "INSERT INTO records SELECT * FROM previous_records;"
                   "ALTER TABLE invoke_registry RENAME TO previous_invoke;"
                   "CREATE TABLE invoke_registry(idx,kind,name COLLATE NOCASE);"
                   "INSERT INTO invoke_registry SELECT * FROM previous_invoke;"
                   "INSERT INTO records VALUES(3,'remote','one'),(4,'local','ONE');"
                   "INSERT INTO invoke_registry VALUES(3,'remote','one'),(4,'local','ONE');")
        report = audit.audit(self.db)
        self.assertEqual(report["name_resolution"]["ambiguous_invoke_names"], 1)
        self.assertEqual(report["name_resolution"]["ambiguous_bound_names"], 1)
        self.assertEqual(report["status"], "CONSISTENT")
        self.assertNotIn("one", report["name_resolution"])

    def test_missing_relation_coverage_split_by_exact_kind(self):
        self.write("INSERT INTO records VALUES(3,'skill','reference'),(4,'local','missing route'),(5,'LOCAL','case variant');"
                   "INSERT INTO ref_install VALUES(3);")
        report = audit.audit(self.db)
        self.assertEqual(report["relations"]["records_without_invoke_ids"], 3)
        self.assertEqual(report["coverage"], {"bound_record_ids":3,"bound_without_invoke_ids":1,
                                               "reference_record_ids":2,"reference_without_ref_ids":1,"bound_reference_overlap_ids":0})
        self.assertEqual(report["status"], "REVIEW")


    def test_duplicate_conflicting_kind_disclosed_as_overlap(self):
        self.write("INSERT INTO records VALUES(1,'skill','one');")
        report=audit.audit(self.db)
        self.assertEqual(report["status"],"REVIEW")
        self.assertEqual(report["coverage"]["bound_reference_overlap_ids"],1)

    def test_snapshot_receipt_binds_exact_bytes_not_just_counts(self):
        first=audit.audit(self.db)
        self.assertEqual(first["snapshot_sha256"],hashlib.sha256(self.db.read_bytes()).hexdigest())
        self.assertEqual(first["snapshot_bytes"],self.db.stat().st_size)
        self.write("UPDATE records SET name='uno' WHERE idx=1; UPDATE invoke_registry SET name='uno' WHERE idx=1;")
        second=audit.audit(self.db)
        self.assertEqual(first["tables"],second["tables"])
        self.assertEqual(second["status"],"CONSISTENT")
        self.assertNotEqual(first["snapshot_sha256"],second["snapshot_sha256"])
        self.assertEqual(second["snapshot_sha256"],hashlib.sha256(self.db.read_bytes()).hexdigest())

    def test_snapshot_mutation_before_digest_refused(self):
        from unittest.mock import patch
        real=audit.digest_snapshot
        def changed(path,expected):
            self.write("UPDATE records SET name='mutation' WHERE idx=1")
            return real(path,expected)
        with patch.object(audit,"digest_snapshot",side_effect=changed):
            with self.assertRaises(audit.AuditRefusal):audit.audit(self.db)

    def test_missing_reference_row_prevents_consistent_verdict(self):
        self.write("INSERT INTO records VALUES(3,'skill','reference');"
                   "INSERT INTO invoke_registry VALUES(3,'skill','reference');")
        report = audit.audit(self.db)
        self.assertEqual(report["relations"]["records_without_invoke_ids"], 0)
        self.assertEqual(report["coverage"]["reference_without_ref_ids"], 1)
        self.assertEqual(report["status"], "REVIEW")
        self.write("INSERT INTO ref_install VALUES(3);")
        self.assertEqual(audit.audit(self.db)["status"], "CONSISTENT")

    def test_unread_table_corruption_cannot_pass_structural_audit(self):
        self.write("CREATE TABLE ancillary(x); INSERT INTO ancillary VALUES(1);")
        from contextlib import closing
        with closing(sqlite3.connect(self.db)) as db:
            page_size=db.execute("PRAGMA page_size").fetchone()[0]
            rootpage=db.execute("SELECT rootpage FROM sqlite_master WHERE name='ancillary'").fetchone()[0]
        with self.db.open("r+b") as file:
            file.seek((rootpage-1)*page_size)
            file.write(b"\xff")
        with self.assertRaises(audit.AuditRefusal) as err:
            audit.audit(self.db)
        self.assertIn("integrity",str(err.exception))

    def test_declared_foreign_key_violation_cannot_pass_audit(self):
        self.write("CREATE TABLE parent(id INTEGER PRIMARY KEY);"
                   "CREATE TABLE ancillary(parent_id REFERENCES parent(id));"
                   "INSERT INTO ancillary VALUES(99);")
        with self.assertRaises(audit.AuditRefusal) as err:audit.audit(self.db)
        self.assertIn("foreign key",str(err.exception))
        self.write("INSERT INTO parent VALUES(99)")
        self.assertEqual(audit.audit(self.db)["status"],"CONSISTENT")

    def test_stale_index_cannot_pass_structural_audit(self):
        self.write("CREATE TABLE ancillary(x TEXT); INSERT INTO ancillary VALUES('alpha');"
                   "CREATE INDEX ancillary_x ON ancillary(x);")
        self.assertEqual(audit.audit(self.db)["status"],"CONSISTENT")
        from contextlib import closing
        with closing(sqlite3.connect(self.db)) as db:
            page_size=db.execute("PRAGMA page_size").fetchone()[0]
            rootpage=db.execute("SELECT rootpage FROM sqlite_master WHERE name='ancillary_x'").fetchone()[0]
        with self.db.open("r+b") as file:
            offset=(rootpage-1)*page_size
            file.seek(offset)
            page=file.read(page_size)
            self.assertEqual(page.count(b"alpha"),1)
            file.seek(offset)
            file.write(page.replace(b"alpha",b"omega"))
        with closing(sqlite3.connect(self.db)) as db:
            self.assertEqual(db.execute("PRAGMA quick_check(1)").fetchall(),[("ok",)])
            self.assertNotEqual(db.execute("PRAGMA integrity_check(1)").fetchall(),[("ok",)])
        with self.assertRaises(audit.AuditRefusal) as err:
            audit.audit(self.db)
        self.assertIn("integrity",str(err.exception))

    def test_readonly_check_constraint_limitation_is_explicit(self):
        self.write("CREATE TABLE ancillary(x INTEGER CHECK(x>0));"
                   "PRAGMA ignore_check_constraints=ON; INSERT INTO ancillary VALUES(-1);")
        from contextlib import closing
        with closing(sqlite3.connect(self.db)) as db:
            self.assertNotEqual(db.execute("PRAGMA integrity_check(1)").fetchall(),[("ok",)])
        with closing(sqlite3.connect(self.db.as_uri()+"?mode=ro&immutable=1",uri=True)) as db:
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("PRAGMA query_only=ON")
            self.assertEqual(db.execute("PRAGMA integrity_check(1)").fetchall(),[("ok",)])
        result=audit.audit(self.db)
        self.assertEqual(result["status"],"CONSISTENT")
        self.assertEqual(result["sqlite_checks"],{"integrity_check":"ok","foreign_key_check":"ok",
                                                   "check_constraints":"not_verified"})
        self.assertFalse(result["execution_verified"])

    def test_same_bytes_different_storage_class_is_identity_mismatch(self):
        self.write("UPDATE invoke_registry SET name=CAST(name AS BLOB) WHERE idx=1;"
                   "UPDATE records SET kind=CAST(kind AS BLOB) WHERE idx=2;")
        r=audit.audit(self.db)
        self.assertEqual(r["status"],"REVIEW")
        self.assertEqual(r["relations"]["invoke_identity_mismatch_ids"],2)
        self.assertEqual(r["tables"]["records"]["invalid_identity_rows"],1)
        self.assertEqual(r["tables"]["invoke_registry"]["invalid_identity_rows"],1)
        self.write("UPDATE invoke_registry SET name=CAST(name AS TEXT) WHERE idx=1;"
                   "UPDATE records SET kind=CAST(kind AS TEXT) WHERE idx=2;")
        self.assertEqual(audit.audit(self.db)["relations"]["invoke_identity_mismatch_ids"],0)
        self.assertEqual(audit.audit(self.db)["status"],"CONSISTENT")

    def test_duplicate_identity_reconciliation_remains_bounded(self):
        self.write("""
            WITH RECURSIVE n(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM n WHERE x<2500)
            INSERT INTO records SELECT 1,'local','one' FROM n;
            WITH RECURSIVE n(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM n WHERE x<2500)
            INSERT INTO invoke_registry SELECT 1,'local','one' FROM n;
            UPDATE records SET name='other' WHERE rowid=(SELECT max(rowid) FROM records);
        """)
        before = hashlib.sha256(self.db.read_bytes()).digest()
        report = audit.audit(self.db)
        self.assertEqual(report["status"], "REVIEW")
        self.assertEqual(report["relations"]["invoke_identity_mismatch_ids"], 1)
        self.assertEqual(report["tables"]["records"]["duplicate_surplus_rows"],2500)
        self.assertEqual(report["tables"]["invoke_registry"]["duplicate_surplus_rows"],2500)
        self.assertEqual(hashlib.sha256(self.db.read_bytes()).digest(), before)
        self.write("UPDATE records SET name='one' WHERE idx=1")
        self.assertEqual(audit.audit(self.db)["relations"]["invoke_identity_mismatch_ids"],0)

    def test_reduced_identity_union_matches_pairwise_oracle(self):
        import random
        rng = random.Random(19)
        from contextlib import closing
        with closing(sqlite3.connect(self.db)) as db:
            db.execute("DELETE FROM records")
            db.execute("DELETE FROM invoke_registry")
            values = [None, "local", "LOCAL", b"local", 1, 1.0, "", "other"]
            for table in ("records", "invoke_registry"):
                db.executemany(f"INSERT INTO {table} VALUES(?,?,?)", [
                    (rng.randrange(60), rng.choice(values), rng.choice(values))
                    for _ in range(180)
                ])
            db.commit()
            expected = db.execute(
                "SELECT count(DISTINCT i.idx) FROM invoke_registry i JOIN records r ON r.idx=i.idx "
                "WHERE typeof(i.idx)='integer' AND i.idx>=0 AND typeof(r.idx)='integer' "
                "AND (typeof(i.kind)!=typeof(r.kind) OR typeof(i.name)!=typeof(r.name) "
                "OR CAST(i.kind AS BLOB) IS NOT CAST(r.kind AS BLOB) "
                "OR CAST(i.name AS BLOB) IS NOT CAST(r.name AS BLOB))").fetchone()[0]
        self.assertEqual(audit.audit(self.db)["relations"]["invoke_identity_mismatch_ids"], expected)

    def test_foreign_key_receipt_distinguishes_vacuous_check_from_declared_relationships(self):
        first=audit.audit(self.db)
        self.assertEqual(first["foreign_key_scope"],{"declared_constraints":0,"status":"none_declared"})
        self.write("CREATE TABLE parent(a INTEGER,b INTEGER,PRIMARY KEY(a,b));"
                   "CREATE TABLE child(a INTEGER,b INTEGER,FOREIGN KEY(a,b) REFERENCES parent(a,b));"
                   "CREATE TABLE second(a INTEGER,b INTEGER,FOREIGN KEY(a,b) REFERENCES parent(a,b));"
                   "INSERT INTO parent VALUES(1,2); INSERT INTO child VALUES(1,2);")
        second=audit.audit(self.db)
        self.assertEqual(second["foreign_key_scope"],{"declared_constraints":2,"status":"checked"})
        self.assertEqual(second["sqlite_checks"]["foreign_key_check"],"ok")
        self.assertFalse(second["execution_verified"])

    def test_numeric_lookup_ceiling_is_separate_from_storage_identity(self):
        self.write("INSERT INTO records VALUES(999999999999999999,'local','within'),"
                   "(1000000000000000000,'remote','above');"
                   "INSERT INTO invoke_registry VALUES(999999999999999999,'local','within'),"
                   "(1000000000000000000,'remote','above');")
        report=audit.audit(self.db)
        self.assertEqual(report["status"],"CONSISTENT")
        self.assertEqual(report["numeric_lookup"],{"max_ascii_digits":18,"record_ids_above_limit":1,
                            "invoke_ids_above_limit":1,"status":"limited"})
        self.assertEqual(report["tables"]["records"]["invalid_id_rows"],0)
        self.write("DELETE FROM records WHERE idx=1000000000000000000;"
                   "DELETE FROM invoke_registry WHERE idx=1000000000000000000;")
        self.assertEqual(audit.audit(self.db)["numeric_lookup"],{"max_ascii_digits":18,
                              "record_ids_above_limit":0,"invoke_ids_above_limit":0,"status":"within_limit"})
