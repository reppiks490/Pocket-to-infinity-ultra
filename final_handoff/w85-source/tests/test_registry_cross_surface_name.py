"""A unique invocation label may still collide with a reference record."""
import pathlib,sqlite3,tempfile,unittest
from contextlib import closing
import registry_audit as a
import registry_compatibility as c

class CrossSurfaceName(unittest.TestCase):
    def make(self, path, records):
        with closing(sqlite3.connect(path)) as db, db:
            db.executescript('CREATE TABLE records(idx,kind,name); CREATE TABLE invoke_registry(idx,kind,name); CREATE TABLE ref_install(idx);')
            db.executemany('INSERT INTO records VALUES(?,?,?)',records)
            db.executemany('INSERT INTO invoke_registry VALUES(?,?,?)',[r for r in records if r[1] in ('local','remote')])
            db.executemany('INSERT INTO ref_install VALUES(?)',[(r[0],) for r in records if r[1]=='reference'])
        return path
    def test_reference_collision_requires_review(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d);rows=[(1,'local','same'),(2,'reference','same')]
            x=self.make(p/'a',rows);y=self.make(p/'b',rows)
            r=a.audit(x)
            self.assertEqual(r['name_resolution']['ambiguous_invoke_names'],0)
            self.assertEqual(r['name_resolution']['ambiguous_bound_names'],0)
            self.assertEqual(c.compare_compatibility([x,y])['status'],'REVIEW')
            self.assertEqual(r['name_resolution']['invoke_names_with_base_collision'],1)
    def test_case_distinct_and_reference_only_are_not_invocation_collisions(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d);rows=[(1,'local','Same'),(2,'reference','same'),(3,'reference','x'),(4,'reference','x')]
            x=self.make(p/'a',rows)
            self.assertEqual(a.audit(x)['name_resolution']['invoke_names_with_base_collision'],0)
    def test_reserved_prefix_is_not_a_literal_catalog_selector(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d);rows=[(1,'local','ultra.fixture'),(2,'remote','Ultra.fixture'),(3,'local','ultra')]
            x=self.make(p/'a',rows);y=self.make(p/'b',rows)
            self.assertEqual(a.audit(x)['status'],'CONSISTENT')
            self.assertEqual(c.compare_compatibility([x,y])['status'],'REVIEW')
            r=a.audit(x)['name_selector']
            self.assertEqual(r['record_reserved_local_namespace_names'],1)
            self.assertEqual(r['invoke_reserved_local_namespace_names'],1)
            self.assertFalse(r['target_id_resolution_verified'])
