"""Catalog discovery cannot treat generated relationship identity as stored."""
from contextlib import closing
import pathlib,sqlite3,tempfile,types,unittest
from unittest.mock import patch
import pocket
class SearchGenerated(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=pathlib.Path(t.name)
    def stage(self,generated):
        p=self.root/(generated or 'ordinary')
        with closing(sqlite3.connect(p)) as c,c:
            decl={'records':'idx,kind,name,description,origin,url,status','invoke_registry':'idx,kind,name,invoke_status,installed_path,blocker','ref_install':'idx,class,installed_status'}
            for table,cols in decl.items():
                if table==generated:cols=cols.replace('idx,','raw,idx GENERATED ALWAYS AS (raw),',1)
                c.execute(f'CREATE TABLE {table}({cols})')
            for table,fields,vals in [('records','idx,kind,name,description,origin,url,status',(1,'local','fixture','','','','ready')),('invoke_registry','idx,kind,name,invoke_status,installed_path,blocker',(1,'local','fixture','invocable_now','','')),('ref_install','idx,class,installed_status',(1,'fixture','declared'))]:
                if table==generated:fields=fields.replace('idx,','raw,',1)
                c.execute(f'INSERT INTO {table}({fields}) VALUES('+','.join('?' for _ in vals)+')',vals)
        return p
    def search(self,p):
        with patch.object(pocket,'DB',p):return pocket.registry_search(types.SimpleNamespace(query='fixture',kind=None,limit=10))
    def test_generated_identity_in_each_table_refused(self):
        for table in ('records','invoke_registry','ref_install'):
            with self.subTest(table=table):
                p=self.stage(table)
                with self.assertRaises(pocket.Refusal) as err:self.search(p)
                self.assertEqual(err.exception.code,'CATALOG_QUERY_FAILED')
    def test_ordinary_identity_preserved(self):
        r=self.search(self.stage(None))
        self.assertEqual([row['idx'] for row in r],[1]);self.assertEqual(r[0]['invoke_identity_match'],1)
