"""A catalog-only metadata match cannot hide a stronger offline ID match."""
import contextlib,io,json,sqlite3,types,unittest
from contextlib import closing
from unittest.mock import patch
import pocket
import test_search_literal as f
class CrossSurfaceTiers(unittest.TestCase):
    setUp=f.LiteralSearch.setUp
    def call(self,query,tools,limit=1,kind=None):
        a=types.SimpleNamespace(cmd='search',query=query,limit=limit,kind=kind)
        with patch.object(pocket,'DB',self.db),patch.object(pocket,'parse',return_value=a),patch.object(pocket.core,'manifest',return_value={'tools':tools}),contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(pocket.main(),0);return json.loads(out.getvalue())
    def test_metadata_flood_does_not_hide_literal_offline_identifier(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.executemany("INSERT INTO records VALUES(?,'remote',?,'needle','fixture','','ready')",[(i,f'other-{i}')for i in range(100,1600)])
        tools=[{'id':'ultra.misc','title':'needle'},{'id':'ultra.needle','title':'Fixture'}]
        self.assertEqual(self.call('needle',tools)[0]['name'],'ultra.needle')
        self.assertEqual(self.call('needle',tools,kind='remote')[0]['idx'],100)
    def test_name_match_legacy_priority_and_title_only_not_promoted(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.executemany("INSERT INTO records VALUES(?,'remote',?,?,'fixture','','ready')",[(20,'needle','x'),(21,'other','needle')])
        tools=[{'id':'ultra.misc','title':'needle'},{'id':'ultra.needle','title':'Fixture'}]
        rows=self.call('needle',tools,limit=4)
        self.assertEqual([r['name']for r in rows],['needle','ultra.needle','other','ultra.misc'])
    def test_ambiguous_identity_cannot_displace_declared_offline_name_match(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.executemany("INSERT INTO records VALUES(?,'remote',?,'x','fixture','','ready')",[(20,'needle'),(20,'different')])
        self.assertEqual(self.call('needle',[{'id':'ultra.needle','title':'Fixture'}])[0]['name'],'ultra.needle')
