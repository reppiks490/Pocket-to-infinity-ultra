"""Fixed actual M aggregate to four typed inert tables, exact receiver check."""
import hashlib,json,os,re,subprocess,sys,tempfile
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
M='portable_lattice/l06/declared-stratum-triple-reference/triple_reference.py'
T='portable_lattice/l14/inert_table.py'
PINS=(('portable_lattice/l12/attrition.py', 4857, '036540b91bf501e853363fd10a128d40b427af7064208d80e003a787409b4427'), ('portable_lattice/l12/common-eligible-denominators/common_eligible.py', 9917, '3c3d2c1e8da8193a54ae66477c2f292a5cd97566e88021dd7fdb63fd7b92fed2'), ('portable_lattice/l12/coupled-retention/coupled_retention.py', 8367, '303f31b0b159228785216342304d3e50057290c3e4052fa27305418d26ac79df'), ('portable_lattice/l12/cross-horizon-joint/cross_horizon.py', 9990, 'b369d3f7b513fb8916eaf11b30e801788838c9473a353dccf853f839b8db98cc'), ('portable_lattice/l12/roster-retention-bounds/retention_bounds.py', 6774, '9301093878f1ea62cc729e48123c8d1823df8a9d6bccc7643c7f9795f9333e48'), ('portable_lattice/l12/three-wave-common-support/three_common.py', 9652, 'f8abb39b6480ca656d51aeee40df6bfbbb9794fc488684af6cfa00bf7637d361'), ('portable_lattice/l06/missingness.py', 6459, 'ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7'), ('portable_lattice/l06/observed-frontier/observed_frontier.py', 8842, 'dcbe2e69008415d6f51a960e7ff0dad069be6f469476d25d0ecb1aad717a68ce'), ('portable_lattice/l06/paired-discordance/discordance.py', 8064, '82f7e2e076c336549fa837e6761a3c8484f06d538c9e813b9e1121985cbd1a6b'), ('portable_lattice/l06/paired-outcome-denominators/denominators.py', 9840, '24214f5ad3ade0d9e2bb47b94821972c8a998bc5e1c07af6722f44a6812c2497'), ('portable_lattice/l20/compositional-acceptance-v2/slice-e7/slice_e7.py', 11871, 'a1898ed0ddff1d4d0f67d25b9fcac5a56ad28b42432c7640dd56dd324e3fcc7e'), ('portable_lattice/l06/declared-stratum-triple-reference/triple_reference.py', 12064, '26e600a6976951f5e1a4f3b5c44072e374ea1adc657886cbc0993ab79aee1cc1'), ('portable_lattice/l14/inert_table.py', 6389, 'fcd500019cc63038ee7e2fde271a13311c788003423bee36e03b8b823dc91c2a'))
MAX_M=3*1024*1024;MAX_TABLE=128*1024;MAX_IN=MAX_M+MAX_TABLE+4096
CELLS=('tt','tf','ft','ff');NAMES=('context','adjacent','waves','masks')
H_CONTEXT=['reference_stdout_sha256','reference_request_sha256','e7_stdout_sha256','classification','reference_status','weighted_consumer_invoked','weighted_pair0_sha256','weighted_pair1_sha256','roster_count','unknown_selected_cells','common_eligible_count','stratum_count','total_weight','positive_empty_strata_count','weighted_endpoint_signed_difference']
H_PAIR=['adjacent_ordinal','left_wave_ordinal','right_wave_ordinal','pooled_available','pooled_denominator']+['pooled_'+k+'_count' for k in CELLS]+['pooled_'+k+'_rate' for k in CELLS]+['pooled_discordance_count','pooled_discordance_rate','pooled_signed_difference','reference_status','reference_available','reference_total_weight']+['weighted_'+k+'_rate' for k in CELLS]+['weighted_discordance_rate','weighted_signed_difference']
H_WAVE=['wave_ordinal','pooled_available','pooled_denominator','pooled_observed_count','pooled_rate','reference_status','weighted_rate']
H_MASK=['mask','observed_w0','observed_w1','observed_w2','count']
class PinError(ValueError):pass
def need(x):
 if not x:raise ValueError()
def exact(x,k):need(type(x) is dict and set(x)==set(k))
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(x):return hashlib.sha256(x).hexdigest()
def pin(x):need(type(x) is str and re.fullmatch('[0-9a-f]{64}',x) is not None);return x
def pairs(ps):
 d={}
 for k,v in ps:need(k not in d);d[k]=v
 return d
def integer(s):need(s!='-0' and len(s)<=17);v=int(s);need(abs(v)<2**53);return v
def no(_):raise ValueError()
def parse(raw):return json.loads(raw.decode('utf8','strict'),object_pairs_hook=pairs,parse_int=integer,parse_float=no,parse_constant=no)
def preflight():
 out=[]
 for rel,n,h in PINS:
  p=ROOT/rel
  try:
   if any(q.is_symlink() for q in (p,*p.parents) if ROOT in (q,*q.parents)):raise PinError()
   with p.open('rb') as f:b=f.read(n+1)
  except OSError:raise PinError() from None
  if len(b)!=n or sha(b)!=h:raise PinError()
  out.append((rel,b))
 return out
def run(root,entry,q,cap,output_cap):
 need(entry in (M,T));raw=canon(q);need(len(raw)<=cap)
 r=subprocess.run([sys.executable,'-I','-B',str(root/entry)],input=raw,capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=180)
 need(r.returncode==0 and not r.stderr and len(r.stdout)<=output_cap)
 v=parse(r.stdout);need(canon(v)+b'\n'==r.stdout);return v,sha(r.stdout)
def count(x,maxval=64):
 need(type(x) is int and 0<=x<=maxval);return x
def frac(v,low=-1,high=1):
 need(type(v) is str and len(v)<=128);f=Fraction(v);need(str(f)==v and low<=f<=high);return f
def table(h,rows):need(all(len(r)==len(h) for r in rows));return dict(headers=h,rows=rows)
def project(m,msha):
 need(m['schema']=='pocket.lattice.l06.declared_stratum_triple_reference.v1' and m['individual_rows_disclosed'] is False)
 roster=count(m['roster_count']);n=m['common_eligible_count'];need(n is None or count(n)<=roster)
 unknown=count(m['unknown_selected_cells'],192);groups=count(m['stratum_count'],4);total=count(m['total_weight'],4000000);need(groups>=1 and total>=1)
 invoked=m['weighted_consumer_invoked'];need(type(invoked) is bool)
 klass=m['classification'];empty=m['positive_empty_strata_count'];end=m['weighted_endpoint_signed_difference']
 pp=m['pooled_pairs'];rr=m['weighted_references'];wr=m['weighted_wave_rates'];wd=m['weighted_adjacent_signed_differences'];masks=m['triple_mask_counts'];ih=m['weighted_stdout_sha256']
 if not invoked:
  need(klass in ('withheld_unknown_selected_cells','withheld_nonmatching_three_wave_model','withheld_original_conjunction','withheld_zero_triple_common') and m['actual_families']==['L12'])
  need(all(v is None for v in (pp,rr,wr,wd,end,masks,empty,ih)))
  status='not_invoked';avail=False
  ih=[None,None];observed=[None]*3
  maskrows=[[i,*[bool(i&(1<<k)) for k in range(3)],None] for i in range(8)]
  adj=[[k,k,k+1,False,None,*([None]*11),status,False,None,*([None]*6)] for k in (0,1)]
  waves=[[k,False,None,None,None,status,None] for k in range(3)]
 else:
  need(klass=='matched_known_declared_strata_triple_common' and m['actual_families']==['L12','L06'] and unknown==0 and type(n) is int and n>0)
  need(type(ih) is list and len(ih)==2);[pin(x) for x in ih]
  need(type(masks) is list and len(masks)==8 and sum(count(v) for v in masks)==n)
  need(count(empty,groups)<=groups and type(pp) is list and len(pp)==2 and type(rr) is list and len(rr)==2)
  status='withheld_positive_weight_empty' if empty else 'available';avail=not empty
  observed=[sum(masks[i] for i in range(8) if i&(1<<k)) for k in range(3)]
  maskrows=[[i,*[bool(i&(1<<k)) for k in range(3)],masks[i]] for i in range(8)]
  if avail:
   need(type(wr) is list and len(wr)==3 and type(wd) is list and len(wd)==2)
   fr=[frac(x,0,1) for x in wr];diff=[frac(x) for x in wd]
   need(diff==[fr[k+1]-fr[k] for k in (0,1)] and sum(diff)==frac(end)==fr[2]-fr[0])
  else:need(wr is None and wd is None and end is None)
  adj=[]
  for k,(p,r) in enumerate(zip(pp,rr)):
   exact(p,('cells','cell_rates','denominator','discordance_count','discordance_rate','signed_difference'))
   exact(p['cells'],CELLS);exact(p['cell_rates'],CELLS);need(type(p['denominator']) is int and p['denominator']==n)
   c={key:count(p['cells'][key]) for key in CELLS}
   want={a+b:sum(masks[i] for i in range(8) if bool(i&(1<<k))==x and bool(i&(1<<(k+1)))==y) for a,x in [('t',True),('f',False)] for b,y in [('t',True),('f',False)]}
   need(c==want and sum(c.values())==n)
   rates={key:frac(p['cell_rates'][key],0,1) for key in CELLS}
   need(rates=={key:Fraction(c[key],n) for key in CELLS})
   need(count(p['discordance_count'])==c['tf']+c['ft'] and frac(p['discordance_rate'],0,1)==rates['tf']+rates['ft'] and frac(p['signed_difference'])==rates['ft']-rates['tf'])
   need(c['tt']+c['tf']==observed[k] and c['tt']+c['ft']==observed[k+1])
   exact(r,('available','total_weight','cell_rates','discordance_rate','signed_difference'));need(r['available'] is avail and type(r['total_weight']) is int and r['total_weight']==total)
   if avail:
    exact(r['cell_rates'],CELLS);cr={key:frac(r['cell_rates'][key],0,1) for key in CELLS}
    need(sum(cr.values())==1 and cr['tt']+cr['tf']==fr[k] and cr['tt']+cr['ft']==fr[k+1])
    need(frac(r['discordance_rate'],0,1)==cr['tf']+cr['ft'] and frac(r['signed_difference'])==cr['ft']-cr['tf']==diff[k])
    weighted=[r['cell_rates'][key] for key in CELLS]+[r['discordance_rate'],r['signed_difference']]
   else:
    need(all(r[x] is None for x in ('cell_rates','discordance_rate','signed_difference')));weighted=[None]*6
   adj.append([k,k,k+1,True,n,*[c[key] for key in CELLS],*[p['cell_rates'][key] for key in CELLS],p['discordance_count'],p['discordance_rate'],p['signed_difference'],status,avail,total,*weighted])
  waves=[[k,True,n,observed[k],str(Fraction(observed[k],n)),status,wr[k] if avail else None] for k in range(3)]
 context=[[msha,pin(m['request_sha256']),pin(m['e7_stdout_sha256']),klass,status,invoked,*ih,roster,unknown,n,groups,total,empty,end]]
 return dict(context=table(H_CONTEXT,context),adjacent=table(H_PAIR,adj),waves=table(H_WAVE,waves),masks=table(H_MASK,maskrows))
def audit(q):
 exact(q,('reference_request','reference_stdout_sha256','bundle','bundle_sha256'));p=pin(q['reference_stdout_sha256']);req=q['reference_request'];need(len(canon(req))<=MAX_M)
 bundle=q['bundle'];received=bundle is not None
 if received:
  exact(bundle,NAMES);need(len(canon(bundle))<=MAX_TABLE and pin(q['bundle_sha256'])==sha(canon(bundle)))
 else:need(q['bundle_sha256'] is None)
 saved=preflight()
 with tempfile.TemporaryDirectory(prefix='l06-triple-report-') as t:
  root=Path(t)
  for rel,b in saved:
   z=root/rel;z.parent.mkdir(parents=True,exist_ok=True);z.write_bytes(b)
  m,msha=run(root,M,req,MAX_M,16384);need(msha==p and m['request_sha256']==sha(canon(req)))
  ts=project(m,msha);out={};receipts={}
  for name in NAMES:
   v=ts[name];e,eh=run(root,T,dict(operation='encode',table=v),MAX_TABLE,MAX_TABLE)
   exact(e,('transport','manifest'));manifest=e['manifest'];need(manifest['schema']=='l14-inert-table-v1' and manifest['rows']==len(v['rows']) and manifest['columns']==len(v['headers']) and manifest['table_sha256']==sha(canon(v)) and manifest['transport_sha256']==sha(e['transport'].encode('ascii')))
   offered=bundle[name] if received else e;exact(offered,('transport','manifest'))
   d,dh=run(root,T,dict(operation='decode',**offered),MAX_TABLE,MAX_TABLE)
   need(canon(d)==canon(v) and canon(offered)==canon(e))
   out[name]=e;receipts[name]=dict(encode_stdout_sha256=eh,decode_stdout_sha256=dh,rows=len(v['rows']),columns=len(v['headers']))
 return dict(schema='pocket.lattice.l06.triple_reference_table_handoff.v1',reference_request_sha256=sha(canon(req)),reference_stdout_sha256=msha,verification='received_exact_reference_bundle' if received else 'produced_exact_reference_bundle',bundle=out,bundle_sha256=sha(canon(out)),tables=receipts,scope='Fixed aggregate tables for supplied synthetic M reference. Null means withheld/unavailable; integer and rational string zero distinct. No raw IDs/records, authenticity, inference, population, selection, or endpoint discordance.')
def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_IN+1);need(len(raw)<=MAX_IN)
  out=canon(audit(parse(raw)))+b'\n';need(len(out)<=MAX_TABLE);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.SubprocessError,ZeroDivisionError):print('{"error":"INVALID_TRIPLE_REFERENCE_HANDOFF"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
