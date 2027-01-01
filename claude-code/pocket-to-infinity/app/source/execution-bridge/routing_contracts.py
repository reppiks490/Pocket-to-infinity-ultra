"""Top-level argument guidance from declared route schemas and reviewed exact validators.
Hints are advisory; the existing route validator remains authoritative.
"""
from universe_rest import PINS as REST_PINS
BASE={
 "pocket.overview":({},[]),"pocket.search":({"query":"string","kind":"string","limit":"integer"},["query"]),
 "pocket.get":({"query":"string","kind":"string"},["query"]),
 "github.repository":({"repo":"string"},["repo"]),
 "github.commit":({"repo":"string","ref":"string"},["repo","ref"]),
 "github.pull_request":({"repo":"string","number":"integer"},["repo","number"]),
 "github.issue":({"repo":"string","number":"integer"},["repo","number"]),
 "github.check_runs":({"repo":"string","ref":"string","limit":"integer"},["repo","ref"]),
 "huggingface.model":({"model":"string"},["model"]),
 "huggingface.dataset":({"dataset":"string"},["dataset"]),
 "math.summary":({"values":"array"},["values"]),
 "math.sha256":({"text":"string"},["text"]),
 "math.quantile":({"values":"array","q":"number"},["values","q"]),
 "math.correlation":({"x":"array","y":"array"},["x","y"]),
 "math.linear_fit":({"x":"array","y":"array"},["x","y"]),
 "math.returns":({"values":"array","kind":"string"},["values","kind"]),
 "math.histogram":({"values":"array","edges":"array"},["values","edges"]),
 "math.normalize":({"values":"array"},["values"]),
 "data.json_pointer":({"value":None,"pointer":"string"},["value","pointer"]),
 "data.json_diff":({"left":None,"right":None},["left","right"]),
 "data.deduplicate":({"items":"array"},["items"]),
 "data.csv_render":({"rows":"array","columns":"array"},["rows","columns"]),
 "data.csv_parse":({"text":"string"},["text"]),
 "data.group_count":({"rows":"array","key":"string"},["rows","key"]),
 "text.metrics":({"text":"string"},["text"]),
 "text.lines":({"text":"string","start":"integer","limit":"integer"},["text","start","limit"]),
}
for r in ("github.branches","github.tags","github.releases","github.workflow_runs"):
 BASE[r]=({"repo":"string","limit":"integer"},["repo"])
for r in ("huggingface.model_search","huggingface.dataset_search"):
 BASE[r]=({"query":"string","limit":"integer"},["query"])

# Only exact reviewed validator bounds are authoritative for literal preflight.
# Generated/example-driven route schemas remain type guidance, not fabricated limits.
BASE_CONSTRAINTS={
 "math.summary":{"values":{"minItems":1,"maxItems":1000}},
 "math.quantile":{"values":{"minItems":1,"maxItems":1000},"q":{"minimum":0,"maximum":1}},
 "math.correlation":{"x":{"minItems":2,"maxItems":1000},"y":{"minItems":2,"maxItems":1000}},
 "math.linear_fit":{"x":{"minItems":2,"maxItems":1000},"y":{"minItems":2,"maxItems":1000}},
 "math.returns":{"values":{"minItems":2,"maxItems":1000},"kind":{"enum":["simple","log"]}},
 "math.histogram":{"values":{"minItems":1,"maxItems":1000},"edges":{"minItems":2,"maxItems":101}},
 "math.sha256":{"text":{"maxLength":16000}},
 "text.metrics":{"text":{"maxLength":16000}},
 "text.lines":{"text":{"maxLength":16000},"start":{"minimum":1,"maximum":16001},"limit":{"minimum":1,"maximum":100}},
 "data.deduplicate":{"items":{"maxItems":1000}},
 "data.csv_render":{"rows":{"maxItems":1000},"columns":{"minItems":1,"maxItems":100}},
 "data.csv_parse":{"text":{"maxLength":16000}},
 "data.group_count":{"rows":{"maxItems":1000},"key":{"minLength":1,"maxLength":256}},
 "data.json_pointer":{"pointer":{"maxLength":512}},
}
def rest_constraints(v):
 c={}
 if v["type"]=="integer":c.update(minimum=v["min"],maximum=v["max"])
 if v["type"]=="string":c.update(minLength=1,maxLength=v["max"],nonblank=True)
 if "pattern" in v:c["pattern"]=v["pattern"]  # advisory exact-source grammar; validator checks it
 if "default" in v:c["default"]=v["default"]
 return c

# Advisory projection only; generated schemas may differ from exact validators.
def review_projection(s,depth=0):
 if not isinstance(s,dict) or depth>7 or any(k in s for k in ("$ref","anyOf","oneOf","allOf","not")):return {}
 out={}
 t=s.get("type")
 if isinstance(t,str):out["types"]=[t]
 elif isinstance(t,list) and all(isinstance(x,str) for x in t):out["types"]=sorted(t)
 for k in ("minimum","maximum","exclusiveMinimum","exclusiveMaximum","minItems","maxItems","minLength","maxLength"):
  if type(s.get(k)) in (int,float):out[k]=s[k]
 if isinstance(s.get("properties"),dict) and len(s["properties"])<=64:
  out["properties"]={k:review_projection(v,depth+1) for k,v in sorted(s["properties"].items())}
  out["required"]=sorted(k for k in s.get("required",[]) if k in out["properties"]);out["closed"]=s.get("additionalProperties") is False
 if isinstance(s.get("items"),dict):out["items"]=review_projection(s["items"],depth+1)
 return out
BASE_ARRAYS={"math.summary":["values"],"math.quantile":["values"],"math.correlation":["x","y"],"math.linear_fit":["x","y"],"math.returns":["values"],"math.histogram":["values","edges"],"math.normalize":["values"]}
def review_base(route):
 return {"types":["object"],"properties":{k:{"types":["array"],"items":{"types":["number"]}} for k in BASE_ARRAYS.get(route,[])}}
def schema_review(shape,supplied,is_type):
 issues=[];visited=0;truncated=False
 def esc(k):return str(k).replace("~","~0").replace("/","~1")
 def add(path,rule):
  nonlocal truncated
  if len(issues)>=24:truncated=True;return
  issues.append({"path":path,"rule":rule})
 def walk(s,v,path,depth=0):
  nonlocal visited,truncated
  if not s:return
  if visited>=256 or len(issues)>=24 or depth>8:truncated=True;return
  visited+=1
  if isinstance(v,dict) and "$ref" in v:return
  if s.get("types") and not any(is_type(v,t) for t in s["types"]):add(path,"type");return
  for rule in ("minimum","maximum","exclusiveMinimum","exclusiveMaximum","minItems","maxItems","minLength","maxLength"):
   if rule not in s:continue
   n=s[rule];bad=False
   if rule=="minimum":bad=type(v) in (int,float) and v<n
   elif rule=="maximum":bad=type(v) in (int,float) and v>n
   elif rule=="exclusiveMinimum":bad=type(v) in (int,float) and v<=n
   elif rule=="exclusiveMaximum":bad=type(v) in (int,float) and v>=n
   elif rule=="minItems":bad=isinstance(v,list) and len(v)<n
   elif rule=="maxItems":bad=isinstance(v,list) and len(v)>n
   elif rule=="minLength":bad=isinstance(v,str) and len(v)<n
   elif rule=="maxLength":bad=isinstance(v,str) and len(v)>n
   if bad:add(path,rule)
  if isinstance(v,dict) and "properties" in s:
   props=s["properties"]
   for k in s.get("required",[]):
    if k not in v:add(path+"/"+esc(k),"required")
   if s.get("closed"):
    for k in sorted(set(v)-props.keys()):add(path+"/"+esc(k),"additionalProperties")
   for k in sorted(v.keys()&props.keys()):
    if visited>=256 or len(issues)>=24:truncated=True;break
    walk(props[k],v[k],path+"/"+esc(k),depth+1)
  if isinstance(v,list) and s.get("items"):
   for i,x in enumerate(v):
    if visited>=256 or len(issues)>=24:truncated=True;break
    walk(s["items"],x,path+"/"+str(i),depth+1)
 walk(shape,supplied,"")
 return {"authoritative":False,"issues":issues,"truncated":truncated,"visited_nodes":visited}

def contract(executor,route):
 schema=executor.describe(route).get("input_schema")
 if route in REST_PINS:
  props=REST_PINS[route]["fields"]
  return {"source":"rest_pin","fields":{k:[v["type"]] for k,v in sorted(props.items())},
          "required":sorted(k for k,v in props.items() if "default" not in v),"closed":True,"constraints":{k:rest_constraints(v) for k,v in sorted(props.items())}}
 if isinstance(schema,dict) and isinstance(schema.get("properties"),dict):
  def types(v):
   t=v.get("type") if isinstance(v,dict) else None
   return sorted(t) if isinstance(t,list) and all(isinstance(x,str) for x in t) else [t] if isinstance(t,str) else []
  return {"source":"declared_route_schema","fields":{k:types(v) for k,v in sorted(schema["properties"].items())},
          "required":sorted(schema.get("required",[])),"closed":schema.get("additionalProperties") is False,"constraints":BASE_CONSTRAINTS.get(route,{}),"review_shape":review_projection(schema)}
 if route in BASE:
  props,req=BASE[route]
  return {"source":"reviewed_base_validator","fields":{k:[v] if v else [] for k,v in sorted(props.items())},"required":sorted(req),"closed":True,"constraints":BASE_CONSTRAINTS.get(route,{}),"review_shape":review_base(route)}
 return None

def argument_hints(c,args):
 if c is None:return None
 supplied=args if isinstance(args,dict) else {}
 keys=set(supplied)
 def is_type(x,t):
  if t=="null":return x is None
  if t=="boolean":return type(x) is bool
  if t=="string":return isinstance(x,str)
  if t=="object":return isinstance(x,dict)
  if t=="array":return isinstance(x,list)
  if t=="number":return type(x) in (float,int)
  if t=="integer":return type(x) in (float,int) and x==int(x)
  return True
 constraints=c.get("constraints",{})
 mismatches=[]
 for k in sorted(keys & constraints.keys()):
  v=supplied[k];spec=constraints[k]
  if not any(is_type(v,t) for t in c["fields"][k]):continue
  for rule,bound in sorted(spec.items()):
   if rule=="minimum":bad=type(v) in (int,float) and v<bound
   elif rule=="maximum":bad=type(v) in (int,float) and v>bound
   elif rule=="enum":bad=v not in bound
   elif rule=="minItems":bad=isinstance(v,list) and len(v)<bound
   elif rule=="maxItems":bad=isinstance(v,list) and len(v)>bound
   elif rule=="minLength":bad=isinstance(v,str) and len(v)<bound
   elif rule=="maxLength":bad=isinstance(v,str) and len(v)>bound
   elif rule=="nonblank":bad=isinstance(v,str) and not v.strip()
   else:continue
   if bad:mismatches.append({"field":k,"rule":rule})
 return {"source":c["source"],"required_fields":c["required"],"fields":[{"name":k,"types":v,"required":k in c["required"],"constraints":constraints.get(k,{})} for k,v in c["fields"].items()],
         "constraint_mismatches":mismatches,
         "schema_review":schema_review(c.get("review_shape",{}),supplied,is_type) if isinstance(args,dict) else {"authoritative":False,"issues":[],"truncated":False,"visited_nodes":0},
         "missing_required":sorted(set(c["required"])-keys),
         "unexpected_fields":sorted(keys-set(c["fields"])) if c["closed"] else [],
         "type_mismatches":sorted(k for k,v in supplied.items() if k in c["fields"] and c["fields"][k] and not any(is_type(v,t) for t in c["fields"][k]))}
