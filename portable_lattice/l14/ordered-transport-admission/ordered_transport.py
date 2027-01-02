"""Fixed receiving-side comparison of supplied inert transport to admitted rows."""
import base64,hashlib,json,math,os,re,subprocess,sys,tempfile
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
I='portable_lattice/l14/inert_table.py'
J='portable_lattice/l14/detached-coverage-admission/coverage_admission.py'
PINS=((I,6389,'fcd500019cc63038ee7e2fde271a13311c788003423bee36e03b8b823dc91c2a'),('portable_lattice/l14/range-proof/range_proof.py',9284,'aa6fd0b080ced116b0ab4888ba92546d1581566d9eaf326be8e339f90697b114'),('portable_lattice/l14/multi-range-proof/multi_range.py',7075,'95fa929a0c64867fbe11ec35fd4ad1eeb345ffd253e1c43c950b64c4ac267181'),('portable_lattice/l14/detached-group-admission/detached_group_admission.py',10624,'a87858fa4d7954bad49337706eb7d2c7f3d3c8fe337574fc6cbc79d66cbf28d4'),(J,9485,'054db209e1101afc8b599f3775aa8751a5284b956a56ef713240e2f37c0268e6'))
LIMIT=6*1024*1024
class PinError(ValueError):pass
def need(v):
 if not v:raise ValueError('INVALID_ORDERED_TRANSPORT')
def exact(v,k):need(type(v) is dict and set(v)==set(k))
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d);d[k]=v
 return d
def integer(s):need(len(s)<=312 and s!='-0');return int(s)
def real(s):need(len(s)<=312);v=float(s);need(math.isfinite(v));return v
def no(_):raise ValueError('INVALID_ORDERED_TRANSPORT')
def parse(raw):return json.loads(raw.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=real,parse_constant=no)
def pins():
 held=[]
 for rel,n,h in PINS:
  try:
   p=ROOT/rel
   if p.is_symlink():raise PinError()
   with p.open('rb') as f:b=f.read(n+1)
  except OSError:raise PinError() from None
  if len(b)!=n or sha(b)!=h:raise PinError()
  held.append((rel,b))
 return held
def call(root,path,q):
 p=subprocess.run([sys.executable,'-I','-B',str(root/path)],input=canon(q),capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=180)
 need(p.returncode==0 and not p.stderr and len(p.stdout)<=LIMIT)
 r=parse(p.stdout);need(p.stdout==canon(r)+b'\n');return r,p.stdout
def indices(r,n):
 need(type(r) is list and 1<=len(r)<=16);out=[];last=-1
 for z in r:
  exact(z,('start','end'));a,b=z['start'],z['end'];need(type(a) is int and type(b) is int and last<a<b<=n and a>=0);out.extend(range(a,b));last=b
 return out
def token(t):
 need(type(t) is str and len(t)<=16416 and re.fullmatch('L14_[A-Za-z0-9_-]+',t) is not None)
 x=t[4:];raw=base64.b64decode(x+'='*(-len(x)%4),altchars=b'-_',validate=True);v=parse(raw)
 need(type(v) in (str,int,float,bool,type(None)) and (type(v) is not str or len(v.encode('utf-8','strict'))<=2048) and (type(v) is not int or v.bit_length()<=1024))
 need(canon(v)==raw and 'L14_'+base64.urlsafe_b64encode(raw).decode('ascii').rstrip('=')==t)
 return v
def audit(q):
 exact(q,('coverage','ordered_expected_ordinals','received'));need(len(canon(q))<=LIMIT)
 b=q['coverage'];exact(b,('request','stdout_sha256'));need(type(b['stdout_sha256']) is str and re.fullmatch('[0-9a-f]{64}',b['stdout_sha256']) is not None)
 req=b['request'];exact(req,('deliveries','expected_root','expected_ranges','coverage_mode','overlap_policy'))
 held=pins()
 with tempfile.TemporaryDirectory(prefix='l14-ordered-transport-') as t:
  root=Path(t)
  for rel,raw in held:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
  r,raw=call(root,J,req);need(sha(raw)==b['stdout_sha256'] and r['schema']=='pocket.lattice.l14.detached_coverage_admission.v1' and r['request_sha256']==sha(canon(req)))
  n=r['original_declared_row_count'];need(type(n) is int and 1<=n<=1000);expected=set(indices(req['expected_ranges'],n));order=q['ordered_expected_ordinals'];need(type(order) is list and 1<=len(order)<=128 and all(type(i) is int for i in order) and len(order)==len(expected)==len(set(order)) and set(order)==expected)
  seen=Counter();rows={};header=None
  for delivery in req['deliveries']:
   d=delivery['request'];ix=indices(d['expected_group_ranges'],n);rs=d['selected_rows'];h=d['header_tokens'];need(len(ix)==len(rs))
   if header is None:header=h
   else:need(canon(header)==canon(h))
   for i,row in zip(ix,rs):
    need(i not in rows or canon(rows[i])==canon(row));rows[i]=row;seen[i]+=1
  actual=set(rows);missing=expected-actual;extras=actual-expected;duplicates=sum(seen.values())-len(actual)
  counts=r['counts'];need(counts['expected_rows']==len(expected) and counts['verified_unique_rows']==len(actual) and counts['expected_verified_rows']==len(expected&actual) and counts['missing_expected_rows']==len(missing) and counts['extra_rows']==len(extras) and counts['duplicate_row_occurrences']==duplicates and counts['received_row_occurrences']==sum(seen.values()))
  cov=not missing and (req['coverage_mode']=='at_least' or not extras);overlap=req['overlap_policy']=='allow' or not duplicates
  need(r['coverage_satisfied']==cov and r['overlap_policy_satisfied']==overlap and r['contract_satisfied']==(cov and overlap))
  out=dict(schema='pocket.lattice.l14.ordered_transport_admission.v1',coverage_satisfied=r['contract_satisfied'],ordered_expected_rows=len(order),missing_expected_rows=len(missing),extra_verified_rows_excluded=len(extras),codec_invoked=False,received_codec_valid=None,transport_matches_expected_ordered_content=None,received_rows=None,ordinal_identity_authenticated=False,source_authenticity_verified=False,hidden_rows_recovered=False,generated_proof=False,raw_tokens_disclosed=False,actual_sharing_performed=False)
  if not r['contract_satisfied']:need(q['received'] is None);return out
  rec=q['received'];exact(rec,('transport','manifest'))
  headers=[token(x) for x in header];need(all(type(x) is str for x in headers) and 1<=len(headers)<=64 and len(headers)==len(set(headers)))
  selected=[rows[i] for i in order];need(all(type(row) is list and len(row)==len(headers) for row in selected));table=dict(headers=headers,rows=[[token(x) for x in row] for row in selected])
  decoded,_=call(root,I,dict(operation='decode',**rec))
  encoded,_=call(root,I,dict(operation='encode',table=table))
  # Independently reconstruct exact canonical inert lines and sidecar commitments.
  transport=''.join(','.join(ts)+'\n' for ts in [header,*selected])
  independent=dict(transport=transport,manifest=dict(schema='l14-inert-table-v1',rows=len(order),columns=len(headers),transport_sha256=sha(transport.encode('ascii')),table_sha256=sha(canon(table))))
  need(canon(encoded)==canon(independent))
  match=canon(rec)==canon(independent);need(match==(canon(decoded)==canon(table)))
  out.update(codec_invoked=True,received_codec_valid=True,transport_matches_expected_ordered_content=match,received_rows=len(decoded['rows']))
  return out
def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(LIMIT+1);need(len(raw)<=LIMIT)
  q=parse(raw);sys.stdout.buffer.write(canon(audit(q))+b'\n');return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.SubprocessError):print('{"error":"INVALID_ORDERED_TRANSPORT"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
