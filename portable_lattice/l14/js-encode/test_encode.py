import base64,hashlib,json,random,subprocess,sys,unittest
from pathlib import Path
P=Path(__file__).parent;ROOT=P.parents[2]
def js(raw):return subprocess.run(['node',str(P/'cli.mjs')],input=raw,capture_output=True,cwd=ROOT,timeout=30)
def py(raw):return subprocess.run([sys.executable,'-B','-m','portable_lattice.l14.inert_table'],input=raw,capture_output=True,cwd=ROOT,timeout=30)
def canon(v):return json.dumps(v,ensure_ascii=True,separators=(',',':'),sort_keys=True)
def token(v):
    t,x=v['type'],v['value']
    return x if t in ('integer','real') else canon(x)
def raw_table(t):
    return '{"headers":'+canon(t['headers'])+',"rows":['+','.join('['+','.join(token(x) for x in row)+']' for row in t['rows'])+']}'
def tag(t,v):return dict(type=t,value=v)
def spec(h,r):return dict(operation='encode',table=dict(headers=h,rows=r))
def sha(s):return hashlib.sha256(s.encode('ascii')).hexdigest()
class Encode(unittest.TestCase):
    def compare(self,q):
        t=q['table'];r=js(canon(q).encode());self.assertEqual(r.returncode,0,r.stderr);out=json.loads(r.stdout)
        raw=raw_table(t);p=py(('{"operation":"encode","table":'+raw+'}').encode());self.assertEqual(p.returncode,0,p.stdout);self.assertEqual(out,json.loads(p.stdout))
        expected=''.join(','.join('L14_'+base64.urlsafe_b64encode(x.encode('ascii')).decode().rstrip('=') for x in row)+'\n' for row in [[canon(x) for x in t['headers']]]+[[token(x) for x in row] for row in t['rows']])
        self.assertEqual(out['transport'],expected);self.assertEqual(out['manifest']['table_sha256'],sha(raw));self.assertEqual(out['manifest']['transport_sha256'],sha(expected))
        dec=py(canon(dict(operation='decode',**out)).encode());self.assertEqual(dec.returncode,0,dec.stdout);self.assertEqual(dec.stdout,raw.encode()+b'\n')
    def test_seeded(self):
        rng=random.Random(531);vals=[tag('null',None),tag('boolean',True),tag('boolean',False),tag('string','=SUM(1,2)'),tag('string','😀é\n\x00'),tag('integer',str(2**1000)),tag('integer','-42'),tag('real','-0.0'),tag('real','0.015625'),tag('real','1000000000.0'),tag('real','-15.125')]
        for _ in range(100):
            n=rng.randrange(1,7);rows=[[rng.choice(vals) for j in range(n)] for i in range(rng.randrange(10))]
            if rows and rng.randrange(2):rows.append(rows[0])
            self.compare(spec([str(i) for i in range(n)],rows))
    def test_boundaries(self):
        for q in [spec([''],[]),spec(['x'],[[tag('string','😀'*512)]]),spec(['x'],[[tag('integer',str(2**1024-1))],[tag('integer',str(-(2**1024-1)))]]),spec([str(i) for i in range(64)],[[tag('null',None)]*64]),spec(['x'],[[tag('boolean',False)]]*1000),spec(['x'],[[tag('integer','0')],[tag('real','0.0')],[tag('real','-0.0')],[tag('real','-1000000000.0')]])]:self.compare(q)
    def test_invalid(self):
        bad=[spec([],[]),spec(['x','x'],[]),spec(['x'],[[]]),spec(['x'],[[tag('null',False)]]),spec(['x'],[[tag('boolean',1)]]),spec(['x'],[[tag('integer','01')]]),spec(['x'],[[tag('integer','-0')]]),spec(['x'],[[tag('integer',str(2**1024))]]),spec(['x'],[[tag('real','1.01')]]),spec(['x'],[[tag('real','1.000')]]),spec(['x'],[[tag('real','1000000000.015625')]]),spec(['x'],[[tag('real','1e0')]]),spec(['x'],[[tag('string','\ud800')]]),spec(['x'],[[tag('string','😀'*513)]]),spec(['x'],[[tag('string','a'*2048)]]*1001),spec(['x'],[[tag('string','😀'*512)]]*400),spec(['x'],[[dict(tag('null',None),extra=True)]])]
        for raw in [canon(x).encode() for x in bad]+[b'\xff',b'{}',b'{"operation":"encode","operation":"encode","table":{"headers":["a"],"rows":[]}}',b' '*5242881]:
            r=js(raw);self.assertEqual((r.returncode,r.stdout),(2,b''))
    def test_narrowed_real_and_large_table(self):
        q=spec(['x'],[[tag('string','😀'*512)]]*330);self.compare(q)
        for v in ('1.01','1000000000.015625'):
            q=spec(['x'],[[tag('real',v)]])
            self.assertEqual(js(canon(q).encode()).returncode,2)
            raw=raw_table(q['table'])
            self.assertEqual(py(('{"operation":"encode","table":'+raw+'}').encode()).returncode,0)
    def test_tamper(self):
        q=spec(['x'],[[tag('integer','9')]]);o=json.loads(js(canon(q).encode()).stdout)
        for mutate in [lambda x:x.update(transport=x['transport'].replace('L14_OQ','L14_OA')),lambda x:x['manifest'].update(rows=2),lambda x:x['manifest'].update(table_sha256='0'*64)]:
            x=json.loads(json.dumps(o));mutate(x);self.assertEqual(py(canon(dict(operation='decode',**x)).encode()).returncode,2)
    def test_fixture(self):
        raw=(P/'example.json').read_bytes();self.compare(json.loads(raw));self.assertEqual(js(raw).stdout,(P/'example.expected.json').read_bytes())
if __name__=='__main__':unittest.main()
