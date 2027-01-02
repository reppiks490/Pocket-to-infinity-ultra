"""Explicit synthetic survey-to-analytic-row bijection and field availability."""
import hashlib,json,math,os,re,subprocess,sys,tempfile
from collections import Counter
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
S='portable_lattice/l10/survey_flow.py';M='portable_lattice/l06/missingness.py'
PINS=((S,6051,'de6f35043d1be235e4e1d0e700ddac82a908e9851766ac534fb3b5b28291db5d'),(M,6459,'ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7'))
ELIG=('eligible','ineligible','unknown');STATUS=('none','partial','complete','excluded');STATES=('MISSING','NULL','OBSERVED')
LIMIT=2*1024*1024+4096
class PinError(ValueError):pass
def need(v):
 if not v:raise ValueError('INVALID_RESPONSE_AVAILABILITY')
def exact(v,k):need(type(v) is dict and set(v)==set(k))
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d);d[k]=v
 return d
def integer(s):need(len(s)<=17);v=int(s);need(abs(v)<2**53);return v
def real(s):need(len(s)<=620);v=float(s);need(math.isfinite(v));return v
def no(_):raise ValueError('INVALID_RESPONSE_AVAILABILITY')
def parse(b):return json.loads(b.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=real,parse_constant=no)
def pins():
 saved=[]
 for rel,n,h in PINS:
  try:
   p=ROOT/rel
   if p.is_symlink():raise PinError()
   with p.open('rb') as f:b=f.read(n+1)
  except OSError:raise PinError() from None
  if len(b)!=n or sha(b)!=h:raise PinError()
  saved.append((rel,b))
 return saved
def call(root,path,q,pin=None):
 p=subprocess.run([sys.executable,'-I','-B',str(root/path)],input=canon(q),capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=30)
 need(p.returncode==0 and not p.stderr and len(p.stdout)<=1024*1024)
 if pin is not None:need(type(pin) is str and re.fullmatch('[0-9a-f]{64}',pin) is not None and sha(p.stdout)==pin)
 r=parse(p.stdout);return r
def frac(n,d):return dict(numerator=n,denominator=d,ratio=str(Fraction(n,d)) if d else None)
def flow(records):
 groups={};allstatus=Counter(x['response_status'] for x in records);reasons=Counter(x['exclusion_reason'] for x in records if x['response_status']=='excluded')
 for e in ELIG:
  rs=[x for x in records if x['eligibility']==e];iv=[x for x in rs if x['invited']];s=Counter(x['response_status'] for x in rs);t=Counter(x['response_status'] for x in iv)
  groups[e]=dict(records=len(rs),invited=len(iv),not_invited=len(rs)-len(iv),response_status_counts={k:s[k] for k in STATUS},invited_status_counts={k:t[k] for k in STATUS},exclusion_reason_counts=dict(Counter(x['exclusion_reason'] for x in rs if x['response_status']=='excluded')))
 e=groups['eligible'];n=e['records'];i=e['invited'];a=e['invited_status_counts'];c=a['complete'];v=c+a['partial'];x=a['excluded'];inv=sum(r['invited'] for r in records)
 return dict(schema='pocket.lattice.l10.survey_flow.v1',observation_only=True,total_records=len(records),total_invited=inv,total_not_invited=len(records)-inv,eligibility_counts={k:g['records'] for k,g in groups.items()},response_status_counts={k:allstatus[k] for k in STATUS},by_eligibility=groups,exclusion_reason_counts=dict(reasons),fractions=dict(eligible_invited=frac(i,n),eligible_complete=frac(c,n),invited_eligible_complete=frac(c,i),eligible_nonexcluded_recorded_response=frac(v,n),invited_eligible_nonexcluded_recorded_response=frac(v,i),invited_eligible_excluded=frac(x,i)))
def state(row,c):return 'MISSING' if c not in row else 'NULL' if row[c] is None else 'OBSERVED'
def missing(rows,cols):
 patterns=Counter(tuple(state(r,c) for c in cols) for r in rows);n=len(rows);assert sum(patterns.values())==n
 totals=[];pairs=[]
 for k,c in enumerate(cols):
  a,b,d=[sum(1 for r in rows if state(r,c)==s) for s in STATES];totals.append(dict(column=c,denominator=n,absent=a,null=b,observed=d,unobserved=a+b))
  for right in cols[k+1:]:
   mx={s:{t:sum(1 for r in rows if state(r,c)==s and state(r,right)==t) for t in STATES} for s in STATES}
   b=dict(absent_absent=mx['MISSING']['MISSING'],absent_null=mx['MISSING']['NULL'],null_absent=mx['NULL']['MISSING'],null_null=mx['NULL']['NULL']);joint=sum(b.values());both=mx['OBSERVED']['OBSERVED'];one=n-joint-both
   pairs.append(dict(left=c,right=right,denominator=n,joint_missing=joint,joint_missing_breakdown=b,either_missing=joint+one,exactly_one_missing=one,both_observed=both,states=mx))
 return dict(schema='pocket.lattice.l06.missingness_cooccurrence.v1',observation_only=True,columns=cols,row_count=n,column_counts=totals,patterns=[dict(states=list(k),count=v) for k,v in sorted(patterns.items())],pairs=pairs),patterns
def classify(rows,cols):
 count=dict(all_observed=0,absent_only=0,null_only=0,absent_and_null=0)
 for r in rows:
  a=any(c not in r for c in cols);b=any(c in r and r[c] is None for c in cols);k='absent_and_null' if a and b else 'absent_only' if a else 'null_only' if b else 'all_observed';count[k]+=1
 return count
def audit(q):
 exact(q,('survey','analysis','ordinal_pairs'));need(len(canon(q))<=LIMIT)
 for b in (q['survey'],q['analysis']):
  exact(b,('request','stdout_sha256'));need(type(b['stdout_sha256']) is str and re.fullmatch('[0-9a-f]{64}',b['stdout_sha256']) is not None)
 s=q['survey']['request'];m=q['analysis']['request'];exact(s,('records',));exact(m,('rows','columns'));rs=s['records'];rows=m['rows'];cols=m['columns']
 need(type(rs) is list and type(rows) is list and len(rs)==len(rows)<=256 and type(cols) is list and 1<=len(cols)<=8)
 pairs=q['ordinal_pairs'];need(type(pairs) is list and len(pairs)==len(rs));relation={}
 for p in pairs:
  exact(p,('survey','analysis'));i,j=p['survey'],p['analysis'];need(type(i) is int and type(j) is int and 0<=i<len(rs) and 0<=j<len(rows) and i not in relation);relation[i]=j
 need(set(relation)==set(relation.values())==set(range(len(rs))))
 saved=pins()
 with tempfile.TemporaryDirectory(prefix='l10-response-availability-') as t:
  root=Path(t)
  for rel,raw in saved:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
  sf=call(root,S,s,q['survey']['stdout_sha256']);mf=call(root,M,m,q['analysis']['stdout_sha256'])
  want,patterns=missing(rows,cols);need(canon(sf)==canon(flow(rs)) and canon(mf)==canon(want))
  strata=[];joint_patterns=Counter();group_counts=Counter()
  for e in ELIG:
   for invited,status in [(False,'none'),*((True,k) for k in STATUS)]:
    subset=[rows[relation[i]] for i,r in enumerate(rs) if (r['eligibility'],r['invited'],r['response_status'])==(e,invited,status)]
    act=call(root,M,dict(rows=subset,columns=cols));w,p=missing(subset,cols);need(canon(act)==canon(w));joint_patterns.update(p)
    av=classify(subset,cols);need(sum(av.values())==len(subset));group_counts[e,invited,status]=len(subset)
    strata.append(dict(eligibility=e,invited=invited,response_status=status,row_count=len(subset),row_availability=av))
  need(joint_patterns==patterns and sum(group_counts.values())==len(rs))
  for e in ELIG:
   g=sf['by_eligibility'][e];need(sum(group_counts[e,iv,st] for iv,st in [(False,'none'),*((True,k) for k in STATUS)])==g['records'])
   need(group_counts[e,False,'none']==g['not_invited'] and all(group_counts[e,True,k]==g['invited_status_counts'][k] for k in STATUS))
 filters={'eligible_all':lambda x:True,'eligible_invited':lambda x:x['invited'],'eligible_complete':lambda x:x['response_status']=='complete','eligible_nonexcluded_recorded_response':lambda x:x['response_status'] in ('partial','complete')}
 out={}
 for name,f in filters.items():
  ss=[x for x in strata if x['eligibility']=='eligible' and f(x)];n=sum(x['row_count'] for x in ss);k=sum(x['row_availability']['all_observed'] for x in ss)
  out[name]=dict(denominator=n,fields_observed=k,fields_unobserved=n-k,ratio=str(Fraction(k,n)) if n else None)
 need(out['eligible_all']['denominator']==sf['eligibility_counts']['eligible'] and out['eligible_invited']['denominator']==sf['by_eligibility']['eligible']['invited'])
 need(out['eligible_complete']['denominator']==sf['fractions']['eligible_complete']['numerator'] and out['eligible_nonexcluded_recorded_response']['denominator']==sf['fractions']['eligible_nonexcluded_recorded_response']['numerator'])
 return dict(schema='pocket.lattice.l10.response_field_availability.v1',scope='Exact descriptive supplied synthetic record/field availability counts, not survey representativeness or eligibility inference.',input_sha256=sha(canon(q)),survey_stdout_sha256=q['survey']['stdout_sha256'],analysis_stdout_sha256=q['analysis']['stdout_sha256'],row_count=len(rs),selected_column_count=len(cols),strata=strata,denominators=out,whole_survey_verified=True,whole_missingness_verified=True,stratified_missingness_verified=True,explicit_bijection_verified=True,raw_ids_disclosed=False,field_names_disclosed=False,exclusion_reasons_disclosed=False,identity_inferred=False,population_inference_verified=False,actual_eligibility_inferred=False,selection_performed=False)
def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(LIMIT+1);need(len(raw)<=LIMIT)
  b=canon(audit(parse(raw)))+b'\n';need(len(b)<=65536);sys.stdout.buffer.write(b);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.SubprocessError):print('{"error":"INVALID_RESPONSE_AVAILABILITY"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
