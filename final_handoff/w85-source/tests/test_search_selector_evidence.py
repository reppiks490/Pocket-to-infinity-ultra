"""Search result is not a literal-name selection or invocation receipt."""
import sqlite3,types,unittest
from contextlib import closing
from unittest.mock import patch
import pocket
import test_search_literal as fixture
class SelectorEvidence(unittest.TestCase):
    setUp=fixture.LiteralSearch.setUp
    def results(self,query='',kind=None):
        with patch.object(pocket,'DB',self.db):
            return pocket.registry_search(types.SimpleNamespace(query=query,kind=kind,limit=500))
    def test_decimal_name_grammar_and_numeric_id_ceiling(self):
        values=[(20,'20'),(21,'020'),(22,'١'),(23,'1234567890123456789'),(10**18,'literal'),(24,'+2'),(25,'é'*2049)]
        with closing(sqlite3.connect(self.db))as c,c:
            c.executemany("INSERT INTO records VALUES(?,'local',?,'fixture','fixture','','ready')",values)
        by={r['idx']:r for r in self.results('fixture')}
        expected={20:'numeric_same_id',21:'numeric_other_id',22:'decimal_rejected',23:'decimal_rejected',10**18:'literal_shape_only',24:'literal_shape_only',25:'name_input_rejected'}
        for idx,status in expected.items():
            with self.subTest(idx=idx):
                row=by[idx];self.assertEqual(row['name_selector_grammar'],status)
                self.assertEqual(row['numeric_id_grammar'],'above_limit' if idx>=10**18 else 'within_limit')
                self.assertFalse(row['selection_authority_verified'])
    def test_global_name_counts_do_not_inherit_kind_filter_or_nocase(self):
        with closing(sqlite3.connect(self.db))as c,c:
            c.executescript("ALTER TABLE records RENAME TO prior; CREATE TABLE records(idx INTEGER,kind TEXT,name TEXT COLLATE NOCASE,description,origin,url,status); INSERT INTO records SELECT * FROM prior;")
            c.executescript("INSERT INTO records VALUES(31,'local','shadow','x','fixture','','ready'),(32,'reference','shadow','x','fixture','','ready'),(33,'remote','Shadow','x','fixture','','ready'); INSERT INTO invoke_registry VALUES(31,'local','shadow','active','',''),(32,'reference','shadow','metadata','',''),(33,'remote','Shadow','active','','');")
        rows=self.results('shadow','local')
        self.assertEqual([r['idx'] for r in rows],[31])
        self.assertEqual((rows[0]['name_record_match_count'],rows[0]['name_invoke_match_count']),(2,2))
        self.assertFalse(rows[0]['selection_authority_verified'])
    def test_ambiguous_stored_identity_withholds_name_grammar_and_counts(self):
        with closing(sqlite3.connect(self.db))as c,c:
            c.execute("INSERT INTO records VALUES(5,'local','different','x','fixture','','ready')")
        row=self.results('exact')[0]
        self.assertEqual(row['idx'],5);self.assertIsNone(row['name_selector_grammar'])
        self.assertIsNone(row['name_record_match_count']);self.assertIsNone(row['name_invoke_match_count'])
        self.assertFalse(row['selection_authority_verified'])
