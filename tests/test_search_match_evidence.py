"""Explanations bind selected rank without promoting ambiguous identity."""
import sqlite3,types,unittest
from contextlib import closing
from unittest.mock import patch
import pocket
import test_search_literal as f
class MatchEvidence(unittest.TestCase):
    setUp=f.LiteralSearch.setUp
    def results(self,query,limit=20):
        with patch.object(pocket,'DB',self.db):
            return pocket.registry_search(types.SimpleNamespace(query=query,kind=None,limit=limit))
    def test_exact_case_prefix_infix_metadata_basis(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.executemany('INSERT INTO records VALUES(?,?,?,?,?,?,?)',[(20,'remote','Needle','x','fixture','','ready'),(21,'remote','needle','x','fixture','','ready'),(22,'remote','needle-plus','x','fixture','','ready'),(23,'local','xneedle','x','fixture','','ready'),(24,'local','other','needle','fixture','','ready')])
        rows=self.results('needle')
        self.assertEqual([(r['idx'],r['discovery_rank'],r['discovery_match_basis']) for r in rows],[(21,0,'exact_name'),(20,1,'ascii_casefold_exact_name'),(22,3,'literal_name_prefix'),(23,5,'literal_name_infix'),(24,8,'literal_metadata_only')])
    def test_ambiguous_exact_hit_explanation_is_withheld(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute("INSERT INTO records VALUES(5,'remote','different','x','fixture','','ready')")
        row=self.results('exact',1)[0]
        self.assertEqual(row['idx'],5);self.assertIsNone(row['name']);self.assertIsNone(row['discovery_rank']);self.assertEqual(row['discovery_match_basis'],'unverified_identity')
    def test_empty_query_browse_not_intent_match(self):
        rows=self.results('',2)
        self.assertTrue(all(r['discovery_match_basis']=='browse' for r in rows))
    def test_literal_wildcard_and_filter_explanations(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute("INSERT INTO records VALUES(20,'remote','%mark-plus','x','fixture','','ready')")
            c.execute("INSERT INTO records VALUES(21,'local','x%mark','x','fixture','','ready')")
        rows=self.results('%mark')
        self.assertEqual([(r['idx'],r['discovery_match_basis']) for r in rows],[(20,'literal_name_prefix'),(21,'literal_name_infix')])
        self.assertTrue(all(r['invoke_status'] is None for r in rows))
