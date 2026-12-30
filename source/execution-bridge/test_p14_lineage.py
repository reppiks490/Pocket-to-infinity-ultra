"""Independent evidence lineage controls: append-only, forks, rollback, source drift."""
import copy,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from evidence_manifest import EvidenceLedger,runtime_identity,verify_manifest,genesis
from pocket_executor import Executor,Refused,digest
from evidence_manifest import compare_lineage
class Lineage(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.identity=runtime_identity(Path(__file__).parent)
        self.ledger=EvidenceLedger(self.root/'base.json',self.identity)
        self.empty=self.ledger.export(genesis(self.identity))
        self.first=self.add(self.ledger,1);self.a=self.ledger.export(self.first)
        self.second=self.add(self.ledger,2,self.first);self.b=self.ledger.export(self.second)
    def add(self,ledger,value,head=None,capture='runtime'):
        return ledger.append(Executor().run('math.summary',{'values':[value,value+2]},'execute'),capture,head)
    def check(self,l,r,relation,common):
        result=compare_lineage(l,l['head'],r,r['head'])
        self.assertEqual(result['relation'],relation);self.assertEqual(result['common_entries'],common)
        self.assertFalse(result['authenticity_proven']);self.assertFalse(result['independent_replay_proven']);self.assertFalse(result['provider_reexecuted'])
        return result
    def test_exact_identity_and_genesis(self):
        self.check(self.a,self.a,'IDENTICAL',1)
        self.check(self.empty,self.empty,'IDENTICAL',0)
        r=self.check(self.empty,self.b,'EXTENDS',0)
        self.assertEqual(r['appended_classes'],{'LOCAL_COMPUTE_RECEIPT':2})
        self.assertEqual(r['common_head'],self.empty['head'])
    def test_append(self):
        r=self.check(self.a,self.b,'EXTENDS',1)
        self.assertTrue(r['append_only']);self.assertEqual(r['common_head'],self.a['head']);self.assertEqual(r['appended_classes'],{'LOCAL_COMPUTE_RECEIPT':1})
    def test_rollback(self):
        r=self.check(self.b,self.a,'ROLLBACK',1)
        self.assertFalse(r['append_only']);self.assertEqual(r['removed_entries'],1);self.assertEqual(r['appended_classes'],{})
    def test_fork_and_fixture_tail(self):
        p=self.root/'fork.json';p.write_text(json.dumps(self.a));fork=EvidenceLedger(p,self.identity)
        h=self.add(fork,99,self.first,'fixture');c=fork.export(h)
        r=self.check(self.b,c,'DIVERGED',1)
        self.assertEqual(r['right_suffix_classes'],{'FIXTURE':1});self.assertFalse(r['append_only'])
        self.assertEqual(r['common_head'],self.first)
        self.assertEqual(self.check(self.a,c,'EXTENDS',1)['appended_classes'],{'FIXTURE':1})
    def test_runtime_drift(self):
        other=copy.deepcopy(self.identity);other['python_version']='99.0.0'
        l=EvidenceLedger(self.root/'other.json',other); h=self.add(l,1);m=l.export(h)
        r=self.check(self.a,m,'NOT_COMPARABLE_RUNTIME',0)
        self.assertIsNone(r['common_head']);self.assertFalse(r['same_runtime']);self.assertFalse(r['append_only'])
    def test_wrong_pins_and_mutation(self):
        for m,head in [(self.b,'0'*64),(self.b,None)]:
            with self.assertRaises(Refused):compare_lineage(self.a,self.first,m,head)
        t=copy.deepcopy(self.b);t['entries'][1]['receipt']['duration_ms']+=1
        with self.assertRaises(Refused):compare_lineage(self.a,self.first,t,self.second)
    def test_rehashed_fork_with_wrong_old_pin(self):
        t=copy.deepcopy(self.b);e=t['entries'][1];e['receipt']['duration_ms']+=1;e['entry_sha256']=digest({k:v for k,v in e.items() if k!='entry_sha256'});t['head']=e['entry_sha256']
        verify_manifest(t,t['head'])
        with self.assertRaises(Refused):compare_lineage(self.a,self.first,t,self.second)
        self.check(self.b,t,'DIVERGED',1)
    def test_cli_status(self):
        a=self.root/'a.json';b=self.root/'b.json';a.write_text(json.dumps(self.a));b.write_text(json.dumps(self.b))
        script=str(Path(__file__).with_name('evidence_manifest.py'))
        def call(l,lh,r,rh):
            p=subprocess.run([sys.executable,script,'compare-lineage',str(l),'--expected-head',lh,'--other-manifest',str(r),'--other-head',rh],capture_output=True,text=True,timeout=10)
            return p.returncode,json.loads(p.stdout)
        self.assertEqual(call(a,self.first,b,self.second)[0],0)
        self.assertEqual(call(b,self.second,a,self.first)[0],1)
        self.assertEqual(call(a,self.first,b,'0'*64)[0],2)
if __name__=='__main__':unittest.main()
