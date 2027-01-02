"""Fixed synthetic proof of decimal admission before geometric comparison."""
import hashlib,json,subprocess,sys,copy
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PINS=json.loads((ROOT/'SOURCE_PINS.json').read_text())
P=ROOT/'portable_lattice/l10/exact-decimal-admission'
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(q):return json.dumps(q,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
for s in PINS:
 p=ROOT/s['path'];assert p.is_file() and not p.is_symlink()
 b=p.read_bytes();assert len(b)==s['size'] and sha(b)==s['sha256']
calls=[]
def call(stage,q,code=0,raw=None):
 args=[sys.executable,'-I','-B',str(P/'decimal_admission.py')] if stage=='gate' else [sys.executable,'-B','-s','-m','portable_lattice.l18.intervals.bounds_audit']
 wire=raw if raw is not None else canon(q);r=subprocess.run(args,input=wire,cwd=ROOT,env={'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8','TZ':'UTC','PYTHONHASHSEED':'0'},capture_output=True,timeout=90)
 assert r.returncode==code,(stage,r.returncode,r.stderr)
 assert (bool(r.stdout),bool(r.stderr))==((True,False) if code==0 else (False,True))
 calls.append(dict(stage=stage,request_sha256=sha(wire),exit=code,stdout_sha256=sha(r.stdout),stderr_sha256=sha(r.stderr)))
 return r.stdout
def geometry(pair,upper):
 claims=[]
 for j,(nom,hi) in enumerate(zip(pair,upper)):
  common=dict(measurement_id='synthetic-coordinate-'+str(j),window_start='2026-01-01T00:00:00Z',window_end='2026-01-01T00:00:01Z',unit='fraction')
  claims.extend([dict(common,source_id='synthetic-envelope',revision_id='r1',lower='0',upper=hi),dict(common,source_id='synthetic-nomination',revision_id='r1',lower=nom,upper=nom)])
 raw=call('geometry',dict(claims=claims));r=json.loads(raw)
 assert len(r['groups'])==2
 actual=[]
 for j,g in enumerate(r['groups']):
  q,hi=Fraction(pair[j]),Fraction(upper[j]);expect=0<=q<=hi
  assert g['qualified'] and (g['intersection'] is not None)==expect
  if expect:assert Fraction(g['intersection']['lower'])==q==Fraction(g['intersection']['upper'])
  else:assert Fraction(g['gap'])==max(Fraction(0)-q,q-hi)
  actual.append(expect)
 return dict(intersections=actual,geometry_qualified=all(actual),geometry_stdout_sha256=sha(raw))
def model(name):
 raw=(P/(name+'.json')).read_bytes();q=json.loads(raw);gb=call('gate',q,raw=raw)
 assert gb==(P/(name+'.expected.json')).read_bytes()
 actual=json.loads(gb);out=[]
 for k,(item,proposal) in enumerate(zip(actual['queries'],q['decimal_proposals'])):
  assert item['query_ordinal']==k+1
  assert item['proposal_sha256']==(None if proposal is None else sha(canon(proposal)))
  if not item['admitted']:
   out.append(dict(admission_status=item['admission_status'],geometry=None));continue
  assert proposal is not None and item['decimal_pair_exact'] and item['joint_member']
  upper=['0.5','0.4'] if name=='finite' and k==2 else ['0.5','0.5']
  out.append(dict(admission_status=item['admission_status'],geometry=geometry(proposal,upper)))
 return out
a=model('finite');b=model('nonterminating')
assert a[0]['geometry'] is None and a[1]['geometry']['geometry_qualified']
assert not a[2]['geometry']['geometry_qualified'] and a[2]['geometry']['intersections']==[True,False]
assert b[2]['geometry'] is None and b[1]['geometry']['geometry_qualified']
bad=json.loads((P/'finite.json').read_bytes());bad['pair_stdout_sha256']='0'*64;call('gate',bad,2)
assert len(calls)==6 and sum(x['stage']=='geometry' for x in calls)==3
print(canon(dict(schema='lattice.evidence.decimal_geometry_handoff.v1',finite=a,nonterminating=b,calls=calls,product_credit=0,host_or_deployment_verified=False)).decode())
