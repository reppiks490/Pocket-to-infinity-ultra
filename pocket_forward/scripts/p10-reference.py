"""Independent reference cases: SQLite left join, set-based missingness, column roundtrip."""
import json,random,sqlite3,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
rng=random.Random(20261228)
cases=[]
def add(route,args,expected):
 cases.append(dict(route=route,args=args,expected=expected))
for n in range(1,17):
 left=[{"id":rng.randrange(10),"v":i} for i in range(n)]
 right=[{"id":i,"info":i*i} for i in rng.sample(range(10),rng.randrange(11))]
 with sqlite3.connect(":memory:") as db:
  db.execute("CREATE TABLE l(pos INTEGER PRIMARY KEY, k INTEGER)")
  db.execute("CREATE TABLE r(k INTEGER PRIMARY KEY, val INTEGER)")
  db.executemany("INSERT INTO l VALUES(?,?)",[(i,r["id"]) for i,r in enumerate(left)])
  db.executemany("INSERT INTO r VALUES(?,?)",[(r["id"],r["info"]) for r in right])
  rows=list(db.execute("SELECT l.pos,r.k,r.val FROM l LEFT JOIN r ON l.k=r.k ORDER BY l.pos"))
  got=[{"left":left[i],"right":None if k is None else dict(id=k,info=v)} for i,k,v in rows]
  matched=sum(k is not None for _,k,_ in rows)
  add("data.lookup_join",dict(left=left,right=right,key="id"),dict(rows=got,matched=matched,unmatched=n-matched))
 columns=["alpha","beta","gamma","delta"]
 table=[{k:rng.choice([None,i,"x",True]) for k in columns if rng.random()<.65} for i in range(n)]
 miss=[[i for i in range(n) if k not in table[i]] for k in columns];nulls=[[i for i in range(n) if k in table[i] and table[i][k] is None] for k in columns]
 matrix=[[sum(table[i].get(k) is None and table[i].get(j) is None for i in range(n)) for j in columns] for k in columns]
 add("data.missing_matrix",dict(rows=table,columns=columns),dict(rows=n,columns=columns,missing=miss,nulls=nulls,pair_unavailable=matrix,complete_rows=sum(all(r.get(k) is not None for k in columns) for r in table)))
 expected=dict(row_count=n,columns=[dict(name=k,values=[r.get(k) for r in table],missing_indices=miss[i]) for i,k in enumerate(columns)])
 # Independent reconstruct check preserves absence and explicit null.
 restored=[{c["name"]:c["values"][i] for c in expected["columns"] if i not in c["missing_indices"]} for i in range(n)]
 assert restored==table
 add("data.columnarize",dict(rows=table,columns=columns),expected)
neg=[
 ("data.schema_infer",{"rows":[{"constructor":1}]}),
 ("data.schema_infer",{"rows":[{"x":1e13}]}),
 ("data.schema_infer",{"rows":[{"x":"\ud800"}]}),
 ("data.schema_infer",{"rows":[{"x":1} for _ in range(1001)]}),
 ("data.schema_validate",{"rows":[],"schema":{"x":{"type":"number","required":1,"nullable":False}},"allow_extra":False}),
 ("data.cast_columns",{"rows":[{"x":"1e-999"}],"types":{"x":"number"}}),
 ("data.cast_columns",{"rows":[{"x":" 1"}],"types":{"x":"integer"}}),
 ("data.cast_columns",{"rows":[{"x":"True"}],"types":{"x":"boolean"}}),
 ("data.lookup_join",{"left":[{"id":None}],"right":[],"key":"id"}),
 ("data.lookup_join",{"left":[{"id":1} for _ in range(1000)],"right":[{"id":1,"payload":"x"*4000}],"key":"id"}),
 ("data.reconcile_keys",{"left":[{"id":True},{"id":True}],"right":[],"key":"id"}),
 ("data.group_robust",{"rows":[{"g":"x","v":"3"}],"group":"g","value":"v"}),
 ("data.columnarize",{"rows":[],"columns":["bad\n"]}),
]
# Typed key equality and absent vs null control.
add("data.lookup_join",{"left":[{"id":True},{"id":1},{"id":"1"}],"right":[{"id":1,"pay":"number"},{"id":"1","pay":"string"}],"key":"id"},{"rows":[{"left":{"id":True},"right":None},{"left":{"id":1},"right":{"id":1,"pay":"number"}},{"left":{"id":"1"},"right":{"id":"1","pay":"string"}}],"matched":2,"unmatched":1})
sys.path.insert(0,str(root/"execution-bridge"))
from pocket_executor import Executor
e=Executor(lambda *a: (_ for _ in ()).throw(AssertionError("no network")))
for c in cases:
 result=e.run(c["route"],c["args"],"execute")
 assert result["status"]=="EXECUTED" and result["result"]==c["expected"],(c,result)
for route,args in neg:
 result=e.run(route,args,"execute")
 assert result["status"]=="REFUSED" and not result["attempted"],(route,result)
(root/"execution-bridge"/"p10-reference-cases.json").write_text(json.dumps({"positive":cases,"negative":[dict(route=r,args=a) for r,a in neg]},ensure_ascii=True,indent=2)+"\n")
print(f"Independent positive {len(cases)} (SQLite reference, missingness direct predicate, column round-trip), negative {len(neg)} passed")
