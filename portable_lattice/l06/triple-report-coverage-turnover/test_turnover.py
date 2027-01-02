import copy,hashlib,json,subprocess,sys,tempfile,shutil,unittest
from pathlib import Path
from fractions import Fraction
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'turnover.py';O=ROOT/'portable_lattice/l06/triple-report-denominator-coverage/coverage.py'
def canon(q):return json.dumps(q,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=300)
def fixture(n):return json.loads((P/(n+'.json')).read_bytes())
class Tests(unittest.TestCase):
 def good(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stderr),(0,b''),r.stderr);self.assertNotIn(b'hidden-synthetic-',r.stdout);return json.loads(r.stdout)
 def bad(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_same_rates_different_support(self):
  a=self.good(fixture('same-retained'));b=self.good(fixture('same-replaced'))
  self.assertTrue(a['same_received_common_denominator']);self.assertTrue(b['same_received_common_denominator']);self.assertIs(b['same_defined_wave_rates'],True)
  self.assertTrue(a['same_delivery_coverage']);self.assertFalse(b['same_delivery_coverage'])
  self.assertEqual([a['regions'][k]['common_denominator'] for k in ('both','before_only','after_only')],[2,0,0])
  self.assertEqual([b['regions'][k]['common_denominator'] for k in ('both','before_only','after_only')],[0,2,2])
 def test_zero_support_status_and_undefined(self):
  a=self.good(fixture('zero-support-added'));self.assertTrue(a['same_received_common_denominator']);self.assertFalse(a['same_delivery_coverage'])
  self.assertEqual(a['regions']['after_only']['roster_count'],1);self.assertEqual(a['regions']['after_only']['common_denominator'],0)
  self.assertEqual(a['group_status_transition_counts']['missing_report']['received_zero_support'],1)
  b=self.good(fixture('none-to-zero'));self.assertIsNone(b['same_defined_wave_rates']);self.assertTrue(b['same_received_common_denominator']);self.assertFalse(b['same_delivery_coverage'])
 def test_independent_region_oracle(self):
  patterns=[['OMO','MOM'],['OMO','MOM'],['OOI']]
  states={'same-retained':([0],[0]),'same-replaced':([0],[1]),'zero-support-added':([0],[0,2]),'none-to-zero':([],[2]),'partial-to-complete':([0],[0,1,2])}
  for n,(a,b) in states.items():
   r=self.good(fixture(n));a=set(a);b=set(b)
   for k,inds in [('both',a&b),('before_only',a-b),('after_only',b-a),('neither',set(range(3))-(a|b))]:
    tr=[v for i in inds for v in patterns[i] if 'I' not in v];want=[sum(sum(2**j for j,x in enumerate(v) if x=='O')==i for v in tr) for i in range(8)];v=r['regions'][k]
    self.assertEqual(v['triple_mask_counts'],want);self.assertEqual(v['group_count'],len(inds));self.assertEqual(v['roster_count'],sum(len(patterns[i]) for i in inds));self.assertEqual(v['common_denominator'],len(tr));self.assertEqual(v['wave_numerators'],[sum(x[j]=='O' for x in tr) for j in range(3)])
   labels=('missing_report','received_zero_support','received_positive_support')
   def st(i,z):return labels[0] if i not in z else labels[1] if i==2 else labels[2]
   mat={s:{t:sum(st(i,a)==s and st(i,b)==t for i in range(3)) for t in labels} for s in labels}
   self.assertEqual(r['group_status_transition_counts'],mat)
 def test_exact_contract_and_rebound(self):
  q=fixture('same-replaced')
  for mut in ('parent','group','order','duplicate','stale','changed_members'):
   z=copy.deepcopy(q)
   if mut=='parent':z['after']['request']['parent']['stdout_sha256']='0'*64
   if mut=='group':z['after']['request']['groups'][0]['group_id']='different'
   if mut=='order':z['after']['request']['groups'].reverse()
   if mut=='duplicate':z['after']['request']['groups'][1]['roster_ids']+=z['after']['request']['groups'][0]['roster_ids']
   if mut=='stale':z['after']['stdout_sha256']='0'*64
   if mut=='changed_members':z['after']['request']['groups'][1]['roster_ids'].reverse()
   self.bad(z)
  z=copy.deepcopy(q);z['after']['request']['groups'].reverse();r=call(O,z['after']['request']);self.assertEqual((r.returncode,r.stderr),(0,b''));z['after']['stdout_sha256']=hashlib.sha256(r.stdout).hexdigest();self.bad(z) # valid actual O, wrong ordered partition
  self.bad(b'{"before":{},"before":{}}')
 def test_one_undefined_side(self):
  q=dict(before=fixture('none-to-zero')['before'],after=fixture('same-retained')['after']);r=self.good(q)
  self.assertIsNone(r['same_defined_wave_rates']);self.assertIsNone(r['same_defined_adjacent_signed_differences'])
  self.assertFalse(r['same_received_common_denominator']);self.assertEqual(r['regions']['after_only']['common_denominator'],2)
 def test_input_bound(self):self.bad(b' '*(16*1024*1024+4097))
 def test_valid_dependency_gate(self):
  q=fixture('same-retained');self.good(q);ds=json.loads((P/'SOURCE_PINS.json').read_text())['files'];self.assertEqual(len(ds),15)
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);cli=root/CLI.relative_to(ROOT);cli.parent.mkdir(parents=True);shutil.copyfile(CLI,cli)
   for d in ds:
    p=root/d['path'];p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/d['path'],p)
   for d in ds:
    p=root/d['path'];b=p.read_bytes();mark=root/'marker';marker=('open('+repr(str(mark))+').close()\n').encode();p.write_bytes(marker+b' '*(len(b)-len(marker)))
    r=call(cli,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(mark.exists());p.write_bytes(b)
   self.assertEqual(call(cli,q).returncode,0)
if __name__=='__main__':unittest.main()
