"""Fixed declared-stratum weighted repeat panel reference over actual E5/I."""
import hashlib,json,os,re,subprocess,sys,tempfile
from fractions import Fraction
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
E='portable_lattice/l20/compositional-acceptance-v2/slice-e5/slice_e5.py'
I='portable_lattice/l06/paired-discordance/discordance.py'
PINS=(
('portable_lattice/l12/attrition.py',4857,'036540b91bf501e853363fd10a128d40b427af7064208d80e003a787409b4427'),
('portable_lattice/l12/roster-retention-bounds/retention_bounds.py',6774,'9301093878f1ea62cc729e48123c8d1823df8a9d6bccc7643c7f9795f9333e48'),
('portable_lattice/l12/coupled-retention/coupled_retention.py',8367,'303f31b0b159228785216342304d3e50057290c3e4052fa27305418d26ac79df'),
('portable_lattice/l12/cross-horizon-joint/cross_horizon.py',9990,'b369d3f7b513fb8916eaf11b30e801788838c9473a353dccf853f839b8db98cc'),
('portable_lattice/l12/common-eligible-denominators/common_eligible.py',9917,'3c3d2c1e8da8193a54ae66477c2f292a5cd97566e88021dd7fdb63fd7b92fed2'),
('portable_lattice/l12/common-eligible-discordance/discordance.py',10196,'6e98ad8780b2565f5cbd3efdf4325301f485a2011a9551f76b56bb3cacb66fd5'),
('portable_lattice/l06/paired-outcome-denominators/denominators.py',9840,'24214f5ad3ade0d9e2bb47b94821972c8a998bc5e1c07af6722f44a6812c2497'),
('portable_lattice/l06/observed-frontier/observed_frontier.py',8842,'dcbe2e69008415d6f51a960e7ff0dad069be6f469476d25d0ecb1aad717a68ce'),
('portable_lattice/l06/missingness.py',6459,'ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7'),
(I,8064,'82f7e2e076c336549fa837e6761a3c8484f06d538c9e813b9e1121985cbd1a6b'),
(E,11202,'a827cfc78a78ad87747d7e6de3324908ca50c19db5d270420e4be935a25cbbab'))
MAX=1536*1024+16384;LABELS=('left_outcome','right_outcome');CELLS=('tt','tf','ft','ff')
def need(x):
 if not x:raise ValueError()
def exact(x,k):need(type(x) is dict and set(x)==set(k))
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d);d[k]=v
 return d
def integer(s):need(s!='-0' and len(s)<=17);v=int(s);need(abs(v)<2**53);return v
def no(_):raise ValueError()
def parse(b):return json.loads(b.decode('utf8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=no,parse_constant=no)
def pins():
 out=[]
 for r,n,h in PINS:
  p=ROOT/r;need(not p.is_symlink())
  with p.open('rb') as f:b=f.read(n+1)
  need(len(b)==n and sha(b)==h);out.append((r,b))
 return out
def run(root,entry,q,pin,cap,schema):
 need(entry in (E,I) and type(pin) is str and re.fullmatch('[0-9a-f]{64}',pin) is not None)
 raw=canon(q);need(len(raw)<=cap)
 p=subprocess.run([sys.executable,'-I','-B',str(root/entry)],input=raw,capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=180)
 need(p.returncode==0 and not p.stderr and len(p.stdout)<=1024*1024 and sha(p.stdout)==pin)
 r=parse(p.stdout);need(canon(r)+b'\n'==p.stdout and r['schema']==schema and r['request_sha256']==sha(raw));return r
def rate(n,d):return str(Fraction(n,d)) if d else None
def paired(c):
 n=sum(c.values());d=c['tf']+c['ft'];return dict(cells={k:c[k] for k in CELLS},cell_rates={k:rate(c[k],n) for k in CELLS} if n else None,denominator=n,discordance_count=d,discordance_rate=rate(d,n),signed_difference=rate(c['ft']-c['tf'],n))
def label(x):need(type(x) is str and bool(x.strip()) and len(x.encode('utf8'))<=128 and all(ord(c)>=32 and ord(c)!=127 for c in x));return x
def partition(raw,ids):
 need(type(raw) is list and 1<=len(raw)<=4);seen=set();labels=set();weights={};groups=[]
 for x in raw:
  exact(x,('stratum_id','roster_ids','weight'));s=label(x['stratum_id']);w=x['weight'];need(s not in labels and type(w) is int and 0<=w<=1000000)
  members=x['roster_ids'];need(type(members) is list and len(members)<=64)
  for n in members:need(type(n) is str and n in ids and n not in seen);seen.add(n)
  labels.add(s);weights[s]=w;groups.append((s,sorted(members)))
 need(seen==ids and sum(weights.values())>0);return groups,weights
def audit(q):
 exact(q,('e5_request','e5_stdout_sha256','strata','weighted'));need(len(canon(q))<=MAX);e=q['e5_request']
 saved=pins()
 with tempfile.TemporaryDirectory(prefix='l06-declared-reference-') as t:
  root=Path(t)
  for r,b in saved:
   p=root/r;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  a=run(root,E,e,q['e5_stdout_sha256'],1024*1024+4096,'pocket.lattice.l20.known_panel_paired_discordance.v1')
  g=e['panel_request']['common_request'];c=g['joint_request'];panel=c['coupled_request']['panel'];ids=set(panel['baseline_roster']);need(len(ids)==len(panel['baseline_roster'])==a['baseline_roster_count']<=64)
  groups,w=partition(q['strata'],ids);total=sum(w.values())
  base=dict(schema='pocket.lattice.l06.declared_stratum_panel_reference.v1',request_sha256=sha(canon(q)),e5_stdout_sha256=q['e5_stdout_sha256'],stratum_count=len(groups),roster_count=len(ids),total_weight=total,positive_weight_stratum_count=sum(v>0 for v in w.values()),unknown_selected_cells=a['unknown_selected_cells'],original_conjunction_satisfied=a['original_conjunction_satisfied'],scope='Explicit fully reported synthetic repeat panel and caller-declared fixed strata/weights; pooled and weighted reference remain separate. No actual eligibility, inference, population, probability, selection or imputation.',individual_rows_disclosed=False,actual_eligibility_inferred=False,actual_observation_inferred=False,assignment_selected=False)
  if a['classification']=='withheld_unknown_selected_cells':
   need(a['actual_families']==['L12'] and a['unknown_selected_cells']>0 and q['weighted'] is None)
   return dict(base,classification='withheld_unknown_selected_cells',actual_families=['L12'],weighted_consumer_invoked=False,weighted_stdout_sha256=None,pooled=None,membership=None,weighted_reference=None)
  need(a['classification']=='matched_known_panel_paired_discordance' and a['actual_families']==['L12','L06'] and a['unknown_selected_cells']==0)
  waves=panel['selected_waves'];idx=g['target_indices'];targets=c['targets'];selected=[targets[k]['wave'] for k in idx];need(len(selected)==2 and all(targets[k]['mode']=='repeat' for k in idx))
  records={(v['id'],v['wave']):v for v in panel['records'] if v['wave'] in waves};need(len(records)==len(ids)*len(waves))
  projected=[];expected=[];pooled=Counter();allmembership=Counter();weighted=Counter();unavailable=[]
  for s,members in groups:
   rows=[];cells=Counter();membership=Counter();states=[Counter(),Counter()]
   for n in members:
    row={}
    for j,(name,wave) in enumerate(zip(LABELS,selected)):
     v=records[n,wave];need(type(v['eligible']) is bool and type(v['observed']) is bool and (v['eligible'] or not v['observed']))
     if v['eligible']:row[name]=v['observed'];states[j]['observed']+=1
     else:states[j]['absent']+=1
    has=[k in row for k in LABELS];membership['both' if all(has) else 'left_only' if has[0] else 'right_only' if has[1] else 'neither']+=1
    if all(has):cells[''.join('t' if row[k] else 'f' for k in LABELS)]+=1
    rows.append(row)
   m={k:membership[k] for k in ('both','left_only','right_only','neither')};need(sum(m.values())==len(members))
   p=paired(cells);need(p['denominator']==m['both']);pooled.update(cells);allmembership.update(m)
   expected.append(dict(stratum_id=s,weight=w[s],paired=p,membership=m,outcome_states=[dict(absent=x['absent'],null=0,observed=x['observed']) for x in states]))
   projected.append(dict(stratum_id=s,minimum_complete=0,rows=rows))
   if w[s]:
    if not p['denominator']:unavailable.append(s)
    else:
     for k in CELLS:weighted[k]+=Fraction(w[s]*cells[k],total*p['denominator'])
  want=dict(required_columns=[],candidates=[dict(column=k,cost=0) for k in LABELS],strata=projected)
  z=q['weighted'];exact(z,('request','stdout_sha256'));dr=z['request'];exact(dr,('denominator_request','denominator_stdout_sha256','weights'))
  den=dr['denominator_request'];exact(den,('frontier_request','frontier_stdout_sha256','analyses'))
  analyses=[dict(analysis_id=x,outcome_column=x+'_outcome',optional_columns=[x+'_outcome']) for x in ('left','right')]
  need(canon(den['frontier_request'])==canon(want) and canon(den['analyses'])==canon(analyses) and canon(dr['weights'])==canon([dict(stratum_id=s,weight=w[s]) for s,_ in groups]))
  report=run(root,I,dr,z['stdout_sha256'],524288,'pocket.lattice.l06.paired_discordance.v1')
  need(report['denominator_stdout_sha256']==dr['denominator_stdout_sha256'] and report['frontier_stdout_sha256']==den['frontier_stdout_sha256'] and report['analysis_ids']==['left','right'] and report['strata']==sorted(expected,key=lambda x:x['stratum_id']))
  p=paired(pooled);need(report['pooled']==p and dict(allmembership)==a['membership'])
  ep=a['paired'];need(ep['cells']==dict(oo=pooled['tt'],om=pooled['tf'],mo=pooled['ft'],mm=pooled['ff']) and all(ep[k]==p[k] for k in ('denominator','discordance_count','discordance_rate','signed_difference')))
  if unavailable:rates=dc=sd=None
  else:
   need(sum(weighted.values())==1);rates={k:str(weighted[k]) for k in CELLS};dc=str(weighted['tf']+weighted['ft']);sd=str(weighted['ft']-weighted['tf'])
  need(report['reference']==dict(total_weight=total,unavailable_positive_weight_strata=sorted(unavailable),cell_rates=rates,discordance_rate=dc,signed_difference=sd))
  return dict(base,classification='matched_known_declared_strata',actual_families=['L12','L06'],weighted_consumer_invoked=True,weighted_stdout_sha256=z['stdout_sha256'],pooled=p,membership=dict(allmembership),weighted_reference=dict(available=not unavailable,total_weight=total,unavailable_positive_weight_strata_count=len(unavailable),cell_rates=rates,discordance_rate=dc,signed_difference=sd))
def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX+1);need(len(raw)<=MAX)
  out=canon(audit(parse(raw)))+b'\n';need(len(out)<=16384);sys.stdout.buffer.write(out);return 0
 except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.SubprocessError,ZeroDivisionError):
  print('{"error":"INVALID_DECLARED_STRATUM_PANEL_REFERENCE"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
