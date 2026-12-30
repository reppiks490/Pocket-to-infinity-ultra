"""Deterministic independent oracle and negative checks; emits exact portable/Worker parity cases."""
from collections import Counter
from itertools import permutations, combinations
import json, random, sys, time
from pathlib import Path
root=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root/'execution-bridge'))
from pocket_executor import Executor
rng=random.Random(81764)
e=Executor(lambda *a: (_ for _ in ()).throw(AssertionError("Unexpected network call")))
cases=[]
def run(route,args):
    assert e.describe(route)["status"]=="BOUND_ROUTE"
    assert e.run(route,args,"plan")["status"]=="READY_TO_TEST"
    got=e.run(route,args,"execute")
    assert got["status"]=="EXECUTED",(route,args,got)
    cases.append(dict(route=route,args=args,result=got["result"],status="EXECUTED"))
    return got["result"]
def reject(route,args):
    for mode in ["plan","execute"]:
        got=e.run(route,args,mode)
        assert got["status"]=="REFUSED" and not got["attempted"],got
    cases.append(dict(route=route,args=args,status="REFUSED"))
def closure(n,edges,undirected=False,remove=None):
    a=[[False]*n for _ in range(n)]
    for i in range(n):
        if i!=remove:a[i][i]=True
    for i,j in edges:
        if remove not in (i,j):
            a[i][j]=True
            if undirected:a[j][i]=True
    for k in range(n):
        for i in range(n):
            if a[i][k]:
                for j in range(n):a[i][j]|=a[k][j]
    return a
def comp_count(n,edges,remove=None):
    a=closure(n,edges,True,remove)
    return sum(i!=remove and not any(a[i][j] for j in range(i)) for i in range(n))
for trial in range(30):
    n=rng.randrange(2,8)
    edges=[[i,j] for i in range(n) for j in range(n) if rng.random()<.23]
    a=closure(n,edges); result=run("graph.scc",{"nodes":n,"edges":edges})
    labels=result["component_of"];assert len(labels)==n
    assert all((labels[i]==labels[j])==(a[i][j] and a[j][i]) for i in range(n) for j in range(n))
    assert sorted(x for g in result["components"] for x in g)==list(range(n))
    assert result["condensation_edges"]==sorted([list(x) for x in {(labels[i],labels[j]) for i,j in edges if labels[i]!=labels[j]}])
    order=list(range(n));rng.shuffle(order); dag=[[i,j] for q,i in enumerate(order) for j in order[q+1:] if rng.random()<.45]
    reduced=run("graph.transitive_reduction",{"nodes":n,"edges":dag})["edges"]
    assert all(x in dag for x in reduced) and closure(n,reduced)==closure(n,dag)
    assert all(not closure(n,[x for x in reduced if x!=y])[y[0]][y[1]] for y in reduced)
    es=[[i,j,rng.randrange(6)] for i,j in edges]
    got=run("graph.minimum_cut",{"nodes":n,"edges":es,"source":0,"sink":n-1})
    cut=min(sum(k for i,j,k in es if i in side and j not in side) for bits in range(1<<(n-2)) for side in [{0}|{i+1 for i in range(n-2) if bits>>i&1}])
    assert got["flow"]==cut==sum(c for i,j,c in got["cut_edges"])
    assert 0 in got["source_side"] and n-1 in got["sink_side"]
    und=[[i,j] for i,j in combinations(range(n),2) if rng.random()<.4]
    r=run("graph.articulation",{"nodes":n,"edges":und});count=comp_count(n,und)
    assert r==dict(articulation_points=[i for i in range(n) if comp_count(n,und,i)>count],bridges=[x for x in und if comp_count(n,[y for y in und if y!=x])>count])
    r=run("graph.greedy_coloring",{"nodes":n,"edges":und})
    assert all(r["colors"][i]!=r["colors"][j] for i,j in und)
    assert not r["optimality_proven"] and r["colors_used"]==1+max(r["colors"])
    # Construct a valid trail, shuffle its edges, and prove the returned walk uses precisely the multiset.
    seq=[rng.randrange(n) for _ in range(rng.randrange(2,25))]; walk=[list(x) for x in zip(seq,seq[1:])];rng.shuffle(walk)
    r=run("graph.euler_trail",{"nodes":n,"edges":walk});assert r["exists"]
    assert Counter(map(tuple,walk))==Counter(zip(r["trail"],r["trail"][1:]))
    c=[[rng.randrange(-8,12) for _ in range(n)]for i in range(n)]
    r=run("optimize.assignment",{"costs":c})
    assert sorted(r["assignment"])==list(range(n))
    assert r["cost"]==sum(c[i][j] for i,j in enumerate(r["assignment"]))==min(sum(c[i][j] for i,j in enumerate(p)) for p in permutations(range(n)))
    intervals=[[x:=rng.randrange(-5,8),x+rng.randrange(1,8)]for _ in range(rng.randrange(1,15))]
    r=run("optimize.interval_partition",{"intervals":intervals})
    assert r["resource_count"]==max(sum(x<=t<y for x,y in intervals) for t in range(-5,15))
    assert all(not(max(x,u)<min(y,v)) or r["allocations"][i]!=r["allocations"][j] for i,(x,y) in enumerate(intervals) for j,(u,v) in enumerate(intervals) if i<j)
# Refusals individually verified across modes.
for route,args in [
("graph.scc",{"nodes":129,"edges":[]}),
("graph.scc",{"nodes":3,"edges":[[0,3]]}),
("graph.scc",{"nodes":True,"edges":[]}),
("graph.transitive_reduction",{"nodes":2,"edges":[[0,1],[1,0]]}),
("graph.minimum_cut",{"nodes":2,"edges":[[0,1,-1]],"source":0,"sink":1}),
("graph.minimum_cut",{"nodes":2,"edges":[],"source":0,"sink":0}),
("graph.articulation",{"nodes":2,"edges":[[0,0]]}),
("graph.euler_trail",{"nodes":2,"edges":[[0,1,2]]}),
("graph.greedy_coloring",{"nodes":2,"edges":[[0,0]]}),
("optimize.assignment",{"costs":[[1,2],[3]]}),
("optimize.assignment",{"costs":[[1000001]]}),
("optimize.interval_partition",{"intervals":[[1,1]]}),
("optimize.interval_partition",{"intervals":[[3,1]]}),
("graph.scc",{"nodes":2,"edges":[],"other":1}),
]:reject(route,args)
# Exact edge conditions and deterministic repeats.
assert not run("graph.euler_trail",{"nodes":4,"edges":[[0,1],[1,0],[2,3],[3,2]]})["exists"]
assert run("graph.minimum_cut",{"nodes":3,"edges":[],"source":0,"sink":2})["flow"]==0
assert run("optimize.interval_partition",{"intervals":[]})["resource_count"]==0
assert run("optimize.assignment",{"costs":[[0,0],[0,0]]})=={"cost":0,"assignment":[0,1]}
# Large bounded boundary sizes; analytically known reference results.
t0=time.monotonic()
assert run("graph.scc",{"nodes":128,"edges":[[i,(i+1)%128] for i in range(128)]})["components"]==[list(range(128))]
assert run("graph.transitive_reduction",{"nodes":128,"edges":[[i,i+1]for i in range(127)]+[[i,i+2]for i in range(126)]})["edges"]==[[i,i+1]for i in range(127)]
assert run("graph.articulation",{"nodes":128,"edges":[[i,i+1]for i in range(127)]})["articulation_points"]==list(range(1,127))
assert run("graph.minimum_cut",{"nodes":128,"edges":[[i,i+1,1000000]for i in range(127)],"source":0,"sink":127})["flow"]==1000000
assert run("optimize.assignment",{"costs":[[0 if i==j else 1 for j in range(40)]for i in range(40)]})["cost"]==0
assert run("optimize.interval_partition",{"intervals":[[i,i+256]for i in range(256)]})["resource_count"]==256
stress_seconds=time.monotonic()-t0
out=root/"p11-parity.json";out.write_text(json.dumps(cases,separators=(',',':')))
print("Independent oracle checks:",sum(c["status"]=="EXECUTED" for c in cases),"refusals:",sum(c["status"]=="REFUSED" for c in cases),"stress seconds:",round(stress_seconds,3))
