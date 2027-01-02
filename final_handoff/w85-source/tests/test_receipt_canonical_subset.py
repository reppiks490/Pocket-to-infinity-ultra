import hashlib,json,random,subprocess,pathlib,unittest
from receipt_canonical_subset import verify
PROFILE='pocket-engine-canonical-safe-integer-v1'
class ReceiptCanonicalSubset(unittest.TestCase):
    def reference(self,values):
        root=pathlib.Path(__file__).resolve().parents[1]
        script="""import {canonical} from './offline/engine.mjs'; import {createHash} from 'node:crypto'; let b=''; for await(const s of process.stdin)b+=s; console.log(JSON.stringify(JSON.parse(b).map(v=>createHash('sha256').update(canonical(v),'utf8').digest('hex'))));"""
        p=subprocess.run(['node','--input-type=module','-e',script],cwd=root,input=json.dumps(values,ensure_ascii=True),text=True,capture_output=True,check=True,timeout=15)
        return json.loads(p.stdout)
    def test_utf16_sort_and_independent_js_oracle(self):
        rng=random.Random(8103)
        def make(depth=0):
            if depth>3 or rng.randrange(3)==0:
                return rng.choice([None,True,False,0,9007199254740991,-9007199254740991,'é😀\n\t"\\','\u2028\u2029'])
            if rng.randrange(2):return [make(depth+1)for _ in range(rng.randrange(4))]
            return {rng.choice(['😀','\ue000','A','a','2','10','é','\u2028'])+str(i):make(depth+1)for i in range(rng.randrange(4))}
        values=[{'😀':1,'\ue000':2,'10':0,'2':False}]+[make()for _ in range(300)]
        hashes=self.reference(values)
        for value,h in zip(values,hashes):
            r=verify({'status':'EXECUTED','result':value,'result_sha256':h},PROFILE)
            self.assertEqual(r['status'],'MATCHED')
            self.assertFalse(r['execution_authorized'])
            self.assertFalse(r['source_authenticated'])
        self.assertEqual(verify({'status':'EXECUTED','result':values[0],'result_sha256':'0'*64},PROFILE)['status'],'MISMATCH')
    def test_explicit_profile_and_unsupported_numeric(self):
        base={'status':'EXECUTED','result':1.0,'result_sha256':'a'*64}
        self.assertEqual(verify(base,PROFILE)['status'],'UNVERIFIED_NUMBER')
        self.assertEqual(verify({**base,'result':2**53},PROFILE)['status'],'UNVERIFIED_NUMBER')
        self.assertEqual(verify({**base,'result':-0.0},PROFILE)['status'],'UNVERIFIED_NUMBER')
        self.assertEqual(verify(base,'unknown')['status'],'UNVERIFIED_PROFILE')
        self.assertEqual(verify({'status':'PLANNED','result':1,'result_sha256':'a'*64},PROFILE)['status'],'INVALID_RECEIPT')
        self.assertEqual(verify({'status':'EXECUTED','result':1,'result_sha256':'g'*64},PROFILE)['status'],'INVALID_RECEIPT')
    def test_bad_values_refused(self):
        for value in ({1:'a'}, {'x':'\ud800'}, {'x':object()}, [float('inf')]):
            self.assertNotEqual(verify({'status':'EXECUTED','result':value,'result_sha256':'a'*64},PROFILE)['status'],'MATCHED')
    def test_resource_bounds(self):
        x=0
        for _ in range(42):x=[x]
        for value in (x,[0]*50001,'a'*(1024*1024+1)):
            self.assertEqual(verify({'status':'EXECUTED','result':value,'result_sha256':'a'*64},PROFILE)['status'],'INVALID_OR_BOUNDED_RESULT')
