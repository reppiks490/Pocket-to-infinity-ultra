"""Exact dual collection cardinality co-conformance on supplied nested documents."""
import hashlib,json,re,subprocess,sys,tempfile
from collections import Counter
from pathlib import Path
from types import ModuleType
ROOT=Path(__file__).resolve().parents[3]
PINS=(('portable_lattice/l15/collection-cardinality-reconciliation/collection_cardinality.py', 16201, '4802de23b08b0688e8a058cdf0279cb77dad823856001fe56d2ceacd5319f907'), ('portable_lattice/l15/source-bound-joint/source_bound.py', 11506, 'edea918877f3ff98d48fd834e9a31cf8fbd960a49bc9bf3b614141a068f9e1c6'), ('portable_lattice/l15/nested_shape.py', 7604, '04ce1ba4d5ec6043aa5c82aa81e2fced4d2171c93873438e58ebe828b9dd125d'), ('portable_lattice/l15/parent-context/parent_context.py', 14677, 'd518f6da7a4e205b5fd39d5d564f6b943eebb196eed678002536d5a94a77dae4'), ('portable_lattice/l15/parent-joint-support/joint_support.py', 8941, '4b1397e3925cb4d41d3c8acdce7cb1a92e75b5d42d2ba228f9a853042816f05e'), ('portable_lattice/l16/quarantine.py', 4694, '7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0'), ('portable_lattice/l16/chunk-stream/stream_quarantine.py', 6403, '9ff18bcfa6cbbc21635a06cb04b23c9db17de11fc3363837a3194747ebbc7c0d'), ('portable_lattice/l16/stream-resume/stream_resume.py', 9453, '88e3b9738787dd3783e1f3c6ef8b241e8bf662b90a8def5d500ccca0ed2c15a0'), ('portable_lattice/l15/nested-collection-contract-regression/collection_regression.py', 17030, '76adf146a8da64942d6a0d2ab6bedf21cd65d3686e8babf78ecd67cf0aaa7c26'))
MAX_E=2*1048576+4096
LIMIT=2*MAX_E+4096
STATES=('met','not_met','withheld')
E=PINS[0][0]
class PinError(ValueError):pass
def require(v):
    if not v:raise ValueError('INVALID_MULTI_COLLECTION')
def exact(v,keys):require(type(v) is dict and set(v)==set(keys))
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def pairs(p):
    d={}
    for k,v in p:require(k not in d);d[k]=v
    return d
def integer(s):require(s!='-0' and len(s)<=17);v=int(s);require(abs(v)<=2**53-1);return v
def bad(_):raise ValueError('INVALID_MULTI_COLLECTION')
def decode(b):return json.loads(b.decode('utf-8','strict'),object_pairs_hook=pairs,parse_int=integer,parse_float=bad,parse_constant=bad)
def source():
    held=[]
    for rel,n,h in PINS:
        p=ROOT/rel
        if p.is_symlink() or p.parent.is_symlink():raise PinError()
        try:
            with p.open('rb') as f:b=f.read(n+1)
        except OSError:raise PinError() from None
        if len(b)!=n or sha(b)!=h:raise PinError()
        held.append((rel,b))
    return held
def activate(held,index,name):
    path,b=held[index];m=ModuleType(name);m.__file__=str(ROOT/path)
    exec(compile(b,m.__file__,'exec',dont_inherit=True),m.__dict__)
    return m
def actual(root,z):
    q=z['request'];b=canon(q);require(len(b)<=MAX_E)
    p=subprocess.run([sys.executable,'-I','-B',str(root/E)],cwd=root,env={'LC_ALL':'C','TZ':'UTC'},input=b,capture_output=True,timeout=420)
    require(p.returncode==0 and not p.stderr and len(p.stdout)<=262144 and sha(p.stdout)==z['stdout_sha256'])
    r=decode(p.stdout);require(canon(r)+b'\n'==p.stdout and r['input_sha256']==sha(b) and r['schema']=='pocket.lattice.l15.collection_cardinality_reconciliation.v1')
    require(r['nested_stdout_sha256']==q['nested_stdout_sha256'] and r['array_context_stdout_sha256']==q['array_context_stdout_sha256'] and canon(r['raw_cardinality'])==canon(q['raw_cardinality']) and canon(r['object_cardinality'])==canon(q['object_cardinality']))
    require(all(r[k] is False for k in ('schema_inferred','array_identity_inferred','source_completeness_verified','raw_payload_disclosed','automatic_action_performed')))
    exact(r['sides'],('before','after'));return r['sides']
def states(docs,q,F):
    """Direct bounded per-document traversal; compare aggregate counts afterward."""
    out=[];visits=[0];failed=Counter();term=0
    for d in docs:
        ends=F.expand(d,q['collection_path'],failed,visits);term+=len(ends);require(term<=2048)
        arrays=[a for a in ends if type(a) is list];rr=q['raw_cardinality'];oc=q['object_cardinality']
        if not arrays:out.append('withheld')
        elif all(rr['min']<=len(a)<=rr['max'] and oc['min']<=sum(type(o) is dict for o in a)<=oc['max'] for a in arrays):out.append('met')
        else:out.append('not_met')
    return out
def marginal(profile):
    d=profile['document_counts'];n=profile['accepted_documents'];met=d['documents_with_every_array_both_within'];reach=d['documents_with_array']
    require(0<=met<=reach<=n and d['documents_without_array']==n-reach)
    return dict(met=met,not_met=reach-met,withheld=n-reach)
def combine(label,requests,receipts,F,Q,policy):
    docs=[];counts=[];joint=Counter();states_pair=[]
    for q,r in zip(requests,receipts):
        profile=F.independently_profile(q,label,Q);require(canon(profile)==canon(r[label]))
        ds,rej=F.docs_from(q,label,Q);require(len(ds)==profile['accepted_documents'] and rej==profile['rejected_physical_lines'])
        status=states(ds,q,F);require(Counter(status)==Counter({k:v for k,v in marginal(profile).items() if v}))
        docs.append(ds);counts.append((profile,rej));states_pair.append(status)
    # Both original producers have exact same supplied resumes and field, including
    # complete physical roster validation. Separate independent decodes must agree.
    require(canon(docs[0])==canon(docs[1]) and counts[0][1]==counts[1][1] and len(states_pair[0])==len(states_pair[1]))
    for a,b in zip(*states_pair):joint[a,b]+=1
    matrix={a:{b:joint[a,b] for b in STATES} for a in STATES}
    left={a:sum(matrix[a].values()) for a in STATES}
    right={b:sum(matrix[a][b] for a in STATES) for b in STATES}
    n=len(docs[0]);rej=counts[0][1]
    require(left==marginal(counts[0][0]) and right==marginal(counts[1][0]) and sum(left.values())==sum(right.values())==n)
    both=sum(joint[a,b] for a in STATES[:2] for b in STATES[:2]);met=joint['met','met']
    why='strict_rejected' if policy=='strict_no_rejected' and rej else 'zero_both_observed_documents' if not both else None
    return dict(accepted_documents=n,rejected_physical_lines=rej,joint_counts=matrix,marginals={'left':left,'right':right},both_observed_documents=both,both_met_documents=met,qualification='withheld' if why else 'observed',withheld_reason=why,both_met_fraction=None if why else dict(numerator=met,denominator=both))
def audit(v):
    exact(v,('left','right','rejected_policy'));require(v['rejected_policy'] in ('strict_no_rejected','accepted_only') and len(canon(v))<=LIMIT)
    sides=[v[k] for k in ('left','right')]
    for z in sides:
        exact(z,('request','stdout_sha256'));require(type(z['stdout_sha256']) is str and re.fullmatch('[0-9a-f]{64}',z['stdout_sha256']) is not None)
    a,b=[z['request'] for z in sides]
    require(canon(a['collection_path'])!=canon(b['collection_path']))
    require(all(canon(a['nested_request'][k])==canon(b['nested_request'][k]) for k in ('before_resume','after_resume','document_field')))
    held=source()
    with tempfile.TemporaryDirectory(prefix='l15-multi-collection-') as td:
        root=Path(td)
        for rel,buf in held:
            p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(buf)
        results=[actual(root,z) for z in sides]
        for rel,buf in held:require((root/rel).read_bytes()==buf)
    # F profile and traversal helpers are exact reviewed source; F CLI not run.
    F=activate(held,8,'_exact_f_profile');Q=activate(held,5,'_exact_quarantine')
    output={k:combine(k,[a,b],results,F,Q,v['rejected_policy']) for k in ('before','after')}
    return dict(schema='pocket.lattice.l15.multi_collection_co_conformance.v1',request_sha256=sha(canon(v)),left_stdout_sha256=sides[0]['stdout_sha256'],right_stdout_sha256=sides[1]['stdout_sha256'],rejected_policy=v['rejected_policy'],sides=output,
        scope='Exact supplied same-side accepted-document co-conformance of reached arrays only. No inferred identity across snapshots, missing collections, schema, source completeness or actual action.',raw_payload_disclosed=False,inferred_identity=False,source_completeness_verified=False,automatic_action_performed=False)
def main():
    try:
        require(len(sys.argv)==1);raw=sys.stdin.buffer.read(LIMIT+1);require(len(raw)<=LIMIT)
        out=canon(audit(decode(raw)))+b'\n';require(len(out)<=262144);sys.stdout.buffer.write(out);return 0
    except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,RecursionError,OverflowError,OSError,subprocess.SubprocessError):print('{"error":"INVALID_MULTI_COLLECTION"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
