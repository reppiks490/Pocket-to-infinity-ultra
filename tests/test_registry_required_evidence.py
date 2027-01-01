"""A legacy structural pass must never satisfy an explicitly complete metadata policy."""
from contextlib import closing
import hashlib, itertools, pathlib, sqlite3, tempfile, unittest
import registry_compatibility as c
import registry_audit as a

class RequiredEvidence(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=pathlib.Path(t.name)
    def fixture(self,name,route,reference,drift=False):
        p=self.root/name
        fields=('invoke_status','installed_path','entrypoint','blocker')
        refs=('class','installed_status')
        with closing(sqlite3.connect(p)) as db,db:
            db.execute('CREATE TABLE records(idx,kind,name)')
            db.execute("INSERT INTO records VALUES(1,'reference','fixture')")
            extra=[x for x,yes in zip(fields,route) if yes]
            db.execute('CREATE TABLE invoke_registry(idx,kind,name'+''.join(','+x for x in extra)+')')
            db.execute('INSERT INTO invoke_registry VALUES('+','.join('?' for _ in range(3+len(extra)))+')',(1,'reference','fixture',*(['changed' if drift else 'label']*len(extra))))
            extra=[x for x,yes in zip(refs,reference) if yes]
            db.execute('CREATE TABLE ref_install(idx'+''.join(','+x for x in extra)+')')
            db.execute('INSERT INTO ref_install VALUES('+','.join('?' for _ in range(1+len(extra)))+')',(1,*(['label']*len(extra))))
        return p
    def test_all_64_column_presence_patterns(self):
        for case,bits in enumerate(itertools.product((False,True),repeat=6)):
            p,q=[self.fixture(f'{case}-{n}',bits[:4],bits[4:]) for n in range(2)]
            hashes=[hashlib.sha256(x.read_bytes()).hexdigest() for x in (p,q)]
            old=c.compare_compatibility([p,q]);strict=c.compare_compatibility([p,q],require_complete_metadata=True)
            expected={'route_metadata':2*int(all(bits[:4])),'reference_membership':2,'reference_metadata':2*int(all(bits[4:]))}
            self.assertEqual(old['status'],'OBSERVED_STRUCTURE_AND_HISTORY_CHECKED')
            self.assertEqual(strict['evidence_coverage']['observed_stage_counts'],expected)
            self.assertEqual(strict['evidence_coverage']['complete'],all(bits))
            self.assertEqual(strict['status'],'OBSERVED_STRUCTURE_AND_HISTORY_CHECKED' if all(bits) else 'REVIEW')
            self.assertFalse(strict['execution_authorized']);self.assertEqual(hashes,[hashlib.sha256(x.read_bytes()).hexdigest() for x in (p,q)])
    def test_observed_change_never_passes_complete_policy(self):
        p=self.fixture('p',(True,)*4,(True,)*2);q=self.fixture('q',(True,)*4,(True,)*2,True)
        r=c.compare_compatibility([p,q],require_complete_metadata=True)
        self.assertTrue(r['evidence_coverage']['complete']);self.assertEqual(r['status'],'REVIEW')
    def test_policy_type_exact_before_read(self):
        for bad in (1,0,None,'true',[]):
            with self.subTest(bad=bad),self.assertRaisesRegex(a.AuditRefusal,'complete metadata policy'):
                c.compare_compatibility(['missing-a','missing-b'],require_complete_metadata=bad)
