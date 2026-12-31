import base64,copy,hashlib,json,random,re,subprocess,sys,unittest
from pathlib import Path
P=Path(__file__).parent;ROOT=P.parents[2]
def b64(b):return base64.b64encode(b).decode()
def sha(b):return hashlib.sha256(b).hexdigest()
def python(req):
    return subprocess.run([sys.executable,'-B','-m','portable_lattice.l16.custody.custody'],input=json.dumps(req).encode(),capture_output=True,cwd=ROOT,timeout=30)
def split(raw):
    p=python(dict(operation='split',source_base64=b64(raw)));assert p.returncode==0,p.stderr;return json.loads(p.stdout)
def js(raw):return subprocess.run(['node',str(P/'cli.mjs')],input=raw,capture_output=True,cwd=ROOT,timeout=30)
def restore(i):return js(json.dumps(dict(operation='restore',inventory=i)).encode())
class Custody(unittest.TestCase):
    def compare(self,raw):
        inv=split(raw);p=restore(inv);self.assertEqual(p.returncode,0,p.stderr);r=json.loads(p.stdout)
        self.assertEqual(base64.b64decode(r['source_base64']),raw);self.assertEqual(r['source_length'],len(raw));self.assertEqual(r['source_sha256'],sha(raw))
        self.assertEqual(r,json.loads(python(dict(operation='restore',inventory=inv)).stdout))
        segments=re.findall(rb'[^\n]*\n|[^\n]+$',raw)
        self.assertEqual([b64(x) for x in segments],[x['base64'] for x in inv['lines']])
    def test_generated(self):
        rng=random.Random(43);choices=[b'{}',b'{"x":1}',b'{"x":false}',b'{"x":null}',b'{"x":[1]}',b'{"x":1,"x":2}',b'{"x":"a"}',b'{"x":"\\ud800"}',b'\xff',b' ',b'[]']
        for _ in range(100):
            raw=b''.join(rng.choice(choices)+rng.choice([b'\n',b'\r\n']) for i in range(rng.randrange(12)))
            if rng.randrange(2):raw=raw.rstrip(b'\n')
            self.compare(raw)
    def test_bounds(self):
        for raw in [b'',b'\n',b'\r',b'\r\n',b'{}\n{}',b'{"x":9007199254740991}\n',b'{"x":-9007199254740991}',b'{"x":"\\ud83d\\ude00","__proto__":true}',b'{"x":NaN}',b'X'*70000+b'\n{}',b'\n'*10000,b'X'*2097152]:
            self.compare(raw)
    def test_tamper(self):
        raw=b'{"x":1}\n\xff\n{}';inv=split(raw)
        mutations=[lambda i:i['lines'].reverse(),lambda i:i['lines'].pop(),lambda i:i['lines'][0].update(ordinal=True),lambda i:i['lines'][0].update(length=1),lambda i:i['lines'][0].update(sha256='0'*64),lambda i:i['lines'][0].update(base64=i['lines'][0]['base64']+'='),lambda i:i.update(source_sha256='0'*64),lambda i:i.update(source_length=1),lambda i:i['lines'][0].update(classification='rejected'),lambda i:i['receipt']['accepted'][0]['record'].update(x=True),lambda i:i['receipt']['accepted'][0]['record'].update(x=2),lambda i:i['receipt']['rejected'][0].update(reason='blank_line'),lambda i:i['receipt']['counts'].update(lines=0),lambda i:i.update(reviewed_parent_sha256='0'*64)]
        for mutate in mutations:
            x=copy.deepcopy(inv);mutate(x);r=restore(x);self.assertEqual((r.returncode,r.stdout),(2,b''))
        x=split(b'{}\n{}\n');x['lines'][0].update(length=6,sha256=sha(b'{}\n{}\n'),base64=b64(b'{}\n{}\n'));x['lines'].pop();self.assertEqual(restore(x).returncode,2)
    def test_unsupported(self):
        for raw in [b'{"x":1.0}',b'{"x":1e0}',b'{"x":-0}',b'{"x":9007199254740992}']:
            self.assertEqual(restore(split(raw)).returncode,2)
        for raw in [b'\xff',b'{}',b'{"operation":"restore","operation":"restore","inventory":{}}',b' '*16777217]:
            self.assertEqual(js(raw).returncode,2)
    def test_sample(self):
        raw=(P/'example.json').read_bytes();r=js(raw);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(r.stdout,(P/'example.expected.json').read_bytes())
if __name__=='__main__':unittest.main()
