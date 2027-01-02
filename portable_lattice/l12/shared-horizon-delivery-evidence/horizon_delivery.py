"""Fixed same-envelope shared-horizon and selected-wave delivery evidence."""
import collections,hashlib,json,math,os,re,subprocess,sys,tempfile
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=[["portable_lattice/l06/panel-observed-delivery-quality/delivery_quality.py",12754,"47a08423664541d2ddb780bd2274a5bdea9e1de2a13b082a68a47f4c8c63b4bf"],["portable_lattice/l12/shared-horizon-reporting-contract/horizon_contract.py",10128,"e9de30d09ab83d1b4f9c41f0349d834017b71ab0a310050dd8d162eded1f86e2"],["portable_lattice/l06/quality-contract-regression/regression.py",10899,"99ddd7b20335371f1fac6cf922f4456efee7fd7f6b3643e137c9073e98d5e2c7"],["portable_lattice/l06/ordinal-stratum-quality-contract/quality_contract.py",8651,"1057879e808120c12310721669582f02d8ec2c05c26c68bf909e534a142c1c37"],["portable_lattice/l06/missingness.py",6459,"ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7"],["portable_lattice/l01/schema_drift.py",6188,"ca63076b3b09a6a0e0fe85d10c600b98fdab8ab2a2e96d3d9003de3be02bd4a9"],["portable_lattice/l12/panel-reporting-regression/panel_regression.py",10956,"6f629d02ac04932add7e34dae451b695c5bedbf7ec73626dbbfe6e2921fdc67f"],["portable_lattice/l12/stratified-panel-coverage-contract/coverage_contract.py",10322,"9a44871ad3fb187998b22fd2058db1fe1be9f3105a44c03f711f74d1daefa34c"],["portable_lattice/l12/balanced/balanced_panel.py",10419,"c88a71e57ecc8321f39381252f5ae81e34e49307958199a4abebdf4562cee2b1"],["portable_lattice/l12/attrition.py",4857,"036540b91bf501e853363fd10a128d40b427af7064208d80e003a787409b4427"]]
T='portable_lattice/l06/panel-observed-delivery-quality/delivery_quality.py'
P='portable_lattice/l12/shared-horizon-reporting-contract/horizon_contract.py'
P_LIMIT=2*1048576+4096;T_LIMIT=2*(2*1048576+4096)+16384;LIMIT=P_LIMIT+T_LIMIT+8192
HIST=('all_observed','complete_known_not_all_observed','unknown_in_history')
DELIVERY=('observed_delivered_conforming','observed_delivered_nonconforming','observed_unreceived','selected_known_eligible_missing','selected_explicit_ineligible','selected_unreported_unknown')
class PinError(ValueError):pass
def need(v):
 if not v:raise ValueError('INVALID_SHARED_HORIZON_DELIVERY')
def exact(v,k):need(type(v)is dict and set(v)==set(k))
def cj(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d);d[k]=v
 return d
def integer(s):need(len(s)<=17 and s!='-0');return int(s)
def real(s):need(len(s)<=512);v=float(s);need(math.isfinite(v));return v
def no(_):raise ValueError('NONFINITE')
def parse(b):return json.loads(b.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=real,parse_constant=no)
def pin(x):need(type(x)is str and re.fullmatch('[0-9a-f]{64}',x) is not None)
def checked():
 held=[]
 for rel,n,h in PINS:
  p=ROOT/rel
  try:
   if any(z.is_symlink() for z in (p,*p.parents) if ROOT in (z,*z.parents)):raise PinError()
   with p.open('rb') as f:b=f.read(n+1)
  except OSError:raise PinError() from None
  if len(b)!=n or sha(b)!=h:raise PinError()
  held.append((rel,b))
 return held
def actual(root,path,s,limit,timeout,schema):
 exact(s,('request','stdout_sha256'));pin(s['stdout_sha256']);raw=cj(s['request']);need(len(raw)<=limit and path in (P,T))
 z=subprocess.run([sys.executable,'-I','-B',str(root/path)],input=raw,capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=timeout)
 need(z.returncode==0 and not z.stderr and len(z.stdout)<=262144 and sha(z.stdout)==s['stdout_sha256']);r=parse(z.stdout);need(cj(r)+b'\n'==z.stdout and r['schema']==schema and r['request_sha256']==sha(raw));return r
def hist(states):
 need(bool(states));return HIST[0] if all(x=='O' for x in states) else HIST[2] if 'U' in states else HIST[1]
def panel_state(z):return 'U' if z is None else 'O' if z['observed'] else 'M' if z['eligible'] else 'I'
def rate(k,n):
 if not n:return None
 f=Fraction(k,n);return dict(numerator=f.numerator,denominator=f.denominator)
def conform(row,columns):
 types={bool:'boolean',int:'integer',float:'real',str:'string'}
 return all(s['name'] in row and row[s['name']] is not None and types.get(type(row[s['name']])) in s['allowed_observed_types'] for s in columns)
def audit(v):
 exact(v,('horizons','delivery','horizon_side','delivery_side'))
 hs,ds=v['horizon_side'],v['delivery_side'];need(hs in ('left','right') and ds in ('before','after'))
 p,t=v['horizons']['request'],v['delivery']['request'];n=p[hs];panel=t['panel']['request'];quality=t['quality']['request']
 # Entire independently supplied original N envelope, including actual N stdout SHA, must be identical.
 need(cj(n)==cj(panel[ds]))
 roster=n['request']['roster'];L=p['left']['request']['selected_waves'];R=p['right']['request']['selected_waves'];union=[x for x in n['request']['waves'] if x in L or x in R]
 need(len(roster)<=256 and 1<=len(union)<=16)
 widx=t['selected_wave_ordinal'];need(type(widx)is int and 1<=widx<=len(n['request']['selected_waves']))
 wave=n['request']['selected_waves'][widx-1];need(wave in union)
 held=checked()
 with tempfile.TemporaryDirectory(prefix='l12-horizon-delivery-') as d:
  root=Path(d)
  for rel,b in held:
   z=root/rel;z.parent.mkdir(parents=True,exist_ok=True);z.write_bytes(b)
  pr=actual(root,P,v['horizons'],P_LIMIT,600,'pocket.lattice.l12.shared_horizon_reporting_contract.v1')
  tr=actual(root,T,v['delivery'],T_LIMIT,1200,'pocket.lattice.l06.panel_observed_delivery_quality.v1')
  for rel,b in held:need((root/rel).read_bytes()==b)
 need(pr['left_stdout_sha256']==p['left']['stdout_sha256'] and pr['right_stdout_sha256']==p['right']['stdout_sha256'] and pr['union_wave_count']==len(union))
 need(all(pr[k] is False for k in ('identity_inferred','eligibility_inferred','dropout_inferred','raw_labels_emitted','selection_performed','authorization_granted')))
 need(tr['quality_stdout_sha256']==t['quality']['stdout_sha256'] and tr['panel_stdout_sha256']==t['panel']['stdout_sha256'] and tr['selected_wave_ordinal']==widx)
 need(all(tr[k] is False for k in ('inferred_record_identity','inferred_unreceived_quality','population_inference_performed','raw_names_or_values_emitted','authorization_granted','selection_performed')))
 records=n['request']['records'];rd={(z['id'],z['wave']):panel_state(z) for z in records};need(len(rd)==len(records) and len(rd)<=4096)
 flat=quality[ds]['request'];rows=flat['rows'];links=t[ds+'_links'];need(len(rows)==len(links)<=256)
 strata=n['request']['strata'];mapping={};flat_group={};panel_group={}
 for k,m in enumerate(t['pair_map']):
  qi,pi=m['quality_pair_ordinal']-1,m['panel_pair_ordinal']-1
  ps=panel['stratum_pairs'][pi][ds+'_stratum_ordinal']-1;qs=quality['stratum_pairs'][qi][ds+'_stratum_ordinal']-1
  need(0<=ps<len(strata) and ps not in mapping);mapping[ps]=(k,qs)
  for j in flat['strata'][qs]['row_ordinals']:need(j not in flat_group);flat_group[j]=ps
  for j in strata[ps]['roster_ordinals']:need(j not in panel_group);panel_group[j]=ps
 need(set(mapping)==set(range(len(strata))) and len(tr['pairs'])==len(pr['strata'])==len(strata) and set(flat_group)==set(range(len(rows))) and set(panel_group)==set(range(len(roster))))
 delivered={};flat_seen=set()
 for z in links:
  exact(z,('flat_row_ordinal','panel_roster_ordinal'));i,j=z['flat_row_ordinal'],z['panel_roster_ordinal'];need(type(i)is int and type(j)is int and i in flat_group and j in panel_group and flat_group[i]==panel_group[j] and i not in flat_seen and j not in delivered and rd.get((roster[j],wave),'U')=='O')
  flat_seen.add(i);delivered[j]=conform(rows[i],flat['columns'])
 need(flat_seen==set(range(len(rows))))
 out=[]
 for ps,stratum in enumerate(strata):
  k,qs=mapping[ps];a=pr['strata'][ps];b=tr['pairs'][k][ds];need(a['stratum_ordinal']==ps+1 and tr['pairs'][k]['pair_ordinal']==k+1)
  m={h:dict.fromkeys(DELIVERY,0) for h in HIST};ph={h:dict.fromkeys(HIST,0) for h in HIST}
  for j in stratum['roster_ordinals']:
   pid=roster[j];lookup=lambda w:rd.get((pid,w),'U')
   l,r,u=(hist([lookup(w) for w in ws]) for ws in (L,R,union));ph[l][r]+=1;state=lookup(wave)
   if state=='O':d=DELIVERY[0] if delivered.get(j) is True else DELIVERY[1] if delivered.get(j) is False else DELIVERY[2]
   else:
    need(j not in delivered);d={'M':DELIVERY[3],'I':DELIVERY[4],'U':DELIVERY[5]}[state]
   m[u][d]+=1
  total=sum(sum(z.values()) for z in m.values());hc={h:sum(m[h].values()) for h in HIST};dc={d:sum(m[h][d] for h in HIST) for d in DELIVERY}
  need(total==a['roster_count']==len(stratum['roster_ordinals']) and cj(ph)==cj(a['history_matrix']))
  need(hc[HIST[0]]==a['joint_all_observed_count'] and hc[HIST[0]]+hc[HIST[1]]==a['joint_known_count'])
  o=dc[DELIVERY[0]]+dc[DELIVERY[1]]+dc[DELIVERY[2]];e=o+dc[DELIVERY[3]];d=dc[DELIVERY[0]]+dc[DELIVERY[1]];cf=dc[DELIVERY[0]]
  need((e,o,d,cf)==(b['known_eligible'],b['observed'],b['delivered'],b['joint_conforming']) and dc[DELIVERY[2]]==b['unreceived_observed'] and dc[DELIVERY[1]]==b['delivered_nonconforming'])
  need(d==len(flat['strata'][qs]['row_ordinals']) and not any(m[HIST[0]][x] for x in DELIVERY[3:]))
  rates=[]
  for h in HIST:
   x=m[h];obs=sum(x[k] for k in DELIVERY[:3]);deliv=x[DELIVERY[0]]+x[DELIVERY[1]]
   rates.append(dict(history_class=h,roster_count=hc[h],selected_explicit_observed=obs,delivered=deliv,delivered_conforming=x[DELIVERY[0]],delivered_of_selected_observed=rate(deliv,obs),conforming_of_delivered=rate(x[DELIVERY[0]],deliv)))
  out.append(dict(stratum_ordinal=ps+1,history_delivery_matrix=m,history_counts=hc,delivery_counts=dc,descriptive_by_history=rates,original_horizon_disposition=a['disposition'],original_selected_delivery_state=b['delivery_state'],original_selected_quality_state=b['quality_state']))
 need(sum(sum(s['history_counts'].values()) for s in out)==len(roster) and sum(s['delivery_counts'][DELIVERY[0]]+s['delivery_counts'][DELIVERY[1]] for s in out)==len(rows))
 return dict(schema='pocket.lattice.l12.shared_horizon_delivery_evidence.v1',request_sha256=sha(cj(v)),horizons_stdout_sha256=v['horizons']['stdout_sha256'],delivery_stdout_sha256=v['delivery']['stdout_sha256'],nominated_panel_stdout_sha256=n['stdout_sha256'],horizon_side=hs,delivery_side=ds,selected_wave_ordinal=widx,union_wave_count=len(union),original_horizon_disposition=pr['overall_disposition'],original_selected_delivery_disposition=tr[ds+'_disposition'],strata=out,scope='Anonymous association of caller-linked supplied analytic delivery with exact common-horizon reported history on one nominated identical N envelope. Other supplied T side not pooled or compared. Unreceived quality unknown; descriptive conditional counts only.',identity_inferred=False,eligibility_inferred=False,dropout_inferred=False,population_inference_performed=False,unreceived_quality_inferred=False,raw_labels_emitted=False,authorization_granted=False,selection_performed=False)
def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(LIMIT+1);need(len(raw)<=LIMIT);v=parse(raw);need(len(cj(v))<=LIMIT);out=cj(audit(v))+b'\n';need(len(out)<=262144);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError,RecursionError,OSError,subprocess.SubprocessError):print('{"error":"INVALID_SHARED_HORIZON_DELIVERY"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
