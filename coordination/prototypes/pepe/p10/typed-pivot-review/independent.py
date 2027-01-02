import random,json
from typed_pivot import evaluate
rng=random.Random(10401);pool=[None,False,True,0,1,-3,"0","1","é","e\u0301","雪",""]
def identity(row,k):
 return (0,) if k not in row else (1,type(row[k]).__name__,row[k])
def desc(k):return dict(state="missing" if k[0]==0 else "null" if k[1]=="NoneType" else "value",value=None if k[0]==0 else k[2])
total=0;collisions=0
for i in range(384):
 rows=[{f:rng.choice(pool) for f in ("r","c","v","extra") if rng.randrange(5)} for _ in range(rng.randrange(0,100))]
 x=[];y=[];lookup={}
 for j,r in enumerate(rows):
  a=identity(r,"r");b=identity(r,"c")
  if a not in x:x.append(a)
  if b not in y:y.append(b)
  lookup.setdefault((x.index(a),y.index(b)),[]).append(dict(source_index=j,**desc(identity(r,"v"))))
 z=evaluate(dict(records=rows,row_field="r",column_field="c",value_field="v"))
 assert z["row_axis"]==[desc(k) for k in x] and z["column_axis"]==[desc(k) for k in y]
 assert z["cells"]==[dict(row=a,column=b,status="collision" if len(v)>1 else "unique",observations=v) for (a,b),v in sorted(lookup.items())]
 assert z["source_rows"]==len(rows) and z["unobserved_cell_count"]==len(x)*len(y)-len(lookup)
 cc=sum(len(v)>1 for v in lookup.values());assert z["collision_cell_count"]==cc;collisions+=cc;total+=len(rows)
 assert sorted(o["source_index"] for c in z["cells"] for o in c["observations"])==list(range(len(rows)))
# axis edge, distinct typed zero and bool; retain collisions without filling
rows=[{"r":i,"c":False,"v":None} for i in range(64)]
z=evaluate(dict(records=rows,row_field="r",column_field="c",value_field="v"));assert len(z["row_axis"])==64
print(json.dumps(dict(cases=384,rows=total,collisions=collisions,seed=10401,axis_boundary=64)))
