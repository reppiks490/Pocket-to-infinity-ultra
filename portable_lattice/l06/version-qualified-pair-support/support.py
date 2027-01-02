"""Fixed actual L08-E and four L06-I paired support projections."""
import hashlib,json,os,re,subprocess,sys,tempfile,time
from collections import Counter
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
E='portable_lattice/l08/row-bound-count-map-drift/row_bound_drift.py'
I='portable_lattice/l06/paired-discordance/discordance.py'
PINS=(('portable_lattice/l08/row-bound-count-map-drift/row_bound_drift.py', 8199, '4753b7e043c917f01945e996d37fb013bdb78ad9472a84816f28de7c60470a89'), ('portable_lattice/l08/count-map-drift/count_map_drift.py', 9483, '2fdb37313e747a50340e81163aab38c8aaef6dcba23960423b216c9aff40cde4'), ('portable_lattice/l08/version-mass/version_mass.py', 7739, 'c04c887231aa8a8b64ec11b576ef840269bb01d950f06f51ebf29d083ab37a72'), ('portable_lattice/l08/crosswalk.py', 6323, 'c59e0b6c08d0a091e56973577ba83f6c73815799a64ab385aa1d91d557259bee'), ('portable_lattice/l06/paired-discordance/discordance.py', 8064, '82f7e2e076c336549fa837e6761a3c8484f06d538c9e813b9e1121985cbd1a6b'), ('portable_lattice/l06/paired-outcome-denominators/denominators.py', 9840, '24214f5ad3ade0d9e2bb47b94821972c8a998bc5e1c07af6722f44a6812c2497'), ('portable_lattice/l06/observed-frontier/observed_frontier.py', 8842, 'dcbe2e69008415d6f51a960e7ff0dad069be6f469476d25d0ecb1aad717a68ce'), ('portable_lattice/l06/missingness.py', 6459, 'ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7'))
MAX=4*1024*1024;MAX_I=524288;MAX_OUTPUT=65536;MAX_RUNTIME_SECONDS=180
CELLS=('tt','tf','ft','ff');NAMES=('left_outcome','right_outcome')
class PinError(ValueError):pass
def need(x):
 if not x:raise ValueError()
def exact(x,k):need(type(x) is dict and set(x)==set(k))
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def equal(a,b):need(canon(a)==canon(b))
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
def run(root,entry,q,digest,deadline):
 need(entry in (E,I));r=canon(q);need(len(r)<=(MAX if entry==E else MAX_I));pin(digest)
 remaining=deadline-time.monotonic();need(remaining>0)
 p=subprocess.run([sys.executable,'-I','-B',str(root/entry)],input=r,capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=min(120,remaining))
 need(time.monotonic()<=deadline and p.returncode==0 and not p.stderr and len(p.stdout)<=1024*1024 and sha(p.stdout)==digest)
 v=parse(p.stdout);need(canon(v)+b'\n'==p.stdout);return v
def text(x,n=512):need(type(x) is str and len(x.encode('utf8','strict'))<=n);return x
def label(x):need(bool(text(x,128).strip()) and all(ord(c)>=32 and ord(c)!=127 for c in x));return x
def typed(v):
 if type(v) is bool:return ('boolean',v)
 if type(v) is int:need(abs(v)<2**53);return ('integer',v)
 if type(v) is str:return ('string',text(v))
 raise ValueError()
def vocab(v,n):
 need(type(v) is list and 1<=len(v)<=n);out=list(map(typed,v));need(len(set(out))==len(out));return out
def validate_rows(rows,category,fields,src):
 need(type(rows) is list and len(rows)<=256);status=dict(rows=len(rows),counted=0,absent=0,null=0,outside_vocab=0)
 for r in rows:
  need(type(r) is dict and set(r)<={category,*fields})
  for name in fields:
   if name in r:need(r[name] is None or type(r[name]) is bool)
  if category not in r:status['absent']+=1
  elif r[category] is None:status['null']+=1
  elif typed(r[category]) not in src:status['outside_vocab']+=1
  else:status['counted']+=1
 need(sum(status[k] for k in ('counted','absent','null','outside_vocab'))==len(rows));return status
def domain(e,src):
 d=e['drift_request'];exact(d,('earlier','later'));a=d['earlier']['request'];b=d['later']['request'];keys=('source_vocab','target_vocab','before_version','after_version','cardinality','edges','counts')
 exact(a,keys);exact(b,keys);equal({k:a[k] for k in keys if k!='counts'},{k:b[k] for k in keys if k!='counts'});equal(a['source_vocab'],e['source_vocab'])
 dst=vocab(a['target_vocab'],4);lookup={y:i for i,y in enumerate(dst)};old,new=label(a['before_version']),label(a['after_version']);need(old!=new and a['cardinality'] in ('one_to_one','many_to_one'))
 need(type(a['edges']) is list and len(a['edges'])==2*len(src));maps=[{},{}]
 for z in a['edges']:
  exact(z,('source','target','version'));x,y=typed(z['source']),typed(z['target']);need(x in src and y in lookup and z['version'] in (old,new));m=maps[int(z['version']==new)];need(x not in m);m[x]=lookup[y]
 for m in maps:
  need(set(m)==set(src) and set(m.values())==set(range(len(dst))))
  if a['cardinality']=='one_to_one':need(len(src)==len(dst))
 return len(dst),maps
def rate(a,b):return str(Fraction(a,b)) if b else None
def paired(c):
 n=sum(c.values());d=c['tf']+c['ft'];return dict(cells={k:c[k] for k in CELLS},denominator=n,cell_rates={k:rate(c[k],n) for k in CELLS} if n else None,discordance_count=d,discordance_rate=rate(d,n),signed_difference=rate(c['ft']-c['tf'],n))
def projection(rows,category,fields,m,nd):
 groups=[[] for _ in range(nd)]
 for r in rows:
  j=m[typed(r[category])];groups[j].append({name:r[field] for name,field in zip(NAMES,fields) if field in r})
 projected=[];expected=[];targets=[];pool=Counter();members=Counter();states=[Counter(),Counter()]
 for j,g in enumerate(groups):
  s=f'target-{j:02}';projected.append(dict(stratum_id=s,minimum_complete=0,rows=g))
  c=Counter();mem=Counter();st=[Counter(),Counter()]
  for r in g:
   has=[]
   for k,name in enumerate(NAMES):
    state='absent' if name not in r else 'null' if r[name] is None else 'observed'
    st[k][state]+=1;has.append(state=='observed')
   mem['both' if all(has) else 'left_only' if has[0] else 'right_only' if has[1] else 'neither']+=1
   if all(has):c[''.join('t' if r[name] else 'f' for name in NAMES)]+=1
  md={k:mem[k] for k in ('both','left_only','right_only','neither')};sd=[{k:x[k] for k in ('absent','null','observed')} for x in st];pc=paired(c);need(sum(md.values())==len(g) and pc['denominator']==md['both'])
  pool.update(c);members.update(md)
  for k in (0,1):states[k].update(sd[k])
  expected.append(dict(stratum_id=s,weight=1,membership=md,outcome_states=sd,paired=pc));targets.append(dict(target_ordinal=j,row_count=len(g),membership=md,outcome_states=sd,paired=pc))
 want=dict(required_columns=[],candidates=[dict(column=k,cost=0) for k in NAMES],strata=projected)
 summary=dict(targets=targets,pooled=paired(pool),pooled_membership={k:members[k] for k in ('both','left_only','right_only','neither')},pooled_outcome_states=[{k:x[k] for k in ('absent','null','observed')} for x in states])
 need(sum(t['row_count'] for t in targets)==len(rows) and sum(summary['pooled_membership'].values())==len(rows))
 return want,expected,summary
def prepare(w,want,nd):
 exact(w,('request','stdout_sha256'));pin(w['stdout_sha256']);q=w['request'];exact(q,('denominator_request','denominator_stdout_sha256','weights'));pin(q['denominator_stdout_sha256'])
 d=q['denominator_request'];exact(d,('frontier_request','frontier_stdout_sha256','analyses'));pin(d['frontier_stdout_sha256']);equal(d['frontier_request'],want)
 equal(d['analyses'],[dict(analysis_id=x,outcome_column=x+'_outcome',optional_columns=[x+'_outcome']) for x in ('left','right')]);equal(q['weights'],[dict(stratum_id=f'target-{k:02}',weight=1) for k in range(nd)]);need(len(canon(q))<=MAX_I);return q
def audit(q):
 deadline=time.monotonic()+MAX_RUNTIME_SECONDS;exact(q,('row_bound_request','row_bound_stdout_sha256','left_field','right_field','projections'));need(len(canon(q))<=MAX)
 saved=preflight();e=q['row_bound_request'];exact(e,('source_vocab','category_field','earlier_rows','later_rows','drift_request','drift_stdout_sha256'));src=vocab(e['source_vocab'],16);category=label(e['category_field']);fields=(label(q['left_field']),label(q['right_field']));need(len({category,*fields})==3)
 snapshots=(e['earlier_rows'],e['later_rows']);status=[validate_rows(r,category,fields,src) for r in snapshots]
 with tempfile.TemporaryDirectory(prefix='l06-version-pair-') as td:
  root=Path(td)
  for rel,b in saved:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  h=pin(q['row_bound_stdout_sha256']);a=run(root,E,e,h,deadline)
  need(a['schema']=='pocket.lattice.l08.row_bound_drift.v1' and a['input_sha256']==sha(canon(e)) and a['earlier_rows_sha256']==sha(canon(snapshots[0])) and a['later_rows_sha256']==sha(canon(snapshots[1])) and type(a['source_count']) is int and a['source_count']==len(src))
  equal(a['earlier'],status[0]);equal(a['later'],status[1]);complete=all(x['rows']==x['counted'] for x in status)
  base=dict(schema='pocket.lattice.l06.version_qualified_pair_support.v1',request_sha256=sha(canon(q)),row_bound_stdout_sha256=h,earlier_category_status=status[0],later_category_status=status[1],weighted_reference_aggregated=False,scope='Exact supplied synthetic typed category mapping versions and observed paired Boolean support under four fixed mathematical projections. Alternative map projections are not observed intermediates or causal effects. No inferred identity, remap, population, selection or rate averaging.')
  if not complete:
   need(a['drift_invoked'] is False and a['drift_verified'] is False and a['targets'] is None and q['projections'] is None)
   return dict(base,all_projections_verified=False,classification='withheld_incomplete_category',projections=None,pooled_invariant_across_maps=None)
  need(a['drift_invoked'] is True and a['drift_verified'] is True and a['drift_stdout_sha256']==e['drift_stdout_sha256'])
  nd,maps=domain(e,src);need(type(a['targets']) is list and len(a['targets'])==nd);projs=q['projections'];need(type(projs) is list and len(projs)==4)
  plans=[projection(rows,category,fields,m,nd) for rows in snapshots for m in maps]
  names=('earlier_counts_earlier_map','earlier_counts_later_map','later_counts_earlier_map','later_counts_later_map')
  # Check every category-mass and all four literal projection requests before I calls.
  for k,(want,expected,summary) in enumerate(plans):
   for j,t in enumerate(summary['targets']):
    equal(a['targets'][j]['target_ordinal'],j);equal(a['targets'][j][names[k]],t['row_count'])
  requests=[prepare(w,plan[0],nd) for w,plan in zip(projs,plans)]
  out=[]
  for k,(w,iq,plan) in enumerate(zip(projs,requests,plans)):
   v=run(root,I,iq,w['stdout_sha256'],deadline);need(v['schema']=='pocket.lattice.l06.paired_discordance.v1' and v['request_sha256']==sha(canon(iq)) and v['denominator_stdout_sha256']==iq['denominator_stdout_sha256'] and v['frontier_stdout_sha256']==iq['denominator_request']['frontier_stdout_sha256'])
   need(all(v[x] is False for x in ('population_inference_verified','imputation_performed','actual_selection_performed','individual_rows_disclosed')));equal(v['analysis_ids'],['left','right'])
   _,expected,summary=plan;equal(v['strata'],expected);equal(v['pooled'],summary['pooled'])
   out.append(dict(snapshot_ordinal=k//2,map_version_ordinal=k%2,actual_i_stdout_sha256=w['stdout_sha256'],**summary))
  for k in (0,2):
   for key in ('pooled','pooled_membership','pooled_outcome_states'):equal(out[k][key],out[k+1][key])
 need(time.monotonic()<=deadline)
 return dict(base,all_projections_verified=True,classification='verified_complete_category_pair_support',projections=out,pooled_invariant_across_maps=[True,True])
def main():
 try:
  need(not sys.argv[1:]);b=sys.stdin.buffer.read(MAX+1);need(len(b)<=MAX)
  out=canon(audit(parse(b)))+b'\n';need(len(out)<=MAX_OUTPUT);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.SubprocessError,ZeroDivisionError):print('{"error":"INVALID_VERSION_PAIR_SUPPORT"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
