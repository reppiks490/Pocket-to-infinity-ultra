"""Fixed two O receipt delivery-coverage turnover under identical declared parent/partition."""
import hashlib,json,os,re,subprocess,sys,tempfile,time
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
O='portable_lattice/l06/triple-report-denominator-coverage/coverage.py'
PINS=(('portable_lattice/l12/attrition.py', 4857, '036540b91bf501e853363fd10a128d40b427af7064208d80e003a787409b4427'), ('portable_lattice/l12/common-eligible-denominators/common_eligible.py', 9917, '3c3d2c1e8da8193a54ae66477c2f292a5cd97566e88021dd7fdb63fd7b92fed2'), ('portable_lattice/l12/coupled-retention/coupled_retention.py', 8367, '303f31b0b159228785216342304d3e50057290c3e4052fa27305418d26ac79df'), ('portable_lattice/l12/cross-horizon-joint/cross_horizon.py', 9990, 'b369d3f7b513fb8916eaf11b30e801788838c9473a353dccf853f839b8db98cc'), ('portable_lattice/l12/roster-retention-bounds/retention_bounds.py', 6774, '9301093878f1ea62cc729e48123c8d1823df8a9d6bccc7643c7f9795f9333e48'), ('portable_lattice/l12/three-wave-common-support/three_common.py', 9652, 'f8abb39b6480ca656d51aeee40df6bfbbb9794fc488684af6cfa00bf7637d361'), ('portable_lattice/l06/missingness.py', 6459, 'ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7'), ('portable_lattice/l06/observed-frontier/observed_frontier.py', 8842, 'dcbe2e69008415d6f51a960e7ff0dad069be6f469476d25d0ecb1aad717a68ce'), ('portable_lattice/l06/paired-discordance/discordance.py', 8064, '82f7e2e076c336549fa837e6761a3c8484f06d538c9e813b9e1121985cbd1a6b'), ('portable_lattice/l06/paired-outcome-denominators/denominators.py', 9840, '24214f5ad3ade0d9e2bb47b94821972c8a998bc5e1c07af6722f44a6812c2497'), ('portable_lattice/l20/compositional-acceptance-v2/slice-e7/slice_e7.py', 11871, 'a1898ed0ddff1d4d0f67d25b9fcac5a56ad28b42432c7640dd56dd324e3fcc7e'), ('portable_lattice/l06/declared-stratum-triple-reference/triple_reference.py', 12064, '26e600a6976951f5e1a4f3b5c44072e374ea1adc657886cbc0993ab79aee1cc1'), ('portable_lattice/l14/inert_table.py', 6389, 'fcd500019cc63038ee7e2fde271a13311c788003423bee36e03b8b823dc91c2a'), ('portable_lattice/l06/triple-reference-table-handoff/handoff.py', 11969, 'a412b00e633ff88f48761873d3bdb1c63538832347c47608c3cf956eda09f4c0'), ('portable_lattice/l06/triple-report-denominator-coverage/coverage.py', 13923, '8ea8d607d735ba67af1612dcf643611820804b9f91f3601d05c9be7a669e21c7'))
MAX_O=8*1024*1024;MAX_INPUT=2*MAX_O+4096;MAX_OUTPUT=16384;MAX_RUNTIME_SECONDS=240
STATES=('missing_report','received_zero_support','received_positive_support')
REGIONS=('neither','before_only','after_only','both')
class PinError(ValueError):pass
def need(x):
 if not x:raise ValueError()
def exact(x,k):need(type(x) is dict and set(x)==set(k))
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def equal(x,y):need(canon(x)==canon(y))
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(v):need(type(v) is str and re.fullmatch('[0-9a-f]{64}',v) is not None);return v
def pairs(ps):
 d={}
 for k,v in ps:need(k not in d);d[k]=v
 return d
def integer(s):need(s!='-0' and len(s)<=17);v=int(s);need(abs(v)<2**53);return v
def no(_):raise ValueError()
def parse(b):return json.loads(b.decode('utf8','strict'),object_pairs_hook=pairs,parse_int=integer,parse_float=no,parse_constant=no)
def preflight():
 saved=[]
 for rel,n,h in PINS:
  p=ROOT/rel
  try:
   if any(x.is_symlink() for x in (p,*p.parents) if ROOT in (x,*x.parents)):raise PinError()
   with p.open('rb') as f:b=f.read(n+1)
  except OSError:raise PinError() from None
  if len(b)!=n or sha(b)!=h:raise PinError()
  saved.append((rel,b))
 return saved
def run(root,wrapped,deadline):
 q=wrapped['request'];b=canon(q);need(len(b)<=MAX_O)
 remain=deadline-time.monotonic();need(remain>0)
 r=subprocess.run([sys.executable,'-I','-B',str(root/O)],input=b,capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=min(180,remain))
 need(time.monotonic()<=deadline and r.returncode==0 and not r.stderr and len(r.stdout)<=MAX_OUTPUT and sha(r.stdout)==pin(wrapped['stdout_sha256']))
 v=parse(r.stdout);need(canon(v)+b'\n'==r.stdout and v['schema']=='pocket.lattice.l06.triple_report_denominator_coverage.v1' and v['request_sha256']==sha(b));return v
def inspect(w):
 exact(w,('request','stdout_sha256'));pin(w['stdout_sha256']);q=w['request'];exact(q,('parent','groups'));need(len(canon(q))<=MAX_O)
 groups=q['groups'];need(type(groups) is list and 1<=len(groups)<=4)
 for g in groups:exact(g,('group_id','roster_ids','received'))
 return q,[dict(group_id=g['group_id'],roster_ids=g['roster_ids']) for g in groups]
def contract(q,declared):
 pp=q['parent'];exact(pp,('request','stdout_sha256'));pin(pp['stdout_sha256'])
 p=pp['request']['reference_request']['e7_request']['panel_request']['joint_request'];cp=p['coupled_request'];panel=cp['panel'];exact(panel,('baseline_roster','later_waves','selected_waves','records'));ids=panel['baseline_roster'];waves=panel['selected_waves']
 need(type(ids) is list and 1<=len(ids)<=64 and all(type(v) is str for v in ids) and len(set(ids))==len(ids) and type(waves) is list and len(waves)==3 and len(set(waves))==3 and all(type(w) is str for w in waves))
 equal(panel['later_waves'],waves);equal(cp['equality_groups'],[]);equal(p['targets'],[dict(wave=w,mode='repeat',measure='eligible_count',op='>=',value='0') for w in waves])
 rec={}
 for r in panel['records']:
  exact(r,('id','wave','eligible','observed'));key=(r['id'],r['wave']);need(key[0] in ids and key[1] in waves and key not in rec and type(r['eligible']) is bool and type(r['observed']) is bool and (r['eligible'] or not r['observed']));rec[key]=r
 need(len(rec)==3*len(ids))
 # Membership is exactly caller-declared; no cross-snapshot inference.
 seen=set();names=set();plans=[]
 for g in declared:
  s=g['group_id'];need(type(s) is str and 1<=len(s.encode('utf8'))<=128 and s not in names);names.add(s);roster=g['roster_ids'];need(type(roster) is list and len(roster)<=64)
  masks=[0]*8
  for i in roster:
   need(type(i) is str and i in ids and i not in seen);seen.add(i);cells=[rec[i,w] for w in waves]
   if all(x['eligible'] for x in cells):masks[sum(2**k for k,x in enumerate(cells) if x['observed'])]+=1
  plans.append((len(roster),masks))
 need(seen==set(ids));return plans
def sum_masks(vs):return [sum(v[i] for v in vs) for i in range(8)]
def numerators(v):return [sum(n for i,n in enumerate(v) if i&(1<<k)) for k in range(3)]
def rate(a,b):return str(Fraction(a,b)) if b else None
def wave_rates(v):
 n=sum(v);return [rate(x,n) for x in numerators(v)] if n else None
def adjacent(v):
 n=sum(v);nums=numerators(v);return [rate(nums[k+1]-nums[k],n) for k in (0,1)] if n else None
def section(plans,indices):
 masks=sum_masks([plans[i][1] for i in indices]);return dict(group_count=len(indices),roster_count=sum(plans[i][0] for i in indices),common_denominator=sum(masks),triple_mask_counts=masks,wave_numerators=numerators(masks))
def receipt(q,v,plans):
 need(v['weighted_references_aggregated'] is False and v['parent_receiver_stdout_sha256']==q['parent']['stdout_sha256'])
 groups=q['groups'];need(type(v['groups']) is list and len(v['groups'])==len(groups)==len(plans))
 active=[];status=[]
 for i,((k,m),g,got) in enumerate(zip(plans,groups,v['groups'])):
  n=sum(m);received=g['received'] is not None
  if received:
   active.append(i);h=pin(g['received']['stdout_sha256']);s='received_positive_support' if n else 'received_zero_support'
  else:h=None;s='missing_report'
  status.append(s)
  equal(got,dict(group_ordinal=i,status=s,expected_roster_count=k,received_roster_count=k if received else 0,expected_common_denominator=n,received_common_denominator=n if received else 0,missing_common_denominator=0 if received else n,receiver_stdout_sha256=h))
 e=section(plans,list(range(len(plans))));r=section(plans,active);missing=section(plans,[i for i in range(len(plans)) if i not in active]);need(e['common_denominator']>0)
 def fields(k,s):return {k+'_roster_count':s['roster_count'],k+'_common_denominator':s['common_denominator'],k+'_triple_mask_counts':s['triple_mask_counts'],k+'_wave_numerators':s['wave_numerators']}
 want=dict(**fields('expected',e),**fields('received',r),**fields('missing',missing),group_count=len(plans),received_group_count=len(active),missing_group_count=len(plans)-len(active),received_zero_support_groups=sum(s=='received_zero_support' for s in status),all_groups_received=len(active)==len(plans),all_common_denominator_received=missing['common_denominator']==0,received_roster_coverage=rate(r['roster_count'],e['roster_count']),received_common_coverage=rate(r['common_denominator'],e['common_denominator']),expected_wave_rates=wave_rates(e['triple_mask_counts']),received_wave_rates=wave_rates(r['triple_mask_counts']),expected_adjacent_signed_differences=adjacent(e['triple_mask_counts']),received_adjacent_signed_differences=adjacent(r['triple_mask_counts']))
 for k,x in want.items():equal(v[k],x)
 return active,status,r
def audit(q):
 deadline=time.monotonic()+MAX_RUNTIME_SECONDS;exact(q,('before','after'));need(len(canon(q))<=MAX_INPUT)
 saved=preflight();a,ca=inspect(q['before']);b,cb=inspect(q['after'])
 equal(a['parent'],b['parent']);equal(ca,cb);plans=contract(a,ca)
 with tempfile.TemporaryDirectory(prefix='l06-turnover-') as t:
  root=Path(t)
  for rel,buf in saved:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(buf)
  av=run(root,q['before'],deadline);bv=run(root,q['after'],deadline)
  aa,ast,ar=receipt(a,av,plans);bb,bst,br=receipt(b,bv,plans)
 aa=set(aa);bb=set(bb)
 region={name:section(plans,[i for i in range(len(plans)) if (int(i in aa)+2*int(i in bb))==k]) for k,name in enumerate(REGIONS)}
 whole=section(plans,list(range(len(plans))))
 # Region conservation not inferred from equal totals; prove independent partition and each marginal.
 for key in ('group_count','roster_count','common_denominator'):
  need(sum(v[key] for v in region.values())==whole[key])
 for key,size in (('triple_mask_counts',8),('wave_numerators',3)):
  need([sum(v[key][i] for v in region.values()) for i in range(size)]==whole[key])
 for got,which in ((ar,('both','before_only')),(br,('both','after_only'))):
  for k in ('group_count','roster_count','common_denominator'):need(got[k]==sum(region[x][k] for x in which))
  for k,size in (('triple_mask_counts',8),('wave_numerators',3)):need(got[k]==[sum(region[x][k][i] for x in which) for i in range(size)])
 matrix={s:{t:sum(x==s and y==t for x,y in zip(ast,bst)) for t in STATES} for s in STATES}
 need(sum(sum(x.values()) for x in matrix.values())==len(plans))
 for s in STATES:need(sum(matrix[s].values())==ast.count(s) and sum(x[s] for x in matrix.values())==bst.count(s))
 aw=wave_rates(ar['triple_mask_counts']);bw=wave_rates(br['triple_mask_counts']);ad=adjacent(ar['triple_mask_counts']);bd=adjacent(br['triple_mask_counts'])
 need(time.monotonic()<=deadline)
 def summary(w,r):
  return dict(o_stdout_sha256=w['stdout_sha256'],received_group_count=r['group_count'],received_roster_count=r['roster_count'],received_common_denominator=r['common_denominator'],received_triple_mask_counts=r['triple_mask_counts'],received_wave_numerators=r['wave_numerators'],received_wave_rates=wave_rates(r['triple_mask_counts']),received_adjacent_signed_differences=adjacent(r['triple_mask_counts']))
 return dict(schema='pocket.lattice.l06.triple_report_coverage_turnover.v1',request_sha256=sha(canon(q)),parent_receiver_stdout_sha256=a['parent']['stdout_sha256'],ordered_partition_sha256=sha(canon(ca)),before=summary(q['before'],ar),after=summary(q['after'],br),whole_declared_support=whole,regions=region,group_status_transition_counts=matrix,same_received_common_denominator=ar['common_denominator']==br['common_denominator'],same_received_roster_count=ar['roster_count']==br['roster_count'],same_received_mask_histogram=ar['triple_mask_counts']==br['triple_mask_counts'],same_defined_wave_rates=aw==bw if aw is not None and bw is not None else None,same_defined_adjacent_signed_differences=ad==bd if ad is not None and bd is not None else None,same_delivery_coverage=aa==bb,weighted_references_aggregated=False,scope='Exact comparison of two supplied report-delivery snapshots on the same supplied synthetic parent and ordered partition. Region membership is receipt presence only, not record changes, chronology, deletion, identity inference, authenticity, population or endpoint discordance.')
def main():
 try:
  need(not sys.argv[1:]);b=sys.stdin.buffer.read(MAX_INPUT+1);need(len(b)<=MAX_INPUT)
  out=canon(audit(parse(b)))+b'\n';need(len(out)<=MAX_OUTPUT);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.SubprocessError,ZeroDivisionError):print('{"error":"INVALID_TRIPLE_REPORT_TURNOVER"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
