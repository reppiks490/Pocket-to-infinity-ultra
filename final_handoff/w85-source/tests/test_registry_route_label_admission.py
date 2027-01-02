"""Stable malformed labels cannot certify compatibility; synthetic snapshots only."""
from contextlib import closing
import pathlib,sqlite3,tempfile,unittest
import registry_compatibility as c

class RouteLabelAdmission(unittest.TestCase):
    def snapshot(self,p,labels):
        with closing(sqlite3.connect(p)) as db,db:
            db.executescript("CREATE TABLE records(idx,kind,name); CREATE TABLE invoke_registry(idx,kind,name,invoke_status,installed_path,entrypoint,blocker); CREATE TABLE ref_install(idx);")
            db.execute("INSERT INTO records VALUES(1,'local','fixture')")
            db.execute("INSERT INTO invoke_registry VALUES(1,'local','fixture',?,?,?,?)",labels)
        return p
    def pair(self,labels):
        with tempfile.TemporaryDirectory() as tmp:
            p=pathlib.Path(tmp)
            return c.compare_compatibility([self.snapshot(p/'a',labels),self.snapshot(p/'b',labels)])
    def test_status_controls(self):
        for value in ('ready\x00','ready\n','ready\x7f','ready\x85'):
            with self.subTest(value=repr(value)):
                r=self.pair((value,'fixture','entry',''))
                self.assertEqual(r['status'],'REVIEW')
                self.assertEqual(r['route_metadata_history']['invalid_or_refused_stages'],2)
    def test_path_controls(self):
        for value in ('fixture\0suffix','fixture\t','fixture\x9f'):
            with self.subTest(value=repr(value)):
                r=self.pair(('ready',value,'entry',''))
                self.assertEqual(r['status'],'REVIEW')
                self.assertEqual(r['route_metadata_history']['invalid_or_refused_stages'],2)
    def test_legitimate_unicode_null_and_multiline_blocker(self):
        for labels in [('ready','café','entry','line 1\nline 2'),(None,None,None,None)]:
            with self.subTest(labels=labels):
                r=self.pair(labels)
                self.assertEqual(r['status'],'OBSERVED_STRUCTURE_AND_HISTORY_CHECKED')
                self.assertFalse(r['execution_authorized'])
