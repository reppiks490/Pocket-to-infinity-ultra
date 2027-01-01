"""Compare two independently admitted detached nominated groups, not omitted rows."""
import hashlib,json,os,re,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(
 ("portable_lattice/l14/inert_table.py",6389,"fcd500019cc63038ee7e2fde271a13311c788003423bee36e03b8b823dc91c2a"),
 ("portable_lattice/l14/range-proof/range_proof.py",9284,"aa6fd0b080ced116b0ab4888ba92546d1581566d9eaf326be8e339f90697b114"),
 ("portable_lattice/l14/multi-range-proof/multi_range.py",7075,"95fa929a0c64867fbe11ec35fd4ad1eeb345ffd253e1c43c950b64c4ac267181"),
 ("portable_lattice/l14/detached-group-admission/detached_group_admission.py",10624,"a87858fa4d7954bad49337706eb7d2c7f3d3c8fe337574fc6cbc79d66cbf28d4"),
)
H=PINS[-1][0];MAX_INPUT=2*1024*1024+2048;MAX_OUTPUT=1024*1024
REL=('equal','disjoint','strict_left_subset','strict_right_subset','partial_overlap')
class PinError(ValueError):pass
def need(x):
 if not x:raise ValueError('INVALID_DETACHED_GROUP_COMPARISON')
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(x):return hashlib.sha256(x).hexdigest()
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d);d[k]=v
 return d
def integer(s):need(s!='-0' and len(s)<=17);v=int(s);need(abs(v)<=(1<<53)-1);return v
def no(_):raise ValueError('INVALID_DETACHED_GROUP_COMPARISON')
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
def actual(root,q):
 need(type(q) is dict and set(q)=={'request','stdout_sha256'} and type(q['request']) is dict and len(canon(q['request']))<=1024*1024)
 pin=q['stdout_sha256'];need(type(pin) is str and re.fullmatch('[0-9a-f]{64}',pin) is not None)
 r=subprocess.run([sys.executable,'-I','-B',str(root/H)],input=canon(q['request']),capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=30)
 need(r.returncode==0 and not r.stderr and len(r.stdout)<=MAX_OUTPUT and sha(r.stdout)==pin)
 v=json.loads(r.stdout);need(r.stdout==canon(v)+b'\n' and v['schema']=='pocket.lattice.l14.detached_group_admission.v1')
 return v
def indices(rs,n,empty=False):
 need(type(rs) is list and len(rs)<=16 and (empty or rs));out=[];end=-1
 for z in rs:
  need(type(z) is dict and set(z)=={'start','end'});a,b=z['start'],z['end'];need(type(a) is int and type(b) is int and 0<=a<b<=n and end<a);out.extend(range(a,b));end=b
 return out
def inspect(q,r):
 # Use only the actually admitted group's proof and supplied token rows.
 # Other report digest labels remain structurally checked by H, not
 # verified memberships and not available as a source for our node map.
 need(all(r[k] is True for k in ('partition_report_digest_matched','partition_structure_consistent','nominated_group_membership_verified','nominated_group_root_independently_recomputed')))
 need(all(r[k] is False for k in ('partition_execution_recomputed','parent_membership_reverified','entire_parent_membership_reverified','covered_union_membership_reverified','other_group_memberships_reverified','raw_token_disclosed','source_authenticity_verified','hidden_rows_recovered')))
 n=r['original_declared_row_count'];need(type(n) is int and 1<=n<=1000)
 g=q['partition_report']['groups'][q['expected_group_ordinal']]['proof'];c=g['columns'];need(type(c) is int and 1<=c<=64 and g['row_count']==n)
 ix=indices(q['expected_group_ranges'],n);parent=set(indices(q['expected_parent_ranges'],n));res=set(indices(q['expected_residual_ranges'],n,True));selected=set(ix);need(g['ranges']==q['expected_group_ranges'] and len(ix)==r['nominated_group_verified_count'])
 need(selected<=parent and len(parent)==r['parent_declared_selected_count'] and len(res)==r['parent_residual_unverified_count'] and len(parent-res-selected)==r['parent_other_groups_unverified_count'] and n-len(parent)==r['original_hidden_row_count'] and n-len(selected)==r['original_all_other_rows_not_verified_count'])
 # Independent original A framing and bottom-up reconstruction. A sibling
 # digest is available only as that exact node, never its descendants.
 u=lambda x:x.to_bytes(8,'big')
 def frame(b):return u(len(b))+b
 def hh(tag,*parts):return hashlib.sha256(b'L14-RANGE-v1\0'+tag+b'\0'+b''.join(parts)).digest()
 def line(ts):return (','.join(ts)+'\n').encode('ascii')
 header=q['header_tokens'];hd=hh(b'header',u(c),frame(line(header)));need(hd.hex()==g['header_sha256'])
 rows=q['selected_rows'];need(len(rows)==len(ix));rowmap=dict(zip(ix,rows))
 nodes={(0,j):hh(b'leaf',hd,u(n),u(j),frame(line(rowmap[j]))) for j in ix}
 for node in g['siblings']:
  key=(node['level'],node['index']);need(key not in nodes);nodes[key]=bytes.fromhex(node['sha256'])
 width=n;level=0;active=set(ix)
 while width>1:
  next_active={j//2 for j in active}
  for j in next_active:
   need((level,2*j) in nodes)
   left=nodes[level,2*j]
   if 2*j+1<width:
    need((level,2*j+1) in nodes);value=hh(b'pair',u(level+1),u(j),left,nodes[level,2*j+1])
   else:value=hh(b'odd',u(level+1),u(j),left)
   key=(level+1,j);need(key not in nodes or nodes[key]==value);nodes[key]=value
  active=next_active;width=(width+1)//2;level+=1
 need((level,0) in nodes)
 root=hh(b'root',hd,u(n),u(c),nodes[level,0]).hex();need(root==q['expected_root']==g['root_sha256'])
 return n,c,header,selected,parent,rowmap,nodes
def audit(q):
 need(type(q) is dict and set(q)=={'left','right','expected_relation'} and q['expected_relation'] in REL and len(canon(q))<=MAX_INPUT)
 saved=pins()
 with tempfile.TemporaryDirectory(prefix='l14-detached-comparison-') as td:
  root=Path(td)
  for rel,b in saved:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  left=actual(root,q['left']);right=actual(root,q['right'])
 lq=q['left']['request'];rq=q['right']['request'];need(lq['expected_root']==rq['expected_root'])
 n,c,h,a,p,lr,ln=inspect(lq,left);rn,rc,rh,b,s,rr,rm=inspect(rq,right)
 need(n==rn and c==rc and canon(h)==canon(rh))
 shared=a&b
 need(all(canon(lr[i])==canon(rr[i]) for i in shared))
 coords=set(ln)&set(rm);need(coords and all(ln[k]==rm[k] for k in coords))
 relation='equal' if a==b else 'disjoint' if not shared else 'strict_left_subset' if a<b else 'strict_right_subset' if b<a else 'partial_overlap'
 counts=dict(left=len(a),right=len(b),intersection=len(shared),left_only=len(a-b),right_only=len(b-a),union=len(a|b),original_other_rows=n-len(a|b))
 need(counts['left']==counts['intersection']+counts['left_only'] and counts['right']==counts['intersection']+counts['right_only'] and counts['union']+counts['original_other_rows']==n)
 return dict(schema='pocket.lattice.l14.detached_group_comparison.v1',scope='Two caller-pinned structurally checked detached reports, two actually reverified nominated group memberships under the same caller root only; no omitted parent/union/other-group membership or source authenticity.',
  relation=relation,expected_relation=q['expected_relation'],matches_expected_relation=relation==q['expected_relation'],original_declared_row_count=n,verified_group_counts=counts,
  declaration_counts=dict(left_parent=len(p),right_parent=len(s),parent_intersection=len(p&s),parent_union=len(p|s)),
  shared_verified_node_coordinate_count=len(coords),all_shared_verified_node_hashes_match=True,overlapping_selected_token_bytes_match=True if shared else None,
  actual_detached_admissions=2,caller_root_labels_match=True,header_tokens_match=True,parent_memberships_reverified=False,other_group_memberships_reverified=False,covered_union_memberships_reverified=False,partition_executions_recomputed=False,
  generated_union_proof=False,source_authenticity_verified=False,hidden_rows_recovered=False,raw_tokens_disclosed=False,actual_sharing_performed=False)
def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);need(len(raw)<=MAX_INPUT)
  q=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=no,parse_constant=no)
  out=canon(audit(q))+b'\n';need(len(out)<=MAX_OUTPUT);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.TimeoutExpired):print('{"error":"INVALID_DETACHED_GROUP_COMPARISON"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
