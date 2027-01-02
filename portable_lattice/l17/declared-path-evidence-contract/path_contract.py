"""Fixed synthetic all-path declared evidence coverage contract."""
import collections,hashlib,heapq,json,math,re,sys
from pathlib import Path
from fractions import Fraction
from types import ModuleType
ROOT=Path(__file__).resolve().parents[3]
PINS=(('portable_lattice/l17/relationship-path-integrity/relationship_path_integrity.py', 10073, 'dc23247642c53e2cd1565cf4dd1751e11ddaa86c0f28acb4bda10b128a535721'), ('portable_lattice/l17/provenance_dag.py', 8332, 'ae966054e98e7fceaee2b89630af0ea2c84164eec0397fdefc7c7ad7778289a6'), ('portable_lattice/l07/foreign_key_audit.py', 5004, '38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17'))
MAX_INPUT=1024*1024
MASKS=('all_checked_pass','failure_only','unreviewed_only','failure_and_unreviewed')
STATES={'checked_pass':0,'checked_fail':1,'unreviewed':2}
class PinError(ValueError):pass
def require(v):
    if not v:raise ValueError('INVALID_DECLARED_PATH_CONTRACT')
def exact(v,keys):require(type(v) is dict and set(v)==set(keys))
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def digest(v):return hashlib.sha256(canon(v)).hexdigest()
def pairs(p):
    d={}
    for k,v in p:require(k not in d);d[k]=v
    return d
def integer(s):require(len(s)<=17 and s!='-0');return int(s)
def real(s):require(len(s)<=512);v=float(s);require(math.isfinite(v));return v
def bad(_):raise ValueError('INVALID_DECLARED_PATH_CONTRACT')
def load():
    checked=[]
    for rel,n,h in PINS:
        p=ROOT/rel
        if p.is_symlink():raise PinError()
        try:
            with p.open('rb') as f:b=f.read(n+1)
        except OSError:raise PinError() from None
        if len(b)!=n or hashlib.sha256(b).hexdigest()!=h:raise PinError()
        checked.append((p,b))
    p,b=checked[0];m=ModuleType('_exact_g');m.__file__=str(p);exec(compile(b,str(p),'exec',dont_inherit=True),m.__dict__);return m
def fraction(v,positive=False):
    exact(v,('numerator','denominator'));a,b=v['numerator'],v['denominator']
    require(type(a) is int and type(b) is int and 0<=a<=b<=10**9 and b>0 and (not positive or a>0));return a,b
def ratio(n,d):
    if not d:return None
    x=Fraction(n,d);return dict(numerator=str(x.numerator),denominator=str(x.denominator))
def clause(lo,hi,n,minimum):
    require(0<=lo<=hi<=n);a,b=minimum
    state='withheld' if not n else 'met' if lo*b>=n*a else 'not_met' if hi*b<n*a else 'withheld'
    return dict(known_count=str(lo),evidence_ceiling_count=str(hi),known_fraction=ratio(lo,n),evidence_ceiling_fraction=ratio(hi,n),disposition=state)
def audit(v):
    exact(v,('graph_request','graph_receipt_sha256','nominations','min_all_checked_pass_fraction','min_any_nominated_checked_pass_fraction'));require(len(canon(v))<=MAX_INPUT)
    q=v['graph_request'];require(len(canon(q))<=524288)
    require(type(v['graph_receipt_sha256']) is str and re.fullmatch('[0-9a-f]{64}',v['graph_receipt_sha256']) is not None)
    all_min=fraction(v['min_all_checked_pass_fraction']);any_min=fraction(v['min_any_nominated_checked_pass_fraction'])
    ns=v['nominations'];require(type(ns) is list and 1<=len(ns)<=4)
    nominations=[];limits=[]
    for z in ns:
        exact(z,('parent_dataset_id','step_id','child_dataset_id','min_traversal_fraction'));t=tuple(z[k] for k in ('parent_dataset_id','step_id','child_dataset_id'))
        require(all(type(x) is str for x in t) and t not in nominations);nominations.append(t);limits.append(fraction(z['min_traversal_fraction'],positive=True))
    G=load();g=G.audit(q)
    require(g['schema']=='pocket.lattice.l17.relationship_path_integrity.v1' and digest(g)==v['graph_receipt_sha256'] and g['input_sha256']==digest(q))
    graph=q['graph'];ids={x['dataset_id'] for x in graph['datasets']};steps=graph['steps'];source,target=q['source_dataset_id'],q['target_dataset_id']
    require(2<=len(ids)<=32 and len(steps)<=32 and source in ids and target in ids and source!=target)
    transitions={(p,z['step_id'],c) for z in steps for p in z['inputs'] for c in z['outputs']}
    require(len(transitions)<=128 and len(transitions)==g['transition_count'] and all(t in transitions for t in nominations))
    statuses={(z['parent_dataset_id'],z['step_id'],z['child_dataset_id']):z['path_status'] for z in g['transition_statuses']}
    require(set(statuses)==transitions and len(statuses)==len(g['transition_statuses']) and all(s in STATES for s in statuses.values()))
    adj={x:[] for x in ids};incoming=dict.fromkeys(ids,0)
    for t in sorted(transitions):adj[t[0]].append(t);incoming[t[2]]+=1
    queue=[n for n in ids if not incoming[n]];heapq.heapify(queue);order=[]
    while queue:
        x=heapq.heappop(queue);order.append(x)
        for t in adj[x]:
            incoming[t[2]]-=1
            if not incoming[t[2]]:heapq.heappush(queue,t[2])
    require(len(order)==len(ids))
    # Count exact compressed typed step transitions, including distinct
    # parallel step identities; stop traversal at declared target.
    prefix=collections.Counter({source:1});suffix=collections.Counter({target:1})
    for x in order:
        if x!=target:
            for t in adj[x]:prefix[t[2]]+=prefix[x]
    for x in reversed(order):
        if x!=target:
            suffix[x]=sum(suffix[t[2]] for t in adj[x])
    total=prefix[target];require(total==suffix[source])
    # Joint full-G evidence class and explicit nomination membership mask.
    bits={t:1<<i for i,t in enumerate(nominations)};state={x:collections.Counter() for x in ids};state[source][(0,0)]=1
    for x in order:
        if x==target:continue
        for t in adj[x]:
            for (mask,quality),count in state[x].items():
                state[t[2]][(mask|bits.get(t,0),quality|STATES[statuses[t]])]+=count
        require(len(state[x])<=64)
    found=state[target];require(len(found)<=64 and sum(found.values())==total)
    full=[sum(n for (mask,quality),n in found.items() if quality==i) for i in range(4)]
    require(g['all_declared_path_count']==str(total) and g['path_counts']=={k:str(full[i]) for i,k in enumerate(MASKS)})
    # Structural per-transition support validated two independent DP
    # projections, neither enumerating or choosing individual routes.
    reports=[];pass_bits=unknown_bits=0
    for i,t in enumerate(nominations):
        bit=1<<i;struct=sum(n for (mask,_),n in found.items() if mask&bit)
        require(struct==(prefix[t[0]]*suffix[t[2]] if t[0]!=target else 0))
        status=statuses[t]
        if status=='checked_pass':pass_bits|=bit
        elif status=='unreviewed':unknown_bits|=bit
        lo=struct if status=='checked_pass' else 0;hi=struct if status!='checked_fail' else 0
        reports.append(dict(nomination_ordinal=i+1,check_status=status,structural_path_count=str(struct),structural_fraction=ratio(struct,total),**clause(lo,hi,total,limits[i])))
    lo=sum(n for (mask,_),n in found.items() if mask&pass_bits);hi=sum(n for (mask,_),n in found.items() if mask&(pass_bits|unknown_bits))
    all_clause=clause(full[0],full[0]+full[2],total,all_min);any_clause=clause(lo,hi,total,any_min)
    flags=[all_clause['disposition'],any_clause['disposition']]+[x['disposition'] for x in reports]
    overall='not_met' if 'not_met' in flags else 'withheld' if 'withheld' in flags else 'met'
    # Include the complete fixed nonzero mask partition, without IDs or
    # a selected path. Named coverage is independent of full-path pass.
    masks=[dict(nomination_mask=m,graph_evidence_class=MASKS[k],path_count=str(n)) for (m,k),n in sorted(found.items()) if n]
    require(sum(int(z['path_count']) for z in masks)==total)
    return dict(schema='pocket.lattice.l17.declared_path_evidence_contract.v1',scope='Caller-declared synthetic syntactic path evidence contract. Evidence ceiling counts only not-yet-excluded path support, not likelihood, actual lineage, or permission.',
        request_sha256=digest(v),graph_receipt_sha256=digest(g),declared_path_count=str(total),graph_path_counts=g['path_counts'],all_checked_pass=all_clause,any_nominated_check=any_clause,
        nominations=reports,anonymous_path_mask_partition=masks,overall_disposition=overall,no_declared_path=not bool(total),actual_lineage_verified=False,authorization_granted=False,route_selected=False,action_performed=False,raw_ids_emitted=False)
def main():
    try:
        require(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
        v=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=pairs,parse_int=integer,parse_float=real,parse_constant=bad)
        out=canon(audit(v))+b'\n';require(len(out)<=65536);sys.stdout.buffer.write(out);return 0
    except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,AttributeError,IndexError,OverflowError,RecursionError,OSError):
        print('{"error":"INVALID_DECLARED_PATH_CONTRACT"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
