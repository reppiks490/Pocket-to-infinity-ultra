"""Reconcile exact literal-name evidence without claiming invocation authority."""
import sqlite3,types,unittest
from contextlib import closing
from unittest.mock import patch
import pocket
import test_search_literal as fixture
class SelectionEvidence(unittest.TestCase):
    setUp=fixture.LiteralSearch.setUp
    def test_distinct_name_and_invocation_conflict_classes(self):
        with closing(sqlite3.connect(self.db))as c,c:
            c.executescript("""INSERT INTO records VALUES(20,'local','solo','fixture','fixture','','ready'),(21,'local','two','fixture','fixture','','ready'),(22,'local','conflict','fixture','fixture','','ready'),(23,'local','noinvoke','fixture','fixture','','ready'),(24,'local','elsewhere','fixture','fixture','','ready'),(25,'local','26','fixture','fixture','','ready'),(26,'local','ultra.fixture','fixture','fixture','','ready');
            INSERT INTO invoke_registry VALUES(20,'local','solo','active','',''),(21,'local','two','active','',''),(41,'local','two','active','',''),(22,'local','different','active','',''),(42,'local','elsewhere','active','','');""")
        with patch.object(pocket,'DB',self.db):
            rows=pocket.registry_search(types.SimpleNamespace(query='fixture',kind=None,limit=500))
        by={r['idx']:r for r in rows}
        expected={5:'ambiguous_record_name',6:'ambiguous_record_name',20:'one_matching_stored_invocation_identity',21:'ambiguous_invocation_name',22:'conflicting_invocation_identity',23:'no_exact_invocation_observed',24:'unverified_exact_invocation_identity',25:'nonliteral_selector_grammar',26:'nonliteral_selector_grammar'}
        for idx,status in expected.items():
            with self.subTest(idx=idx):
                self.assertEqual(by[idx]['literal_selection_evidence'],status);self.assertFalse(by[idx]['selection_authority_verified'])
    def test_ambiguous_record_id_never_certifies_literal_selection(self):
        with closing(sqlite3.connect(self.db))as c,c:c.execute("INSERT INTO records VALUES(5,'local','other','fixture','fixture','','ready')")
        with patch.object(pocket,'DB',self.db):
            row=next(r for r in pocket.registry_search(types.SimpleNamespace(query='exact',kind=None,limit=20))if r['idx']==5)
        self.assertEqual(row['literal_selection_evidence'],'unverified_identity');self.assertFalse(row['selection_authority_verified'])
