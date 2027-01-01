"""Two independently verified revision windows and own clipped custody only."""
import base64,hashlib,json,os,re,subprocess,sys,tempfile
from pathlib import Path
from types import ModuleType
ROOT=Path(__file__).resolve().parents[3]
PINS=(('portable_lattice/l05/detached-payload-membership/membership_core.py', 5014, '4d76e67cea47e21987af699d0f2b45a20d791015da853d812b6e9ec035fb3556'), ('portable_lattice/l05/detached-payload-membership/verify_witness.py', 1216, 'af3efdc91d8ac6ad27ace679dc43d40fe7ec00cdd311c046ff3dc401fafa62d0'), ('portable_lattice/l05/detached-window-coherence/window_coherence.py', 7443, '2ee47c42bac5c309af011153b08162872902b06b79f9aabd25fbf45d59c14ccc'), ('portable_lattice/l16/byte-range-cover/byte_range_cover.py', 11509, '5f0790d37daf89369a9bd1aefe2c0532711ba4a4cdac26d6983e9115e3c3d8b7'), ('portable_lattice/l16/checkpoint-consensus/checkpoint_consensus.py', 11117, '1e8cada1780367cd7fd471ceaeb02090ad3e5a3484aaea2c3601ce4691ab49a7'), ('portable_lattice/l16/chunk-stream/stream_quarantine.py', 6403, '9ff18bcfa6cbbc21635a06cb04b23c9db17de11fc3363837a3194747ebbc7c0d'), ('portable_lattice/l16/cross-root-byte-concordance/cross_root_concordance.py', 10467, '5be1ae23823365696301a9e1067f2de6ef8f5671abee629421ce987ccfc44c92'), ('portable_lattice/l16/multi-window-seam-custody/window_custody.py', 11582, '8bb64f411ddeb70ecebf8188fe5827a88eb7c5451fdeeb173775a116e1378721'), ('portable_lattice/l16/partition-seam-audit/partition_seam.py', 9624, '35e39a1fc3d0d73d214aaf78e352de6003844ba5d6bb529c0e47555d7b6e6962'), ('portable_lattice/l16/physical-line-proof/physical_proof.py', 11216, '1817d508bbb95de10e315d2b0095fd7b85f63ff15a657f85fe31098e5d1c8f84'), ('portable_lattice/l16/quarantine.py', 4694, '7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0'), ('portable_lattice/l16/stream-resume/stream_resume.py', 9453, '88e3b9738787dd3783e1f3c6ef8b241e8bf662b90a8def5d500ccca0ed2c15a0'))
J='portable_lattice/l05/detached-window-coherence/window_coherence.py'
W='portable_lattice/l16/multi-window-seam-custody/window_custody.py'
F='portable_lattice/l16/cross-root-byte-concordance/cross_root_concordance.py'
LIMIT=48*1024*1024+16384;MAX_OUTPUT=8192
class PinError(ValueError):pass
def need(v):
 if not v:raise ValueError('INVALID_DUAL_WINDOW_CUSTODY')
def exact(v,k):need(type(v) is dict and set(v)==set(k))
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d);d[k]=v
 return d
def integer(s):need(s!='-0' and len(s)<=17);v=int(s);need(abs(v)<(1<<53));return v
def no(_):raise ValueError('INVALID_DUAL_WINDOW_CUSTODY')
def digest(v):return sha(canon(v))
def pin(v):return type(v) is str and re.fullmatch('[0-9a-f]{64}',v) is not None
def pins():
 out=[]
 for rel,n,h in PINS:
  p=ROOT/rel
  try:
   if p.is_symlink():raise PinError()
   with p.open('rb') as f:b=f.read(n+1)
  except OSError:raise PinError() from None
  if len(b)!=n or sha(b)!=h:raise PinError()
  out.append((rel,b))
 return out
def run(root,entry,q,d):
 need(entry in (J,W) and pin(d))
 r=subprocess.run([sys.executable,'-I','-B',str(root/entry)],input=canon(q),capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=150)
 need(r.returncode==0 and not r.stderr and len(r.stdout)<=1024*1024 and sha(r.stdout)==d)
 v=json.loads(r.stdout);need(canon(v)+b'\n'==r.stdout and v['input_sha256' if entry==J else 'request_sha256']==digest(q));return v
def selected(q):
 meta={x['sequence']:x for x in q['witness']['entries']};out={}
 for x in q['selected_payloads']:
  n=x['sequence'];b=base64.b64decode(x['payload_base64'],validate=True);m=meta[n]
  need(n not in out and base64.b64encode(b).decode('ascii')==x['payload_base64'] and len(b)==m['payload_length']<=65536 and sha(b)==m['payload_sha256']);out[n]=b
 need(sorted(out)==q['expected_selected_sequences'])
 return out
def clips(q,w,f):
 # Actual W already verified H roots, receipt hashes and every partition.
 # Independently requalify F/E for each present own partition and check
 # original direct selected geometry + exact clip parity; no other
 # window's whole-line disclosure fills any own clip.
 arrays=[];geometry={};header=None
 for win,report in zip(q['windows'],w['windows']):
  h=win['seam_request'];lo=h['target']['start_offset'];hi=h['target']['end_offset_exclusive'];need(h['expected_root']==q['expected_root'] and (lo,hi)==(report['start_offset'],report['end_offset_exclusive']))
  parts=[];known=0
  for part in h['partitions']:
   z=part['range'];a,b=z['start_offset'],z['end_offset_exclusive'];d=part['disclosure']
   if d is None:continue
   cover=d['cover_request'];phys=cover['physical_request'];proof=phys['proof'];need(phys['expected_root']==q['expected_root'] and cover['ranges']==[z])
   head=(proof['source_sha256'],proof['total_bytes'],proof['counts']);header=head if header is None else header;need(head==header)
   actual,details=f.qualify(d);need(actual['root_sha256']==q['expected_root'] and len(details)==1)
   verified=details[z['range_id']];need(verified['query']==z)
   expected=[];direct=[]
   for m,wire in zip(proof['selected_lines'],phys['selected_raw_lines']):
    k=m['line'];x=m['offset'];y=x+m['length'];raw=base64.b64decode(wire['base64'],validate=True)
    need(wire['line']==k and base64.b64encode(raw).decode('ascii')==wire['base64'] and len(raw)==y-x and sha(raw)==m['sha256'])
    v=(x,y,m);need(k not in geometry or geometry[k]==v);geometry[k]=v
    u,v=max(x,a),min(y,b)
    if u<v:
     piece=raw[u-x:v-x];expected.append((u-a,v-a,piece));direct.append((k,u,v,piece))
   actual_pieces=[(x,y,bytes(raw)) for x,y,raw in verified['parts']]
   need(actual_pieces==expected and len(actual_pieces)==len(actual['ranges'][0]['verified_fragments']))
   need(verified['covered']==sum(v-u for _,u,v,_ in direct));known+=verified['covered'];parts.extend(direct)
  need(known==report['covered_bytes'] and hi-lo-known==report['unverified_bytes'])
  need(all(x[2]<=y[1] for x,y in zip(parts,parts[1:])))
  arrays.append((lo,hi,parts))
 need(len(arrays)==len(q['windows'])==len(w['windows'])==2 and header is not None and sum(x['covered_bytes'] for x in w['windows'])==w['covered_bytes'])
 return arrays,geometry,header
def compare(nom,values,arrays,geo,header):
 fields=('sequence','line','start_offset','length');need(type(nom) is list and 1<=len(nom)<=16)
 seen_seq=set();seen_line=set();decl=[];unknown_geometry=0;eq_common=0
 zero=lambda:dict(nominated_clip_bytes=0,own_covered_bytes=0,missing_own_clip_bytes=0,equal_observed_bytes=0,different_observed_bytes=0,length_incompatible_observed_bytes=0,outside_nominated_count=0,withheld_nominated_count=0,partial_nominated_count=0,complete_clip_equal_count=0,complete_clip_different_count=0,complete_clip_length_incompatible_count=0)
 summaries=[zero(),zero()]
 for m in nom:
  exact(m,fields);s,k,a,n=(m[x] for x in fields);need(all(type(x) is int for x in (s,k,a,n)) and s not in seen_seq and k not in seen_line and 1<=k<=header[2]['lines'] and 0<=a<a+n<=header[1] and n<=65536 and s in values[0] and s in values[1])
  seen_seq.add(s);seen_line.add(k);decl.append((a,a+n,k));eq_common+=values[0][s]==values[1][s]
  if k in geo:need(geo[k][:2]==(a,a+n))
  else:unknown_geometry+=1
  # A caller cannot nominate geometry that overlaps a different supplied
  # physical ordinal. Absence of any geometry remains explicitly unknown.
  need(all(j==k or a+n<=x or y<=a for j,(x,y,_) in geo.items()))
  for i,(lo,hi,parts) in enumerate(arrays):
   r=summaries[i];x,y=max(lo,a),min(hi,a+n);size=max(0,y-x);r['nominated_clip_bytes']+=size
   if not size:r['outside_nominated_count']+=1;continue
   covered=eq=ne=inc=0;payload=values[i][s]
   for line,u,v,piece in parts:
    if line!=k:continue
    need(x<=u<v<=y and len(piece)==v-u and k in geo)
    covered+=v-u
    if len(payload)!=n:inc+=v-u;continue
    # Compare only exact local interval bytes, never the disclosed
    # full-line content from another partition/window, and never hidden.
    selected_piece=payload[u-a:v-a];need(len(selected_piece)==len(piece))
    equal=sum(c==d for c,d in zip(piece,selected_piece));eq+=equal;ne+=len(piece)-equal
   need(0<=covered<=size and eq+ne+inc==covered)
   r['own_covered_bytes']+=covered;r['missing_own_clip_bytes']+=size-covered;r['equal_observed_bytes']+=eq;r['different_observed_bytes']+=ne;r['length_incompatible_observed_bytes']+=inc
   if not covered:r['withheld_nominated_count']+=1
   elif covered<size:r['partial_nominated_count']+=1
   elif inc:r['complete_clip_length_incompatible_count']+=1
   elif ne:r['complete_clip_different_count']+=1
   else:r['complete_clip_equal_count']+=1
 need(all(x[1]<=y[0] for x,y in zip(sorted(decl),sorted(decl)[1:])))
 for r in summaries:
  need(r['own_covered_bytes']+r['missing_own_clip_bytes']==r['nominated_clip_bytes'] and r['equal_observed_bytes']+r['different_observed_bytes']+r['length_incompatible_observed_bytes']==r['own_covered_bytes'])
 return summaries,eq_common,unknown_geometry
def audit(q):
 exact(q,('coherence_request','coherence_stdout_sha256','custody_request','custody_stdout_sha256','expected_root','nominations'));need(len(canon(q))<=LIMIT and pin(q['expected_root']))
 jq,wq=q['coherence_request'],q['custody_request'];need(type(jq) is dict and len(canon(jq))<=16*1024*1024+4096 and type(wq) is dict and len(canon(wq))<=32*1024*1024+8192 and wq['expected_root']==q['expected_root'] and len(wq['windows'])==2)
 saved=pins()
 with tempfile.TemporaryDirectory(prefix='l05-dual-custody-') as td:
  root=Path(td)
  for rel,b in saved:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  j=run(root,J,jq,q['coherence_stdout_sha256']);w=run(root,W,wq,q['custody_stdout_sha256'])
  need(j['schema']=='pocket.lattice.l05.detached_window_coherence.v1' and w['schema']=='pocket.lattice.l16.multi_window_seam_custody.v1' and w['root_sha256']==q['expected_root'])
  need(all(j[k] is False for k in ('issuer_authenticity_verified','source_authenticity_verified','hidden_payload_bytes_verified','raw_payload_disclosed')) and all(w[k] is False for k in ('source_authenticity_verified','whole_source_verified','missing_bytes_recovered','raw_payload_disclosed','proof_synthesized')))
  values=[selected(jq[x+'_request']) for x in ('earlier','later')];both=set(values[0])&set(values[1]);eq=sum(values[0][k]==values[1][k] for k in both)
  need(j['common_selected_count']==len(both) and j['common_selected_equal_bytes_count']==eq and j['common_selected_different_bytes_count']==len(both)-eq)
  # F is a fixed reviewed, already length/SHA-gated source buffer; its
  # own nested literal pins resolve only within the private tree.
  f=ModuleType('_exact_F');f.__file__=str(root/F);exec(compile(dict(saved)[F],f.__file__,'exec',dont_inherit=True),f.__dict__)
  arrays,geo,header=clips(wq,w,f)
  sides,n_equal,unknown=compare(q['nominations'],values,arrays,geo,header)
  return dict(schema='pocket.lattice.l05.dual_window_custody_binding.v1',scope='Explicit selected revision and physical ordinal same-root own clipped synthetic byte comparison only; no entire line equality, identity, source authority or hidden recovery.',input_sha256=digest(q),coherence_stdout_sha256=q['coherence_stdout_sha256'],custody_stdout_sha256=q['custody_stdout_sha256'],metadata_window_status=j['metadata_window_status'],custody_inter_window_status=w['handoffs'][0]['status'],nominated_count=len(q['nominations']),nominated_common_selected_equal_count=n_equal,nominated_common_selected_different_count=len(q['nominations'])-n_equal,unverified_nominated_geometry_count=unknown,sides=sides,whole_line_equality_verified=False,source_authenticity_verified=False,identity_inferred=False,missing_bytes_recovered=False,raw_payload_disclosed=False)
def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(LIMIT+1);need(len(raw)<=LIMIT)
  q=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=no,parse_constant=no)
  out=canon(audit(q))+b'\n';need(len(out)<=MAX_OUTPUT);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError,RecursionError,OSError,subprocess.SubprocessError):print('{"error":"INVALID_DUAL_WINDOW_CUSTODY"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
