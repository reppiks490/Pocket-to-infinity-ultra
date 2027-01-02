import json
import pathlib
import subprocess
import sys
import unittest
import random
from foreign_key_audit import audit
HERE=pathlib.Path(__file__).resolve().parent

class AuditTests(unittest.TestCase):
    def test_partition_and_mixed_missing(self):
        p=[{'id':1,'code':'a'},{'id':1,'code':'a'},{'id':2,'code':'b'},
           {'id':None},{'id':3,'code':None},{}]
        c=[{'x':1,'c':'a'},{'x':2,'c':'b'},{'x':3,'c':'c'},{'x':None},
           {'x':3,'c':None},{'c':'x'}]
        r=audit(p,c,['id','code'],['x','c'])
        self.assertEqual(r['counts']['parents'],{'input':6,'unique':1,'duplicate':2,'absent':2,'null':1})
        self.assertEqual(r['counts']['children'],{'input':6,'valid':1,'ambiguous':1,'orphan':1,'absent':2,'null':1})
        self.assertEqual(r['duplicate_parent_groups'],[{'group_id':0,'parent_indices':[0,1]}])
        self.assertEqual(r['children'][0]['group_id'],0)
        self.assertEqual(r['children'][1]['parent_index'],2)
        self.assertEqual(r['children'][3]['absent_positions'],[1])
        self.assertEqual(r['children'][3]['null_positions'],[0])

    def test_exact_typed_values(self):
        values=[1,1.0,True,'1',0,-0.0,0.0,False,'A','a','é','e\u0301']
        p=[{'p':v} for v in values]
        r=audit(p,[{'c':v} for v in reversed(values)],['p'],['c'])
        self.assertEqual([x['parent_index'] for x in r['children']],list(reversed(range(len(values)))))

    def test_composite_order(self):
        p=[dict(a=1,b=2),dict(a=2,b=1)]
        c=[dict(x=1,y=2)]
        self.assertEqual(audit(p,c,['a','b'],['y','x'])['children'][0]['parent_index'],1)

    def test_duplicates_not_joined(self):
        p=[{'k':1}]*1000;c=[{'k':1}]*1000
        r=audit(p,c,['k'],['k'])
        self.assertEqual(len(r['duplicate_parent_groups']),1)
        self.assertEqual(len(r['duplicate_parent_groups'][0]['parent_indices']),1000)
        self.assertEqual(r['counts']['children']['ambiguous'],1000)
        self.assertTrue(all(x=={'index':i,'status':'ambiguous','group_id':0} for i,x in enumerate(r['children'])))

    def test_maximum_binding(self):
        p=[{'k':i} for i in range(10000)]
        c=[{'fk':i} for i in reversed(range(10000))]
        r=audit(p,c,['k'],['fk'])
        self.assertEqual(r['counts']['children']['valid'],10000)
        self.assertEqual(r['counts']['parents']['unique'],10000)
        self.assertEqual(r['children'][0]['parent_index'],9999)
        self.assertEqual(r['children'][-1]['parent_index'],0)

    def test_empty(self):
        r=audit([],[],['p'],['c'])
        self.assertEqual(r['parents'],[])
        self.assertEqual(r['children'],[])
        self.assertEqual(audit([], [{'k':1}], ['p'],['k'])['children'][0]['status'],'orphan')

    def test_random_oracle(self):
        rng=random.Random(20261231)
        for _ in range(50):
            p=[{'k':rng.randrange(10)} for _ in range(rng.randrange(20))]
            c=[{'k':rng.randrange(10)} for _ in range(rng.randrange(20))]
            r=audit(p,c,['k'],['k'])
            for row,out in zip(c,r['children']):
                hits=[i for i,x in enumerate(p) if x['k']==row['k']]
                if len(hits)==1:self.assertEqual(out['parent_index'],hits[0])
                elif not hits:self.assertEqual(out['status'],'orphan')
                else:self.assertEqual(r['duplicate_parent_groups'][out['group_id']]['parent_indices'],hits)
            for side in ('parents','children'):
                counts=r['counts'][side]
                self.assertEqual(counts['input'],sum(v for k,v in counts.items() if k!='input'))

    def test_refuse_malformed(self):
        bad=[([],[],[],[]),([],[],['x','x'],['x','y']),([],[],['x'],['x','y']),
             ([{'x':1,'other':{}}],[],['x'],['x']),([{'x':float('nan')}],[],['x'],['x']),
             ([{'x':2**53}],[],['x'],['x']),([{'x':'\ud800'}],[],['x'],['x']),
             ([{'x':1}]*10001,[],['x'],['x']),([],[],['x'*257],['x'])]
        for args in bad:
            with self.subTest(args=repr(args)[:70]),self.assertRaises(ValueError):
                audit(*args)

class CliTests(unittest.TestCase):
    def cli(self,data):
        return subprocess.run([sys.executable,str(HERE/'foreign_key_audit.py')],input=data,capture_output=True)
    def test_example(self):
        p=self.cli((HERE/'example.json').read_bytes())
        self.assertEqual((p.returncode,p.stderr,p.stdout),(0,b'',(HERE/'example.expected.json').read_bytes()))
    def test_refusal(self):
        for b in (b'[]',b'{"parents":[],"parents":[]}',b'{"v":NaN}',b'{"v":1e400}',
                  b' '*4194305,b'\xff',b'['*2000):
            p=self.cli(b)
            self.assertEqual((p.returncode,p.stdout),(2,b''))
            self.assertEqual(json.loads(p.stderr)['error']['code'],'INVALID_INPUT')
if __name__=='__main__':unittest.main()
