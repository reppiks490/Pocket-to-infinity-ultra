import copy
import hashlib
import json
import pathlib
import random
import subprocess
import sys
import unittest
from portable_lattice.l02 import multiset_delta as l02
from portable_lattice.l02.replay.replay_delta import replay
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[2]
C=l02._canonical

def compare(a,b,k=['k']):return l02.compare(a,b,k)
def canon(rows):return sorted(C(r) for r in rows)

class Tests(unittest.TestCase):
    def test_exact_typed_and_duplicates(self):
        before=[{'k':True,'v':0.0},{'k':1,'v':None},{'k':1,'v':None},{'k':1.0,'v':-0.0},{'k':'1'}]
        after=[{'k':True,'v':-0.0},{'k':1},{'k':1,'v':None},{'k':1.0,'v':0.0},{'k':'1','v':None}]
        r=replay(before,['k'],compare(before,after))
        self.assertEqual(canon(r['target']),canon(after))
        self.assertEqual(canon(r['inverse']),canon(before))
        self.assertTrue(r['inverse_verified'])

    def test_order(self):
        before=[{'k':2},{'k':1},{'k':2}]
        after=[{'k':3},{'k':2}]
        r=compare(before,after)
        self.assertEqual(replay(before,['k'],r),replay(list(reversed(before)),['k'],r))

    def test_tampered_count_bool_and_float(self):
        before=[{'k':1,'x':0}];after=[{'k':1,'x':1}]
        r=compare(before,after)
        for v in (True,1.0,2,0,2**53):
            bad=copy.deepcopy(r);bad['groups'][0]['before_residual'][0]['count']=v
            with self.subTest(v=v),self.assertRaises(ValueError):replay(before,['k'],bad)
        bad=copy.deepcopy(r);bad['rows_after']=True
        with self.assertRaises(ValueError):replay(before,['k'],bad)

    def test_tampered_row_and_key(self):
        before=[{'k':True,'v':0}];after=[{'k':True,'v':1}]
        r=compare(before,after)
        bad=copy.deepcopy(r);bad['groups'][0]['key']=[1]
        with self.assertRaises(ValueError):replay(before,['k'],bad)
        bad=copy.deepcopy(r);bad['groups'][0]['before_residual'][0]['row']['v']=False
        with self.assertRaises(ValueError):replay(before,['k'],bad)
        bad=copy.deepcopy(r);bad['groups'][0]['after_residual'][0]['row']['k']=1
        with self.assertRaises(ValueError):replay(before,['k'],bad)

    def test_tampered_report_canonical(self):
        before=[{'k':1,'v':0}];after=[{'k':1,'v':1}]
        r=compare(before,after)
        bad=copy.deepcopy(r);bad['groups'][0]['changes'][0]['after_value']=True
        with self.assertRaises(ValueError):replay(before,['k'],bad)
        bad=copy.deepcopy(r);bad['groups'][0]['changes'][0]['after_present']=1
        with self.assertRaises(ValueError):replay(before,['k'],bad)
        bad=copy.deepcopy(r);bad['groups'][0]['status']='unique_unchanged'
        with self.assertRaises(ValueError):replay(before,['k'],bad)

    def test_duplicates_groups_and_residuals(self):
        before=[{'k':1,'v':0}]*2
        after=[{'k':1,'v':1}]*2
        r=compare(before,after)
        bad=copy.deepcopy(r);bad['groups'].append(copy.deepcopy(bad['groups'][0]))
        with self.assertRaises(ValueError):replay(before,['k'],bad)
        bad=copy.deepcopy(r);bad['groups'][0]['before_residual']=[{'row':{'k':1,'v':0},'count':1}]*2
        with self.assertRaises(ValueError):replay(before,['k'],bad)

    def test_empty_and_max(self):
        self.assertEqual(replay([],['k'],compare([],[]))['target'],[])
        a=[{'k':i} for i in range(1000)]
        b=[{'k':i+1} for i in range(1000)]
        self.assertEqual(canon(replay(a,['k'],compare(a,b))['target']),canon(b))

    def test_randomized_roundtrip(self):
        rng=random.Random(20261231)
        for _ in range(100):
            a=[{'k':rng.randrange(5),'n':rng.randrange(3)} for _ in range(rng.randrange(40))]
            b=[{'k':rng.randrange(5),'n':rng.randrange(3)} for _ in range(rng.randrange(40))]
            r=replay(a,['k'],compare(a,b))
            self.assertEqual(canon(r['inverse']),canon(a))
            self.assertEqual(canon(r['target']),canon(b))

    def test_composite_and_hashes(self):
        a=[{'k':1,'q':'a','x':1},{'k':1,'q':'b','x':None}]
        b=[{'k':1,'q':'b'},{'k':1,'q':'a','x':True}]
        keys=['k','q'];report=compare(a,b,keys)
        r=replay(a,keys,report)
        expected=hashlib.sha256(C(report).encode()).hexdigest()
        self.assertEqual(r['forward_report_sha256'],expected)
        self.assertEqual(r['inverse_report_sha256'],hashlib.sha256(C(compare(b,a,keys)).encode()).hexdigest())
        self.assertEqual(r['original_row_multiset_sha256'],hashlib.sha256(C(r['inverse']).encode()).hexdigest())
        wrong=copy.deepcopy(report);wrong['groups'].reverse()
        with self.assertRaises(ValueError):replay(a,keys,wrong)
        with self.assertRaises(ValueError):replay(a,list(reversed(keys)),report)

    def cli(self,b):return subprocess.run([sys.executable,'-B','-m','portable_lattice.l02.replay.replay_delta'],cwd=ROOT,input=b,capture_output=True)

    def test_exact_cli(self):
        p=self.cli((HERE/'example.json').read_bytes())
        self.assertEqual((p.returncode,p.stderr,p.stdout),(0,b'',(HERE/'example.expected.json').read_bytes()))

    def test_bad_cli(self):
        for b in (b'{}',b'{"before":[],"before":[]}',b'{"x":NaN}',b'\xff',b' '*4194305):
            p=self.cli(b);self.assertEqual((p.returncode,p.stdout),(2,b''))
            self.assertEqual(json.loads(p.stderr)['error']['code'],'INVALID_INPUT')
if __name__=='__main__':unittest.main()
