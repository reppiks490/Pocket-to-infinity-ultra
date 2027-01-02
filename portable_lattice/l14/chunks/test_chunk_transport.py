import copy
import hashlib
import json
import pathlib
import random
import subprocess
import sys
import unittest
from portable_lattice.l14 import inert_table as l14
from portable_lattice.l14.chunks.chunk_transport import split,assemble
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[2]
C=l14._canonical

def sample():return json.loads((HERE/'example.split.json').read_bytes())['table']

def repin(chunk):
    chunk['chunk_sha256']=hashlib.sha256(C({k:v for k,v in chunk.items() if k!='chunk_sha256'})).hexdigest()

class Tests(unittest.TestCase):
    def test_order_types(self):
        t=sample();b=split(t,2);r=assemble(b)
        self.assertEqual(C(r['table']),C(t))
        self.assertEqual(b['manifest']['table_sha256'],hashlib.sha256(C(t)).hexdigest())
        self.assertEqual([c['offset'] for c in b['chunks']],[0,2,4])
        self.assertEqual([c['count'] for c in b['chunks']],[2,2,1])

    def test_random_roundtrip(self):
        rng=random.Random(20261231);v=[None,'',False,True,1,1.0,-0.0,0.0,'雪','=x',2**80]
        for _ in range(100):
            t={'headers':['a','b'],'rows':[[rng.choice(v),rng.choice(v)] for _ in range(rng.randrange(50))]}
            self.assertEqual(C(assemble(split(t,rng.randrange(1,20)))['table']),C(t))

    def test_missing_extra_reorder(self):
        b=split(sample(),2)
        for edit in (lambda x:x['chunks'].pop(),lambda x:x['chunks'].append(x['chunks'][0]),
                     lambda x:x['chunks'].reverse(),lambda x:x['chunks'].__setitem__(1,x['chunks'][0])):
            bad=copy.deepcopy(b);edit(bad)
            with self.assertRaises(ValueError):assemble(bad)

    def test_counts_and_digests(self):
        b=split(sample(),2)
        for key,value in [('index',True),('offset',1),('count',2.0),('chunk_sha256','0'*64)]:
            bad=copy.deepcopy(b);bad['chunks'][0][key]=value
            if key!='chunk_sha256':repin(bad['chunks'][0])
            with self.assertRaises(ValueError):assemble(bad)
        for key,value in [('total_rows',100),('chunk_count',True),('header_sha256','0'*64),('table_sha256','0'*64)]:
            bad=copy.deepcopy(b);bad['manifest'][key]=value
            with self.assertRaises(ValueError):assemble(bad)

    def test_header_mismatch_even_rehashed(self):
        b=split(sample(),2)
        c=b['chunks'][1];t=l14.decode(c['transport'],c['manifest'])
        t['headers'][0]='changed';c.update(l14.encode(t));repin(c)
        with self.assertRaises(ValueError):assemble(b)

    def test_noncanonical_even_rehashed(self):
        b=split(sample(),2)
        c=b['chunks'][0];c['transport']=c['transport'].replace('\n','\r\n')
        c['manifest']['transport_sha256']=hashlib.sha256(c['transport'].encode()).hexdigest()
        repin(c)
        with self.assertRaises(ValueError):assemble(b)

    def test_empty_and_big(self):
        t={'headers':['','b'],'rows':[]};b=split(t,1)
        self.assertEqual(len(b['chunks']),1);self.assertEqual(b['chunks'][0]['count'],0)
        self.assertEqual(C(assemble(b)['table']),C(t))
        t={'headers':['x'],'rows':[[i] for i in range(4000)]}
        b=split(t,1000)
        self.assertEqual(len(b['chunks']),4)
        self.assertEqual(C(assemble(b)['table']),C(t))

    def test_full_digest_even_rehashed_chunk(self):
        b=split(sample(),2)
        c=b['chunks'][0];t=l14.decode(c['transport'],c['manifest'])
        t['rows'][0][2]=1
        c.update(l14.encode(t));repin(c)
        with self.assertRaises(ValueError):assemble(b)

    def test_exact_chunk_boundary(self):
        t={'headers':['x'],'rows':[[i] for i in range(128)]}
        b=split(t,1)
        self.assertEqual(len(b['chunks']),128)
        self.assertEqual(C(assemble(b)['table']),C(t))

    def test_bounds(self):
        for t,n in ((sample(),0),(sample(),True),(sample(),1001),({'headers':['a'],'rows':[[0]]*4001},1000),
                    ({'headers':['a'],'rows':[[0]]*129},1),({'headers':['a'],'rows':[['\ud800']]},1),
                    ({'headers':['a','a'],'rows':[]},1),({'headers':['a'],'rows':[[{}]]},1)):
            with self.assertRaises(ValueError):split(t,n)

    def cli(self,b):return subprocess.run([sys.executable,'-B','-m','portable_lattice.l14.chunks.chunk_transport'],cwd=ROOT,input=b,capture_output=True)
    def test_exact_cli(self):
        for mode in ('split','assemble'):
            p=self.cli((HERE/f'example.{mode}.json').read_bytes())
            self.assertEqual((p.returncode,p.stderr,p.stdout),(0,b'',(HERE/f'example.{mode}.expected.json').read_bytes()))
    def test_bad_cli(self):
        for b in (b'{}',b'{"operation":"split","operation":"assemble"}',b'{"x":NaN}',b'\xff'):
            p=self.cli(b);self.assertEqual((p.returncode,p.stdout),(2,b''))
            self.assertEqual(json.loads(p.stderr)['error']['code'],'INVALID_INPUT')
if __name__=='__main__':unittest.main()
