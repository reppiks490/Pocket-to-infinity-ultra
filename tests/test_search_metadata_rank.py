"""Metadata-only exact relevance precedes prefix/infix regardless of kind."""
from contextlib import closing
import random,sqlite3,types,unittest
from unittest.mock import patch
import pocket
import test_search_literal as f
class MetadataRank(unittest.TestCase):
    setUp=f.LiteralSearch.setUp
    def results(self,q,k=20):
        with patch.object(pocket,'DB',self.db):return pocket.registry_search(types.SimpleNamespace(query=q,kind=None,limit=k))
    def test_metadata_exact_remote_beats_incidental_local(self):
        with closing(sqlite3.connect(self.db))as c,c:
            c.executemany('INSERT INTO records VALUES(?,?,?,?,?,?,?)',[(20,'local','a','xneedle','x','','ready'),(21,'local','b','needle plus','x','','ready'),(22,'remote','c','other','NEEDLE','','ready'),(23,'remote','needle-plus','x','x','','ready')])
        rows=self.results('needle');self.assertEqual([r['idx']for r in rows],[23,22,21,20]);self.assertEqual([r['discovery_metadata_basis']for r in rows],[None,'exact','prefix','infix']);self.assertEqual(self.results('needle',2)[1]['idx'],22)
    def test_generated_independent_ascii_oracle_and_literal_wildcards(self):
        rng=random.Random(5402);rows=[];queries=['key'+str(i)+'%' for i in range(40)]
        for i,q in enumerate(queries):
            vals=[('local','x'+q,'unused'),('remote','unused',q.upper()),('local',q+'tail','unused'),('reference','other','x'+q)]
            rng.shuffle(vals)
            for k,(kind,desc,origin)in enumerate(vals):rows.append((100+i*4+k,kind,'fixture'+str(i*4+k),desc,origin,'','ready'))
        with closing(sqlite3.connect(self.db))as c,c:c.executemany('INSERT INTO records VALUES(?,?,?,?,?,?,?)',rows)
        trans=str.maketrans('ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz')
        for q in queries:
            fold=q.translate(trans);ranked=[]
            for idx,kind,name,desc,origin,*_ in rows:
                fields=[desc.translate(trans),origin.translate(trans)]
                if not any(fold in x for x in fields):continue
                tier=0 if fold in fields else 1 if any(x.startswith(fold)for x in fields)else 2
                ranked.append((tier,{'local':0,'remote':1}.get(kind,2),idx))
            self.assertEqual([r['idx']for r in self.results(q)], [x[2]for x in sorted(ranked)])
    def test_ambiguous_identity_never_gets_metadata_explanation(self):
        with closing(sqlite3.connect(self.db))as c,c:c.executemany('INSERT INTO records VALUES(?,?,?,?,?,?,?)',[(20,'local','a','needle','x','','ready'),(20,'remote','b','other','x','','ready')])
        row=self.results('needle',1)[0];self.assertIsNone(row['discovery_rank']);self.assertIsNone(row['discovery_metadata_basis'])
