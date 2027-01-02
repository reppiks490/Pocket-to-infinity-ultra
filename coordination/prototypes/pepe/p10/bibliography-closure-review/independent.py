import random,json
from reference_coverage import evaluate
rng=random.Random(10707);roots_n=edges=cycles=0
for i in range(384):
 n=rng.randrange(1,36);ids=[f"id-{j}" for j in range(n)];missing=["missing-a","雪"];allids=ids+missing
 graph={k:[rng.choice(allids) for _ in range(rng.randrange(0,10))] for k in ids}
 # Reference bitset closure with bounded repeated reachability expansion.
 index={v:j for j,v in enumerate(allids)}
 bits=[sum(1<<index[v] for v in set(graph.get(k,[]))) for k in allids]
 for step in range(len(allids)):
  prev=bits[:]
  for j,b in enumerate(prev):
   for t,c in enumerate(prev):
    if (b>>t)&1:bits[j]|=c
  if bits==prev:break
 roots=rng.sample(allids,min(len(allids),16));rows=[dict(id=k,references=v) for k,v in graph.items()];rng.shuffle(rows)
 z=evaluate(dict(records=rows,roots=roots));assert z["record_count"]==len(ids);assert z["unique_reference_edges"]==sum(len(set(v)) for v in graph.values())
 for result,root in zip(z["roots"],roots):
  reach=bits[index[root]]|(1<<index[root]);known=sorted(k for k in ids if reach&(1<<index[k]));absent=sorted(k for k in missing if reach&(1<<index[k]));cyclic=[k for k in known if bits[index[k]]&(1<<index[k])]
  assert result["root"]==root and result["known"]==known and result["missing"]==absent and result["cycle_members"]==cyclic
  cycles+=len(cyclic);roots_n+=1
 edges+=z["unique_reference_edges"]
print(json.dumps(dict(graphs=384,roots=roots_n,edges=edges,cycle_members=cycles,seed=10707,reference="independent bitset closure")))
