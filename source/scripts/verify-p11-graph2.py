"""Independent brute force and BFS oracle; cross-runtime exact values."""
from pathlib import Path
import random,json,sys
from collections import deque
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'execution-bridge'))
from pocket_executor import Executor
e=Executor(lambda *a: (_ for _ in ()).throw(AssertionError("Unexpected network")))
rng=random.Random(81765);cases=[]
def run(route,args,want=None):
    assert e.run(route,args,"plan")["status"]=="READY_TO_TEST"
    got=e.run(route,args,"execute");assert got["status"]=="EXECUTED",got
    if want is not None:assert got["result"]==want,(route,args,got,want)
    cases.append(dict(route=route,args=args,status="EXECUTED",result=got["result"]))
    return got["result"]
def refuse(route,args):
    for m in ["plan","execute"]:
        got=e.run(route,args,m);assert got["status"]=="REFUSED" and not got["attempted"],got
    cases.append(dict(route=route,args=args,status="REFUSED"))
for _ in range(70):
    n=rng.randrange(1,8);weights=[rng.randrange(-5,6) for i in range(n)]
    edges=[[i,j,rng.randrange(0,7)+weights[j]-weights[i]] for i in range(n) for j in range(n) if rng.random()<.32]
    # Bellman-Ford snapshot relaxation independently handles signed paths.
    answer=[]
    for s in range(n):
        d=[None]*n;d[s]=0
        for k in range(n-1):
            nxt=d.copy()
            for i,j,w in edges:
                if d[i] is not None and (nxt[j] is None or d[i]+w<nxt[j]):nxt[j]=d[i]+w
            d=nxt
        answer.append(d)
    run("graph.all_pairs_distance",{"nodes":n,"edges":edges},{"distances":answer})
    order=list(range(n));rng.shuffle(order);edges=[[i,j] for q,i in enumerate(order) for j in order[q+1:] if rng.random()<.5]
    s=rng.randrange(n);counts=[0]*n
    # Enumerate every path recursively, unlike the implementation's DP.
    def walk(i):
        counts[i]+=1
        for u,v in edges:
            if u==i:walk(v)
    walk(s);run("graph.dag_path_counts",{"nodes":n,"edges":edges+edges[:2],"source":s},{"source":s,"path_counts":list(map(str,counts))})
    coins=sorted(set(rng.sample(range(1,16),rng.randrange(1,7))));t=rng.randrange(0,70)
    q=deque([(0,0)]);seen={0};want=None
    while q:
        value,k=q.popleft()
        if value==t:want=k;break
        for c in coins:
            v=value+c
            if v<=t and v not in seen:seen.add(v);q.append((v,k+1))
    got=run("optimize.coin_change",{"coins":coins,"target":t})
    assert got["count"]==want and got["possible"]==(want is not None)
    if want is not None:assert sum(got["coins"])==t and len(got["coins"])==want and all(c in coins for c in got["coins"])
# Exact large count outside IEEE754; chain with two per layer.
edges=[[0,1],[0,2]]+[[i,j] for k in range(1,61) for i in (2*k-1,2*k) for j in (2*k+1,2*k+2)]
result=run("graph.dag_path_counts",{"nodes":123,"edges":edges,"source":0})
assert result["path_counts"][-1]==str(2**60)
assert run("optimize.coin_change",{"coins":[1,7,11],"target":10000})["count"]==910
result=run("graph.all_pairs_distance",{"nodes":80,"edges":[[i,i+1,-1000000] for i in range(79)]})
assert result["distances"][0][-1]==-79000000
for route,args in [
 ("graph.all_pairs_distance",{"nodes":2,"edges":[[0,1,-2],[1,0,1]]}),
 ("graph.all_pairs_distance",{"nodes":3,"edges":[[2,2,-1]]}),
 ("graph.all_pairs_distance",{"nodes":81,"edges":[]}),
 ("graph.all_pairs_distance",{"nodes":2,"edges":[[0,2,1]]}),
 ("graph.all_pairs_distance",{"nodes":2,"edges":[[0,1,True]]}),
 ("graph.dag_path_counts",{"nodes":2,"edges":[[0,1],[1,0]],"source":0}),
 ("graph.dag_path_counts",{"nodes":2,"edges":[[1,1]],"source":0}),
 ("graph.dag_path_counts",{"nodes":2,"edges":[],"source":2}),
 ("optimize.coin_change",{"coins":[0,1],"target":2}),
 ("optimize.coin_change",{"coins":[1],"target":10001}),
 ("optimize.coin_change",{"coins":[True],"target":2}),
 ("optimize.coin_change",{"coins":[1],"target":2,"extra":1})]:refuse(route,args)
(root/'p11-graph2-parity.json').write_text(json.dumps(cases,separators=(',',':')))
print("Independent Python oracles:",sum(c["status"]=="EXECUTED" for c in cases),"positive,",sum(c["status"]=="REFUSED" for c in cases),"negative")
