"""Literal discovery must mask numerically equal noninteger conflicts."""
import pathlib
import sqlite3
import sys
import tempfile
import types
import unittest
from contextlib import closing
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import pocket

class SearchNumericStorage(unittest.TestCase):
    def rows(self,mode=None):
        with tempfile.TemporaryDirectory() as tmp:
            p=pathlib.Path(tmp)/"fixture.sqlite"
            with closing(sqlite3.connect(p)) as db,db:
                db.executescript("""
                CREATE TABLE records(idx,kind,name,description,origin,url,status);
                CREATE TABLE ref_install(idx,class,installed_status);
                CREATE TABLE invoke_registry(idx,kind,name,invoke_status,installed_path,blocker);
                """)
                if mode=="record":
                    db.execute("INSERT INTO records VALUES(3.0,'remote','other','fixture','','','blocked')")
                db.executescript("""
                INSERT INTO records VALUES(3,'remote','fixture','fixture','','','ready'),(4,'remote','fixture-next','fixture','','','ready');
                INSERT INTO ref_install VALUES(4,'reference','ready');
                INSERT INTO invoke_registry VALUES(4,'remote','fixture-next','public_api_no_key','','');
                """)
                if mode in ("ref","real-only"):
                    db.execute("INSERT INTO ref_install VALUES(3.0,'other','blocked')")
                if mode in ("invoke","real-only"):
                    db.execute("INSERT INTO invoke_registry VALUES(3.0,'remote','other','quarantined','','')")
                if mode!="real-only":
                    db.execute("INSERT INTO ref_install VALUES(3,'reference','ready')")
                    db.execute("INSERT INTO invoke_registry VALUES(3,'remote','fixture','public_api_no_key','','')")
            old=p.read_bytes()
            with patch.object(pocket,"DB",p):
                rows=pocket.registry_search(types.SimpleNamespace(query="fixture",kind=None,limit=2))
            self.assertEqual(p.read_bytes(),old)
            self.assertEqual([x["idx"] for x in rows],[3,4])
            self.assertTrue(all(type(x["idx"]) is int for x in rows))
            self.assertEqual(rows[1]["invoke_identity_match"],1)
            return rows[0]
    def test_base_numeric_equal_real_conflict_is_not_hidden(self):
        row=self.rows("record")
        self.assertEqual(row["record_match_count"],2)
        for key in ("name","kind","invoke_status","ref_class","invoke_identity_match"):
            self.assertIsNone(row[key])
    def test_child_numeric_equal_real_conflicts_mask_their_metadata(self):
        with self.subTest(child="ref"):
            row=self.rows("ref")
            self.assertEqual(row["ref_match_count"],2)
            self.assertIsNone(row["ref_class"]);self.assertIsNone(row["installed_status"])
            self.assertEqual(row["invoke_identity_match"],1)
        with self.subTest(child="invoke"):
            row=self.rows("invoke")
            self.assertEqual(row["invoke_match_count"],2)
            self.assertIsNone(row["invoke_status"]);self.assertIsNone(row["invoke_identity_match"])
            self.assertEqual(row["ref_match_count"],1)
    def test_real_only_children_count_but_never_supply_metadata(self):
        row=self.rows("real-only")
        self.assertEqual((row["ref_match_count"],row["invoke_match_count"]),(1,1))
        self.assertIsNone(row["ref_class"]);self.assertIsNone(row["invoke_status"])
        self.assertEqual(row["invoke_identity_match"],0)
    def test_unique_integer_control(self):
        row=self.rows()
        self.assertEqual((row["record_match_count"],row["ref_match_count"],row["invoke_match_count"]),(1,1,1))
        self.assertEqual(row["invoke_identity_match"],1)
        self.assertEqual(row["ref_class"],"reference")
