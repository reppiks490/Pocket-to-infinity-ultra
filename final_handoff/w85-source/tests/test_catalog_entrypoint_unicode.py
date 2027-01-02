"""Escaped non-scalar JSON must not earn a valid metadata/path receipt."""
import pathlib,sqlite3,tempfile,unittest
from contextlib import closing
from unittest.mock import patch
import test_catalog_health as fixture
import pocket
class EntrypointUnicode(unittest.TestCase):
    inventory=fixture.CatalogHealth.inventory
    def test_invalid_scalar_values_keys_and_nested_entries(self):
        invalid=[r'{"hint":"\ud800"}',r'{"\udfff":1}',r'[{"nested":[{"hint":"\ud800x"}]}]']
        good=[r'{"hint":"\ud83d\ude00"}','{"hint":"café"}','[]']
        with tempfile.TemporaryDirectory() as tmp:
            p=pathlib.Path(tmp)/'catalog.sqlite'
            with closing(sqlite3.connect(p)) as db,db:
                db.executescript("CREATE TABLE records(idx,kind,name); CREATE TABLE invoke_registry(idx,kind,name,installed_path,invoke_status,entrypoint);")
                for i,v in enumerate(invalid+good,1):
                    db.execute("INSERT INTO records VALUES(?,'tool',?)",(i,str(i)))
                    db.execute("INSERT INTO invoke_registry VALUES(?,'tool',?,'','invocable_now',?)",(i,str(i),v))
            before=p.read_bytes()
            with patch.object(pocket.activation,'inspect',side_effect=lambda r,_:{"dir":str(r['idx'])}) as inspect:
                x=self.inventory(p)
            self.assertEqual(x['registry']['metadata_invalid_rows'],len(invalid))
            self.assertEqual(x['registry']['distinct_valid_smoke_paths'],len(good))
            self.assertEqual([c.args[0]['idx'] for c in inspect.call_args_list],list(range(4,7)))
            self.assertEqual(before,p.read_bytes())
    def test_direct_validator_preserves_unicode_scalar(self):
        self.assertFalse(pocket.active_entrypoint_metadata_valid(r'{"nested":{"\ud800":null}}'))
        self.assertTrue(pocket.active_entrypoint_metadata_valid(r'{"nested":{"\ud83d\ude00":null}}'))
