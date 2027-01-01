"""Exact caller-declared receiver report partition coverage; pooled counts only."""
import hashlib,json,os,re,subprocess,sys,tempfile,time
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
N='portable_lattice/l06/triple-reference-table-handoff/handoff.py'
T='portable_lattice/l14/inert_table.py'
PINS=(('portable_lattice/l12/attrition.py', 4857, '036540b91bf501e853363fd10a128d40b427af7064208d80e003a787409b4427'), ('portable_lattice/l12/common-eligible-denominators/common_eligible.py', 9917, '3c3d2c1e8da8193a54ae66477c2f292a5cd97566e88021dd7fdb63fd7b92fed2'), ('portable_lattice/l12/coupled-retention/coupled_retention.py', 8367, '303f31b0b159228785216342304d3e50057290c3e4052fa27305418d26ac79df'), ('portable_lattice/l12/cross-horizon-joint/cross_horizon.py', 9990, 'b369d3f7b513fb8916eaf11b30e801788838c9473a353dccf853f839b8db98cc'), ('portable_lattice/l12/roster-retention-bounds/retention_bounds.py', 6774, '9301093878f1ea62cc729e48123c8d1823df8a9d6bccc7643c7f9795f9333e48'), ('portable_lattice/l12/three-wave-common-support/three_common.py', 9652, 'f8abb39b6480ca656d51aeee40df6bfbbb9794fc488684af6cfa00bf7637d361'), ('portable_lattice/l06/missingness.py', 6459, 'ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7'), ('portable_lattice/l06/observed-frontier/observed_frontier.py', 8842, 'dcbe2e69008415d6f51a960e7ff0dad069be6f469476d25d0ecb1aad717a68ce'), ('portable_lattice/l06/paired-discordance/discordance.py', 8064, '82f7e2e076c336549fa837e6761a3c8484f06d538c9e813b9e1121985cbd1a6b'), ('portable_lattice/l06/paired-outcome-denominators/denominators.py', 9840, '24214f5ad3ade0d9e2bb47b94821972c8a998bc5e1c07af6722f44a6812c2497'), ('portable_lattice/l20/compositional-acceptance-v2/slice-e7/slice_e7.py', 11871, 'a1898ed0ddff1d4d0f67d25b9fcac5a56ad28b42432c7640dd56dd324e3fcc7e'), ('portable_lattice/l06/declared-stratum-triple-reference/triple_reference.py', 12064, '26e600a6976951f5e1a4f3b5c44072e374ea1adc657886cbc0993ab79aee1cc1'), ('portable_lattice/l14/inert_table.py', 6389, 'fcd500019cc63038ee7e2fde271a13311c788003423bee36e03b8b823dc91c2a'), ('portable_lattice/l06/triple-reference-table-handoff/handoff.py', 11969, 'a412b00e633ff88f48761873d3bdb1c63538832347c47608c3cf956eda09f4c0'))
MAX_INPUT=8*1024*1024;MAX_N=3*1024*1024+128*1024+4096;MAX_T=128*1024;MAX_OUTPUT=16384;MAX_RUNTIME_SECONDS=180
class PinError(ValueError):pass
def need(x):
 if not x:raise ValueError()
def exact(x,k):need(type(x) is dict and set(x)==set(k))
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(s):need(type(s) is str and re.fullmatch('[0-9a-f]{64}',s) is not None);return s
def unique(ps):
 d={}
 for k,v in ps:need(k not in d);d[k]=v
 return d
def integer(s):need(s!='-0' and len(s)<=17);v=int(s);need(abs(v)<2**53);return v
def no(_):raise ValueError()
def parse(b):return json.loads(b.decode('utf8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=no,parse_constant=no)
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
def run(root,entry,q,cap,outcap,deadline):
 need(entry in (N,T));b=canon(q);need(len(b)<=cap)
 remaining=deadline-time.monotonic();need(remaining>0)
 r=subprocess.run([sys.executable,'-I','-B',str(root/entry)],input=b,capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=min(120,remaining))
 need(time.monotonic()<=deadline)
 need(r.returncode==0 and not r.stderr and len(r.stdout)<=outcap)
 v=parse(r.stdout);need(canon(v)+b'\n'==r.stdout);return v,sha(r.stdout)
def label(x):need(type(x) is str and 1<=len(x.encode('utf8'))<=128 and bool(x.strip()) and all(ord(c)>=32 and ord(c)!=127 for c in x));return x
def count(x,n=64):need(type(x) is int and 0<=x<=n);return x
def rate(a,b):return str(Fraction(a,b)) if b else None
def panel(report):
 exact(report,('request','stdout_sha256'));pin(report['stdout_sha256']);q=report['request'];exact(q,('reference_request','reference_stdout_sha256','bundle','bundle_sha256'))
 need(type(q['bundle']) is dict and pin(q['bundle_sha256'])==sha(canon(q['bundle'])) and len(canon(q))<=MAX_N);pin(q['reference_stdout_sha256'])
 e=q['reference_request']['e7_request'];j=e['panel_request'];c=j['joint_request'];exact(c,('coupled_request','targets'));cp=c['coupled_request'];exact(cp,('panel','equality_groups'));need(cp['equality_groups']==[])
 pn=cp['panel'];exact(pn,('baseline_roster','later_waves','selected_waves','records'));ids=pn['baseline_roster'];waves=pn['selected_waves'];need(type(ids) is list and len(ids)<=64 and len(set(ids))==len(ids) and all(type(v) is str for v in ids))
 need(type(waves) is list and len(waves)==3 and len(set(waves))==3 and all(type(w) is str for w in waves) and canon(pn['later_waves'])==canon(waves) and canon(j['target_indices'])==canon([0,1,2]))
 want=[dict(wave=w,mode='repeat',measure='eligible_count',op='>=',value='0') for w in waves];need(canon(c['targets'])==canon(want))
 records=pn['records'];need(type(records) is list and len(records)==3*len(ids));seen=set()
 for r in records:
  exact(r,('id','wave','eligible','observed'));k=(r['id'],r['wave']);need(k[0] in ids and k[1] in waves and k not in seen and type(r['eligible']) is bool and type(r['observed']) is bool and (r['eligible'] or not r['observed']));seen.add(k)
 need(len(seen)==3*len(ids));return pn
def masks(pn):
 rec={(r['id'],r['wave']):r for r in pn['records']};out=[0]*8
 for i in pn['baseline_roster']:
  r=[rec[i,w] for w in pn['selected_waves']]
  if all(x['eligible'] for x in r):out[sum(2**k for k,x in enumerate(r) if x['observed'])]+=1
 return out
def numerators(m):return [sum(v for i,v in enumerate(m) if i&(1<<k)) for k in range(3)]
def paircells(m,k):
 return {a+b:sum(m[i] for i in range(8) if bool(i&(1<<k))==x and bool(i&(1<<(k+1)))==y) for a,x in [('t',True),('f',False)] for b,y in [('t',True),('f',False)]}
def rows(root,b,deadline):
 exact(b,('transport','manifest'));v,_=run(root,T,dict(operation='decode',**b),MAX_T,MAX_T,deadline)
 exact(v,('headers','rows'));need(type(v['headers']) is list and type(v['rows']) is list and len(set(v['headers']))==len(v['headers']) and all(len(r)==len(v['headers']) for r in v['rows']))
 return [dict(zip(v['headers'],r)) for r in v['rows']]
def qualify(root,wrapped,pn,expected,deadline):
 q=wrapped['request'];r,digest=run(root,N,q,MAX_N,MAX_T,deadline)
 need(digest==wrapped['stdout_sha256'] and r['schema']=='pocket.lattice.l06.triple_reference_table_handoff.v1' and r['verification']=='received_exact_reference_bundle')
 need(r['reference_stdout_sha256']==q['reference_stdout_sha256'] and r['reference_request_sha256']==sha(canon(q['reference_request'])) and r['bundle_sha256']==q['bundle_sha256'] and canon(r['bundle'])==canon(q['bundle']))
 exact(r['bundle'],('context','adjacent','waves','masks'))
 ctx=rows(root,r['bundle']['context'],deadline);adj=rows(root,r['bundle']['adjacent'],deadline);wave=rows(root,r['bundle']['waves'],deadline);ms=rows(root,r['bundle']['masks'],deadline);need(len(ctx)==1 and len(adj)==2 and len(wave)==3 and len(ms)==8)
 c=ctx[0];n=sum(expected);need(c['reference_stdout_sha256']==q['reference_stdout_sha256'] and type(c['roster_count']) is int and c['roster_count']==len(pn['baseline_roster']) and type(c['unknown_selected_cells']) is int and c['unknown_selected_cells']==0 and type(c['common_eligible_count']) is int and c['common_eligible_count']==n)
 if n:
  need(c['classification']=='matched_known_declared_strata_triple_common' and c['weighted_consumer_invoked'] is True)
 else:need(c['classification']=='withheld_zero_triple_common' and c['weighted_consumer_invoked'] is False and c['reference_status']=='not_invoked')
 observed_masks=[]
 for i,x in enumerate(ms):
  need(type(x['mask']) is int and x['mask']==i and all(x['observed_w'+str(k)] is bool(i&(1<<k)) for k in range(3)))
  if n:need(count(x['count'])==expected[i]);observed_masks.append(x['count'])
  else:need(x['count'] is None);observed_masks.append(0)
 need(observed_masks==expected)
 nums=numerators(observed_masks)
 for k,x in enumerate(wave):
  need(type(x['wave_ordinal']) is int and x['wave_ordinal']==k and x['pooled_available'] is bool(n))
  if n:need(type(x['pooled_denominator']) is int and x['pooled_denominator']==n and count(x['pooled_observed_count'])==nums[k] and x['pooled_rate']==rate(nums[k],n))
  else:need(all(x[z] is None for z in ('pooled_denominator','pooled_observed_count','pooled_rate')))
 for k,x in enumerate(adj):
  need(type(x['adjacent_ordinal']) is int and x['adjacent_ordinal']==k and x['pooled_available'] is bool(n))
  if n:
   cc=paircells(observed_masks,k);need(type(x['pooled_denominator']) is int and x['pooled_denominator']==n)
   for v in ('tt','tf','ft','ff'):need(count(x['pooled_'+v+'_count'])==cc[v] and x['pooled_'+v+'_rate']==rate(cc[v],n))
   need(count(x['pooled_discordance_count'])==cc['tf']+cc['ft'] and x['pooled_discordance_rate']==rate(cc['tf']+cc['ft'],n) and x['pooled_signed_difference']==rate(cc['ft']-cc['tf'],n))
  else:
   need(x['pooled_denominator'] is None and all(x['pooled_'+v+'_'+k2] is None for v in ('tt','tf','ft','ff') for k2 in ('count','rate')) and all(x[k2] is None for k2 in ('pooled_discordance_count','pooled_discordance_rate','pooled_signed_difference')))
 return observed_masks,digest
def audit(q):
 deadline=time.monotonic()+MAX_RUNTIME_SECONDS
 exact(q,('parent','groups'));need(len(canon(q))<=MAX_INPUT)
 saved=preflight()
 pn=panel(q['parent']);ids=pn['baseline_roster'];need(len(ids)>0)
 groups=q['groups'];need(type(groups) is list and 1<=len(groups)<=4)
 names=set();seen=set();plans=[]
 for i,g in enumerate(groups):
  exact(g,('group_id','roster_ids','received'));s=label(g['group_id']);need(s not in names);names.add(s)
  members=g['roster_ids'];need(type(members) is list and len(members)<=64)
  for x in members:need(type(x) is str and x in ids and x not in seen);seen.add(x)
  ss=set(members);sub=dict(pn,baseline_roster=[x for x in ids if x in ss],records=[r for r in pn['records'] if r['id'] in ss])
  if g['received'] is not None:need(canon(panel(g['received']))==canon(sub))
  plans.append((i,sub,g['received'],masks(sub)))
 need(seen==set(ids));expected=masks(pn);n=sum(expected);need(n>0 and expected==[sum(p[3][i] for p in plans) for i in range(8)])
 with tempfile.TemporaryDirectory(prefix='l06-report-coverage-') as t:
  root=Path(t)
  for rel,b in saved:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  parent,ph=qualify(root,q['parent'],pn,expected,deadline);need(parent==expected)
  received=[0]*8;roster_received=0;received_groups=0;zero_groups=0;out=[]
  for i,sub,wrapped,mm in plans:
   k=len(sub['baseline_roster']);den=sum(mm)
   if wrapped is None:status='missing_report';h=None;got=0;rr=0
   else:
    actual,h=qualify(root,wrapped,sub,mm,deadline);need(actual==mm);received=[a+b for a,b in zip(received,actual)]
    got=sum(actual);rr=k;roster_received+=k;received_groups+=1;zero_groups+=int(got==0);status='received_positive_support' if got else 'received_zero_support'
   out.append(dict(group_ordinal=i,status=status,expected_roster_count=k,received_roster_count=rr,expected_common_denominator=den,received_common_denominator=got,missing_common_denominator=den-got,receiver_stdout_sha256=h))
 missing=[a-b for a,b in zip(expected,received)];need(all(v>=0 for v in missing));nr=sum(received);nm=sum(missing);need(nr+nm==n and roster_received<=len(ids))
 en,rn,mn=map(numerators,(expected,received,missing));need(all(a==b+c for a,b,c in zip(en,rn,mn)))
 need(time.monotonic()<=deadline)
 return dict(schema='pocket.lattice.l06.triple_report_denominator_coverage.v1',request_sha256=sha(canon(q)),parent_receiver_stdout_sha256=ph,group_count=len(groups),received_group_count=received_groups,missing_group_count=len(groups)-received_groups,received_zero_support_groups=zero_groups,all_groups_received=received_groups==len(groups),all_common_denominator_received=nm==0,expected_roster_count=len(ids),received_roster_count=roster_received,missing_roster_count=len(ids)-roster_received,received_roster_coverage=rate(roster_received,len(ids)),expected_common_denominator=n,received_common_denominator=nr,missing_common_denominator=nm,received_common_coverage=rate(nr,n),expected_triple_mask_counts=expected,received_triple_mask_counts=received,missing_triple_mask_counts=missing,expected_wave_numerators=en,received_wave_numerators=rn,missing_wave_numerators=mn,expected_wave_rates=[rate(v,n) for v in en],received_wave_rates=[rate(v,nr) for v in rn] if nr else None,expected_adjacent_signed_differences=[rate(en[k+1]-en[k],n) for k in (0,1)],received_adjacent_signed_differences=[rate(rn[k+1]-rn[k],nr) for k in (0,1)] if nr else None,groups=out,weighted_references_aggregated=False,scope='Exact mathematical delivery coverage of explicit supplied fully known synthetic parent and the declared disjoint report partitions. Missing report distinct from received zero support; no extrapolation, identity inference, hidden data, authentication, population, probability or actual data sharing.')
def main():
 try:
  need(not sys.argv[1:]);b=sys.stdin.buffer.read(MAX_INPUT+1);need(len(b)<=MAX_INPUT)
  out=canon(audit(parse(b)))+b'\n';need(len(out)<=MAX_OUTPUT);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.SubprocessError,ZeroDivisionError):print('{"error":"INVALID_TRIPLE_REPORT_COVERAGE"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
