import base64, hashlib, json, random, subprocess, sys, unittest
from pathlib import Path
P=Path(__file__).parent;ROOT=P.parents[2]
def call(raw,transport=None):
    return subprocess.run(['node',str(P/'cli.mjs')],input=base64.b64encode(raw)+b'\n' if transport is None else transport,capture_output=True,cwd=ROOT,timeout=15)
def compare(raw):
    a=call(raw);b=subprocess.run([sys.executable,'-B','-m','portable_lattice.l16.quarantine'],input=raw,capture_output=True,cwd=ROOT,timeout=15)
    assert a.returncode==b.returncode,(a.stderr,b.stderr)
    x=json.loads(a.stdout);y=json.loads(b.stdout)
    if 'error' in y:assert x==y;return x
    y['accepted']=[{k:v for k,v in row.items() if k!='record'} for row in y['accepted']]
    assert x==y,(x,y)
    lines=raw.split(b'\n');physical=[l+b'\n' for l in lines[:-1]]+([lines[-1]] if lines[-1] else [])
    assert x['input_sha256']==hashlib.sha256(raw).hexdigest()
    for l,row in zip(physical,sorted(x['accepted']+x['rejected'],key=lambda r:r['line'])):assert row['sha256']==hashlib.sha256(l).hexdigest()
    return x
class TestQuarantine(unittest.TestCase):
    def test_generated(self):
        rng=random.Random(96)
        choices=[b'{}',b'{"x":1}',b'{"x":false}',b'{"x":null}',b'{"x":"a"}',b'{"x":[1]}',b'{"x":1,"x":2}',b'{"x":NaN}',b'{"x":1e999}',b'{"x":"\\ud800"}',b'{"x":',b' ',b'\xfe',b'[]',b'{"x":{"a":1,"a":2}}',b'{"x":"[{}]"}']
        for _ in range(110):
            parts=[]
            for i in range(rng.randrange(1,14)):
                line=rng.choice(choices) if rng.randrange(2) else json.dumps({'x':rng.randrange(-100000,100000),'key':'é😀'+str(i)}).encode()
                parts.append(line+rng.choice([b'\n',b'\r\n']))
            raw=b''.join(parts)
            if rng.randrange(2):raw=raw.rstrip(b'\n')
            compare(raw)
    def test_boundaries(self):
        cases=[b'',b'\n',b'\r\n',b'{}\r',b'\xef\xbb\xbf{}\n',b'{"x":"\\ud83d\\ude00"}',b'{"x":"\\ud83d"}',b'{"\\ud800":0}',b'{"x":1,"\\u0078":2}',b'{"x":1,"x":2,}',b'{"x":1,"x":NaN}',b'{"x":1,"x":2}x',b'{"x":-Infinity}',b'{"x":01}',b'{"x":'+b'1'*512+b'}',b'{"x":'+b'1'*513+b'}',b'{"x":-'+b'1'*512+b'}',b'{"x":1e'+b'0'*511+b'}',b'['*65+b']'*65,b'['*64+b']'*64,b']',b'\t\r ',b' '*32768,b' '*32769,b' '*65536+b'\n',b'\n'*10000,b'\n'*10001,b'a'*(2*1024*1024+1),
               json.dumps({str(i):None for i in range(128)}).encode(),json.dumps({str(i):None for i in range(129)}).encode(),b'{"x":"'+b'a'*32760+b'"}',b'{"x":"'+b'a'*32761+b'"}']
        for raw in cases:compare(raw)
    def test_bad_transport(self):
        for raw in [b'!!!!',b'YQ=',b'YR==',b'YQ==\n\n',b' YQ==',b'YQ==\r\n',b'\xff',b'YQ==YQ==']:
            p=call(b'',raw);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b'')
    def test_sample(self):
        raw=base64.b64decode((P/'example.b64').read_bytes());compare(raw);a=call(raw);self.assertEqual(a.stdout,(P/'example.expected.json').read_bytes())
if __name__=='__main__':unittest.main()
