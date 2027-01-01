"""Bounded abstract application dependency availability and recovery planning."""
from pocket_executor import Route,Refused,fields
from p11_graph import integer,require
DESCRIPTIONS={
 "graph.service_dependency_availability":"Resolve supplied service availability under AND-of-OR dependency groups by least fixed point, with activation waves and unavailable witness groups; no actual monitoring.",
 "optimize.service_recovery_selection":"Exact maximum weighted reachable service availability from supplied hypothetical repair options under budget; no actual recovery action."
}
def lst(a,lo,hi):require(type(a)is list and lo<=len(a)<=hi);return a
def graph(a):
 n=len(lst(a,1,24));nodes=[]
 for v in a:
  fields(v,("available","requirements"));require(type(v["available"])is bool)
  groups=[]
  for g in lst(v["requirements"],0,8):groups.append(tuple(sorted({integer(i,0,n-1)for i in lst(g,1,24)})))
  nodes.append((v["available"],groups))
 return nodes
def resolve(nodes,repaired=()):
 eligible={i for i,(avail,_) in enumerate(nodes) if avail}|set(repaired)
 active=set();waves=[]
 while True:
  wave=[i for i in sorted(eligible-active) if all(any(j in active for j in g)for g in nodes[i][1])]
  if not wave:break
  active.update(wave);waves.append(wave)
 return active,waves
def report(nodes,active,waves,repaired=()):
 level={i:k for k,w in enumerate(waves)for i in w}
 return {"active":sorted(active),"inactive":[i for i in range(len(nodes))if i not in active],"activation_waves":waves,"services":[{"service":i,"available":avail or i in repaired,"active":i in active,"activation_wave":level.get(i),"unsatisfied_groups":[k for k,g in enumerate(groups)if not any(j in active for j in g)]}for i,(avail,groups)in enumerate(nodes)],"scope":"SUPPLIED_DEPENDENCY_MODEL_ONLY"}
def compute(route,a):
 if route=="graph.service_dependency_availability":
  fields(a,("services",));nodes=graph(a["services"]);active,waves=resolve(nodes);return report(nodes,active,waves)
 if route=="optimize.service_recovery_selection":
  fields(a,("services","weights","repairs","budget"));nodes=graph(a["services"]);n=len(nodes);weights=[integer(v,0,1000000)for v in lst(a["weights"],n,n)];budget=integer(a["budget"],0,1000000);repairs=[];seen=set()
  for r in lst(a["repairs"],0,12):
   fields(r,("service","cost"));i=integer(r["service"],0,n-1);cost=integer(r["cost"],0,1000000);require(i not in seen and not nodes[i][0]);seen.add(i);repairs.append((i,cost))
  baseline,_=resolve(nodes);base=sum(weights[i]for i in baseline);best=None
  for mask in range(1<<len(repairs)):
   selected=tuple(i for i in range(len(repairs))if mask&1<<i);cost=sum(repairs[i][1]for i in selected)
   if cost>budget:continue
   repaired={repairs[i][0]for i in selected};active,waves=resolve(nodes,repaired);value=sum(weights[i]for i in active);key=(-value,cost,selected)
   if best is None or key<best[0]:best=(key,active,waves,repaired)
  (minus,cost,selected),active,waves,repaired=best
  return {"baseline_weight":base,"total_weight":-minus,"added_weight":-minus-base,"total_cost":cost,"remaining_budget":budget-cost,"selected":[{"repair":i,"service":repairs[i][0],"cost":repairs[i][1]}for i in selected],"newly_active":sorted(active-baseline),"post_repair":report(nodes,active,waves,repaired),"scope":"HYPOTHETICAL_REPAIR_PLAN_ONLY"}
 raise Refused("Unknown service dependency operation")
def schema(route):
 I=lambda l,h:{"type":"integer","minimum":l,"maximum":h}
 A=lambda v,l,h:{"type":"array","items":v,"minItems":l,"maxItems":h}
 def O(p):return {"type":"object","properties":p,"required":list(p),"additionalProperties":False}
 p={"services":A(O({"available":{"type":"boolean"},"requirements":A(A(I(0,23),1,24),0,8)}),1,24)}
 if route.startswith("optimize."):p.update(weights=A(I(0,1000000),1,24),repairs=A(O({"service":I(0,23),"cost":I(0,1000000)}),0,12),budget=I(0,1000000))
 return O(p)
def routes():
 def validate(n,a):compute(n,a);return a
 return {n:Route(d,"Pocket P11 practical operations XIV","local_compute",lambda a,http,n=n:compute(n,a),lambda a,n=n:validate(n,a),input_schema=schema(n))for n,d in DESCRIPTIONS.items()}
