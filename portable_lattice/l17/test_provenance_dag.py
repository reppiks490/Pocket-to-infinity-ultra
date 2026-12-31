import hashlib
import json
import pathlib
import subprocess
import sys
import unittest
import itertools
from provenance_dag import audit
HERE=pathlib.Path(__file__).resolve().parent

def d(id,kind='generated'):
    return {'dataset_id':id,'sha256':hashlib.sha256(id.encode()).hexdigest(),'kind':kind}
def s(id,inputs,outputs):
    return {'step_id':id,'inputs':inputs,'outputs':outputs}

class AuditTests(unittest.TestCase):
    def test_valid_dag(self):
        datasets=[d('raw','external'),d('clean'),d('summary')]
        steps=[s('A',['raw'],['clean']),s('B',['clean'],['summary'])]
        r=audit(datasets,steps)
        self.assertTrue(r['valid'])
        self.assertEqual(r['step_order'],['A','B'])
        self.assertEqual(r['counts']['known_edges'],4)
        self.assertEqual(r['counts']['declared_edges'],4)

    def test_invalid_producers(self):
        datasets=[d('raw','external'),d('missing'),d('many')]
        steps=[s('A',['not-declared'],['raw','many']),s('B',[],['many','phantom'])]
        r=audit(datasets,steps)
        self.assertFalse(r['valid'])
        self.assertEqual(r['missing_references'],[{'step_id':'A','role':'input','dataset_id':'not-declared'},
                                                  {'step_id':'B','role':'output','dataset_id':'phantom'}])
        self.assertEqual(r['undeclared_producer_dataset_ids'],['missing'])
        self.assertEqual(r['external_producer_violations'],[{'dataset_id':'raw','step_ids':['A']}])
        self.assertEqual(r['multiple_producers'],[{'dataset_id':'many','step_ids':['A','B']}])
        self.assertEqual(r['counts']['declared_edges'],5)
        self.assertEqual(r['counts']['known_edges'],3)
        self.assertIsNone(r['step_order'])

    def test_cycles(self):
        ds=[d('x'),d('y'),d('z')]
        st=[s('A',['y'],['x']),s('B',['x'],['y']),s('C',['z'],['z'])]
        r=audit(ds,st)
        self.assertFalse(r['valid'])
        self.assertEqual(r['counts']['cyclic_components'],2)
        self.assertEqual(r['counts']['cycle_witness_edges'],6)
        edges={(('dataset',v),('step',t['step_id'])) for t in st for v in t['inputs']}
        edges|={(('step',t['step_id']),('dataset',v)) for t in st for v in t['outputs']}
        for c in r['cycle_components']:
            path=[(o['type'],o['id']) for o in c['witness']]
            self.assertEqual(path[0],path[-1])
            self.assertTrue(all((u,v) in edges for u,v in zip(path,path[1:])))
        self.assertIsNone(r['topological_order'])

    def test_permutation(self):
        ds=[d('a','external'),d('b','external'),d('c')]
        st=[s('S',['a','b'],['c']),s('T',['c'],[])]
        expected=audit(ds,st)
        for p in itertools.permutations(ds):
            for q in itertools.permutations(st):
                rev=[dict(x,inputs=list(reversed(x['inputs'])),outputs=list(reversed(x['outputs']))) for x in q]
                self.assertEqual(audit(list(p),rev),expected)

    def test_digest_change_binds_receipt(self):
        x=audit([d('raw','external')],[])
        y=audit([dict(d('raw','external'),sha256='0'*64)],[])
        self.assertNotEqual(x['claims_sha256'],y['claims_sha256'])
        self.assertEqual(y['dataset_claims'][0]['sha256'],'0'*64)

    def test_namespaced_ids(self):
        r=audit([d('same','external'),d('other')],[s('same',['same'],['other'])])
        self.assertTrue(r['valid'])

    def test_empty(self):
        r=audit([],[])
        self.assertTrue(r['valid'])
        self.assertEqual(r['topological_order'],[])

    def test_invalid_shapes(self):
        for ds,st in (([d('x')]*2,[]),([], [s('A',[],[])]*2),([], [s('A',['x','x'],[])]),
                      ([d(' ')],[]),([dict(d('x'),sha256='a')],[]),
                      ([dict(d('x'),kind='other')],[]),([dict(d('x'),extra='path')],[]),
                      ([d(str(i)) for i in range(10001)],[])):
            with self.subTest(n=len(ds)),self.assertRaises(ValueError):audit(ds,st)

    def test_deep_chain_iterative(self):
        ds=[d('0000','external')]+[d(f'{i:04d}') for i in range(1,2000)]
        st=[s(f'S{i:04d}',[f'{i-1:04d}'],[f'{i:04d}']) for i in range(1,2000)]
        r=audit(ds,st)
        self.assertTrue(r['valid'])
        self.assertEqual(len(r['step_order']),1999)

class CliTests(unittest.TestCase):
    def cli(self,b):return subprocess.run([sys.executable,str(HERE/'provenance_dag.py')],input=b,capture_output=True)
    def test_example(self):
        p=self.cli((HERE/'example.json').read_bytes())
        self.assertEqual((p.returncode,p.stderr,p.stdout),(0,b'',(HERE/'example.expected.json').read_bytes()))
    def test_invalid(self):
        for b in (b'[]',b'{"datasets":[],"datasets":[]}',b'{"v":NaN}',b' '*4194305,b'\xff',b'['*2000):
            p=self.cli(b)
            self.assertEqual((p.returncode,p.stdout),(2,b''))
            self.assertEqual(json.loads(p.stderr)['error']['code'],'INVALID_INPUT')

if __name__=='__main__':unittest.main()
