"""Literal bibliography reference coverage, no fetching or identifier resolution."""
def label(s):return type(s) is str and 1<=len(s)<=128 and not any(ord(c)<32 or 0xD800<=ord(c)<=0xDFFF for c in s)
def evaluate(a):
 if type(a) is not dict or set(a)!={"records","roots"}:raise ValueError("schema")
 rows,roots=a["records"],a["roots"]
 if type(rows) is not list or len(rows)>128 or type(roots) is not list or not 1<=len(roots)<=16 or any(not label(x) for x in roots) or len(set(roots))!=len(roots):raise ValueError("bounded inputs")
 graph={};edges=0
 for r in rows:
  if type(r) is not dict or set(r)!={"id","references"} or not label(r["id"]) or r["id"] in graph or type(r["references"]) is not list or len(r["references"])>64 or any(not label(x) for x in r["references"]):raise ValueError("literal record")
  refs=list(dict.fromkeys(r["references"]));edges+=len(refs)
  if edges>4096:raise ValueError("edge cap")
  graph[r["id"]]=refs
 cache={}
 def closure(start):
  if start in cache:return cache[start]
  seen=set();missing=set();todo=[start]
  while todo:
   u=todo.pop()
   if u in seen or u in missing:continue
   if u not in graph:missing.add(u);continue
   seen.add(u);todo.extend(graph[u])
  cache[start]=(sorted(seen),sorted(missing));return cache[start]
 results=[]
 for root in roots:
  known,missing=closure(root);cycles=[]
  for u in known:
   if any(u in closure(v)[0] for v in graph[u] if v in graph):cycles.append(u)
  results.append(dict(root=root,known=known,missing=missing,cycle_members=cycles))
 return dict(record_count=len(graph),unique_reference_edges=edges,roots=results,scope="Literal supplied bibliography only; missing IDs are not fetched or given authority.")
