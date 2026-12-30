import itertools,random,json
from pocket_executor import Executor
from workflow import run_workflow
rng=random.Random(1605);e=Executor(lambda *a:(_ for _ in ()).throw(AssertionError('no network')));G='graph.tree_path_queries';P='optimize.mutual_pairing_plan'
def tree_oracle(a):
 adj={i:{}for i in range(a['nodes'])}
 for i,j,w in a['edges']:adj[i][j]=w;adj[j][i]=w
 def path(i,j):
  stack=[(i,[i],0)]
  while stack:
   u,p,w=stack.pop()
   if u==j:return p,w
   for v,c in adj[u].items():
    if v not in p:stack.append((v,p+[v],w+c))
  raise AssertionError('disconnected')
 result=[]
 for l,r in a['queries']:
  p,w=path(l,r);pl,_=path(a['root'],l);pr,_=path(a['root'],r);co=[i for i,j in zip(pl,pr)if i==j][-1]
  result.append({'left':l,'right':r,'ancestor':co,'edge_distance':len(p)-1,'weighted_distance':w,'path':p,'left_is_ancestor':l==co,'right_is_ancestor':r==co})
 return {'root':a['root'],'queries':result,'scope':'SUPPLIED_WEIGHTED_TREE_ONLY'}
def pairing_oracle(a):
 edges=sorted((min(i,j),max(i,j),w)for i,j,w in a['edges']);candidates=[]
 for k in range(a['items']//2+1):
  for combo in itertools.combinations(edges,k):
   ids=[x for i,j,w in combo for x in [i,j]]
   if len(ids)!=len(set(ids)):continue
   candidates.append((-sum(w for i,j,w in combo),-k,tuple((i,j)for i,j,w in combo),combo))
 v,c,_,pairs=min(candidates);used={x for i,j,w in pairs for x in [i,j]}
 return {'total_value':-v,'pair_count':-c,'pairs':[{'left':i,'right':j,'value':w}for i,j,w in pairs],'unmatched':[i for i in range(a['items'])if i not in used],'scope':'SUPPLIED_COMPATIBILITY_ONLY'}
cases=[];examples=json.load(open('galaxy/examples.json'))
def add(r,a,want=None):
 if want is None:want=(tree_oracle if r==G else pairing_oracle)(a)
 z=e.run(r,a,'execute');assert z['status']=='EXECUTED' and z['result']==want,(a,z,want);cases.append({'route':r,'args':a,'expected':want})
for _ in range(120):
 n=rng.randrange(1,18);edges=[[i,rng.randrange(i),rng.randrange(100)]for i in range(1,n)];rng.shuffle(edges)
 add(G,{'nodes':n,'root':rng.randrange(n),'edges':edges,'queries':[[rng.randrange(n),rng.randrange(n)]for _ in range(8)]})
 n=rng.randrange(1,8);edges=[[i,j,rng.randrange(7)]for i in range(n)for j in range(i+1,n)if rng.random()<.55];rng.shuffle(edges)
 add(P,{'items':n,'edges':edges})
for r in [G,P]:add(r,examples[r])
add(G,{'nodes':128,'root':0,'edges':[[i,i+1,1]for i in range(127)],'queries':[[0,127],[127,63],[64,64]]})
add(P,{'items':16,'edges':[[i,j,1]for i in range(16)for j in range(i+1,16)]},{'total_value':8,'pair_count':8,'pairs':[{'left':i,'right':i+1,'value':1}for i in range(0,16,2)],'unmatched':[],'scope':'SUPPLIED_COMPATIBILITY_ONLY'})
bad=[]
for r,k,v in [(G,'root',99),(G,'nodes',True),(G,'edges',[[0,1,1],[1,2,1],[2,0,1],[3,4,1]]),(G,'queries',[[0,8]]),(G,'edges',[[0,1,1],[1,0,1],[1,3,1],[1,4,1]]),(P,'items',17),(P,'edges',[[0,0,1]]),(P,'edges',[[0,1,3],[1,0,4]]),(P,'edges',[[0,1,-1]])]:
 a={**examples[r],k:v};assert e.run(r,a,'execute')['status']=='REFUSED';bad.append({'route':r,'args':a})
work=[]
for r,path,cols,csv in [(G,'/queries',['left','right','ancestor','weighted_distance'],'left,right,ancestor,weighted_distance\n3,4,1,7\n2,4,0,9\n1,3,1,5\n'),(P,'/pairs',['left','right','value'],'left,right,value\n0,2,10\n1,3,9\n')]:
 steps=[{'id':'plan','route':r,'arguments':examples[r]},{'id':'table','route':'data.csv_render','arguments':{'rows':{'$ref':'plan','path':path},'columns':cols}}]
 c={'outputs':[{'name':'plan','step':'plan','path':''},{'name':'csv','step':'table','path':'/text'}]}
 w=run_workflow(e,steps,'execute',c);assert w['status']=='WORKFLOW_EXECUTED' and w['outputs'][1]['value']==csv,(r,w);work.append({'steps':steps,'controls':c,'outputs':w['outputs']})
print(json.dumps({'cases':cases,'controls':bad,'workflows':work,'summary':{'valid':len(cases),'invalid':len(bad),'workflows':len(work)}},indent=2))
