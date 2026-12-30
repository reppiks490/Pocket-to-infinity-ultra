"""SQLite-backed CLI contract from ebc9018, including zero and both upper bounds."""
import contextlib
import io
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pocket


class SearchBounds(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "index").mkdir()
        with contextlib.closing(sqlite3.connect(self.root/"index/catalog.sqlite")) as c, c:
            c.executescript("""
                CREATE TABLE records(idx INTEGER,kind TEXT,name TEXT,description TEXT,origin TEXT,url TEXT,status TEXT);
                CREATE TABLE ref_install(idx INTEGER,class TEXT,installed_status TEXT);
                CREATE TABLE invoke_registry(idx INTEGER,invoke_status TEXT,installed_path TEXT,blocker TEXT);
            """)
            c.executemany("INSERT INTO records VALUES(?,?,?,?,?,?,?)",
                          [(i,"local","tool"+str(i),"tool","fixture","","") for i in range(1,1006)])

    def run_search(self, limit, command="search"):
        argv = ["pocket.py", command, "tool", "--limit", str(limit)]
        with patch.object(pocket,"ROOT",self.root),patch.object(sys,"argv",argv),\
             contextlib.redirect_stdout(io.StringIO()) as out:
            code = pocket.main()
        return code,json.loads(out.getvalue())

    def test_valid_limit(self):
        code, rows = self.run_search(2)
        self.assertEqual(code,0)
        self.assertEqual([r["idx"] for r in rows],[1,2])

    def test_negative_rejected(self):
        with patch.object(pocket.registry, "catalog",side_effect=AssertionError):
            self.assertEqual(self.run_search(-1)[0],2)

    def test_excess_rejected(self):
        with patch.object(pocket.registry, "catalog",side_effect=AssertionError):
            self.assertEqual(self.run_search(1001)[0],2)

    def test_zero_and_maximum(self):
        self.assertEqual(self.run_search(0),(0,[]))
        self.assertEqual(len(self.run_search(1000)[1]),1000)

    def test_route_page_retains_own_limit(self):
        self.assertEqual(self.run_search(101,"routes")[0],2)
        self.assertEqual(self.run_search(100,"routes")[0],0)


if __name__=="__main__":
    unittest.main()
