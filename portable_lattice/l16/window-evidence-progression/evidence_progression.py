"""Same-root synthetic custody evidence progression, never recovery."""
import collections, hashlib,json,os,re,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=[["portable_lattice/l16/window-evidence-quality-contract/window_quality.py",9111,"0294372dbc507f9fbdac6b2ee78169a8c7362d1a67e833f645a5865a14165ca8"],["portable_lattice/l16/multi-window-seam-custody/window_custody.py",11582,"8bb64f411ddeb70ecebf8188fe5827a88eb7c5451fdeeb173775a116e1378721"],["portable_lattice/l16/partition-seam-audit/partition_seam.py",9624,"35e39a1fc3d0d73d214aaf78e352de6003844ba5d6bb529c0e47555d7b6e6962"],["portable_lattice/l16/cross-root-byte-concordance/cross_root_concordance.py",10467,"5be1ae23823365696301a9e1067f2de6ef8f5671abee629421ce987ccfc44c92"],["portable_lattice/l16/byte-range-cover/byte_range_cover.py",11509,"5f0790d37daf89369a9bd1aefe2c0532711ba4a4cdac26d6983e9115e3c3d8b7"],["portable_lattice/l16/physical-line-proof/physical_proof.py",11216,"1817d508bbb95de10e315d2b0095fd7b85f63ff15a657f85fe31098e5d1c8f84"],["portable_lattice/l16/checkpoint-consensus/checkpoint_consensus.py",11117,"1e8cada1780367cd7fd471ceaeb02090ad3e5a3484aaea2c3601ce4691ab49a7"],["portable_lattice/l16/stream-resume/stream_resume.py",9453,"88e3b9738787dd3783e1f3c6ef8b241e8bf662b90a8def5d500ccca0ed2c15a0"],["portable_lattice/l16/chunk-stream/stream_quarantine.py",6403,"9ff18bcfa6cbbc21635a06cb04b23c9db17de11fc3363837a3194747ebbc7c0d"],["portable_lattice/l16/quarantine.py",4694,"7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0"]]
L=PINS[0][0]
LIMIT=32*1024*1024+12288
MAX_SOURCE=2*1024*1024
STATES=('accepted_verified','rejected_verified','within_window_unverified','undeclared_gap')
METRICS=('covered_bytes','accepted_verified_bytes','rejected_verified_bytes','within_window_unverified_bytes','undeclared_gap_bytes','rejected_lower_bytes','rejected_upper_bytes')
class PinError(ValueError):pass
def need(x):
 if not x:raise ValueError('INVALID_EVIDENCE_PROGRESSION')
def exact(x,k):need(type(x) is dict and set(x)==set(k))
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(x):return hashlib.sha256(x).hexdigest()
def pairs(p):
 d={}
 for k,v in p:need(k not in d);d[k]=v
 return d
def integer(s):need(s!='-0' and len(s)<=12);return int(s)
def no(_):raise ValueError('INVALID_EVIDENCE_PROGRESSION')
def parse(b):return json.loads(b.decode('utf-8','strict'),object_pairs_hook=pairs,parse_int=integer,parse_float=no,parse_constant=no)
def checked():
 saved=[]
 for rel,n,h in PINS:
  p=ROOT/rel
  try:
   if any(z.is_symlink() for z in (p,*p.parents) if ROOT in (z,*z.parents)):raise PinError()
   with p.open('rb') as f:b=f.read(n+1)
  except OSError:raise PinError() from None
  if len(b)!=n or sha(b)!=h:raise PinError()
  saved.append((rel,b))
 return saved
def actual(root,q,pin):
 b=canon(q);need(len(b)<=LIMIT)
 z=subprocess.run([sys.executable,'-I','-B',str(root/L)],input=b,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},capture_output=True,timeout=300)
 need(z.returncode==0 and not z.stderr and len(z.stdout)<=262144 and sha(z.stdout)==pin)
 r=parse(z.stdout);need(canon(r)+b'\n'==z.stdout and r['schema']=='pocket.lattice.l16.window_quality_contract.v1' and r['request_sha256']==sha(b) and r['window_receipt_sha256']==q['window_receipt_sha256'])
 need(all(r[k] is False for k in ('rejected_upper_bound_sharpness_verified','source_authenticity_verified','source_completeness_verified','missing_bytes_recovered','raw_payload_disclosed')))
 return r
def geometry(q,a,b):
 # Only after actual L: reconstruct own-partition clipped status intervals.
 windows=[];clips=[]
 for w in q['window_request']['windows']:
  h=w['seam_request'];lo,hi=h['target']['start_offset'],h['target']['end_offset_exclusive']
  need(a<=lo<hi<=b and (not windows or windows[-1][1]<=lo));windows.append((lo,hi))
  prev=lo
  for p in h['partitions']:
   rr=p['range'];l,r=rr['start_offset'],rr['end_offset_exclusive'];need(prev==l<r<=hi);prev=r
   d=p['disclosure']
   if d is None:continue
   for m in d['cover_request']['physical_request']['proof']['selected_lines']:
    s,t=m['offset'],m['offset']+m['length'];need(0<=s<t<=MAX_SOURCE and m['status'] in ('accepted','rejected'))
    u,v=max(l,s),min(r,t)
    if u<v:clips.append((u,v,m['status']+'_verified'))
  need(prev==hi)
 clips.sort();need(len(clips)<=1024 and all(i==0 or clips[i-1][1]<=x[0] for i,x in enumerate(clips)))
 return windows,clips
def state(g,t):
 w,c=g
 for a,b,s in c:
  if a<=t<b:return s
 return 'within_window_unverified' if any(a<=t<b for a,b in w) else 'undeclared_gap'
def matrix(g,h,a,b):
 cuts={a,b}
 for windows,clips in (g,h):
  for z in (*windows,*clips):
   for x in z[:2]:
    if a<x<b:cuts.add(x)
 points=sorted(cuts);need(len(points)<=4200)
 m={(s,t):0 for s in STATES for t in STATES}
 for x,y in zip(points,points[1:]):
  s,t=state(g,x),state(h,x)
  need(not(s in STATES[:2] and t in STATES[:2] and s!=t))
  m[s,t]+=y-x
 need(sum(m.values())==b-a)
 return m
def margin(m,side):
 v={s:sum(n for k,n in m.items() if k[side]==s) for s in STATES}
 a,r,w,g=(v[s] for s in STATES)
 return dict(covered_bytes=a+r,accepted_verified_bytes=a,rejected_verified_bytes=r,within_window_unverified_bytes=w,undeclared_gap_bytes=g,rejected_lower_bytes=r,rejected_upper_bytes=r+w+g)
def statuses(c,band):
 return dict(withheld_contract_status='violated' if c['within_window_unverified_bytes']>band['max_withheld_bytes'] else 'satisfied',
 gap_contract_status='violated' if c['undeclared_gap_bytes']>band['max_undeclared_gap_bytes'] else 'satisfied',
 rejected_contract_status='violated' if c['rejected_lower_bytes']>band['max_rejected_bytes'] else 'satisfied_conservative_upper' if c['rejected_upper_bytes']<=band['max_rejected_bytes'] else 'withheld_unknown')
def summarize(m,before,after):
 bc,ac=margin(m,0),margin(m,1)
 need(all(bc[k]==before[k] and ac[k]==after[k] for k in METRICS))
 retained=sum(m[s,t] for s in STATES[:2] for t in STATES[:2]); gained=sum(m[s,t] for s in STATES[2:] for t in STATES[:2]);lost=sum(m[s,t] for s in STATES[:2] for t in STATES[2:])
 need(retained+lost==bc['covered_bytes'] and retained+gained==ac['covered_bytes'])
 rel='non_nested' if gained and lost else 'strict_expansion' if gained else 'strict_contraction' if lost else 'same_verified_coordinates'
 bl,bu=bc['rejected_lower_bytes'],bc['rejected_upper_bytes'];al,au=ac['rejected_lower_bytes'],ac['rejected_upper_bytes']
 if not lost:need(bl<=al<=au<=bu)
 if not gained:need(al<=bl<=bu<=au)
 bounds='same_bounds' if (bl,bu)==(al,au) else 'strict_contraction' if bl<=al<=au<=bu else 'strict_expansion' if al<=bl<=bu<=au else 'non_nested_bounds'
 return dict(before=bc,after=ac,verified_retained_bytes=retained,newly_verified_bytes=gained,no_longer_verified_bytes=lost,verified_coordinate_relation=rel,conservative_rejection_interval_relation=bounds,conservative_rejection_interval_width_delta=(au-al)-(bu-bl),transitions=[dict(before_state=s,after_state=t,bytes=m[s,t]) for s in STATES for t in STATES])
def audit(q):
 exact(q,('before_request','after_request','before_stdout_sha256','after_stdout_sha256'))
 u,v=q['before_request'],q['after_request']
 for x in (u,v):exact(x,('window_request','window_receipt_sha256','bands'))
 bu,au=u['window_request'],v['window_request']
 need(bu['expected_root']==au['expected_root'] and type(bu['expected_root']) is str and canon(bu['expected_range'])==canon(au['expected_range']) and canon(u['bands'])==canon(v['bands']))
 for key in ('before_stdout_sha256','after_stdout_sha256'):need(type(q[key]) is str and re.fullmatch('[0-9a-f]{64}',q[key]) is not None)
 a,b=bu['expected_range']['start_offset'],bu['expected_range']['end_offset_exclusive'];need(type(a) is int and type(b) is int and 0<=a<b<=MAX_SOURCE)
 held=checked()
 with tempfile.TemporaryDirectory(prefix='l16-progression-') as d:
  root=Path(d)
  for rel,x in held:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(x)
  r,s=actual(root,u,q['before_stdout_sha256']),actual(root,v,q['after_stdout_sha256'])
 g,h=geometry(u,a,b),geometry(v,a,b);bands=[]
 total={(x,y):0 for x in STATES for y in STATES}
 need(len(u['bands'])==len(r['bands'])==len(s['bands']))
 status_lists=[[],[]]
 for i,(band,p,z) in enumerate(zip(u['bands'],r['bands'],s['bands'])):
  need(p['band_ordinal']==z['band_ordinal']==i and all(p[k]==z[k]==val for k,val in band.items()))
  m=matrix(g,h,band['start_offset'],band['end_offset_exclusive']);res=summarize(m,p,z)
  before,after=statuses(res['before'],band),statuses(res['after'],band)
  need(all(p[k]==val for k,val in before.items()) and all(z[k]==val for k,val in after.items()))
  status_lists[0].extend(before.values());status_lists[1].extend(after.values())
  bands.append(dict(band_ordinal=i,**res,before_contract_statuses=before,after_contract_statuses=after))
  for k,n in m.items():total[k]+=n
 need(sum(total.values())==b-a and total==matrix(g,h,a,b))
 def qualify(x):return 'violated_on_supplied_evidence' if 'violated' in x else 'withheld_unknown' if 'withheld_unknown' in x else 'satisfied_on_supplied_evidence'
 need(qualify(status_lists[0])==r['qualification'] and qualify(status_lists[1])==s['qualification'])
 return dict(schema='pocket.lattice.l16.window_evidence_progression.v1',request_sha256=sha(canon(q)),before_stdout_sha256=q['before_stdout_sha256'],after_stdout_sha256=q['after_stdout_sha256'],before_qualification=r['qualification'],after_qualification=s['qualification'],bands=bands,global_summary=summarize(total,r['totals'],s['totals']),scope='Anonymous comparison of supplied own-clip evidence at same declared root, range and policy. Conservative intervals are not sharp; coordinate nesting is not actual data recovery or classification of hidden bytes.',source_authenticity_verified=False,source_completeness_verified=False,missing_bytes_recovered=False,raw_payload_disclosed=False,hidden_classification_inferred=False)
def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(2*LIMIT+4097);need(len(raw)<=2*LIMIT+4096);q=parse(raw);need(len(canon(q))<=2*LIMIT+4096);out=canon(audit(q))+b'\n';need(len(out)<=262144);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError,RecursionError,OSError,subprocess.SubprocessError):print('{"error":"INVALID_EVIDENCE_PROGRESSION"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
