import unittest,sqlite3,pathlib,tempfile
from contextlib import closing
from unittest.mock import patch
import registry_version_audit as m
class RecoveredIdentityProjection(unittest.TestCase):
    def test_bad_large_cells_not_transferred(self):
        for enc in ('UTF-8','UTF-16le','UTF-16be'):
            for bad in (('x'*2**20,'k','n'),(1,'x'*2**20,'n'),(1,'k',b'x'*2**20)):
                with tempfile.TemporaryDirectory() as tmp:
                    path=pathlib.Path(tmp)/'s.sqlite'
                    with closing(sqlite3.connect(path)) as db,db:
                        db.execute("PRAGMA encoding='"+enc+"'")
                        db.execute('CREATE TABLE records(idx,kind,name)')
                        db.execute('INSERT INTO records VALUES(?,?,?)',bad)
                    original=sqlite3.connect;sizes=[]
                    def connect(*a,**kw):
                        db=original(*a,**kw)
                        def row(cur,v):
                            sizes.extend(len(x) for x in v if type(x) in (str,bytes))
                            return v
                        db.row_factory=row
                        return db
                    with patch.object(m.sqlite3,'connect',side_effect=connect):
                        with self.assertRaises(m.AuditRefusal):m.read_copy(path)
                    self.assertLess(max(sizes,default=0),8193)
