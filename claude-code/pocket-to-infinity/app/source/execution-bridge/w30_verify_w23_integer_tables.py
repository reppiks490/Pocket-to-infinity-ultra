import json,pathlib,random,copy
from pocket_executor import Executor
E=Executor();assert len(E.routes)==812
C='data.crossfoot_audit';A='data.largest_remainder_allocate';cases=[]
def ck(route,a,expected=None,status='EXECUTED'):
 r=E.run(route,a,'execute');assert r['status']==status,(route,a,r)
 if status=='REFUSED':assert not r['attempted']
 else:
  for k,v in (expected or {}).items():assert r['result'][k]==v,(k,r)
 cases.append({'route':route,'arguments':copy.deepcopy(a),'status':status,'result':r.get('result')})
base={'matrix':[[10,-2],[3,4]],'reported_rows':[8,7],'reported_columns':[13,2],'reported_grand':15}
ck(C,base,{'valid':True,'grand_total':15,'issues':[]})
ck(C,{**base,'reported_rows':[7,8]}, {'valid':False,'reported_totals_self_consistent':True,'issues':[{'axis':'row','index':0,'expected':8,'reported':7,'difference':-1},{'axis':'row','index':1,'expected':7,'reported':8,'difference':1}]})
ck(C,{**base,'reported_columns':[12,2],'reported_grand':14},{'valid':False,'reported_totals_self_consistent':False})
ck(C,{'matrix':[[0]],'reported_rows':[0],'reported_columns':[0],'reported_grand':0},{'valid':True})
ck(C,{'matrix':[[1000000000]*20]*20,'reported_rows':[20000000000]*20,'reported_columns':[20000000000]*20,'reported_grand':400000000000},{'valid':True,'grand_total':400000000000})
for a in [{**base,'matrix':[[1],[2,3]]},{**base,'reported_rows':[8]},{**base,'matrix':[[True,2],[3,4]]},{**base,'reported_grand':400000000001},{**base,'matrix':[]},{**base,'unexpected':0}]:ck(C,a,status='REFUSED')
ck(A,{'total':10,'weights':[1,1,1]},{'allocations':[4,3,3],'allocated_extra_indices':[0]})
ck(A,{'total':7,'weights':[2,3,5]},{'allocations':[1,2,4]})
ck(A,{'total':0,'weights':[1,5]},{'allocations':[0,0]})
ck(A,{'total':5,'weights':[0,1,0]},{'allocations':[0,5,0]})
ck(A,{'total':1000000,'weights':[1000000]*100},{'allocations':[10000]*100})
for a in [{'total':1,'weights':[0,0]},{'total':1,'weights':[]},{'total':-1,'weights':[1]},{'total':1,'weights':[True]},{'total':1000001,'weights':[1]},{'total':1,'weights':[1.5]},{'total':1,'weights':[1],'extra':1}]:ck(A,a,status='REFUSED')
rng=random.Random(2305)
for _ in range(20):
 n,m=rng.randint(1,8),rng.randint(1,8);mat=[[rng.randint(-1000000000,1000000000) for _ in range(m)] for _ in range(n)];r=list(map(sum,mat));c=list(map(sum,zip(*mat)));g=sum(c);ck(C,{'matrix':mat,'reported_rows':r,'reported_columns':c,'reported_grand':g},{'valid':True,'grand_total':sum(r)});r[0]+=1;ck(C,{'matrix':mat,'reported_rows':r,'reported_columns':c,'reported_grand':g},{'valid':False,'issues':[{'axis':'row','index':0,'expected':r[0]-1,'reported':r[0],'difference':1}]})
 from fractions import Fraction
 w=[rng.randint(1,1000000) for _ in range(rng.randint(1,50))];total=rng.randint(0,1000000);exact=[Fraction(total*x,sum(w)) for x in w];base_alloc=[int(x) for x in exact];extra=total-sum(base_alloc);order=sorted(range(len(w)),key=lambda j:(-(exact[j]-base_alloc[j]),j));expected=base_alloc[:]
 for j in order[:extra]:expected[j]+=1
 ck(A,{'total':total,'weights':w},{'allocations':expected,'allocated_extra_indices':order[:extra]})
pathlib.Path('W30_COMPUTE_W23_PY.json').write_text(json.dumps(cases,indent=2));print(len(cases),'actual Python calls;',sum(c['status']=='EXECUTED' for c in cases),'executed; seeded reference controls included')
