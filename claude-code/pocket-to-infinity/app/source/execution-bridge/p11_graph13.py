"""Exact bounded software verification and dependency-aware project selection."""
from pocket_executor import Route,Refused,fields
from p11_graph import integer,require
DESCRIPTIONS={
 "optimize.budgeted_test_selection":"Exact maximum unique requirement-weight coverage from supplied test candidates, under duration budget. Estimates only; no actual tests executed.",
 "optimize.dependency_closed_selection":"Exact maximum supplied project benefit within cost budget with all transitive prerequisites included, including cyclic all-or-none groups."
}
def lst(a,lo,hi):require(type(a)is list and lo<=len(a)<=hi);return a
def test_selection(a):
 fields(a,("requirement_weights","tests","budget"));weights=[integer(v,0,1000000) for v in lst(a["requirement_weights"],1,20)]
 budget=integer(a["budget"],0,1000000);tests=[]
 for t in lst(a["tests"],1,16):
  fields(t,("duration","covers"));d=integer(t["duration"],0,1000000);cov=sorted({integer(i,0,len(weights)-1) for i in lst(t["covers"],0,20)});mask=sum(1<<i for i in cov);tests.append((d,cov,mask))
 best=(0,0,());winner=0
 def visit(i,duration,mask,benefit,chosen):
  nonlocal best,winner
  if i==len(tests):
   key=(-benefit,duration,chosen)
   if key<best:best=key;winner=mask
   return
  visit(i+1,duration,mask,benefit,chosen)
  d,c,m=tests[i]
  if duration+d<=budget:
   gain=sum(weights[j] for j in c if not mask&(1<<j))
   visit(i+1,duration+d,mask|m,benefit+gain,chosen+(i,))
 visit(0,0,0,0,())
 gain,duration,chosen=best
 return {"total_weight":-gain,"total_duration":duration,"remaining_duration":budget-duration,"covered_requirements":[j for j in range(len(weights)) if winner&(1<<j)],"uncovered_requirements":[j for j in range(len(weights)) if not winner&(1<<j)],"selection":[{"test":i,"duration":tests[i][0]}for i in chosen],"scope":"DECLARED_COVERAGE_NOT_TEST_EXECUTION"}
def project_selection(a):
 fields(a,("projects","prerequisites","budget"));budget=integer(a["budget"],0,1000000);projects=[]
 for p in lst(a["projects"],1,16):
  fields(p,("cost","benefit"));projects.append((integer(p["cost"],0,1000000),integer(p["benefit"],0,1000000)))
 n=len(projects);required=[0]*n
 for v in lst(a["prerequisites"],0,256):
  i,j=[integer(x,0,n-1)for x in lst(v,2,2)];required[i]|=1<<j
 best=(0,0,())
 def visit(i,cost,benefit,mask,need,chosen):
  nonlocal best
  if i==n:
   if need&~mask:return
   key=(-benefit,cost,chosen)
   if key<best:best=key
   return
  visit(i+1,cost,benefit,mask,need,chosen)
  c,b=projects[i]
  if cost+c<=budget:visit(i+1,cost+c,benefit+b,mask|1<<i,need|required[i],chosen+(i,))
 visit(0,0,0,0,0,())
 gain,cost,chosen=best
 return {"total_benefit":-gain,"total_cost":cost,"remaining_budget":budget-cost,"selection":[{"project":i,"cost":projects[i][0],"benefit":projects[i][1]}for i in chosen],"scope":"DECLARED_PROJECTS_AND_PREREQUISITES_ONLY"}
def compute(route,a):
 if route=="optimize.budgeted_test_selection":return test_selection(a)
 if route=="optimize.dependency_closed_selection":return project_selection(a)
 raise Refused("Unknown bounded selection route")
def schema(route):
 I=lambda l,h:{"type":"integer","minimum":l,"maximum":h}
 A=lambda v,l,h:{"type":"array","items":v,"minItems":l,"maxItems":h}
 def O(p):return {"type":"object","properties":p,"required":list(p),"additionalProperties":False}
 if route=="optimize.budgeted_test_selection":p={"requirement_weights":A(I(0,1000000),1,20),"tests":A(O({"duration":I(0,1000000),"covers":A(I(0,19),0,20)}),1,16),"budget":I(0,1000000)}
 else:p={"projects":A(O({"cost":I(0,1000000),"benefit":I(0,1000000)}),1,16),"prerequisites":A(A(I(0,15),2,2),0,256),"budget":I(0,1000000)}
 return O(p)
def routes():
 def validate(n,a):compute(n,a);return a
 return {n:Route(d,"Pocket P11 practical operations XIII","local_compute",lambda a,http,n=n:compute(n,a),lambda a,n=n:validate(n,a),input_schema=schema(n))for n,d in DESCRIPTIONS.items()}
