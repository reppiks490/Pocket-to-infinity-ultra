"""Mixed storage representations cannot advertise an ambiguous route ID."""
import contextlib
import io
import json
import pathlib
import sqlite3
import tempfile
import types
import unittest
from contextlib import closing
from unittest.mock import patch
import activation
import pocket

class NumericStorageCollision(unittest.TestCase):
    def setup_db(self, duplicate_table=None):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        db=pathlib.Path(tmp.name)/"catalog.sqlite"
        with closing(sqlite3.connect(db)) as c,c:
            c.executescript("""
            CREATE TABLE records(idx,kind,name);
            CREATE TABLE invoke_registry(idx,kind,name,invoke_status,installed_path,blocker,entrypoint);
            INSERT INTO records VALUES(3,'remote','fixture-one'),(4,'remote','fixture-two');
            INSERT INTO invoke_registry VALUES
            (3,'remote','fixture-one','invocable_now','','',''),
            (4,'remote','fixture-two','public_api_no_key','','','');
            """)
            if duplicate_table=="records":
                c.execute("INSERT INTO records VALUES(3.0,'remote','fixture-one')")
            elif duplicate_table=="invoke_registry":
                c.execute("INSERT INTO invoke_registry VALUES(3.0,'remote','fixture-one','invocable_now','','','')")
            elif duplicate_table=="both":
                c.execute("INSERT INTO records VALUES(3.0,'remote','fixture-one')")
                c.execute("INSERT INTO invoke_registry VALUES(3.0,'remote','fixture-one','invocable_now','','','')")
        return db
    def list_ids(self,db):
        a=types.SimpleNamespace(cmd="routes-list",kind="remote",invocable=True,limit=1)
        with patch.object(pocket,"DB",db),patch.object(pocket,"parse",return_value=a),contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(pocket.main(),0)
        return [r["idx"] for r in json.loads(out.getvalue())]
    def test_numeric_equal_real_rows_must_count_before_storage_filter(self):
        for table in ("records","invoke_registry","both"):
            with self.subTest(table=table):
                db=self.setup_db(table)
                a=types.SimpleNamespace(id="3",run=True,arguments=None,extra=[],timeout=300)
                with patch.object(pocket,"DB",db),patch.object(activation,"inspect") as inspect,patch.object(activation,"smoke") as smoke:
                    with self.assertRaises(pocket.Refusal) as refused:pocket.run_ref(a)
                    self.assertIn(refused.exception.code,("IDENTITY_CONFLICT","INVALID_ID"))
                    inspect.assert_not_called();smoke.assert_not_called()
                self.assertEqual(self.list_ids(db),[4])
    def test_unique_integer_control_preserved(self):
        self.assertEqual(self.list_ids(self.setup_db()),[3])
