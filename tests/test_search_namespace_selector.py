"""Offline namespace becomes a discovery boundary, not a legacy name binding."""
import contextlib,io,json,sqlite3,types,unittest
from contextlib import closing
from unittest.mock import patch
import pocket
import test_search_literal as fixture
class NamespaceSelector(unittest.TestCase):
    setUp=fixture.LiteralSearch.setUp
    def call(self,query,limit=1,kind=None):
        args=types.SimpleNamespace(cmd="search",query=query,limit=limit,kind=kind)
        with patch.object(pocket,"DB",self.db),patch.object(pocket,"parse",return_value=args),patch.object(pocket.core,"manifest",return_value={"tools":[{"id":"ultra.fixture","title":"Fixture"},{"id":"ultra.other","title":"Other"}]}),contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(pocket.main(),0);return json.loads(out.getvalue())
    def setup_rows(self):
        with closing(sqlite3.connect(self.db))as c,c:
            c.executescript("INSERT INTO records VALUES(20,'local','ultra.fixture','fixture','fixture','','ready'),(21,'remote','ULTRA.FIXTURE','fixture','fixture','','ready')")
    def test_casefolded_namespace_discovery_preserves_canonical_offline_top1(self):
        self.setup_rows()
        for q in ("ultra.fixture","ULTRA.FIXTURE","Ultra.Fixture"):
            with self.subTest(q=q):
                row=self.call(q)[0]
                self.assertEqual(row["origin"],"ultra_offline")
                self.assertEqual(row["name"],"ultra.fixture")
    def test_reserved_legacy_literal_name_disclosed_without_authority(self):
        self.setup_rows();rows=self.call("ultra.fixture",limit=5)
        legacy={r["idx"]:r for r in rows if "idx" in r}
        self.assertEqual(legacy[20]["name_selector_grammar"],"offline_namespace_reserved")
        self.assertEqual(legacy[21]["name_selector_grammar"],"literal_shape_only")
        self.assertFalse(legacy[20]["selection_authority_verified"])
    def test_ordinary_query_and_explicit_remote_filter_unchanged(self):
        self.setup_rows()
        self.assertIn("idx",self.call("fixture")[0])
        self.assertEqual(self.call("ULTRA.FIXTURE",kind="remote")[0]["idx"],21)
