import json,random,subprocess,sys,unittest,hashlib,html
from html.parser import HTMLParser
from pathlib import Path
P=Path(__file__).parent;ROOT=P.parents[2]
def run(raw):
    return [subprocess.run(c,input=raw,capture_output=True,cwd=ROOT,timeout=20) for c in [['node',str(P/'cli.mjs')],[sys.executable,'-B','-m','portable_lattice.l13.dictionary_renderer']]]
def field(n,desc='description',required=False,**kw):return dict(name=n,type='text',description=desc,required=required,**kw)
def count(n,a,z,o,**kw):return dict(column=n,denominator=a+z+o,absent=a,null=z,observed=o,**kw)
def spec(f,c):return dict(fields=f,column_counts=c)
class Parse(HTMLParser):
    def __init__(self):super().__init__();self.tags=[];self.rows=[];self.row=None;self.cell=False
    def handle_starttag(self,t,a):
        self.tags.append((t,dict(a)))
        if t=='tr':self.row=[]
        if t in ('td','th') and self.row is not None:self.cell=True;self.row.append('')
    def handle_endtag(self,t):
        if t in ('td','th'):self.cell=False
        if t=='tr':self.rows.append(self.row);self.row=None
    def handle_data(self,s):
        if self.cell:self.row[-1]+=s
class Renderer(unittest.TestCase):
    def compare(self,raw):
        a,b=run(raw);self.assertEqual((a.returncode,b.returncode),(0,0),(a.stderr,b.stderr));x=json.loads(a.stdout);self.assertEqual(x,json.loads(b.stdout))
        q=json.loads(raw);by={c['column']:c for c in q['column_counts']};expected=[]
        for f in q['fields']:
            c=by[f['name']];n=c['denominator'];yes=lambda v:'Not observed (no rows)' if v is None else 'Yes' if v else 'No'
            expected.append([f['name'],f['type'],f['description'],f.get('unit') or 'Not specified',yes(f['required']),yes(c['absent']==0 if n else None),yes(c['observed']==n if n else None)]+[f'{c[k]} / {n}' for k in ('absent','null','observed')])
        p=Parse();p.feed(x['html']);self.assertEqual(p.rows[1:],expected)
        self.assertTrue(all(t in {'html','head','meta','title','body','main','h1','p','table','caption','thead','tr','th','tbody','td'} for t,a in p.tags))
        self.assertTrue(all(a.get('scope') in ('row','col') for t,a in p.tags if t=='th'))
        self.assertEqual(x['text'].splitlines()[4:],['\t'.join(r) for r in expected])
        for r in expected:
            for v in r:self.assertIn(html.escape(v,quote=True),x['html'])
        for k in ('html','text'):self.assertEqual(x[k+'_sha256'],hashlib.sha256(x[k].encode()).hexdigest())
        self.assertEqual(x['request_sha256'],hashlib.sha256(raw).hexdigest())
    def test_seeded(self):
        rng=random.Random(465);texts=['α','é','é','😀','<script> & " \'','line space',' =SUM(A1)']
        for _ in range(100):
            n=rng.randrange(20);fields=[];counts=[]
            for j in range(rng.randrange(1,10)):
                k=str(j)+rng.choice(texts);a=rng.randrange(n+1);z=rng.randrange(n-a+1);o=n-a-z
                fields.append(field(k,rng.choice(texts),bool(rng.randrange(2)),**({'unit':rng.choice(texts)} if rng.randrange(2) else {})))
                counts.append(count(k,a,z,o,**({'unobserved':a+z} if rng.randrange(2) else {})))
            rng.shuffle(counts);self.compare(json.dumps(spec(fields,counts),ensure_ascii=True).encode())
    def test_boundaries(self):
        for q in [spec([field('x')],[count('x',0,0,0)]),spec([field('x')],[count('x',0,1000000000,0)]),spec([field('😀'*32,'😀'*1024,unit='é'*64)],[count('😀'*32,0,0,1)]),spec([field(str(i)) for i in range(128)],[count(str(i),1,1,1) for i in reversed(range(128))]),spec([field('é'),field('é')],[count('é',0,0,1),count('é',0,1,0)]),spec([field('<img onerror="x">',"&<>\'\"")],[count('<img onerror="x">',1,0,0)])]:
            self.compare(json.dumps(q,ensure_ascii=True).encode())
    def test_invalid(self):
        f=field('x');c=count('x',0,0,1);bad=[spec([],[]),spec([f,f],[c,c]),spec([f],[count('y',0,0,1)]),spec([f],[dict(c,denominator=2)]),spec([f],[dict(c,unobserved=1)]),spec([f,field('y')],[c,count('y',0,0,2)]),spec([dict(f,required=1)],[c]),spec([f],[dict(c,observed=True)]),spec([dict(f,description='😀'*1025)],[c]),spec([field('😀'*33)],[c]),spec([dict(f,description=' ')],[c]),spec([f],[dict(c,absent=-1)]),spec([f],[dict(c,denominator=1000000001)]),spec([dict(f,extra=True)],[c])]
        for v in ['\x00','\x1f','\x7f','\u0085','\u200d','\ufeff','\u2028','\u2029','\ud800']:
            bad.append(spec([dict(f,description='x'+v)],[c]))
        for raw in [json.dumps(q).encode() for q in bad]+[b'\xff',b'{}',b'{"fields":[],"fields":[],"column_counts":[]}',b' '*262145,json.dumps(spec([f],[c])).replace('"observed": 1','"observed": 1.0').encode()]:
            a,b=run(raw);self.assertEqual((a.returncode,b.returncode),(2,2))
    def test_cap(self):
        raw=json.dumps(spec([field('x')],[count('x',0,0,1)])).encode();pad=raw+b' '*(262144-len(raw));self.compare(pad)
        for p in run(pad+b' '):self.assertEqual(p.returncode,2)
    def test_fixture(self):
        raw=(P/'example.json').read_bytes();self.compare(raw);self.assertEqual(run(raw)[0].stdout,(P/'example.expected.json').read_bytes())
if __name__=='__main__':unittest.main()
