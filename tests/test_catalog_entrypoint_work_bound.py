"""Inventory matches bounded route-entrypoint admission before inspection."""
import json,pathlib,sqlite3,tempfile,unittest
from contextlib import closing
from unittest.mock import patch
import pocket
import test_catalog_health as fixture
class EntryWorkBound(unittest.TestCase):
    inventory=fixture.CatalogHealth.inventory
    def test_excessive_metadata_not_inspected(self):
        bad=['{"v":"'+('x'*(1024*1024))+'"}',json.dumps({'v':[0]*4094}),'{"v":'+'['*64+'0'+']'*64+'}']
        good=[json.dumps({'v':[0]*4093}),'{"v":'+'['*63+'0'+']'*63+'}','{"v":"😀"}']
        with tempfile.TemporaryDirectory() as tmp:
            p=pathlib.Path(tmp)/'catalog.sqlite'
            with closing(sqlite3.connect(p)) as db,db:
                db.executescript("CREATE TABLE records(idx,kind,name); CREATE TABLE invoke_registry(idx,kind,name,installed_path,invoke_status,entrypoint);")
                for i,v in enumerate(bad+good,1):
                    db.execute("INSERT INTO records VALUES(?,'tool',?)",(i,str(i)))
                    db.execute("INSERT INTO invoke_registry VALUES(?,'tool',?,'','invocable_now',?)",(i,str(i),v))
            before=p.read_bytes()
            with patch.object(pocket.activation,'inspect',side_effect=lambda row,_:{'dir':str(row['idx'])}) as inspect:
                r=self.inventory(p)
            self.assertEqual(r['registry']['metadata_invalid_rows'],3)
            self.assertEqual(r['registry']['distinct_valid_smoke_paths'],3)
            self.assertEqual([c.args[0]['idx']for c in inspect.call_args_list],[4,5,6])
            self.assertEqual(p.read_bytes(),before)
    def test_raw_byte_cap_before_json_decoder(self):
        bad='{"v":"'+('é'*(1024*512))+'"}'
        with patch.object(pocket.json,'loads',return_value={}) as decode:
            self.assertFalse(pocket.active_entrypoint_metadata_valid(bad));decode.assert_not_called()
    def test_exact_raw_boundary_and_scalar_ordinary_json(self):
        valid='{"v":"'+'x'*(1024*1024-8)+'"}'
        self.assertEqual(len(valid.encode()),1024*1024)
        self.assertTrue(pocket.active_entrypoint_metadata_valid(valid))
        self.assertFalse(pocket.active_entrypoint_metadata_valid('{"x":1e999}'))
