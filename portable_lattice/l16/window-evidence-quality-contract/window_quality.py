"""Caller-declared per-band quality contract over exact clipped custody evidence."""
import hashlib,json,os,re,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(('portable_lattice/l16/multi-window-seam-custody/window_custody.py', 11582, '8bb64f411ddeb70ecebf8188fe5827a88eb7c5451fdeeb173775a116e1378721'), ('portable_lattice/l16/partition-seam-audit/partition_seam.py', 9624, '35e39a1fc3d0d73d214aaf78e352de6003844ba5d6bb529c0e47555d7b6e6962'), ('portable_lattice/l16/cross-root-byte-concordance/cross_root_concordance.py', 10467, '5be1ae23823365696301a9e1067f2de6ef8f5671abee629421ce987ccfc44c92'), ('portable_lattice/l16/byte-range-cover/byte_range_cover.py', 11509, '5f0790d37daf89369a9bd1aefe2c0532711ba4a4cdac26d6983e9115e3c3d8b7'), ('portable_lattice/l16/physical-line-proof/physical_proof.py', 11216, '1817d508bbb95de10e315d2b0095fd7b85f63ff15a657f85fe31098e5d1c8f84'), ('portable_lattice/l16/checkpoint-consensus/checkpoint_consensus.py', 11117, '1e8cada1780367cd7fd471ceaeb02090ad3e5a3484aaea2c3601ce4691ab49a7'), ('portable_lattice/l16/stream-resume/stream_resume.py', 9453, '88e3b9738787dd3783e1f3c6ef8b241e8bf662b90a8def5d500ccca0ed2c15a0'), ('portable_lattice/l16/chunk-stream/stream_quarantine.py', 6403, '9ff18bcfa6cbbc21635a06cb04b23c9db17de11fc3363837a3194747ebbc7c0d'), ('portable_lattice/l16/quarantine.py', 4694, '7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0'))
J='portable_lattice/l16/multi-window-seam-custody/window_custody.py'
MAX_SOURCE=2*1024*1024
MAX_J=32*1024*1024+8192
MAX_INPUT=MAX_J+4096
MAX_OUTPUT=262144
METRICS=('covered_bytes','accepted_verified_bytes','rejected_verified_bytes','within_window_unverified_bytes','undeclared_gap_bytes','rejected_lower_bytes','rejected_upper_bytes')
class PinError(ValueError):pass
def need(x):
 if not x:raise ValueError('INVALID_WINDOW_QUALITY_CONTRACT')
def exact(x,k):need(type(x) is dict and set(x)==set(k))
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(x):return sha(canon(x))
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d);d[k]=v
 return d
def integer(s):need(s!='-0' and len(s)<=12);return int(s)
def no(_):raise ValueError('INVALID_WINDOW_QUALITY_CONTRACT')
def parse(b):return json.loads(b.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=no,parse_constant=no)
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
def actual(q,pin,saved):
 raw=canon(q);need(len(raw)<=MAX_J)
 with tempfile.TemporaryDirectory(prefix='l16-window-quality-') as d:
  root=Path(d)
  for rel,b in saved:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  z=subprocess.run([sys.executable,'-I','-B',str(root/J)],input=raw,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},capture_output=True,timeout=240)
 need(z.returncode==0 and not z.stderr and len(z.stdout)<=1048576)
 r=parse(z.stdout);need(canon(r)+b'\n'==z.stdout and digest(r)==pin)
 need(r['schema']=='pocket.lattice.l16.multi_window_seam_custody.v1' and r['request_sha256']==sha(raw) and r['root_sha256']==q['expected_root'])
 need(all(r[k] is False for k in ('source_authenticity_verified','whole_source_verified','missing_bytes_recovered','raw_payload_disclosed','proof_synthesized')))
 return r
def intersection(a,b,c,d):return max(0,min(b,d)-max(a,c))
def intervals(q,r,a,b):
 # Actual J validated each selected proof and raw-byte hash and clipped
 # per-partition evidence. Reconstruct geometry independently from the
 # now-qualified selected physical-line metadata; never use raw bytes
 # or lend selected line coverage across partition boundaries.
 windows=[];clips=[];num=0
 for w,report in zip(q['windows'],r['windows']):
  h=w['seam_request'];lo,hi=h['target']['start_offset'],h['target']['end_offset_exclusive']
  need(a<=lo<hi<=b and (not windows or windows[-1][1]<=lo) and lo==report['start_offset'] and hi==report['end_offset_exclusive'])
  windows.append((lo,hi));cursor=lo;known=0
  for part in h['partitions']:
   z=part['range'];x,y=z['start_offset'],z['end_offset_exclusive'];need(cursor==x<y<=hi);cursor=y
   d=part['disclosure']
   if d is None:continue
   selected=d['cover_request']['physical_request']['proof']['selected_lines']
   pclips=[]
   for m in selected:
    s,t=m['offset'],m['offset']+m['length'];k=m['status'];u,v=max(s,x),min(t,y)
    need(k in ('accepted','rejected') and 0<=s<t<=MAX_SOURCE)
    if u<v:pclips.append((u,v,k))
   pclips.sort()
   need(all(x<=u<v<=y and (i==0 or pclips[i-1][1]<=u) for i,(u,v,_) in enumerate(pclips)))
   known+=sum(v-u for u,v,k in pclips);num+=len(pclips);clips.extend(pclips)
  need(cursor==hi and known==report['covered_bytes'] and hi-lo-known==report['unverified_bytes'])
 need(len(windows)==len(q['windows'])==len(r['windows']) and num<=1024 and sum(y-x for x,y,k in clips)==r['covered_bytes'])
 need(all(clips[i-1][1]<=u for i,(u,v,k) in enumerate(clips) if i))
 return windows,clips
def counts(windows,clips,a,b):
 declared=sum(intersection(a,b,x,y) for x,y in windows)
 positive=sum(intersection(a,b,x,y) for x,y,k in clips if k=='accepted')
 negative=sum(intersection(a,b,x,y) for x,y,k in clips if k=='rejected')
 covered=positive+negative;withheld=declared-covered;gap=b-a-declared
 need(0<=covered<=declared<=b-a and withheld>=0 and gap>=0)
 return dict(covered_bytes=covered,accepted_verified_bytes=positive,rejected_verified_bytes=negative,within_window_unverified_bytes=withheld,undeclared_gap_bytes=gap,rejected_lower_bytes=negative,rejected_upper_bytes=negative+withheld+gap)
def audit(req):
 exact(req,('window_request','window_receipt_sha256','bands'));need(len(canon(req))<=MAX_INPUT)
 q=req['window_request'];p=req['window_receipt_sha256']
 need(type(p) is str and re.fullmatch('[0-9a-f]{64}',p) is not None)
 ex=q['expected_range'];a,b=ex['start_offset'],ex['end_offset_exclusive'];need(type(a) is int and type(b) is int and 0<=a<b<=MAX_SOURCE)
 bands=req['bands'];need(type(bands) is list and 1<=len(bands)<=8);cursor=a
 for z in bands:
  exact(z,('start_offset','end_offset_exclusive','max_withheld_bytes','max_undeclared_gap_bytes','max_rejected_bytes'))
  c,d=z['start_offset'],z['end_offset_exclusive'];need(type(c) is int and type(d) is int and cursor==c<d<=b);cursor=d
  need(all(type(z[k]) is int and 0<=z[k]<=MAX_SOURCE for k in ('max_withheld_bytes','max_undeclared_gap_bytes','max_rejected_bytes')))
 need(cursor==b)
 saved=checked();r=actual(q,p,saved)
 need(r['expected_start_offset']==a and r['expected_end_offset_exclusive']==b and r['expected_bytes']==b-a)
 windows,clips=intervals(q,r,a,b);total=counts(windows,clips,a,b)
 need(all(total[k]==r[k] for k in ('covered_bytes','within_window_unverified_bytes','undeclared_gap_bytes')))
 need(sum(y-x for x,y in windows)==r['declared_window_bytes'])
 out=[];statuses=[]
 for i,z in enumerate(bands):
  c,d=z['start_offset'],z['end_offset_exclusive'];ct=counts(windows,clips,c,d)
  ws='violated' if ct['within_window_unverified_bytes']>z['max_withheld_bytes'] else 'satisfied'
  gs='violated' if ct['undeclared_gap_bytes']>z['max_undeclared_gap_bytes'] else 'satisfied'
  rs='violated' if ct['rejected_lower_bytes']>z['max_rejected_bytes'] else 'satisfied_conservative_upper' if ct['rejected_upper_bytes']<=z['max_rejected_bytes'] else 'withheld_unknown'
  statuses.extend((ws,gs,rs));out.append(dict(band_ordinal=i,**z,**ct,withheld_contract_status=ws,gap_contract_status=gs,rejected_contract_status=rs))
 need(all(sum(z[k] for z in out)==total[k] for k in METRICS))
 label='violated_on_supplied_evidence' if 'violated' in statuses else 'withheld_unknown' if 'withheld_unknown' in statuses else 'satisfied_on_supplied_evidence'
 return dict(schema='pocket.lattice.l16.window_quality_contract.v1',scope='Caller-declared review bands; exact verified clipped accepted/rejected bytes, gap and unverified bytes; conservative rejection upper bound not sharp or inferred classification.',request_sha256=digest(req),window_receipt_sha256=p,qualification=label,totals=total,bands=out,rejected_upper_bound_sharpness_verified=False,source_authenticity_verified=False,source_completeness_verified=False,missing_bytes_recovered=False,raw_payload_disclosed=False)
def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);need(len(raw)<=MAX_INPUT);b=canon(audit(parse(raw)))+b'\n';need(len(b)<=MAX_OUTPUT);sys.stdout.buffer.write(b);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError,RecursionError,OSError,subprocess.SubprocessError):print('{"error":"INVALID_WINDOW_QUALITY_CONTRACT"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
