"""Fixed synthetic reference graph and nomination coverage handoff."""
import collections,hashlib,json,math,os,re,subprocess,sys,tempfile
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(('portable_lattice/l07/parallel-reference-change-decomposition/change_decomposition.py', 11038, 'f10c47ec245011bb4424bc77501f5443600749c22b0f3651667c290e60b8a95b'), ('portable_lattice/l07/parallel-reference-quality-contract/parallel_contract.py', 9583, '20078448f700808c1b3c82510594b53c18bfae30cffec1d0967832aa598c3daa'), ('portable_lattice/l07/foreign_key_audit.py', 5004, '38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17'), ('portable_lattice/l17/relationship-path-integrity/relationship_path_integrity.py', 10073, 'dc23247642c53e2cd1565cf4dd1751e11ddaa86c0f28acb4bda10b128a535721'), ('portable_lattice/l17/provenance_dag.py', 8332, 'ae966054e98e7fceaee2b89630af0ea2c84164eec0397fdefc7c7ad7778289a6'), ('portable_lattice/l07/parallel-reference-declared-path-handoff/path_handoff.py', 12436, '1cd3dc7d9fceba1775ea299211f4764f6f4853701e20802501c4619eb82ababd'), ('portable_lattice/l17/declared-path-evidence-contract/path_contract.py', 8964, 'a2f86921b55c32a5810db4088fa363d4ede00c8418c0711014520f34c3f7bb17'), ('portable_lattice/l17/parallel-nomination-coverage-contract/parallel_nomination.py', 11391, '414d729a4097717e3b29625290fb198ef71e68f1f9aa782783ef76d131d75c84'))
R='portable_lattice/l07/parallel-reference-declared-path-handoff/path_handoff.py';G='portable_lattice/l17/relationship-path-integrity/relationship_path_integrity.py';I='portable_lattice/l17/parallel-nomination-coverage-contract/parallel_nomination.py'
CELLS=('c0p0','c0p1','c1p0','c1p1')
MASKS=('all_checked_pass','failure_only','unreviewed_only','failure_and_unreviewed')
R_LIMIT=4*(4*1048576+4096)+16384+4*524288+8192;I_LIMIT=3*1048576+4096;LIMIT=R_LIMIT+4*I_LIMIT+32768
class PinError(ValueError):pass
def need(x):
    if not x:raise ValueError('INVALID_REFERENCE_NOMINATION')
def keys(x,k):need(type(x)is dict and set(x)==set(k))
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(x):need(type(x)is str and re.fullmatch('[0-9a-f]{64}',x) is not None)
def unique(ps):
    d={}
    for k,v in ps:need(k not in d);d[k]=v
    return d
def integer(s):need(s!='-0' and len(s)<=17);v=int(s);need(abs(v)<=2**53-1);return v
def real(s):need(len(s)<=128);v=float(s);need(math.isfinite(v));return v
def bad(_):raise ValueError('INVALID_NUMBER')
def parse(raw):return json.loads(raw.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=real,parse_constant=bad)
def buffers():
    out=[]
    for rel,n,h in PINS:
        p=ROOT/rel
        if any(x.is_symlink() for x in (p,*p.parents) if ROOT in (x,*x.parents)):raise PinError()
        try:
            with p.open('rb') as f:b=f.read(n+1)
        except OSError:raise PinError() from None
        if len(b)!=n or sha(b)!=h:raise PinError()
        out.append((rel,b))
    return out
def actual(root,entry,z):
    keys(z,('request','stdout_sha256'));pin(z['stdout_sha256']);raw=canon(z['request']);cap,timeout,schema,digestkey={
      R:(R_LIMIT,1800,'pocket.lattice.l07.parallel_reference_declared_path_handoff.v1','request_sha256'),
      G:(524288,240,'pocket.lattice.l17.relationship_path_integrity.v1','input_sha256'),
      I:(I_LIMIT,900,'pocket.lattice.l17.parallel_nomination_coverage_contract.v1','request_sha256')}[entry]
    need(len(raw)<=cap)
    p=subprocess.run([sys.executable,'-I','-B',str(root/entry)],input=raw,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},capture_output=True,timeout=timeout)
    need(p.returncode==0 and not p.stderr and len(p.stdout)<=1048576 and sha(p.stdout)==z['stdout_sha256'])
    r=parse(p.stdout);need(canon(r)+b'\n'==p.stdout and r['schema']==schema and r[digestkey]==sha(raw));return r,p.stdout
def edge(x):return tuple(x[k] for k in ('parent_dataset_id','step_id','child_dataset_id'))
def fixed_policy(z,g):
    keys(z,('policies','minimum_covering_policies_per_path','min_path_fraction'))
    need(type(z['policies'])is list and 2<=len(z['policies'])<=3)
    literals=[];sets=[]
    for p in z['policies']:
        keys(p,('request','stdout_sha256'));pin(p['stdout_sha256']);q=p['request']
        keys(q,('graph_request','graph_receipt_sha256','nominations','min_all_checked_pass_fraction','min_any_nominated_checked_pass_fraction'));pin(q['graph_receipt_sha256'])
        need(canon(q['graph_request'])==canon(g))
        need(type(q['nominations'])is list and 1<=len(q['nominations'])<=4)
        ns={edge(x) for x in q['nominations']};need(len(ns)==len(q['nominations']) and ns not in sets);sets.append(ns)
        literals.append({x:q[x] for x in ('nominations','min_all_checked_pass_fraction','min_any_nominated_checked_pass_fraction')})
    need(len(set().union(*sets))<=8)
    return canon(dict(policies=literals,minimum_covering_policies_per_path=z['minimum_covering_policies_per_path'],min_path_fraction=z['min_path_fraction'])),sets
def dp(g,gr,sets,rr):
    # Independent per-policy abstract state; NOT I's nomination-edge bitset DP.
    # A path's state for each policy grows 0 none -> 1 fail only -> 2 U ceiling
    # -> 3 known pass. Maximum along edges preserves exactly each policy class.
    ids={x['dataset_id'] for x in g['graph']['datasets']};s,t=g['source_dataset_id'],g['target_dataset_id'];need(2<=len(ids)<=32 and s in ids and t in ids and s!=t)
    es={(a,x['step_id'],b) for x in g['graph']['steps'] for a in x['inputs'] for b in x['outputs']};need(len(g['graph']['steps'])<=32 and len(es)<=128)
    st={edge(x):x['path_status'] for x in gr['transition_statuses']};need(len(st)==len(gr['transition_statuses'])==gr['transition_count'] and set(st)==es and set().union(*sets)<=es)
    status={'checked_fail':(1,1),'unreviewed':(2,2),'checked_pass':(3,0)}
    need(set(st.values())<=set(status))
    adj=collections.defaultdict(list);ind=dict.fromkeys(ids,0)
    for a,b,c in sorted(es):adj[a].append((a,b,c));ind[c]+=1
    ready=collections.deque(sorted(x for x in ids if not ind[x]));order=[]
    while ready:
        u=ready.popleft();order.append(u)
        for e in adj[u]:
            v=e[2];ind[v]-=1
            if not ind[v]:ready.append(v)
    need(len(order)==len(ids))
    states={u:collections.Counter() for u in ids};states[s][(0,)*len(sets)+(0,)]=1
    for u in order:
        need(len(states[u])<=4**len(sets)*4)
        if u==t:continue
        for e in adj[u]:
            z=e[2];local,mask=status[st[e]];values=[local if e in ns else 0 for ns in sets]
            for q,n in states[u].items():
                v=tuple(max(a,b) for a,b in zip(q[:-1],values))+(q[-1]|mask,);states[z][v]+=n
    hist=collections.Counter();quality=collections.Counter()
    for q,n in states[t].items():
        v=q[:-1];c=q[-1];hist[sum(x>0 for x in v),sum(x==3 for x in v),sum(x>=2 for x in v),c]+=n;quality[c]+=n
    pc={x:str(quality[i]) for i,x in enumerate(MASKS)};n=sum(hist.values())
    need(pc==gr['path_counts']==rr['path_counts'] and str(n)==rr['declared_path_count']==gr['all_declared_path_count'])
    return hist,pc,n
def rat(k,n):
    if not n:return None
    x=Fraction(k,n);return dict(numerator=str(x.numerator),denominator=str(x.denominator))
def compare(hist,counts,n,iq,ir):
    k=iq['minimum_covering_policies_per_path'];f=iq['min_path_fraction'];need(type(k)is int and 1<=k<=len(iq['policies']))
    keys(f,('numerator','denominator'));a,b=f['numerator'],f['denominator'];need(type(a)is int and type(b)is int and 0<=a<=b<=10**9 and b>0)
    want=[dict(structural_policy_count=s,known_policy_count=lo,ceiling_policy_count=hi,graph_evidence_class=MASKS[c],path_count=str(v)) for (s,lo,hi,c),v in sorted(hist.items()) if v]
    need(ir['anonymous_policy_count_partition']==want and ir['graph_path_counts']==counts and ir['declared_path_count']==str(n) and ir['no_declared_path'] is (not n))
    lower=sum(v for (s,lo,hi,c),v in hist.items() if lo>=k);upper=sum(v for (s,lo,hi,c),v in hist.items() if hi>=k);struct=sum(v for (s,lo,hi,c),v in hist.items() if s>=k);unc=sum(v for (s,lo,hi,c),v in hist.items() if not s)
    need(0<=lower<=upper<=struct<=n)
    disposition='withheld' if not n else 'met' if lower*b>=n*a else 'not_met' if upper*b<n*a else 'withheld'
    support=dict(known_count=str(lower),evidence_ceiling_count=str(upper),known_fraction=rat(lower,n),evidence_ceiling_fraction=rat(upper,n),disposition=disposition)
    matrix={}
    for i,name in enumerate(MASKS):
        m=[sum(v for (s,lo,hi,c),v in hist.items() if c==i and pred(lo,hi)) for pred in (lambda lo,hi:lo>=k,lambda lo,hi:lo<k<=hi,lambda lo,hi:hi<k)]
        need(sum(m)==int(counts[name]));matrix[name]=dict(zip(('known_supported','withheld','known_excluded'),map(str,m)))
    expected=dict(joint_support=support,structurally_uncovered_paths=str(unc),structurally_insufficient_paths=str(n-struct),known_excluded_paths=str(n-upper),withheld_paths=str(upper-lower),known_supported_paths=str(lower),full_graph_quality_partition=matrix,minimum_covering_policies_per_path=k,min_path_fraction=f)
    need(all(canon(ir[x])==canon(v) for x,v in expected.items()))
    return {**expected,'anonymous_policy_count_partition':want}
def audit(v):
    keys(v,('reference_handoff','policy_cells'));r=v['reference_handoff'];keys(r,('request','stdout_sha256'));pin(r['stdout_sha256']);keys(v['policy_cells'],CELLS)
    rc=r['request']['graph_cells'];keys(rc,CELLS);locked=None;allsets=[]
    for name in CELLS:
        z=v['policy_cells'][name];keys(z,('request','stdout_sha256'));pin(z['stdout_sha256']);g=rc[name]['request'];p,sets=fixed_policy(z['request'],g)
        if locked is None:locked=p
        else:need(locked==p)
        allsets.append(sets)
    held=buffers();out=[]
    with tempfile.TemporaryDirectory(prefix='l17-reference-nomination-') as td:
        root=Path(td)
        for rel,b in held:
            q=root/rel;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(b)
        rr,_=actual(root,R,r);need(rr['reference_change_stdout_sha256']==r['request']['reference_change']['stdout_sha256'] and len(rr['cells'])==4)
        need(all(rr[k] is False for k in ('actual_lineage_verified','actual_identity_inferred','source_truth_verified','causal_effect_inferred','route_selected','repair_performed','actual_execution_performed','raw_ids_emitted')))
        for j,name in enumerate(CELLS):
            cell=rr['cells'][j];policy=v['policy_cells'][name];iq=policy['request'];g=rc[name]
            scope='supplied_endpoint' if j in (0,3) else 'cross_combination';need(cell['cell']==name and cell['cell_scope']==scope and cell['graph_stdout_sha256']==g['stdout_sha256'])
            gr,raw=actual(root,G,g);nonlf=sha(raw[:-1]);need(all(p['request']['graph_receipt_sha256']==nonlf for p in iq['policies']))
            need(gr['graph_receipt_sha256']==g['request']['graph_receipt_sha256'] and all(gr[k] is False for k in ('graph_modified','source_truth_verified','actual_lineage_verified','raw_rows_disclosed','actual_execution_performed')))
            ir,_=actual(root,I,policy);need(ir['graph_receipt_sha256']==nonlf and all(ir[k] is False for k in ('independent_corroboration_verified','actual_lineage_verified','authorization_granted','route_selected','action_performed','raw_ids_emitted')))
            need(len(ir['policies'])==len(iq['policies']) and all(x['stdout_sha256']==y['stdout_sha256'] and x['policy_ordinal']==i for i,(x,y) in enumerate(zip(ir['policies'],iq['policies']),1)))
            hist,pc,n=dp(g['request'],gr,allsets[j],cell);summary=compare(hist,pc,n,iq,ir)
            out.append(dict(cell=name,cell_scope=scope,graph_stdout_sha256=g['stdout_sha256'],graph_receipt_sha256=nonlf,nomination_stdout_sha256=policy['stdout_sha256'],relational_qualification=cell['relational_qualification'],strict_path_counts=pc,declared_path_count=str(n),original_policy_dispositions=[x['overall_disposition'] for x in ir['policies']],**summary))
        for rel,b in held:need((root/rel).read_bytes()==b)
    baseline=out[0];contrasts=[]
    for x in out[1:]:
        need(x['declared_path_count']==baseline['declared_path_count'])
        contrasts.append(dict(cell=x['cell'],cell_scope=x['cell_scope'],strict_counts_equal_to_first=canon(x['strict_path_counts'])==canon(baseline['strict_path_counts']),known_support_count_delta=str(int(x['known_supported_paths'])-int(baseline['known_supported_paths'])),ceiling_support_count_delta=str(int(x['joint_support']['evidence_ceiling_count'])-int(baseline['joint_support']['evidence_ceiling_count'])),first_disposition=baseline['joint_support']['disposition'],this_disposition=x['joint_support']['disposition']))
    return dict(schema='pocket.lattice.l17.reference_nomination_coverage.v1',request_sha256=sha(canon(v)),reference_handoff_stdout_sha256=r['stdout_sha256'],cells=out,contrasts_against_first=contrasts,scope='Synthetic exact reference graph cells with fixed explicit nomination policies. Strict whole-path quality and nomination evidence separate; cross-combinations mathematical only.',actual_lineage_verified=False,causal_effect_inferred=False,independent_corroboration_verified=False,raw_ids_emitted=False,route_selected=False,authorization_granted=False,action_performed=False)
def main():
    try:
        need(len(sys.argv)==1);raw=sys.stdin.buffer.read(LIMIT+1);need(len(raw)<=LIMIT);q=parse(raw);need(len(canon(q))<=LIMIT);b=canon(audit(q))+b'\n';need(len(b)<=1048576);sys.stdout.buffer.write(b);return 0
    except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,RecursionError,OverflowError,OSError,subprocess.SubprocessError):print('{"error":"INVALID_REFERENCE_NOMINATION"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
