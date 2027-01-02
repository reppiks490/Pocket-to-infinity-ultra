import hashlib
import itertools
import json
import pathlib
import subprocess
import sys
import unittest
from group_split import split

ROOT=pathlib.Path(__file__).resolve().parent
P=[{'partition':'train','weight':3},{'partition':'test','weight':1}]
R=[{'record_id':'a','group_id':'g1'},{'record_id':'b','group_id':'g1'},{'record_id':'c','group_id':'g2'}]

class SplitTests(unittest.TestCase):
    def test_perm(self):
        base=split(R,'s',P)
        for perm in itertools.permutations(R):
            self.assertEqual(split(list(perm),'s',list(reversed(P))),base)
        self.assertEqual(base['assignments'][0]['partition'],base['assignments'][1]['partition'])
        self.assertEqual(sum(x['record_count'] for x in base['partitions']),3)
        self.assertEqual(sum(x['group_count'] for x in base['partitions']),2)

    def test_exact_oracle(self):
        groups=[{'record_id':str(i),'group_id':str(i)} for i in range(500)]
        r=split(groups,'𝛂',P)
        for a in r['assignments']:
            msg=b'pocket-lattice-l11-group-v1\x00'+json.dumps(['𝛂',a['group_id']],ensure_ascii=False,separators=(',',':')).encode()
            h=int(hashlib.sha256(msg).hexdigest(),16)
            expected='test' if 4*h < 2**256 else 'train'
            self.assertEqual(a['partition'],expected)

    def test_ambiguous_concatenation(self):
        self.assertNotEqual(split([{'record_id':'a','group_id':'bc'}],'a',P)['config_sha256'],
                            split([{'record_id':'a','group_id':'c'}],'ab',P)['config_sha256'])
        self.assertNotEqual(split([{'record_id':'a','group_id':'bc'}],'a',P)['groups'][0]['group_sha256'],
                            split([{'record_id':'a','group_id':'c'}],'ab',P)['groups'][0]['group_sha256'])

    def test_audit(self):
        proposed=[{'record_id':'a','group_id':'g1','partition':'train'},
                  {'record_id':'b','group_id':'incorrect','partition':'test'},
                  {'record_id':'extra','group_id':'g3','partition':'train'}]
        r=split(R,'s',P,proposed)['audit']
        self.assertEqual(r['missing_record_ids'],['c'])
        self.assertEqual(r['unknown_record_ids'],['extra'])
        self.assertEqual(r['wrong_group_record_ids'],['b'])
        self.assertEqual(r['leaked_group_ids'],['g1'])
        self.assertFalse(r['passes'])
        clean=split(R,'s',P)['assignments']
        self.assertTrue(split(R,'s',P,clean)['audit']['passes'])

    def test_empty_and_one_partition(self):
        self.assertEqual(split([],'s',P)['assignments'],[])
        r=split(R,'s',[{'partition':'everything','weight':1}])
        self.assertEqual({x['partition'] for x in r['assignments']},{'everything'})

    def test_join_stability(self):
        old=split(R,'s',P)
        extra=[{'record_id':'xx','group_id':'g1'},{'record_id':'yy','group_id':'unseen'}]
        new=split(extra+R,'s',P)
        self.assertEqual([x for x in new['assignments'] if x['record_id'] in {'a','b','c'}],old['assignments'])
        self.assertNotEqual(old['record_set_sha256'],new['record_set_sha256'])

    def test_maximum_records_and_partitions(self):
        rows=[{'record_id':str(i),'group_id':'g'+str(i//10)} for i in range(10000)]
        parts=[{'partition':'p'+str(i),'weight':1_000_000} for i in range(32)]
        rep=split(rows,'synthetic',parts)
        self.assertEqual(rep['counts'],dict(records=10000,groups=1000))
        self.assertEqual(sum(x['record_count'] for x in rep['partitions']),10000)
        self.assertEqual(sum(x['group_count'] for x in rep['partitions']),1000)
        assigned={r['group_id']:r['partition'] for r in rep['groups']}
        self.assertTrue(all(assigned[r['group_id']]==r['partition'] for r in rep['assignments']))

    def test_bounds_and_refusal(self):
        for records,salt,parts,proposed in (
            (R+R,'s',P,None),(R,' ',P,None),(R,'s',[],None),(R,'s',P+P,None),
            (R,'s',[{'partition':'x','weight':True}],None),(R,'s',[{'partition':'x','weight':0}],None),
            ([{'record_id':'x','group_id':'\ud800'}],'s',P,None),
            (R,'s',P,[{'record_id':'a','group_id':'g1','partition':'fake'}]),
            (R,'s',P,[{'record_id':'a','group_id':'g1','partition':'test'}]*2),
            ([{'record_id':str(i),'group_id':'x'} for i in range(10001)],'s',P,None)):
            with self.subTest(n=len(records)),self.assertRaises(ValueError):split(records,salt,parts,proposed)

class CliTests(unittest.TestCase):
    def cli(self,b):return subprocess.run([sys.executable,str(ROOT/'group_split.py')],input=b,capture_output=True)
    def test_example(self):
        p=self.cli((ROOT/'example.json').read_bytes())
        self.assertEqual((p.returncode,p.stderr,p.stdout),(0,b'',(ROOT/'example.expected.json').read_bytes()))
    def test_invalid(self):
        for b in (b'[]',b'{"records":[],"records":[]}',b'{"a":NaN}',b'{"a":1.1}',b' '*4194305,b'\xff',b'['*2000):
            p=self.cli(b)
            self.assertEqual((p.returncode,p.stdout),(2,b''))
            self.assertEqual(json.loads(p.stderr)['error']['code'],'INVALID_INPUT')

if __name__=='__main__':unittest.main()
