"""Cap SQL-to-Python field copies before hashing, preserving UTF-8 semantics."""
import pathlib,sqlite3,tempfile,unittest
from contextlib import closing
from unittest.mock import patch
import registry_route_metadata as m

class MetadataProjectionAdmission(unittest.TestCase):
    def fixture(self,idx,status,path,encoding='UTF-8',reference=False):
        with tempfile.TemporaryDirectory() as tmp:
            file=pathlib.Path(tmp)/'synthetic.sqlite'
            with closing(sqlite3.connect(file)) as db,db:
                db.execute("PRAGMA encoding='"+encoding+"'")
                db.executescript('CREATE TABLE invoke_registry(idx,invoke_status,installed_path,entrypoint,blocker); CREATE TABLE ref_install(idx,class,installed_status);')
                db.execute('INSERT INTO invoke_registry VALUES(?,?,?,?,?)',(idx,status,path,None,None))
                db.execute('INSERT INTO ref_install VALUES(?,?,?)',(idx,status,path))
            received=[];original=sqlite3.connect
            def connect(*args,**kwargs):
                c=original(*args,**kwargs)
                def rows(cur,out):
                    received.extend(len(v) for v in out if type(v) in (str,bytes))
                    return out
                c.row_factory=rows;return c
            reader=m.read_reference_metadata if reference else m.read_route_metadata
            with patch.object(m.sqlite3,'connect',side_effect=connect):
                val=reader(file,m.structure.snapshot(file))
            return val,max(received,default=0)
    def test_oversized_text_blob_and_index_never_copied(self):
        for reference in (False,True):
            for idx,status,path in ((1,'x'*2**20,'ok'),(1,b'x'*2**20,'ok'),('x'*2**20,'ok','ok')):
                with self.subTest(reference=reference,kind=type(status)):
                    result,peak=self.fixture(idx,status,path,reference=reference)
                    self.assertEqual(result,('INVALID_OR_BOUNDED_METADATA',None))
                    self.assertLessEqual(peak,2*m.MAX_FIELD_BYTES)
    def test_utf8_byte_boundary_across_database_encodings(self):
        for enc in ('UTF-8','UTF-16le','UTF-16be'):
            for v in ('a'*4096,'é'*2048,'😀'*1024):
                with self.subTest(enc=enc,size=len(v)):
                    r,_=self.fixture(1,v,None,encoding=enc)
                    self.assertEqual(r[0],'OBSERVED')
            r,_=self.fixture(1,'é'*2049,None,encoding=enc)
            self.assertEqual(r,('INVALID_OR_BOUNDED_METADATA',None))
