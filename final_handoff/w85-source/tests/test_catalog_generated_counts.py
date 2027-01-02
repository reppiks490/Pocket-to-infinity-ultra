"""Catalog aggregate claims require stored ordinary columns, not generated values."""
from contextlib import closing
from pathlib import Path
import sqlite3,tempfile,unittest
from unittest.mock import patch
import pocket
import test_catalog_health as f
class GeneratedCounts(unittest.TestCase):
    inventory=f.CatalogHealth.inventory
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)
    def case(self,name,record_kind=False,generated=None,kind_optional=False):
        p=self.root/name
        defs={'idx':'INTEGER','kind':'TEXT','name':'TEXT','installed_path':'TEXT','invoke_status':'TEXT','entrypoint':'TEXT','blocker':'TEXT'}
        vals={'idx':1,'kind':'local','name':'fixture','installed_path':'','invoke_status':'invocable_now','entrypoint':'[]','blocker':''}
        if generated:
            raw=vals[generated]; literal=str(raw) if type(raw)is int else "'"+raw+"'"
            defs[generated]+=' GENERATED ALWAYS AS ('+literal+') STORED'
        with closing(sqlite3.connect(p))as db,db:
            db.execute("CREATE TABLE records(idx INTEGER,name TEXT,kind TEXT"+(" GENERATED ALWAYS AS ('local') STORED" if record_kind else '')+")")
            if record_kind:db.execute("INSERT INTO records(idx,name) VALUES(1,'fixture')")
            else:db.execute("INSERT INTO records VALUES(1,'fixture','local')")
            db.execute('CREATE TABLE invoke_registry('+','.join(k+' '+v for k,v in defs.items())+')')
            fields=[k for k in defs if k!=generated];db.execute('INSERT INTO invoke_registry('+','.join(fields)+') VALUES('+','.join('?' for _ in fields)+')',[vals[k]for k in fields])
        return p
    def test_generated_record_kind_cannot_publish_total(self):
        p=self.case('kind',record_kind=True)
        with patch.object(pocket.activation,'inspect',return_value={'dir':'fixture'})as inspect:
            r=self.inventory(p);self.assertEqual(r['catalog_status'],'invalid');self.assertIsNone(r['total']);inspect.assert_not_called()
    def test_generated_required_invocation_or_optional_blocker_refuses(self):
        for field in ('idx','name','installed_path','invoke_status','entrypoint','blocker'):
            with self.subTest(field=field),patch.object(pocket.activation,'inspect',return_value={'dir':'fixture'})as inspect:
                r=self.inventory(self.case(field,generated=field));self.assertEqual(r['catalog_status'],'invalid');self.assertIsNone(r['registry']);inspect.assert_not_called()
    def test_ordinary_columns_and_legacy_optional_kind(self):
        with patch.object(pocket.activation,'inspect',return_value={'dir':'fixture'})as inspect:
            r=self.inventory(self.case('ordinary'));self.assertEqual(r['catalog_status'],'ready');self.assertEqual(r['registry']['distinct_valid_smoke_paths'],1);inspect.assert_called_once()
        with patch.object(pocket.activation,'inspect')as inspect:
            r=self.inventory(self.case('kind-optional',generated='kind'));self.assertEqual(r['catalog_status'],'ready');self.assertEqual(r['registry']['identity_status'],'unavailable');inspect.assert_not_called()
