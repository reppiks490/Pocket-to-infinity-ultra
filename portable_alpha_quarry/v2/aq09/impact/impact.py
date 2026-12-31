"""Static change-impact planner for a supplied pinned AQ09 audit receipt. No evaluation."""
import json,sys,re,html,heapq
class Invalid(ValueError):pass
def need(cond,msg):
 if not cond:raise Invalid(msg)
def key(k):
 if not isinstance(k,str):return False
 m=re.fullmatch(r"([a-z_][a-z0-9_]{0,31})!([A-Z]{1,3})([1-9][0-9]{0,6})",k)
 if not m:return False
 c=0
 for x in m[2]:c=c*26+ord(x)-64
 return c<=16384 and int(m[3])<=1048576
def keys(v,limit):
 need(isinstance(v,list) and len(v)<=limit and all(key(x) for x in v),"invalid_cell_keys")
 need(len(set(v))==len(v),"duplicate_key")
 return set(v)
def order(nodes,graph):
 # edges dependency -> consumer, restricted to impacted nodes.
 indeg={n:len(graph.get(n,set())&nodes) for n in nodes}
 adj={n:set() for n in nodes}
 for n in nodes:
  for d in graph.get(n,set())&nodes:adj[d].add(n)
 queue=[n for n,i in indeg.items() if i==0];heapq.heapify(queue)
 out=[]
 while queue:
  n=heapq.heappop(queue);out.append(n)
  for c in sorted(adj[n]):
   indeg[c]-=1
   if indeg[c]==0:heapq.heappush(queue,c)
 return out if len(out)==len(nodes) else None
def plan(x):
 need(isinstance(x,dict) and set(x)=={"audit","cells","changed"},"invalid_envelope")
 cells=keys(x["cells"],256);changed=keys(x["changed"],256)
 need(bool(changed) and changed<=cells,"changed_not_existing")
 a=x["audit"]
 fields={"cells","cycles","dependencies","edges","formulas","issues","limitations","parsed_formulas","verdict"}
 need(isinstance(a,dict) and set(a)==fields,"invalid_audit_schema")
 for k in ("cells","edges","formulas","parsed_formulas"):need(type(a[k]) is int and a[k]>=0,"invalid_count")
 need(a["cells"]==len(cells) and a["formulas"]<=len(cells) and a["edges"]<=8192,"count_mismatch")
 need(isinstance(a["dependencies"],dict) and len(a["dependencies"])==a["parsed_formulas"]<=a["formulas"],"formula_count_mismatch")
 graph={}
 for n,ds in a["dependencies"].items():
  need(key(n) and n in cells,"invalid_formula_cell");graph[n]=keys(ds,256)
 need(sum(map(len,graph.values()))==a["edges"],"edge_count_mismatch")
 missing={(n,d) for n,ds in graph.items() for d in ds-cells}
 need(isinstance(a["issues"],list) and len(a["issues"])<=8704 and isinstance(a["cycles"],list) and len(a["cycles"])<=256,"invalid_diagnostics")
 reported_missing=set();unsupported=set();reported_cycles={}
 cycle_groups=[]
 for gr in a["cycles"]:
  g=keys(gr,256);need(g and g<=graph.keys(),"invalid_cycle_group");cycle_groups.append(frozenset(g))
 need(len(set(cycle_groups))==len(cycle_groups) and sum(map(len,cycle_groups))==len(set().union(*cycle_groups)),"duplicate_cycle")
 for it in a["issues"]:
  need(isinstance(it,dict) and key(it.get("cell")) and it["cell"] in cells and isinstance(it.get("code"),str) and re.fullmatch(r"[a-z_]{1,60}",it["code"]),"invalid_issue")
  n,c=it["cell"],it["code"]
  if c=="missing_cell":
   need(set(it)=={"cell","code","reference"} and key(it["reference"]),"invalid_missing_issue")
   m=(n,it["reference"]);need(m not in reported_missing,"duplicate_missing");reported_missing.add(m)
  elif c=="cycle":
   need(set(it)=={"cell","code","component"} and n not in reported_cycles,"invalid_cycle_issue")
   g=frozenset(keys(it["component"],256));need(n in g and g in cycle_groups,"invalid_cycle_issue");reported_cycles[n]=g
  else:
   need(set(it)=={"cell","code"} and n not in graph and n not in unsupported,"invalid_unsupported_issue");unsupported.add(n)
 need(missing==reported_missing and len(unsupported)+len(graph)==a["formulas"],"diagnostic_count_mismatch")
 need(set(reported_cycles)==set().union(*cycle_groups),"cycle_diagnostic_mismatch")
 # Independently validate cycle components by reachability on the actual reported graph.
 def reach(n):
  seen=set();stack=[n]
  while stack:
   for d in graph.get(stack.pop(),set())&graph.keys():
    if d not in seen:seen.add(d);stack.append(d)
  return seen
 reachability={n:reach(n) for n in graph}
 actual={frozenset(d for d in rs if n in reachability[d]) for n,rs in reachability.items() if n in rs}
 need(actual==set(cycle_groups),"cycle_graph_mismatch")
 need(a["verdict"]==("review" if a["issues"] else "clear") and isinstance(a["limitations"],str) and len(a["limitations"])<=1024,"verdict_mismatch")
 rev={n:set() for n in cells}
 for n,ds in graph.items():
  for d in ds&cells:rev[d].add(n)
 impacted=set(changed);stack=list(changed)
 while stack:
  for n in rev[stack.pop()]:
   if n not in impacted:impacted.add(n);stack.append(n)
 complete=not bool(a["issues"])
 ordered=order(impacted,graph) if complete else None
 need(not complete or ordered is not None,"cycle_graph_mismatch")
 affected=sorted(impacted-changed); status="COMPLETE STATIC GRAPH" if complete else "INCOMPLETE — known closure only; unseen effects possible"
 reason={"missing_references":len(missing),"unsupported_formulas":len(unsupported),"cycle_groups":len(actual)}
 lines=[status,"Changed: "+", ".join(sorted(changed)),"Known dependents: "+(", ".join(affected) or "(none)"),"Dependency order: "+(" -> ".join(ordered) if ordered else "unavailable"),"Diagnostics: "+str(reason)]
 rows=[]
 for n in sorted(impacted):
  label="changed" if n in changed else "known dependent"
  idx=str(ordered.index(n)+1) if ordered else "unknown"
  rows.append(f"<tr><th scope='row'>{html.escape(n)}</th><td>{label}</td><td>{idx}</td></tr>")
 page="<!doctype html><html lang='en'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Spreadsheet change-impact plan</title><style>body{font:1rem system-ui;margin:1rem}table{border-collapse:collapse;width:100%}th,td{border:1px solid;padding:.4em;text-align:left}</style><main><h1>Spreadsheet change-impact plan</h1><p>"+html.escape(status)+"</p><p>"+html.escape(lines[-1])+"</p><table><caption>Known impacted cells; static order if available</caption><thead><tr><th scope='col'>Cell</th><th scope='col'>Role</th><th scope='col'>Order</th></tr></thead><tbody>"+"".join(rows)+"</tbody></table><p>Supplied audit/cell inventory only. Not spreadsheet evaluation or prediction of values. Changing formula syntax may invalidate the graph.</p></main></html>"
 return {"complete":complete,"changed":sorted(changed),"known_affected":affected,"order":ordered,"diagnostics":reason,"text":"\n".join(lines)+"\n","html":page,"limitations":"Supplied static audit and explicit inventory only; no recalculation or formula evaluation. Unknown graph effects are possible if audit incomplete."}
def unique(pairs):
 d={}
 for k,v in pairs:
  need(k not in d,"duplicate_json_key");d[k]=v
 return d
def main():
 try:
  b=sys.stdin.buffer.read(2097153);need(len(b)<=2097152,"input_limit")
  x=json.loads(b.decode(),object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(Invalid('nonfinite_json')))
  print(json.dumps(plan(x),sort_keys=True,ensure_ascii=True));return 0
 except (ValueError,RecursionError,TypeError,OverflowError) as e:
  print(json.dumps({"error":str(e)[:200]}));return 2
if __name__=="__main__":sys.exit(main())
