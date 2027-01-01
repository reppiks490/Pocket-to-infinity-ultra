"""Match-field evidence is literal, same-row and separate from route authority."""
import random,sqlite3,types,unittest
from contextlib import closing
from unittest.mock import patch
import pocket
import test_search_literal as f
class MatchFields(unittest.TestCase):
    setUp=f.LiteralSearch.setUp
    def results(self,query,limit=500,kind=None):
        with patch.object(pocket,'DB',self.db):
            return pocket.registry_search(types.SimpleNamespace(query=query,kind=kind,limit=limit))
    def test_both_metadata_fields_and_name(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.executemany('INSERT INTO records VALUES(?,?,?,?,?,?,?)',[(20,'local','needle','NEEDLE description','xneedle','','ready'),(21,'local','other','xneedle','needle','','ready'),(22,'remote','other','x','needle','','ready')])
        rows=self.results('needle')
        self.assertEqual([(r['idx'],r['discovery_matched_fields'])for r in rows],[(20,['name','description','origin']),(21,['description','origin']),(22,['origin'])])
        self.assertEqual([r['discovery_match_basis']for r in rows],['exact_name','literal_metadata_only','literal_metadata_only'])
    def test_ambiguous_and_browse_no_evidence(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute("INSERT INTO records VALUES(5,'remote','different','exact','exact','','ready')")
        self.assertIsNone(self.results('exact',1)[0]['discovery_matched_fields'])
        self.assertTrue(all(r['discovery_matched_fields']==[] for r in self.results('',2)))
    def test_independent_literal_ascii_matching_oracle(self):
        rng=random.Random(5102);texts=['needle','NEEDLE','xneedle','other','literal%','literal_','literal\\','é','É','needle\x00suffix',None]
        rows=[(i,'local' if i%2 else 'remote',f'n{i}',rng.choice(texts),rng.choice(texts),'','ready') for i in range(30,110)]
        with closing(sqlite3.connect(self.db)) as c,c:
            c.executemany('INSERT INTO records VALUES(?,?,?,?,?,?,?)',rows)
        trans=str.maketrans('ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz')
        for query in ('needle','%','_','\\','é','É','n3','not found'):
            expected={i:[key for key,v in zip(('name','description','origin'),(name,desc,origin)) if type(v)is str and '\x00' not in v and query.translate(trans) in v.translate(trans)] for i,kind,name,desc,origin,_,_ in rows}
            expected={k:v for k,v in expected.items() if v}
            actual={r['idx']:r['discovery_matched_fields'] for r in self.results(query) if r['idx']>=30}
            self.assertEqual(actual,expected)
    def test_nul_and_nontext_not_proven_match(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute('INSERT INTO records VALUES(?,?,?,?,?,?,?)',(20,'local','needle','needle\x00bad',sqlite3.Binary(b'needle'),'','ready'))
        row=self.results('needle')[0]
        self.assertEqual(row['discovery_matched_fields'],['name']);self.assertIsNone(row['invoke_status'])
