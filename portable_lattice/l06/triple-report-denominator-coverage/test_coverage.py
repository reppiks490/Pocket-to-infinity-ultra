import copy,hashlib,json,subprocess,sys,tempfile,shutil,unittest
from pathlib import Path
from fractions import Fraction
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'coverage.py'
def canon(q):return json.dumps(q,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=240)
def fixture(n):return json.loads((P/(n+'.json')).read_bytes())
class Tests(unittest.TestCase):
 def good(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stderr),(0,b''),r.stderr);self.assertNotIn(b'hidden-synthetic-',r.stdout);return json.loads(r.stdout)
 def bad(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_same_rates_missing_denominator(self):
  a=self.good(fixture('complete'));b=self.good(fixture('half'))
  self.assertEqual((a['expected_common_denominator'],a['received_common_denominator'],a['missing_common_denominator']),(4,4,0))
  self.assertEqual((b['expected_common_denominator'],b['received_common_denominator'],b['missing_common_denominator']),(4,2,2))
  self.assertEqual(a['received_wave_rates'],b['received_wave_rates']);self.assertEqual(b['received_wave_rates'],['1/2']*3)
  self.assertEqual(b['received_common_coverage'],'1/2');self.assertEqual((a['received_roster_count'],b['received_roster_count']),(5,2))
 def test_zero_support_not_missing(self):
  a=self.good(fixture('missing-zero'));b=self.good(fixture('zero-only'));c=self.good(fixture('none'))
  self.assertEqual(a['missing_common_denominator'],0);self.assertEqual(a['missing_roster_count'],1);self.assertFalse(a['all_groups_received'])
  self.assertEqual(b['received_common_denominator'],0);self.assertEqual(b['received_zero_support_groups'],1);self.assertEqual(b['received_roster_count'],1)
  self.assertIsNone(b['received_wave_rates']);self.assertIsNone(c['received_wave_rates']);self.assertEqual(c['received_zero_support_groups'],0)
 def test_independent_counts(self):
  for n,which in [('complete',[0,1,2]),('half',[0]),('zero-only',[2]),('none',[])]:
   r=self.good(fixture(n));rows=[['OMO','MOM'],['OMO','MOM'],['OOI']];tr=[v for i,z in enumerate(rows) if i in which for v in z if 'I' not in v]
   counts=[sum(sum(2**k for k,x in enumerate(v) if x=='O')==j for v in tr) for j in range(8)]
   self.assertEqual(r['received_triple_mask_counts'],counts);self.assertEqual(r['received_wave_numerators'],[sum(v[k]=='O' for v in tr) for k in range(3)])
   self.assertEqual(r['received_wave_rates'],[str(Fraction(sum(v[k]=='O' for v in tr),len(tr))) for k in range(3)] if tr else None)
 def test_invalid_partition_and_rebound(self):
  q=fixture('complete')
  for mut in ('duplicate','omit','wrong_group','bad_sha','not_receiver','parent_not_receiver','changed_record'):
   z=copy.deepcopy(q)
   if mut=='duplicate':z['groups'][1]['roster_ids']+=z['groups'][0]['roster_ids']
   if mut=='omit':z['groups']=z['groups'][:-1]
   if mut=='wrong_group':z['groups'][0]['received']=z['groups'][1]['received']
   if mut=='bad_sha':z['groups'][0]['received']['stdout_sha256']='0'*64
   if mut=='not_receiver':z['groups'][0]['received']['request'].update(bundle=None,bundle_sha256=None)
   if mut=='parent_not_receiver':z['parent']['request'].update(bundle=None,bundle_sha256=None)
   if mut=='changed_record':z['groups'][0]['received']['request']['reference_request']['e7_request']['panel_request']['joint_request']['coupled_request']['panel']['records'][0]['observed']=False
   self.bad(z)
  self.bad(b'{"parent":{},"parent":{}}')
 def test_explicit_empty_group(self):
  q=fixture("complete");q["groups"].append(dict(group_id="explicit-empty",roster_ids=[],received=None));r=self.good(q)
  self.assertEqual((r["missing_roster_count"],r["missing_common_denominator"],r["missing_group_count"]),(0,0,1));self.assertFalse(r["all_groups_received"]);self.assertTrue(r["all_common_denominator_received"])
 def test_input_bound(self):self.bad(b' '*(8*1024*1024+1))
 def test_valid_dependency_gate(self):
  q=fixture('half');self.good(q);ds=json.loads((P/'SOURCE_PINS.json').read_text())['files'];self.assertEqual(len(ds),14)
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);cli=root/CLI.relative_to(ROOT);cli.parent.mkdir(parents=True);shutil.copyfile(CLI,cli)
   for d in ds:
    x=root/d['path'];x.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/d['path'],x)
   for d in ds:
    x=root/d['path'];b=x.read_bytes();mark=root/'marker';marker=('open('+repr(str(mark))+').close()\n').encode();x.write_bytes(marker+b' '*(len(b)-len(marker)))
    r=call(cli,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(mark.exists());x.write_bytes(b)
   self.assertEqual(call(cli,q).returncode,0)
if __name__=='__main__':unittest.main()
