"""Exact seam topology of explicitly refined reporting memberships, not measured continuity."""
import hashlib,json,os,re,subprocess,sys,tempfile
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(('portable_lattice/l18/common-support-continuity-contract/continuity.py', 15084, 'e0fa8dc7601d1bd29ff3fee8a6cebc6a38cc0b8ec43dc159c0b82a34dde8dd10'), ('portable_lattice/l18/cross-context-named-support/cross_context.py', 14072, '123fd7022df92fd8fdf93c65cd6ac41013b7a3a1c576514fc5023b65d7aac736'), ('portable_lattice/l18/named-window-partition/partition.py', 11621, 'e7519b112f674ac5b3d4a7d0441b737dd75908b895e8a8813746758e956b3459'), ('portable_lattice/l18/named-pair-support/named.py', 8234, 'ca88a545a8ea6966996c91d328a6ae14dc90875fdefef4da4de21a46706decb5'), ('portable_lattice/l18/paired-group-survival/paired_group_survival.py', 7399, '62377ee4b48fb201fa0b76c5056b8ce1ae7c9aeafdc588832c3839aa942fa9a1'), ('portable_lattice/l18/version-frontier-delta/version_frontier_delta.py', 11656, '29f65e0dd41bb24b90b3bbb640c37a6c62d90d807a901fcb1cd69a4853488df1'), ('portable_lattice/l18/dependence-frontier/group_frontier.py', 9554, '812e6965acbd8d3c5e13be35b93078dfc79f892c05a2c51983bc0bf26dab1e57'), ('portable_lattice/l18/frontier/frontier.py', 5828, '12459756e223d8971ee047c888820ee762b8168b49bf43a1d6e213b51668d6c0'), ('portable_lattice/l18/intervals/bounds_audit.py', 6536, '2d2b5c13d83fc82d2ff1873639a2c9ed9ee9f6c1decb132b9fb154911e3e1cf8'), ('portable_lattice/l18/reconcile.py', 5846, 'd8cf3106af25f4ac0679811b8f1dc6e27e1823c78f5030e81cb1f6d5439886c8'), ('portable_lattice/l18/named-query-coexistence/coexistence.py', 8006, '372e5bcf3b2f5f0da2e4365ab12d7c25c12590665eef7b1b69de06ed93f7999a'), ('portable_lattice/l18/named-interval-containment/containment.py', 9101, '5000dcee110f24203311259da060678b685a5ca4f23d26cd8d08b18ab8d08c07'))
N=PINS[0][0];N_LIMIT=2*(4*1048576+8192)+32768+4096;LIMIT=2*N_LIMIT+8192;ATOMS=1043
STATES=('supported','gap','unavailable')
class PinError(ValueError):pass
def need(x):
    if not x:raise ValueError('INVALID_CONTINUITY_REFINEMENT')
def exact(x,ks):need(type(x) is dict and set(x)==set(ks))
def canon(q):return json.dumps(q,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(x):need(type(x) is str and re.fullmatch('[0-9a-f]{64}',x) is not None)
def unique(xs):
    d={}
    for k,v in xs:need(k not in d);d[k]=v
    return d
def integer(s):need(re.fullmatch(r'0|[1-9][0-9]{0,3}',s) is not None);return int(s)
def bad(_):raise ValueError('INVALID_NUMBER')
def parse(b):return json.loads(b.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=bad,parse_constant=bad)
def pins():
    held=[]
    for rel,n,h in PINS:
        p=ROOT/rel
        try:
            if p.is_symlink() or p.parent.is_symlink():raise PinError()
            with p.open('rb') as f:b=f.read(n+1)
        except OSError:raise PinError() from None
        if len(b)!=n or sha(b)!=h:raise PinError()
        held.append((rel,b))
    return held
def actual(root,side):
    q=side['request'];pin(side['stdout_sha256']);b=canon(q);need(len(b)<=N_LIMIT)
    p=subprocess.run([sys.executable,'-I','-B',str(root/N)],input=b,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},capture_output=True,timeout=510)
    need(p.returncode==0 and not p.stderr and len(p.stdout)<=2*1048576 and sha(p.stdout)==side['stdout_sha256'])
    a=parse(p.stdout);need(canon(a)+b'\n'==p.stdout and a['schema']=='pocket.lattice.l18.common_support_continuity_contract.v1' and a['input_sha256']==sha(b))
    need(a['comparison_request_sha256']==sha(canon(q['comparison_request'])) and a['comparison_stdout_sha256']==q['comparison_stdout_sha256'])
    need(all(a[k] is False for k in ('actual_measurement_verified','actual_quality_verified','source_truth_verified','source_ranking_performed','coordinate_selected','group_equivalence_inferred')))
    return a
def decimal(v):need(type(v) is str and re.fullmatch(r'[+-]?[0-9]{1,32}(?:\.[0-9]{1,32})?',v) is not None);return F(v)
def interval(v):
    exact(v,('lower','upper','lower_closed','upper_closed'));a,b=decimal(v['lower']),decimal(v['upper']);l,u=v['lower_closed'],v['upper_closed']
    need(type(l) is bool and type(u) is bool and (a<b or a==b and l and u));return a,b,l,u
def contains(iv,x):
    a,b,l,u=iv;return (a<x or a==x and l) and (x<b or x==b and u)
def model(l):
    k=l['base_request'];req=k['coexistence_request'];n=req['named_request'];f=n['paired'];groups=[];cuts=set()
    for s in ('old','new'):
        x=f['version_request'][s]['frontier_request'];m={v['source_id']:v['dependence_group_id'] for v in x['source_groups']};g={}
        for c in x['claims']:
            a,b=decimal(c['lower']),decimal(c['upper']);need(a<=b);cuts.update((a,b));g.setdefault(m[c['source_id']],[]).append((a,b))
        groups.append(g)
    choices={v['name']:[(p['old_group_id'],p['new_group_id']) for p in v['pairs']] for v in n['queries']}
    return interval(k['interval']),sorted(cuts),groups,choices,req['query_names']
def status(m,x,name):
    _,cuts,groups,choices,names=m
    if not cuts[0]<=x<=cuts[-1]:return 'unavailable'
    active=[{k for k,ivs in g.items() if any(a<=x<=b for a,b in ivs)} for g in groups]
    ns=names if name is None else [name]
    return 'supported' if all(a in active[0] and b in active[1] for n in ns for a,b in choices[n]) else 'gap'
def grid(base,models,windows):
    a,b,_,_=base;cuts={a,b}
    cuts.update(x for m in models for x in m[1] if a<x<b)
    cuts.update(x for w in windows for x in w[:2] if a<x<b)
    xs=sorted(cuts);out=[]
    for i,x in enumerate(xs):
        if contains(base,x):out.append((x,x,x))
        if i+1<len(xs):y=xs[i+1];out.append((x,y,(x+y)/2))
    need(0<len(out)<=ATOMS);return out
def masks(rows,windows):return [sum((1<<i) for i,w in enumerate(windows) if contains(w,x)) for _,_,x in rows]
def bits(rows,models,pair):
    out=[]
    for _,_,x in rows:
        a,b=(status(m,x,n) for m,n in zip(models,pair))
        out.append('unavailable' if 'unavailable' in (a,b) else 'supported' if a==b=='supported' else 'gap')
    return out
def runs(rows,keys):
    out=[]
    for (a,b,_),k in zip(rows,keys):
        if k is None:prev=None;continue
        if out and prev==k:out[-1]=(k,out[-1][1],b,out[-1][3]+(b-a))
        else:out.append((k,a,b,b-a))
        prev=k
    return out
def stat(rows,f):
    rr=runs(rows,[True if x else None for x in f]);width=sum((b-a for (a,b,_),x in zip(rows,f) if x),F(0))
    return dict(coordinate_width=str(width),component_count=len(rr),singleton_count=sum(a==b for _,a,b,_ in rr),point_atom_count=sum(x and a==b for (a,b,_),x in zip(rows,f)),open_span_atom_count=sum(x and a<b for (a,b,_),x in zip(rows,f)))
def geometry(rows,ms,ss,k):
    fl=[x==k for x in ms];parts={s:stat(rows,[g and t==s for g,t in zip(fl,ss)]) for s in STATES}
    geometry=stat(rows,fl);av=stat(rows,[g and t!='unavailable' for g,t in zip(fl,ss)])
    gap_runs=runs(rows,[True if g and t=='gap' else None for g,t in zip(fl,ss)])
    mx=max((v[3] for v in gap_runs),default=F(0))
    w=F(geometry['coordinate_width']);aw=F(av['coordinate_width']);sw=F(parts['supported']['coordinate_width']);uw=F(parts['unavailable']['coordinate_width'])
    return dict(geometry=geometry,available=av,**parts,largest_gap_component_width=str(mx),common_supported_fraction=str(sw/aw) if aw else None,unavailable_fraction=str(uw/w) if w else None)
def verify_receipt(n,rows,ms,models,correspondence,req):
    queries=req['required_queries'];expected=[(m,q) for m in req['required_masks'] for q in queries];need(len(n['requirements'])==len(expected));out={}
    for (m,q),a in zip(expected,n['requirements']):
        need(a['mask']==m and a['query']==q)
        pair=(None,None) if q=='all_nominated' else (correspondence[q]['left_name'],correspondence[q]['right_name'])
        ss=bits(rows,models,pair);g=geometry(rows,ms,ss,m);need(all(canon(a[k])==canon(v) for k,v in g.items()))
        p=req['policy'];checks={}
        def ratio(v,r,limit,minimum):
            if v is None:return 'point_only' if r['component_count'] and p['zero_width_mode']=='point_only' else 'undefined'
            return 'pass' if (F(v)>=F(limit) if minimum else F(v)<=F(limit)) else 'fail'
        checks=dict(minimum_common_supported_fraction=ratio(g['common_supported_fraction'],g['available'],p['minimum_common_supported_fraction'],True),maximum_gap_component_width='pass' if F(g['largest_gap_component_width'])<=F(p['maximum_gap_component_width']) else 'fail',maximum_gap_singletons='pass' if g['gap']['singleton_count']<=p['maximum_gap_singletons'] else 'fail',maximum_unavailable_fraction=ratio(g['unavailable_fraction'],g['geometry'],p['maximum_unavailable_fraction'],False),maximum_unavailable_singletons='pass' if g['unavailable']['singleton_count']<=p['maximum_unavailable_singletons'] else 'fail')
        st='fail' if 'fail' in checks.values() else 'withheld' if not g['available']['component_count'] or 'undefined' in checks.values() else 'pass_available_only' if g['unavailable']['component_count'] else 'pass'
        need(a['checks']==checks and a['status']==st);out[m,q]=a
    sts=[a['status'] for a in out.values()];need(n['contract_status']==('fail' if 'fail' in sts else 'withheld' if 'withheld' in sts else 'pass_available_only' if 'pass_available_only' in sts else 'pass'))
    return out
def seam(rows,cm,fm,ss,m,state,child_ids,coarse,fine):
    flags=[c==m and s==state for c,s in zip(cm,ss)]
    cr=runs(rows,[True if t else None for t in flags]);fr=runs(rows,[x if t else None for x,t in zip(fm,flags)])
    # Atoms have a common cut grid; adjacent same-state atoms with different
    # membership masks join exactly through an owned point, never across an absent atom.
    joins=0;prev=None;join_points=0
    for (a,b,_),c,x,s in zip(rows,cm,fm,ss):
        if c!=m or s!=state:prev=None;continue
        if prev is not None and prev[0]!=x:
            joins+=1;need(prev[1]==a);need(prev[2] or a==b);join_points+=1
        prev=(x,b,a==b)
    need(joins==len(fr)-len(cr))
    cg=stat(rows,flags);fg=[stat(rows,[t and x==i for t,x in zip(flags,fm)]) for i in child_ids]
    def topo(g):return {k:g[k] for k in ('coordinate_width','component_count','singleton_count')}
    need(topo(cg)==topo(coarse[state]))
    for i,g in zip(child_ids,fg):need(topo(g)==topo(fine[i][state]))
    need(sum(F(g['coordinate_width']) for g in fg)==F(cg['coordinate_width']) and sum(g['point_atom_count'] for g in fg)==cg['point_atom_count'] and sum(g['open_span_atom_count'] for g in fg)==cg['open_span_atom_count'] and sum(g['component_count'] for g in fg)==len(fr))
    return dict(coarse_coordinate_width=cg['coordinate_width'],coarse_components=len(cr),coarse_singletons=cg['singleton_count'],fine_fragments=len(fr),fine_singleton_fragments=sum(g['singleton_count'] for g in fg),seam_joins=joins,point_incident_seam_joins=join_points,coarse_maximum_component_width=str(max((v[3] for v in cr),default=F(0))),maximum_fine_fragment_width=str(max((v[3] for v in fr),default=F(0))),common_grid_point_atoms=cg['point_atom_count'],common_grid_open_span_atoms=cg['open_span_atom_count'])
def audit(q):
    exact(q,('coarse','fine','coarse_to_fine'))
    for k in ('coarse','fine'):exact(q[k],('request','stdout_sha256'));pin(q[k]['stdout_sha256'])
    c,f=q['coarse']['request'],q['fine']['request'];a,b=c['comparison_request'],f['comparison_request'];need(canon(c['policy'])==canon(f['policy']) and canon(c['required_queries'])==canon(f['required_queries']) and canon(a['query_correspondence'])==canon(b['query_correspondence']))
    cw=fw=None
    for side in ('left','right'):
        l=a[side]['request'];r=b[side]['request'];need(canon(l['base_request'])==canon(r['base_request']) and l['base_stdout_sha256']==r['base_stdout_sha256'])
        ci=[z['interval'] for z in l['windows']];fi=[z['interval'] for z in r['windows']]
        if cw is None:cw,fw=ci,fi
        else:need(canon(cw)==canon(ci) and canon(fw)==canon(fi))
    inj=q['coarse_to_fine'];need(type(inj) is list and 1<=len(cw)<len(fw)<=4 and len(inj)==len(cw) and all(type(i) is int and 0<=i<len(fw) for i in inj) and len(set(inj))==len(inj))
    need(all(canon(cw[j])==canon(fw[i]) for j,i in enumerate(inj)))
    def project(x):return sum(1<<j for j,i in enumerate(inj) if x&(1<<i))
    cms=c['required_masks'];fms=f['required_masks'];need(type(cms) is list and cms and all(type(x) is int and 0<=x<1<<len(cw) for x in cms) and len(set(cms))==len(cms))
    fiber={m:[i for i in range(1<<len(fw)) if project(i)==m] for m in cms}
    need(type(fms) is list and all(type(x) is int for x in fms) and len(fms)==len(set(fms)) and set(fms)=={x for v in fiber.values() for x in v})
    held=pins()
    with tempfile.TemporaryDirectory(prefix='l18-refinement-reviewed-') as td:
        root=Path(td)
        for rel,buf in held:
            p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(buf)
        ar=actual(root,q['coarse']);br=actual(root,q['fine'])
        for rel,buf in held:need((root/rel).read_bytes()==buf)
    models=[model(a[k]['request']) for k in ('left','right')];base=models[0][0];need(base==models[1][0]);cw=[interval(w) for w in cw];fw=[interval(w) for w in fw]
    cr=grid(base,models,cw);fr=grid(base,models,fw);cm=masks(cr,cw);fm=masks(fr,fw);corr=a['query_correspondence']
    ac=verify_receipt(ar,cr,cm,models,corr,c);bf=verify_receipt(br,fr,fm,models,corr,f)
    cmf=masks(fr,cw);need(all(project(x)==y for x,y in zip(fm,cmf)))
    results=[]
    for m in cms:
        for k in c['required_queries']:
            ss=bits(fr,models,(None,None) if k=='all_nominated' else (corr[k]['left_name'],corr[k]['right_name']))
            pa=ac[m,k];ch={i:bf[i,k] for i in fiber[m]}
            empty=[i for i in fiber[m] if ch[i]['geometry']['component_count']==0]
            need(sum(F(x['geometry']['coordinate_width']) for x in ch.values())==F(pa['geometry']['coordinate_width']))
            states={s:seam(fr,cmf,fm,ss,m,s,fiber[m],pa,ch) for s in STATES}
            need(states['gap']['coarse_maximum_component_width']==pa['largest_gap_component_width'] and F(states['gap']['maximum_fine_fragment_width'])==max(F(v['largest_gap_component_width']) for v in ch.values()))
            results.append(dict(coarse_mask=m,query=k,coarse_status=pa['status'],fine_reports=[dict(mask=i,status=ch[i]['status'],geometry_empty=i in empty) for i in fiber[m]],empty_fine_masks=empty,states=states))
    return dict(schema='pocket.lattice.l18.continuity_refinement_seams.v1',input_sha256=sha(canon(q)),coarse_stdout_sha256=q['coarse']['stdout_sha256'],fine_stdout_sha256=q['fine']['stdout_sha256'],coarse_window_count=len(cw),fine_window_count=len(fw),coarse_native_atom_count=len(cr),fine_native_atom_count=len(fr),common_refined_atom_count=len(fr),exact_mask_projection_verified=True,requirements=results,raw_coordinates_emitted=False,source_truth_verified=False,source_ranking_performed=False,actual_measurement_verified=False,actual_continuity_verified=False,coordinate_selected=False,policy_recommended=False)
def main():
    try:
        need(not sys.argv[1:]);b=sys.stdin.buffer.read(LIMIT+1);need(len(b)<=LIMIT);q=parse(b);need(len(canon(q))<=LIMIT)
        out=canon(audit(q))+b'\n';need(len(out)<=2*1048576);sys.stdout.buffer.write(out);return 0
    except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,RecursionError,OverflowError,OSError,subprocess.SubprocessError):print('{"error":"INVALID_CONTINUITY_REFINEMENT"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
