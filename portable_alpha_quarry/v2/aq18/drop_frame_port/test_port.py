import hashlib,json,subprocess,unittest,pathlib, random
P=pathlib.Path(__file__).resolve().parent
assert hashlib.sha256((P/'drop_frame.py').read_bytes()).hexdigest()=='a8fc082786277aa71e51d262aecc9129451479a19816ddb990413518f451c2ed'
def run(cmd,raw):
 p=subprocess.run(cmd,input=raw,capture_output=True,cwd=P);return p.returncode,p.stdout
class Port(unittest.TestCase):
 def parity(self,raw,code=0):
  if not isinstance(raw,bytes):raw=json.dumps(raw).encode()
  a=run(['python3','-I','-B','drop_frame.py'],raw);b=run(['node','cli.js'],raw);self.assertEqual(a,b);self.assertEqual(a[0],code);return json.loads(a[1])
 def test_sample(self):self.parity((P/'example.json').read_bytes())
 def test_independent_minute_boundaries(self):
  for rate,n,d in [('30000/1001',30,2),('60000/1001',60,4)]:
   pairs=[];index=0;rng=random.Random(n)
   for minute in range(1440):
    first=d if minute%10 else 0;length=60*n-first
    for offset in (0,length-1,rng.randrange(length)):
     raw=offset+first;label=f'{minute//60:02}:{minute%60:02}:{raw//n:02};{raw%n:02}';pairs.append({'frame':index+offset,'label':label})
    index+=length
   self.assertEqual(index,2589408 if n==30 else 5178816)
   for j in range(0,len(pairs),4096):
    a=pairs[j:j+4096]
    for key in ('frames','labels'):
     field='frame' if key=='frames' else 'label';out=self.parity({'rate':rate,key:[x[field] for x in a]});self.assertEqual(out['items'],a);self.assertEqual(out['day_frames'],index)
 def test_refusals(self):
  raws=[b'{}',b'{"rate":"30000/1001","frames":[1.0]}',b'{"rate":"30000/1001","frames":[1e0]}',b'{"rate":"30000/1001","frames":[true]}',b'{"rate":"30000/1001","frames":[-1]}',b'{"rate":"30000/1001","frames":[2589408]}',b'{"rate":"60000/1001","frames":[5178816]}',b'{"rate":"60000/1001","labels":["00:01:00;03"]}',b'{"rate":"30000/1001","labels":["00:01:00;01"]}',b'{"rate":"30000/1001","labels":["24:00:00;00"]}',b'{"rate":"30","frames":[0]}',b'{"rate":"30000/1001","frames":[]}',b'{"rate":"30000/1001","frames":[1],"frames":[2]}',b'{"rate":"30000/1001","frames":[1],"labels":["00:00:00;01"]}',b'\xff',b'\xef\xbb\xbf{}',b' '*262145,json.dumps({'rate':'30000/1001','frames':[0]*4097}).encode()]
  for raw in raws:
   with self.subTest(raw=raw[:60]):self.parity(raw,2)
 def test_lexical(self):
  self.parity(b'{"fr\\u0061mes":[-0,0,1799],"rate":"30000/1001"}')
if __name__=='__main__':unittest.main()
