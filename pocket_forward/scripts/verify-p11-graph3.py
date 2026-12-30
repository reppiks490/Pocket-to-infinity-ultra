import random,json,sys,pathlib,itertools,functools
from collections import deque
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'execution-bridge'))
from pocket_executor import Executor
rng=random.Random(1103);e=Executor(lambda *a:(_ for _ in ()).throw(AssertionError('network')));cases=[]
def run(r,a):
 assert e.run(r,a,'plan')['status']=='READY_TO_TEST';v=e.run(r,a,'execute');assert v['status']=='EXECUTED',v
 assert e.run(r,a,'execute')['result']==v['result'];cases.append(dict(route=r,args=a,result=v['result'],status='EXECUTED'));return v['result']
def reject(r,a):
 for m in ['plan','execute']:
  v=e.run(r,a,m);assert v['status']=='REFUSED' and not v['attempted'],v
 cases.append(dict(route=r,args=a,status='REFUSED'))
def reach(n,edges,s,skip=None,directed=True):
 if s==skip:return set()
 seen={s};q=[s]
 for i in q:
  for u,v in edges:
   if i==u and v!=skip and v not in seen:seen.add(v);q.append(v)
   if not directed and i==v and u!=skip and u not in seen:seen.add(u);q.append(u)
 return seen
@functools.lru_cache(None)
def merge_opt(w):
 if len(w)<=1:return 0
 return min(w[i]+w[j]+merge_opt(tuple(sorted([x for k,x in enumerate(w) if k not in (i,j)]+[w[i]+w[j]]))) for i in range(len(w)) for j in range(i+1,len(w)))
for t in range(24):
 n=rng.randint(2,7);edges=[[i,j] for i in range(n) for j in range(i+1,n) if rng.random()<.4]
 r=run('graph.bipartite',{'nodes':n,'edges':edges});possible=any(all((bits>>i&1)!=(bits>>j&1) for i,j in edges) for bits in range(1<<n));assert r['bipartite']==possible
 if possible:assert all(r['colors'][i]!=r['colors'][j] for i,j in edges)
 r=run('graph.core_numbers',{'nodes':n,'edges':edges});core=[0]*n
 for bits in range(1,1<<n):
  S=[i for i in range(n) if bits>>i&1];k=min(sum(int(i in (u,v) and u in S and v in S) for u,v in edges) for i in S)
  for i in S:core[i]=max(core[i],k)
 assert r=={'core_numbers':core,'degeneracy':max(core)}
 de=[[i,j] for i in range(n) for j in range(n) if i!=j and rng.random()<.3];s=rng.randrange(n)
 r=run('graph.dominators',{'nodes':n,'edges':de,'source':s});R=reach(n,de,s)
 dom=[[j for j in range(n) if i not in reach(n,de,s,j)] if i in R else [] for i in range(n)]
 assert r['dominators']==dom,(r,dom)
 for i,D in enumerate(dom):
  cand=set(D)-{i};want=next((j for j in cand if set(dom[j])==cand),None);assert r['immediate'][i]==want
 tree=[[rng.randrange(i),i] for i in range(1,n)];r=run('graph.tree_diameter',{'nodes':n,'edges':tree})
 dist=[]
 for i in range(n):
  d={i:0};q=[i]
  for u in q:
   for a,b in tree:
    v=b if a==u else a if b==u else None
    if v is not None and v not in d:d[v]=d[u]+1;q.append(v)
  dist.append(max(d.values()))
 assert r['diameter']==max(dist)==len(r['path'])-1 and all(sorted(x) in [sorted(e) for e in tree] for x in zip(r['path'],r['path'][1:]))
 m=min(n,5);p=[rng.sample(range(m),m) for _ in range(m)];q=[rng.sample(range(m),m) for _ in range(m)]
 r=run('optimize.stable_matching',{'proposers':p,'receivers':q})['proposer_to_receiver']
 def stable(a):return not any(p[i].index(j)<p[i].index(a[i]) and q[j].index(i)<q[j].index(a.index(j)) for i in range(m) for j in range(m))
 allstable=[v for v in itertools.permutations(range(m)) if stable(v)];assert stable(r) and all(p[i].index(r[i])<=p[i].index(v[i]) for v in allstable for i in range(m))
 a=[rng.randrange(10) for i in range(n)];k=rng.randrange(1,n+1);r=run('optimize.contiguous_partition',{'values':a,'groups':k});cost=lambda c:max(sum(a[i:j]) for i,j in zip(c,c[1:]))
 assert r['max_sum']==min(cost((0,*c,n)) for c in itertools.combinations(range(1,n),k-1))==cost(r['boundaries'])
 w=[rng.randrange(1,10) for _ in range(n)];r=run('optimize.huffman_lengths',{'weights':w});assert r['weighted_cost']==merge_opt(tuple(sorted(w))) and sum(2**(-l) for l in r['lengths'])==1
 a=[rng.randrange(-5,6) for _ in range(n)];r=run('optimize.longest_increasing_subsequence',{'values':a});opts=[tuple(i for i in range(n) if bits>>i&1) for bits in range(1<<n)];best=min((x for x in opts if all(a[i]<a[j] for i,j in zip(x,x[1:]))),key=lambda x:(-len(x),x))
 assert r['indices']==list(best)
# max bounds stress deterministic
n=128;edges=[[i,i+1] for i in range(n-1)]
assert run('graph.tree_diameter',{'nodes':n,'edges':edges})['diameter']==127
assert run('graph.core_numbers',{'nodes':n,'edges':edges})['degeneracy']==1
assert run('graph.bipartite',{'nodes':n,'edges':edges})['bipartite']
assert run('graph.dominators',{'nodes':n,'edges':edges,'source':0})['immediate'][-1]==126
assert run('optimize.contiguous_partition',{'values':[1]*128,'groups':32})['max_sum']==4
assert run('optimize.huffman_lengths',{'weights':[1]*256})['weighted_cost']==2048
assert run('optimize.longest_increasing_subsequence',{'values':list(range(256))})['length']==256
assert run('optimize.stable_matching',{'proposers':[list(range(40))]*40,'receivers':[list(range(40))]*40})['proposer_to_receiver']==list(range(40))
for c in json.loads((root/'execution-bridge/galaxy-cases.json').read_text())[-8:]:reject(c['route'],c['invalid'])
for r,a in [
('graph.bipartite',{'nodes':129,'edges':[]}),('graph.core_numbers',{'nodes':2,'edges':[[1,1]]}),('graph.tree_diameter',{'nodes':4,'edges':[[0,1],[1,2],[2,0]]}),('graph.dominators',{'nodes':2,'edges':[[0,1]],'source':True}),
('optimize.contiguous_partition',{'values':[1]*129,'groups':2}),('optimize.huffman_lengths',{'weights':[1]*257}),('optimize.longest_increasing_subsequence',{'values':[1.5]}),('optimize.stable_matching',{'proposers':[[0],[0]],'receivers':[[0,1],[0,1]]})]:reject(r,a)
(root/'p11-graph3-parity.json').write_text(json.dumps(cases,separators=(',',':')))
print('Independent exact oracle:',sum(c['status']=='EXECUTED' for c in cases),'positive',sum(c['status']=='REFUSED' for c in cases),'negative, repeatedly deterministic')
