from typed_unpivot import evaluate
from test_typed_unpivot import pivot
import json,random,copy,hashlib
r=random.Random(100412)
pool=[None,False,True,0,1,-1,9007199254740991,-9007199254740991,"0","true","é","e\u0301","雪","", "😀"]
def encode(rows):return json.dumps(rows,ensure_ascii=True,sort_keys=True,separators=(",",":"))
nrows=ncells=0
for k in range(384):
 rows=[{f:r.choice(pool) for f in ("r","c","v") if r.randrange(5)} for _ in range(r.randrange(1,257))]
 # Axes are independently ordered by reverse typed encoding; output must not depend on axis order.
 def desc(row,k):return dict(state="missing" if k not in row else "null" if row[k] is None else "value",value=row.get(k))
 def iden(row,k):return encode(desc(row,k))
 ax=sorted({iden(x,"r") for x in rows},reverse=True);ay=sorted({iden(x,"c") for x in rows},reverse=True)
 grouped={}
 for i,x in enumerate(rows):grouped.setdefault((ax.index(iden(x,"r")),ay.index(iden(x,"c"))),[]).append(dict(source_index=i,**desc(x,"v")))
 cells=[dict(row=i,column=j,status="unique" if len(v)==1 else "collision",observations=list(reversed(v))) for (i,j),v in grouped.items()]
 r.shuffle(cells);q=dict(row_axis=list(map(json.loads,ax)),column_axis=list(map(json.loads,ay)),cells=cells,source_rows=len(rows),row_field="r",column_field="c",value_field="v")
 z=evaluate(q);assert encode(z["records"])==encode(rows) and z["source_rows"]==len(rows)
 nrows+=len(rows);ncells+=len(cells)
b=pivot([{"r":False,"c":0,"v":True},{"r":0,"c":False}])
bad=[{},dict(b,source_rows=3),dict(b,row_field="v"),dict(b,row_axis=b["row_axis"]*2),dict(b,cells=[]),dict(b,cells=b["cells"]*2)]
for field,v in [("row",True),("column",-1),("status","collision")]:
 a=copy.deepcopy(b);a["cells"][0][field]=v;bad.append(a)
for a in bad:
 try:evaluate(a)
 except ValueError:continue
 raise AssertionError("accepted invalid")
print(json.dumps(dict(pivots=384,projected_rows=nrows,nonempty_cells=ncells,refusals=len(bad),source_sha256=hashlib.sha256(open("typed_unpivot.py","rb").read()).hexdigest(),test_sha256=hashlib.sha256(open("test_typed_unpivot.py","rb").read()).hexdigest())))
