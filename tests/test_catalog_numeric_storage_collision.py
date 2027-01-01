"""Catalog evidence must count numeric-equal storage collisions before inspection."""
import pathlib
import sqlite3
import tempfile
import unittest
from contextlib import closing
from unittest.mock import patch
import pocket

class CatalogNumericCollision(unittest.TestCase):
    def run_fixture(self,duplicate=None):
        with tempfile.TemporaryDirectory() as tmp:
            db=pathlib.Path(tmp)/"catalog.sqlite"
            with closing(sqlite3.connect(db)) as conn,conn:
                conn.executescript("""
                CREATE TABLE records(idx,kind,name);
                CREATE TABLE invoke_registry(idx,kind,name,installed_path,invoke_status,entrypoint);
                INSERT INTO records VALUES(3,'remote','fixture-one'),(4,'remote','fixture-two');
                INSERT INTO invoke_registry VALUES
                    (3,'remote','fixture-one','','invocable_now',''),
                    (4,'remote','fixture-two','','invocable_now','');
                """)
                if duplicate in ("records","both"):
                    conn.execute("INSERT INTO records VALUES(3.0,'remote','fixture-one')")
                if duplicate in ("invoke_registry","both"):
                    conn.execute("INSERT INTO invoke_registry VALUES(3.0,'remote','fixture-one','','invocable_now','')")
            before=db.read_bytes()
            with patch.object(pocket,"DB",db),patch.object(pocket.core,"manifest",return_value={"tools":[{"pack":"fixture"}],"digest":"synthetic"}),patch.object(pocket.core,"node_runtime",return_value=None),patch.object(pocket.activation,"inspect",side_effect=lambda row,_:{"dir":str(row["idx"])}) as inspect:
                report=pocket.inventory()
            self.assertEqual(db.read_bytes(),before)
            self.assertEqual(report["catalog_status"],"ready")
            return report,[c.args[0]["idx"] for c in inspect.call_args_list]
    def test_mixed_integer_real_identity_never_claims_match_or_inspects(self):
        for table in ("records","invoke_registry","both"):
            with self.subTest(table=table):
                report,inspected=self.run_fixture(table)
                r=report["registry"]
                self.assertEqual(r["identity_matched_rows"],1)
                self.assertEqual(r["identity_unmatched_or_ambiguous_rows"],r["rows"]-1)
                self.assertEqual(r["distinct_valid_smoke_paths"],1)
                self.assertEqual(inspected,[4])
                # Storage health remains separate from route binding equality.
                self.assertEqual(r["record_invalid_id_rows"],1 if table in ("records","both") else 0)
                self.assertEqual(r["record_distinct_valid_ids"],2)
    def test_unique_integer_storage_preserves_positive_inspection_scope(self):
        report,inspected=self.run_fixture()
        self.assertEqual(report["registry"]["identity_matched_rows"],2)
        self.assertEqual(report["registry"]["distinct_valid_smoke_paths"],2)
        self.assertEqual(inspected,[3,4])
