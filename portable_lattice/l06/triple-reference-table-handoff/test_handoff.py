from pathlib import Path
from fractions import Fraction
import base64,copy,hashlib,json,subprocess,sys,tempfile,shutil,unittest
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'handoff.py';T=ROOT/'portable_lattice/l14/inert_table.py'
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=180)
def fixture(n):return json.loads((P/(n+'.json')).read_bytes())
def actual(p,q):
 r=call(p,q);assert (r.returncode,r.stderr)==(0,b''),r.stderr;return json.loads(r.stdout)
def decode(x):return actual(T,dict(operation='decode',**x))
def encode(x):return actual(T,dict(operation='encode',table=x))
def records(t):return [dict(zip(t['headers'],row)) for row in t['rows']]
class Tests(unittest.TestCase):
 def good(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stderr),(0,b''),r.stderr);self.assertNotIn(b'synthetic-id-',r.stdout);x=json.loads(r.stdout);self.assertEqual(x['bundle_sha256'],sha(canon(x['bundle'])));return x
 def bad(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def tables(self,r):return {k:records(decode(v)) for k,v in r['bundle'].items()}
 def test_opposite_and_receiver(self):
  a,b=(self.good(fixture(n)) for n in ('left-heavy','right-heavy'));ta,tb=(self.tables(r) for r in (a,b))
  self.assertEqual([len(ta[x]) for x in ('context','adjacent','waves','masks')],[1,2,3,8])
  self.assertEqual([r['pooled_signed_difference'] for r in ta['adjacent']],['0','0'])
  self.assertEqual([r['weighted_signed_difference'] for r in ta['adjacent']],['-1/2','1/2'])
  self.assertEqual([r['weighted_signed_difference'] for r in tb['adjacent']],['1/2','-1/2'])
  self.assertEqual(ta['context'][0]['weighted_endpoint_signed_difference'],tb['context'][0]['weighted_endpoint_signed_difference'])
  q=fixture('left-heavy');q.update(bundle=a['bundle'],bundle_sha256=a['bundle_sha256']);r=self.good(q);self.assertEqual(r['verification'],'received_exact_reference_bundle');self.assertEqual(r['bundle'],a['bundle'])
  q.update(bundle=b['bundle'],bundle_sha256=b['bundle_sha256']);self.bad(q)
 def test_null_vs_zero(self):
  a,b,c=[self.tables(self.good(fixture(n))) for n in ('positive-empty','zero-weight','unknown')]
  self.assertEqual(a['context'][0]['reference_status'],'withheld_positive_weight_empty')
  self.assertEqual(b['context'][0]['reference_status'],'available')
  self.assertEqual(c['context'][0]['reference_status'],'not_invoked')
  self.assertIsNone(a['waves'][1]['weighted_rate']);self.assertEqual(b['waves'][1]['weighted_rate'],'0')
  self.assertIsNone(c['adjacent'][0]['pooled_denominator']);self.assertEqual(b['adjacent'][0]['pooled_tt_count'],0)
  self.assertIs(type(b['adjacent'][0]['pooled_tt_count']),int)
  self.assertTrue(all(x['count'] is None for x in c['masks']))
 def test_valid_reencoded_tamper(self):
  q=fixture('positive-empty');r=self.good(q);b=copy.deepcopy(r['bundle']);t=decode(b['waves']);i=t['headers'].index('weighted_rate');t['rows'][1][i]='0';b['waves']=encode(t)
  q.update(bundle=b,bundle_sha256=sha(canon(b)));self.bad(q)
  q=fixture('left-heavy');r=self.good(q);b=copy.deepcopy(r['bundle']);t=decode(b['adjacent']);t['rows'].reverse();b['adjacent']=encode(t);q.update(bundle=b,bundle_sha256=sha(canon(b)));self.bad(q)
 def test_typed_mask_and_fraction_oracle(self):
  r=self.tables(self.good(fixture('left-heavy')));m=r['masks'];self.assertEqual(sum(x['count'] for x in m),2)
  for i,x in enumerate(m):
   self.assertEqual((x['mask'],x['observed_w0'],x['observed_w1'],x['observed_w2']),(i,*[bool(i&(1<<k)) for k in range(3)]))
   self.assertTrue(all(type(x[k]) is bool for k in ('observed_w0','observed_w1','observed_w2')))
  a=r['adjacent'];w=r['waves']
  for i,x in enumerate(a):
   self.assertEqual(Fraction(x['weighted_signed_difference']),Fraction(w[i+1]['weighted_rate'])-Fraction(w[i]['weighted_rate']))
   self.assertEqual(sum(x['pooled_'+c+'_count'] for c in ('tt','tf','ft','ff')),x['pooled_denominator'])
  self.assertEqual(sum(Fraction(x['weighted_signed_difference']) for x in a),Fraction(r['context'][0]['weighted_endpoint_signed_difference']))
 def test_stale_shape_and_lexical(self):
  q=fixture('left-heavy');r=self.good(q)
  for z in [dict(q,reference_stdout_sha256='0'*64),dict(q,bundle=r['bundle'],bundle_sha256='0'*64),dict(q,bundle=None,bundle_sha256=r['bundle_sha256']),dict(q,bundle={'waves':r['bundle']['waves']},bundle_sha256=sha(canon({'waves':r['bundle']['waves']})))]:
   self.bad(z)
  self.bad(b'{"reference_request":{},"reference_request":{}}')
 def test_independent_inert_wire_oracle(self):
  for name in ('left-heavy','positive-empty','unknown'):
   b=self.good(fixture(name))['bundle']
   for label,v in b.items():
    text=v['transport'];manifest=v['manifest'];cells=[]
    self.assertEqual(sha(text.encode('ascii')),manifest['transport_sha256'])
    for line in text.splitlines():
     row=[]
     for tok in line.split(','):
      self.assertTrue(tok.startswith('L14_'));payload=tok[4:];raw=base64.urlsafe_b64decode(payload+'='*(-len(payload)%4));x=json.loads(raw)
      self.assertEqual(raw,canon(x))
      row.append(x)
     cells.append(row)
    table=dict(headers=cells[0],rows=cells[1:]);self.assertEqual(canon(table),canon(decode(v)));self.assertEqual(sha(canon(table)),manifest['table_sha256'])
    self.assertEqual((len(table['rows']),len(table['headers'])),(manifest['rows'],manifest['columns']))
 def test_input_bound(self):
  self.bad(b' '*(3*1024*1024+128*1024+4097))
 def test_dependencies_valid_tamper(self):
  q=fixture('left-heavy');self.good(q);ds=json.loads((P/'SOURCE_PINS.json').read_text())['files'];self.assertEqual(len(ds),13)
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);cli=root/CLI.relative_to(ROOT);cli.parent.mkdir(parents=True);shutil.copyfile(CLI,cli)
   for d in ds:
    p=root/d['path'];p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/d['path'],p)
   for d in ds:
    p=root/d['path'];b=p.read_bytes();mark=root/'marker';marker=('open('+repr(str(mark))+').close()\n').encode();p.write_bytes(marker+b' '*(len(b)-len(marker)))
    r=call(cli,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(mark.exists());p.write_bytes(b)
   self.assertEqual(call(cli,q).returncode,0)
if __name__=='__main__':unittest.main()
