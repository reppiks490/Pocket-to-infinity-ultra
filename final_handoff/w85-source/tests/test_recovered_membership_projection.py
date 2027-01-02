import unittest,sqlite3,tempfile,pathlib
from contextlib import closing
from unittest.mock import patch
import registry_route_metadata as m

class RecoveredMembershipProjection(unittest.TestCase):
    def test_no_large_bad_id_materialized(self):
        for enc in ('UTF-8','UTF-16le','UTF-16be'):
            for invalid in ('x'*2**20,b'x'*2**20):
                with tempfile.TemporaryDirectory() as tmp:
                    path=pathlib.Path(tmp)/'s.sqlite'
                    with closing(sqlite3.connect(path)) as db,db:
                        db.execute("PRAGMA encoding='"+enc+"'")
                        db.execute('CREATE TABLE ref_install(idx)')
                        db.execute('INSERT INTO ref_install VALUES(?)',(invalid,))
                    sizes=[];original=sqlite3.connect
                    def connect(*a,**kw):
                        conn=original(*a,**kw)
                        def row(cur,v):
                            sizes.extend(len(x) for x in v if type(x) in (str,bytes))
                            return v
                        conn.row_factory=row
                        return conn
                    with patch.object(m.sqlite3,'connect',side_effect=connect):
                        result=m.read_reference_membership(path,m.structure.snapshot(path))
                    self.assertEqual(result,('INVALID_OR_BOUNDED_MEMBERSHIP',None))
                    self.assertLess(max(sizes,default=0),4096)
