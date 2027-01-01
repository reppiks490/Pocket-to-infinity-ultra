"""Exact named interval containment inside a supplied finite mathematical hull."""
import hashlib
import json
from fractions import Fraction
from pathlib import Path
import re
import subprocess
import sys
import tempfile
ROOT=Path(__file__).resolve().parents[3]
PINS=(
 ('portable_lattice/l18/named-pair-support/named.py',8234,'ca88a545a8ea6966996c91d328a6ae14dc90875fdefef4da4de21a46706decb5'),
 ('portable_lattice/l18/paired-group-survival/paired_group_survival.py',7399,'62377ee4b48fb201fa0b76c5056b8ce1ae7c9aeafdc588832c3839aa942fa9a1'),
 ('portable_lattice/l18/version-frontier-delta/version_frontier_delta.py',11656,'29f65e0dd41bb24b90b3bbb640c37a6c62d90d807a901fcb1cd69a4853488df1'),
 ('portable_lattice/l18/dependence-frontier/group_frontier.py',9554,'812e6965acbd8d3c5e13be35b93078dfc79f892c05a2c51983bc0bf26dab1e57'),
 ('portable_lattice/l18/frontier/frontier.py',5828,'12459756e223d8971ee047c888820ee762b8168b49bf43a1d6e213b51668d6c0'),
 ('portable_lattice/l18/intervals/bounds_audit.py',6536,'2d2b5c13d83fc82d2ff1873639a2c9ed9ee9f6c1decb132b9fb154911e3e1cf8'),
 ('portable_lattice/l18/reconcile.py',5846,'d8cf3106af25f4ac0679811b8f1dc6e27e1823c78f5030e81cb1f6d5439886c8'),
 ('portable_lattice/l18/named-query-coexistence/coexistence.py',8006,'372e5bcf3b2f5f0da2e4365ab12d7c25c12590665eef7b1b69de06ed93f7999a'),
)
MAX=4196352
ERROR=b'{"error":"INVALID_INPUT"}\n'
def check(v):
    if not v:raise ValueError('invalid named interval')
def exact(v,ks):check(type(v) is dict and set(v)==set(ks))
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(v):check(type(v) is str and re.fullmatch('[0-9a-f]{64}',v) is not None);return v
def obj(values):
    d={}
    for k,v in values:check(k not in d);d[k]=v
    return d
def bad(_):raise ValueError('numeric tokens not permitted')
def parse(b):return json.loads(b.decode('utf-8','strict'),object_pairs_hook=obj,parse_int=bad,parse_float=bad,parse_constant=bad)
def decimal(v):
    check(type(v) is str and re.fullmatch(r'[+-]?[0-9]{1,32}(?:\.[0-9]{1,32})?',v) is not None)
    return Fraction(v)
def actual(req,expected):
    held=[]
    for rel,n,h in PINS:
        p=ROOT/rel;check(not p.is_symlink() and not p.parent.is_symlink())
        with p.open('rb') as f:b=f.read(n+1)
        check(len(b)==n and sha(b)==h);held.append((rel,b))
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        for rel,b in held:
            p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        def call(i,q,limit,cap):
            raw=canon(q);check(len(raw)<=limit)
            r=subprocess.run([sys.executable,'-I','-B',str(root/PINS[i][0])],input=raw,capture_output=True,timeout=90,cwd=td,env={'PATH':'/usr/bin:/bin','LC_ALL':'C','TZ':'UTC'})
            check(r.returncode==0 and not r.stderr and len(r.stdout)<=cap)
            v=json.loads(r.stdout);check(canon(v)+b'\n'==r.stdout);return v,r.stdout
        i,ib=call(7,req,4195328,1048576)
        h,hb=call(0,req['named_request'],4194304,4194304)
        check(sha(ib)==expected and sha(hb[:-1])==pin(req['named_receipt_sha256']))
        return i,h
def contains(r,x):
    a,b=Fraction(r['lower']),Fraction(r['upper'])
    check(type(r['lower_closed']) is bool and type(r['upper_closed']) is bool)
    return (a<x or a==x and r['lower_closed']) and (x<b or x==b and r['upper_closed'])

def model(side):
    groups={r['source_id']:r['dependence_group_id'] for r in side['source_groups']}
    return [(groups[r['source_id']],decimal(r['lower']),decimal(r['upper'])) for r in side['claims']]
def atoms(cuts,lo_closed,hi_closed):
    out=[]
    for j,x in enumerate(cuts):
        if (j!=0 or lo_closed) and (j!=len(cuts)-1 or hi_closed):out.append((x,x,x))
        if j+1<len(cuts):
            y=cuts[j+1];out.append((x,y,(x+y)/2))
    return out

def stats(rows,flags):
    # Consecutive selected atoms are connected; excluded singleton
    # separates adjacent open spans even if width of the gap is zero.
    n=single=0;width=Fraction();start=end=None
    for (lo,hi,_),keep in zip(rows,flags):
        if keep:
            width+=hi-lo
            if start is None:start=lo;n+=1
            end=hi
        elif start is not None:
            single+=start==end;start=end=None
    if start is not None:single+=start==end
    return dict(coordinate_width=str(width),component_count=n,singleton_count=single)

def audit(q):
    exact(q,('coexistence_request','coexistence_stdout_sha256','interval'));check(len(canon(q))<=MAX)
    req=q['coexistence_request'];exact(req,('named_request','named_receipt_sha256','query_names'))
    p=pin(q['coexistence_stdout_sha256']);v=q['interval'];exact(v,('lower','upper','lower_closed','upper_closed'))
    lo,hi=decimal(v['lower']),decimal(v['upper']);lc,uc=v['lower_closed'],v['upper_closed']
    check(type(lc) is bool and type(uc) is bool and (lo<hi or lo==hi and lc and uc))
    i,h=actual(req,p)
    check(i['schema']=='pocket.lattice.l18.named_query_coexistence.v1' and h['schema']=='pocket.lattice.l18.named_pair_support.v1' and i['input_sha256']==sha(canon(req)) and h['input_sha256']==sha(canon(req['named_request'])) and i['named_receipt_sha256']==req['named_receipt_sha256'])
    names=sorted(req['query_names']);orders=h['query_bit_order'];check(names==i['query_bit_order'])
    named=req['named_request'];f=named['paired'];pairs={(x['old_group_id'],x['new_group_id']) for x in f['group_pairs']}
    queries={r['name']:{(x['old_group_id'],x['new_group_id']) for x in r['pairs']} for r in named['queries']}
    profiles={x['name']:x for x in h['query_profiles']};check(sorted(queries)==orders and set(profiles)==set(orders) and all(n in queries for n in names))
    old,new=[model(f['version_request'][s]['frontier_request']) for s in ('old','new')]
    xs=sorted({x for _,a,b in old+new for x in (a,b)})
    check(xs and 2*len(xs)-1==i['atom_count']==h['atom_count']<=511)
    hull=h['common_finite_hull'];check(Fraction(hull['lower'])==xs[0] and Fraction(hull['upper'])==xs[-1])
    def support(x):
        o={g for g,a,b in old if a<=x<=b};n={g for g,a,b in new if a<=x<=b}
        present={(a,b) for a,b in pairs if a in o and b in n}
        ok={k for k,ps in queries.items() if ps<=present}
        mask=sum(1<<j for j,k in enumerate(orders) if k in ok)
        # Match actual H exact open/closed support masks and profiles.
        hits=[r['mask'] for r in h['occupied_masks'] if any(contains(z,x) for z in r['regions'])]
        check(hits==[mask] and all((k in ok)==any(contains(z,x) for z in profiles[k]['regions']) for k in orders))
        return ok
    original=atoms(xs,True,True);global_ok=any(set(names)<=support(x) for _,_,x in original)
    full=(1<<len(names))-1
    check(global_ok==any(r['mask']==full for r in i['maximal_coexistent']) and global_ok==(not any((m&full)==m for m in i['minimal_noncoexistent_masks'])))
    inside=lo>=xs[0] and hi<=xs[-1]
    a,b=max(lo,xs[0]),min(hi,xs[-1]);ac=(a!=lo or lc);bc=(b!=hi or uc)
    usable=a<b or a==b and ac and bc
    if usable:
        cuts=sorted({a,b}|{x for x in xs if a<x<b});rows=atoms(cuts,ac,bc);check(rows and len(rows)<=513)
        oks=[support(x) for _,_,x in rows]
    else:rows=[];oks=[]
    def summarize(predicate):
        if not rows:return dict(in_hull_support_nonempty=None,in_hull_contained=None,whole_interval_contained=None,support=None,gap=None)
        flags=[predicate(o) for o in oks];s=stats(rows,flags);g=stats(rows,[not x for x in flags])
        check(Fraction(s['coordinate_width'])+Fraction(g['coordinate_width'])==b-a)
        return dict(in_hull_support_nonempty=any(flags),in_hull_contained=all(flags),whole_interval_contained=all(flags) if inside else None,support=s,gap=g)
    allr=summarize(lambda o:set(names)<=o)
    check(not allr['in_hull_support_nonempty'] or global_ok)
    return dict(schema='pocket.lattice.l18.named_interval_containment.v1',input_sha256=sha(canon(q)),coexistence_stdout_sha256=p,
       hull_status='inside' if inside else 'partial' if usable else 'outside',in_hull_nonempty=usable,requested_coordinate_width=str(hi-lo),
       in_hull_coordinate_width=str(b-a) if usable else None,queries=[dict(query_ordinal=j,**summarize(lambda o,n=n:n in o)) for j,n in enumerate(names)],
       all_nominated=allr,global_coexistence=global_ok,
       scope='Exact mathematical named support inside supplied finite hull only; outside unknown, no actual measurement or preferred interval.',
       source_truth_verified=False,source_ranking_performed=False,coordinate_selected=False,group_equivalence_inferred=False)
def main():
    try:
        check(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX+1);check(len(raw)<=MAX)
        out=canon(audit(parse(raw)))+b'\n';check(len(out)<=65536)
    except (ValueError,TypeError,KeyError,IndexError,UnicodeError,OverflowError,RecursionError,OSError,ZeroDivisionError,subprocess.SubprocessError):sys.stderr.buffer.write(ERROR);return 2
    sys.stdout.buffer.write(out);return 0
if __name__=='__main__':raise SystemExit(main())
