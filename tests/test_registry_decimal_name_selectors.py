"""Exact stored names and CLI selector grammar are independent evidence."""
import pathlib,sqlite3,tempfile,unittest
from contextlib import closing
import registry_audit as audit
import registry_compatibility as compat

class DecimalNameSelectors(unittest.TestCase):
    def check(self,rows,expected):
        with tempfile.TemporaryDirectory() as tmp:
            paths=[pathlib.Path(tmp)/str(i) for i in range(2)]
            for p in paths:
                with closing(sqlite3.connect(p)) as db,db:
                    db.executescript("CREATE TABLE records(idx,kind,name COLLATE NOCASE); CREATE TABLE invoke_registry(idx,kind,name COLLATE NOCASE); CREATE TABLE ref_install(idx);")
                    for table in ("records","invoke_registry"):
                        db.executemany("INSERT INTO "+table+" VALUES(?,?,?)",rows)
            a=audit.audit(paths[0]); c=compat.compare_compatibility(paths)
            self.assertEqual(a["status"],"CONSISTENT")
            self.assertEqual(a["name_selector"]["record_decimal_names_as_numeric_ids"],expected[0])
            self.assertEqual(a["name_selector"]["record_decimal_names_rejected"],expected[1])
            self.assertEqual(a["name_selector"]["invoke_decimal_names_as_numeric_ids"],expected[0])
            self.assertEqual(a["name_selector"]["invoke_decimal_names_rejected"],expected[1])
            self.assertEqual(c["stages"][0]["name_selector_limited"],bool(sum(expected)))
            self.assertEqual(c["status"],"REVIEW" if sum(expected) else "OBSERVED_STRUCTURE_AND_HISTORY_CHECKED")
            self.assertFalse(c["execution_authorized"])
    def test_ascii_decimal_names_do_not_encode_literal_name_selection(self):
        self.check([(1,"local","2"),(2,"remote","002"),(3,"local","3")],(3,0))
    def test_non_ascii_and_overlength_decimal_names_rejected_by_id_grammar(self):
        self.check([(1,"local","١"),(2,"local","1234567890123456789"),(3,"remote","０")],(0,3))
    def test_nondecimal_names_remain_literal(self):
        self.check([(1,"local","2a"),(2,"remote","²"),(3,"local","+3")],(0,0))
