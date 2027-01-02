import copy,hashlib,json,subprocess,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parent
BIN=ROOT/'custody.py'
def wire(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def sha(x):return hashlib.sha256(wire(x)).hexdigest()
def run(q,raw=None):
 return subprocess.run([sys.executable,'-I','-B',str(BIN)],input=wire(q) if raw is None else raw,capture_output=True,cwd=ROOT,timeout=30)
def success(q):
 r=run(q);assert r.returncode==0 and not r.stderr,(r.returncode,r.stderr);return json.loads(r.stdout)
def rows():
 a=[dict(id='a',eligibility='eligible',invited=True,response_status='complete'),dict(id='b',eligibility='eligible',invited=True,response_status='partial')]
 b=copy.deepcopy(a);b[1]['eligibility']='ineligible';return a,b
def issue(a):return dict(operation='issue',records=a,source_sha256=sha(a))
def desc(x):return dict(state='null' if x is None else 'value',value=x)
def projection(a,field):
 # Independent fixture oracle: row axis uses id in source order; invitation bool column; each ID unique.
 y=[];cells=[]
 for i,r in enumerate(a):
  c=desc(r['invited'])
  if c not in y:y.append(c)
  cells.append(dict(row=i,column=y.index(c),status='unique',observations=[dict(source_index=i,**desc(r[field]))]))
 return dict(row_field='id',column_field='invited',value_field=field,row_axis=[desc(r['id']) for r in a],column_axis=y,cells=cells,source_rows=len(a))
def consume(receipt,a,b=None):
 if b is None:b=a
 return dict(operation='consume',receipt=receipt,receipt_sha256=sha(receipt),status_projection=projection(a,'response_status'),eligibility_projection=projection(b,'eligibility'))
def refused(q,raw=None):
 r=run(q,raw);assert r.returncode==2 and not r.stdout and r.stderr,(r.returncode,r.stdout,r.stderr)
class Custody(unittest.TestCase):
 def test_exact_bound_pair(self):
  a,b=rows()
  for x,n in [(a,2),(b,1)]:
   receipt=success(issue(x));self.assertEqual(receipt['status_projection_sha256'],sha(projection(x,'response_status')))
   self.assertEqual(receipt['eligibility_projection_sha256'],sha(projection(x,'eligibility')))
   o=success(consume(receipt,x));self.assertEqual(o['report']['fractions']['eligible_complete']['denominator'],n);self.assertFalse(o['source_origin_attested']);self.assertNotIn('records',o)
 def test_cross_source_mix(self):
  a,b=rows();receipt=success(issue(a));refused(consume(receipt,a,b))
 def test_receipt_wrong_pin(self):
  a,_=rows();q=consume(success(issue(a)),a);q['receipt_sha256']='0'*64;refused(q)
 def test_source_wrong_pin(self):
  a,_=rows();q=issue(a);q['source_sha256']='0'*64;refused(q)
 def test_forced_projection_hash_not_source_match(self):
  a,b=rows();r=success(issue(a));r['eligibility_projection_sha256']=sha(projection(b,'eligibility'));refused(consume(r,a,b))
 def test_changed_report_pin(self):
  a,_=rows();r=success(issue(a));r['survey_report_sha256']='0'*64;refused(consume(r,a))
 def test_order_and_overlap(self):
  a,_=rows();r=success(issue(a));q=consume(r,a,list(reversed(a)));q['receipt']['eligibility_projection_sha256']=sha(q['eligibility_projection']);q['receipt_sha256']=sha(q['receipt']);refused(q)
 def test_outside_schema_and_duplicate(self):
  a,_=rows()
  for x in [a+[a[0]], [dict(a[0],extra=1)],[dict(a[0],response_status='excluded')],[dict(a[0],invited=0)]]:refused(issue(x))
 def test_empty(self):
  r=success(issue([]));o=success(consume(r,[]));self.assertEqual(o['report']['fractions']['eligible_complete'],dict(numerator=0,denominator=0,ratio=None))
 def test_independent_eligibility_controls(self):
  for mask in range(8):
   x=[dict(id=str(i),eligibility='eligible' if mask>>i&1 else 'unknown',invited=True,response_status='complete' if i%2==0 else 'partial') for i in range(3)]
   o=success(consume(success(issue(x)),x));q=o['report']['fractions']['eligible_complete'];self.assertEqual(q['denominator'],sum(bool(mask>>i&1) for i in range(3)));self.assertEqual(q['numerator'],sum(bool(mask>>i&1) and i%2==0 for i in range(3)))
 def test_duplicate_json_and_cap(self):
  a,_=rows();q=issue(a);refused(None,wire(q)[:-1]+b',"operation":"issue"}');refused(None,b' '*1048577)
if __name__=='__main__':unittest.main()
