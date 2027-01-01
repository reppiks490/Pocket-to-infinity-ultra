"""Reviewed local task templates. Explicit data only; no inferred inputs or execution."""
import re,math
from pocket_executor import Refused
from workflow import run_workflow
from routing_contracts import contract, argument_hints
I=lambda name:{"$input":name}
R=lambda name,path:{"$ref":name,"path":path}
def step(id,route,args,when=None):return {"id":id,"route":route,"arguments":args,**({"when":when} if when else {})}
def output(name,step,path):return {"name":name,"step":step,"path":path}
def recipe(title,description,anchors,inputs,steps,outputs):
 return {"title":title,"description":description,"anchors":anchors,"inputs":inputs,"steps":steps,"outputs":outputs}
RECIPES={
"csv-profile":recipe("CSV profile and group counts","Parse supplied CSV, infer column types and count rows by an explicitly supplied key; no external file read.",[["csv","comma separated"],["profile","schema","column types","data quality"],["group","groups","counts","frequency"]],{"csv_text":"string","group_key":"string"},[
 step("read","data.csv_parse",{"text":I("csv_text")}),step("profile","data.schema_infer",{"rows":R("read","/rows")}),step("groups","data.group_count",{"rows":R("read","/rows"),"key":I("group_key")})],
 [output("columns","read","/columns"),output("profile","profile",""),output("counts","groups","/groups")]),
"api-migration":recipe("API migration review","Generate before/after static API contracts, compare and validate a supplied proposed request; no live server.",[["api","openapi"],["migration","version","contract"],["validate","review","changes","check"]],{"before":"object","after":"object","request_method":"string","request_path":"string","path_parameters":"object","query_parameters":"object","request_body":"object|null"},[
 step("old","dev.openapi_skeleton",I("before")),step("new","dev.openapi_skeleton",I("after")),step("review","dev.openapi_contract_diff",{"before":R("old","/document"),"after":R("new","/document")}),step("request","dev.openapi_request_validate",{"document":R("new","/document"),"method":I("request_method"),"path":I("request_path"),"path_parameters":I("path_parameters"),"query_parameters":I("query_parameters"),"body":I("request_body")})],
 [output("new_contract","new","/document"),output("changes","review",""),output("request_review","request","")]),
"staffing-report":recipe("Staffing pattern report","Optimize one supplied preapproved pattern per worker, then export a CSV only when feasible; no real staffing action.",[["staffing","roster","worker","workers","shift","shifts"],["coverage","cover","headcount","demand"],["plan","cost","report","csv"]],{"staffing":"object"},[
 step("plan","optimize.staffing_pattern_cover",I("staffing")),step("csv","data.csv_render",{"rows":R("plan","/assignments"),"columns":["worker","pattern","cost"]},{**R("plan","/feasible"),"equals":True})],
 [output("feasible","plan","/feasible"),output("cost","plan","/total_cost"),output("coverage","plan","/coverage"),output("csv","csv","/text")]),
"inventory-report":recipe("Inventory replenishment report","Plan deterministic stock replenishment under supplied constraints, export CSV only when feasible; no purchase or order.",[["inventory","stock","replenishment"],["plan","restock","lot"],["cost","capacity","demand","csv"]],{"inventory":"object"},[
 step("plan","optimize.inventory_lot_plan",I("inventory")),step("csv","data.csv_render",{"rows":R("plan","/schedule"),"columns":["period","order","demand","ending_stock"]},{**R("plan","/feasible"),"equals":True})],
 [output("feasible","plan","/feasible"),output("cost","plan","/total_cost"),output("schedule","plan","/schedule"),output("csv","csv","/text")]),
"citation-review":recipe("Citation and index comparison","Compare supplied citation identifiers and two observed index sets only; no independent source or freshness proof.",[["research","papers","bibliography"],["citation","references","citations"],["overlap","coverage","indexes"]],{"bibliography":"array","known":"array","index_left":"object","index_right":"object"},[
 step("coverage","research.citation_coverage",{"bibliography":I("bibliography"),"known":I("known")}),step("overlap","research.query_overlap",{"left":I("index_left"),"right":I("index_right")})],
 [output("citation_coverage","coverage",""),output("index_overlap","overlap","")]),
"checksum-report":recipe("Release checksum report","Parse supplied GNU checksum listing, render CSV, hash the rendered report; does not verify original file bytes.",[["checksum","checksums","hash manifest"],["release","bundle","artifact"],["report","csv","digest"]],{"algorithm":"string","lines":"array"},[
 step("parse","dev.checksum_list_parse",{"algorithm":I("algorithm"),"lines":I("lines")}),step("csv","data.csv_render",{"rows":R("parse","/entries"),"columns":["path","digest","mode"]}),step("digest","math.sha256",{"text":R("csv","/text")})],
 [output("listing","parse",""),output("csv","csv","/text"),output("report_digest","digest","/sha256")])
}
# Wave 13: practical reviewed tasks with named reports and no inferred inputs.
RECIPES.update({
"dependency-release-review":recipe("Dependency release impact review","Compare supplied old/new lock entries, trace explicitly selected package impact, and export the affected list; no package downloads or runtime proof.",[["dependency","dependencies","package","packages"],["lock","lockfile","release"],["impact","affected","upgrade"]],{"before":"array","after":"array","packages":"array","dependencies":"array","changed":"array","scopes":"array"},[
 step("lock","dev.lock_diff",{"before":I("before"),"after":I("after")}),step("impact","dev.dependency_impact",{"packages":I("packages"),"dependencies":I("dependencies"),"changed":I("changed"),"scopes":I("scopes")}),step("csv","data.csv_render",{"rows":R("impact","/affected"),"columns":["package","distance","via","root"]})],
 [output("lock_changes","lock",""),output("impact","impact",""),output("csv","csv","/text")]),
"research-date-audit":recipe("Research citation chronology audit","Audit declared publication intervals and supplied citation coverage; export date findings, not evidence of actual availability or authenticity.",[["citation","citations","references"],["chronology","publication dates","timeline"],["audit","check","review"]],{"citations":"array","bibliography":"array","known":"array"},[
 step("dates","research.citation_chronology",{"citations":I("citations")}),step("coverage","research.citation_coverage",{"bibliography":I("bibliography"),"known":I("known")}),step("csv","data.csv_render",{"rows":R("dates","/citations"),"columns":["index","citing","cited","status"]})],
 [output("dates","dates",""),output("coverage","coverage",""),output("csv","csv","/text")]),
"numeric-group-report":recipe("Grouped numeric data report","Produce missing/null-aware grouped numeric summaries of supplied typed rows and render the requested report columns.",[["numeric","numerical","numbers"],["group","grouped","groups"],["report","totals","summary"]],{"rows":"array","group_keys":"array","value_columns":"array","report_columns":"array"},[
 step("profile","data.schema_infer",{"rows":I("rows")}),step("report","data.group_numeric_report",{"rows":I("rows"),"group_keys":I("group_keys"),"value_columns":I("value_columns")}),step("csv","data.csv_render",{"rows":R("report","/rows"),"columns":I("report_columns")}),step("hash","math.sha256",{"text":R("csv","/text")})],
 [output("profile","profile",""),output("report","report",""),output("csv","csv","/text"),output("report_digest","hash","/sha256")]),
"document-version-review":recipe("Document version comparison","Measure supplied versions and exact edit distance, hash each text, and generate a short quantitative CSV; no semantic or factual quality verdict.",[["document","draft","text"],["version","revision","versions"],["compare","comparison","changes"]],{"before":"string","after":"string"},[
 step("old","text.metrics",{"text":I("before")}),step("new","text.metrics",{"text":I("after")}),step("distance","text.edit_distance",{"left":I("before"),"right":I("after")}),step("oldhash","math.sha256",{"text":I("before")}),step("newhash","math.sha256",{"text":I("after")}),step("csv","data.csv_render",{"rows":[{"version":"before","words":R("old","/words"),"characters":R("old","/characters"),"sha256":R("oldhash","/sha256")},{"version":"after","words":R("new","/words"),"characters":R("new","/characters"),"sha256":R("newhash","/sha256")}],"columns":["version","words","characters","sha256"]})],
 [output("before_metrics","old",""),output("after_metrics","new",""),output("edit_distance","distance",""),output("csv","csv","/text")]),
"workstream-portfolio-report":recipe("Workstream portfolio planning report","Choose one supplied option per workstream under resource constraints, with CSV only when feasible; no external project actions.",[["workstream","workstreams","portfolio"],["resources","capacity","capacities"],["plan","selection","benefit"]],{"portfolio":"object"},[
 step("plan","optimize.workstream_option_plan",I("portfolio")),step("csv","data.csv_render",{"rows":R("plan","/selection"),"columns":["workstream","option","benefit"]},{**R("plan","/feasible"),"equals":True})],
 [output("feasible","plan","/feasible"),output("total_benefit","plan","/total_benefit"),output("used_resources","plan","/used_resources"),output("csv","csv","/text")]),
"ordered-batch-report":recipe("Ordered batch scheduling report","Solve supplied ordered consolidation under capacity and deadlines, export the schedule only if feasible; no actual dispatch.",[["batch","batches","consolidation"],["deadline","deadlines","due"],["schedule","scheduling","plan"]],{"batch_problem":"object"},[
 step("plan","optimize.ordered_batch_plan",I("batch_problem")),step("csv","data.csv_render",{"rows":R("plan","/batches"),"columns":["start_index","end_exclusive","dispatch_time","total_weight","setup_cost","waiting_cost","batch_cost"]},{**R("plan","/feasible"),"equals":True})],
 [output("feasible","plan","/feasible"),output("total_cost","plan","/total_cost"),output("csv","csv","/text")])
})

# Wave 16: reviewed software/reliability and validated data handoff recipes.
RECIPES.update({
"test-budget-report":recipe("Budgeted verification coverage report","Select supplied test candidates under a duration budget, report covered and uncovered declared requirements, and hash the selection CSV. No tests are executed.",[["test","tests","verification"],["coverage","requirements"],["budget","duration"]],{"requirement_weights":"array","tests":"array","budget":"integer"},[
 step("choose","optimize.budgeted_test_selection",{"requirement_weights":I("requirement_weights"),"tests":I("tests"),"budget":I("budget")}),step("csv","data.csv_render",{"rows":R("choose","/selection"),"columns":["test","duration"]}),step("digest","math.sha256",{"text":R("csv","/text")})],
 [output("coverage_plan","choose",""),output("selection_csv","csv","/text"),output("report_digest","digest","/sha256")]),
"service-recovery-review":recipe("Service dependency recovery review","Evaluate supplied service availability and hypothetical repair options, then export and hash the selected plan. Declared availability only; no monitoring or service action.",[["service","services","dependency"],["recovery","repair","restore"],["availability","outage","budget"]],{"services":"array","weights":"array","repairs":"array","budget":"integer"},[
 step("baseline","graph.service_dependency_availability",{"services":I("services")}),step("scenario","optimize.service_recovery_selection",{"services":I("services"),"weights":I("weights"),"repairs":I("repairs"),"budget":I("budget")}),step("csv","data.csv_render",{"rows":R("scenario","/selected"),"columns":["repair","service","cost"]}),step("digest","math.sha256",{"text":R("csv","/text")})],
 [output("current_model","baseline",""),output("hypothetical_plan","scenario",""),output("selection_csv","csv","/text"),output("report_digest","digest","/sha256")]),
"prerequisite-portfolio-report":recipe("Prerequisite-constrained project portfolio","Select an exact declared-project portfolio under budget with all prerequisites, export and hash its selection. Does not begin projects.",[["portfolio","projects","project"],["prerequisites","dependencies","prerequisite"],["budget","benefit","selection"]],{"projects":"array","prerequisites":"array","budget":"integer"},[
 step("choose","optimize.dependency_closed_selection",{"projects":I("projects"),"prerequisites":I("prerequisites"),"budget":I("budget")}),step("csv","data.csv_render",{"rows":R("choose","/selection"),"columns":["project","cost","benefit"]}),step("digest","math.sha256",{"text":R("csv","/text")})],
 [output("portfolio","choose",""),output("selection_csv","csv","/text"),output("report_digest","digest","/sha256")]),
"schema-migration-review":recipe("Schema migration compatibility and row audit","Compare declared writer and reader contracts; independently validate the same supplied rows against both. Export reader validation issues, not a migration approval.",[["schema","schemas","contract"],["writer","reader"],["migration","compatibility","compatible"]],{"rows":"array","writer_schema":"object","reader_schema":"object","writer_allow_extra":"boolean","reader_allow_extra":"boolean"},[
 step("compatibility","data.schema_compatibility",{"writer":I("writer_schema"),"reader":I("reader_schema"),"writer_allow_extra":I("writer_allow_extra"),"reader_allow_extra":I("reader_allow_extra")}),step("writer","data.schema_validate",{"rows":I("rows"),"schema":I("writer_schema"),"allow_extra":I("writer_allow_extra")}),step("reader","data.schema_validate",{"rows":I("rows"),"schema":I("reader_schema"),"allow_extra":I("reader_allow_extra")}),step("csv","data.csv_render",{"rows":R("reader","/errors"),"columns":["row","field","code"]}),step("digest","math.sha256",{"text":R("csv","/text")})],
 [output("compatibility","compatibility",""),output("writer_validation","writer",""),output("reader_validation","reader",""),output("reader_issues_csv","csv","/text"),output("report_digest","digest","/sha256")]),
"guarded-row-update":recipe("Guarded row-change handoff","Apply supplied before/after changes only to an in-memory table, validate the proposed result, and produce CSV and hash only when the proposed rows pass the supplied schema. No file/database changes.",[["rows","row","table"],["delta","changes","update"],["schema","validate","validation","guarded"]],{"rows":"array","keys":"array","changes":"array","schema":"object","allow_extra":"boolean","report_columns":"array"},[
 step("before","data.schema_validate",{"rows":I("rows"),"schema":I("schema"),"allow_extra":I("allow_extra")}),step("delta","data.row_delta_apply",{"rows":I("rows"),"keys":I("keys"),"changes":I("changes")}),step("after","data.schema_validate",{"rows":R("delta","/rows"),"schema":I("schema"),"allow_extra":I("allow_extra")}),step("csv","data.csv_render",{"rows":R("delta","/rows"),"columns":I("report_columns")},{**R("after","/valid"),"equals":True}),step("digest","math.sha256",{"text":R("csv","/text")},{**R("after","/valid"),"equals":True})],
 [output("before_validation","before",""),output("proposed_changes","delta",""),output("after_validation","after",""),output("validated_csv","csv","/text"),output("report_digest","digest","/sha256")])
})

# Wave 17: exact engineering, research, data and generated query reports.
RECIPES.update({
"transformed-mesh-review":recipe("Transformed mesh engineering review","Check original closed mesh; transform supplied vertices in meters; calculate geometry, mass and normals only if orientation is preserved. Self-intersections are not tested; no fabrication.",[["mesh","cad"],["transform","transformed","affine","scale"],["mass","volume","normals","geometry"]],{"vertices":"array","faces":"array","matrix":"array","offset":"array","density":"number"},[
 step("original","geometry.closed_mesh_metrics",{"vertices":I("vertices"),"faces":I("faces")}),step("transform","geometry.mesh_affine_transform",{"vertices":I("vertices"),"matrix":I("matrix"),"offset":I("offset")}),step("shape","geometry.closed_mesh_metrics",{"vertices":R("transform","/vertices"),"faces":I("faces")},{**R("transform","/orientation_reversed"),"equals":False}),step("mass","geometry.mesh_mass_properties",{"vertices":R("transform","/vertices"),"faces":I("faces"),"density_kg_m3":I("density")},{**R("transform","/orientation_reversed"),"equals":False}),step("normals","geometry.mesh_vertex_normals",{"vertices":R("transform","/vertices"),"faces":I("faces")},{**R("transform","/orientation_reversed"),"equals":False})],
 [output("original_metrics","original",""),output("transform","transform",""),output("transformed_metrics","shape",""),output("mass_properties","mass",""),output("normals","normals","")]),
"meta-effect-review":recipe("Fixed and random effects meta-analysis","Calculate heterogeneity and fixed effect, then use estimated between-study variance for a random effect comparison on the same supplied estimates. Assumes independent common-scale studies; descriptive, no causal claim.",[["meta analysis","meta-analysis","studies"],["effects","effect","estimate","estimates"],["heterogeneity","random","fixed"]],{"effects":"array","standard_errors":"array","confidence_percent":"integer"},[
 step("heterogeneity","stats.meta_heterogeneity",{"effects":I("effects"),"standard_errors":I("standard_errors")}),step("fixed","stats.meta_fixed_effect",{"effects":I("effects"),"standard_errors":I("standard_errors"),"confidence_percent":I("confidence_percent")}),step("random","stats.meta_random_effect",{"effects":I("effects"),"standard_errors":I("standard_errors"),"confidence_percent":I("confidence_percent"),"tau_squared":R("heterogeneity","/tau_squared")})],
 [output("heterogeneity","heterogeneity",""),output("fixed_effect","fixed",""),output("random_effect","random","")]),
"data-quality-reconciliation":recipe("Typed data quality and reconciliation report","Independently check the same supplied rows for domain and numeric bounds issues, compare grouped totals against explicit expected totals, and export issue reports; not approval to use the dataset.",[["data","rows","table"],["quality","validation","audit"],["domain","bounds","reconciliation"]],{"rows":"array","domains":"object","allow_missing":"boolean","bounds":"object","expected_rows":"array","group_keys":"array","value":"string","expected_value":"string","tolerance":"number"},[
 step("domain","data.domain_check",{"rows":I("rows"),"domains":I("domains"),"allow_missing":I("allow_missing")}),step("bounds","data.numeric_bounds_check",{"rows":I("rows"),"bounds":I("bounds")}),step("totals","data.group_total_check",{"rows":I("rows"),"expected_rows":I("expected_rows"),"group_keys":I("group_keys"),"value":I("value"),"expected_value":I("expected_value"),"tolerance":I("tolerance")}),step("domain_csv","data.csv_render",{"rows":R("domain","/violations"),"columns":["row","column","reason"]}),step("bounds_csv","data.csv_render",{"rows":R("bounds","/violations"),"columns":["row","column","reason"]}),step("totals_csv","data.csv_render",{"rows":R("totals","/rows"),"columns":["group_1","row_count","observed_sum","expected","delta","status"]})],
 [output("domain_audit","domain",""),output("bounds_audit","bounds",""),output("total_audit","totals",""),output("domain_csv","domain_csv","/text"),output("bounds_csv","bounds_csv","/text"),output("totals_csv","totals_csv","/text")]),
"sqlite-grouped-report-kit":recipe("SQLite grouped report query kit","Generate consistent STRICT table DDL, parameterized insert template, grouped report and per-group ranked query from supplied schema. SQL text and parameters only; nothing executes on a database.",[["sqlite","sql"],["grouped","group","aggregate"],["report","query","queries","ranking"]],{"schema":"object","rows":"array","group_by":"array","aggregates":"array","minimum_count":"integer","order_by":"array","rank_alias":"string","top_n":"integer","limit":"integer"},[
 step("ddl","dev.sqlite_table_ddl",{"schema":I("schema")}),step("insert","dev.sqlite_insert_template",{"schema":I("schema"),"rows":I("rows")}),step("report","dev.sqlite_group_report",{"schema":I("schema"),"group_by":I("group_by"),"aggregates":I("aggregates"),"minimum_count":I("minimum_count"),"limit":I("limit")}),step("ranking","dev.sqlite_top_per_group",{"schema":I("schema"),"partition_by":I("group_by"),"order_by":I("order_by"),"rank_alias":I("rank_alias"),"top_n":I("top_n"),"limit":I("limit")})],
 [output("ddl","ddl",""),output("insert_template","insert",""),output("grouped_report","report",""),output("ranked_query","ranking","")]),
"weighted-tree-report":recipe("Rooted tree path distance report","Resolve weighted-tree paths; group query distances by lowest common ancestor; export query and group counts/sums. No external network or navigation.",[["tree","hierarchy"],["path","paths","ancestor","ancestry"],["distance","distances","report"]],{"nodes":"integer","root":"integer","edges":"array","queries":"array"},[
 step("paths","graph.tree_path_queries",{"nodes":I("nodes"),"root":I("root"),"edges":I("edges"),"queries":I("queries")}),step("select","data.select",{"rows":R("paths","/queries"),"keys":["ancestor","weighted_distance"]}),step("groups","data.group_numeric_report",{"rows":R("select","/rows"),"group_keys":["ancestor"],"value_columns":["weighted_distance"]}),step("paths_csv","data.csv_render",{"rows":R("paths","/queries"),"columns":["left","right","ancestor","weighted_distance"]}),step("groups_csv","data.csv_render",{"rows":R("groups","/rows"),"columns":["group_1","measure","observed","sum"]})],
 [output("paths","paths",""),output("grouped_distances","groups",""),output("paths_csv","paths_csv","/text"),output("groups_csv","groups_csv","/text")]),
"mutual-pairing-report":recipe("Weighted mutual pairing report","Optimize supplied compatibility pairs, keep unmatched items visible, export and hash the pair table. No person assignment or third-party action.",[["pairs","pairing","pair"],["mutual","compatibility","compatible"],["plan","weighted","value","report"]],{"items":"integer","edges":"array"},[
 step("pair","optimize.mutual_pairing_plan",{"items":I("items"),"edges":I("edges")}),step("csv","data.csv_render",{"rows":R("pair","/pairs"),"columns":["left","right","value"]}),step("digest","math.sha256",{"text":R("csv","/text")})],
 [output("pairing","pair",""),output("unmatched","pair","/unmatched"),output("selection_csv","csv","/text"),output("report_digest","digest","/sha256")])
})

def task_recipe_plan(executor,query,spec):
 def out(status,candidates=(),recipe_id=None,missing=(),invalid=(),steps=(),controls=None,plan=None):
  return {"status":status,"attempted":False,"requires_explicit_execute":True,"recipe_id":recipe_id,"recipe_candidates":[summary(x) for x in candidates],"missing_fields":list(missing),"invalid_fields":list(invalid),"steps":list(steps),"controls":controls,"plan":plan,"scope":"REVIEWED_LOCAL_TEMPLATE_ONLY"}
 def summary(id):
  r=RECIPES[id];return {"id":id,"title":r["title"],"description":r["description"],"inputs":r["inputs"],"routes":[s["route"] for s in r["steps"]],"output_names":[x["name"] for x in r["outputs"]]}
 def norm(t):return " "+" ".join(re.findall(r"[a-z0-9]+",t.lower()))+" "
 def injection(v):
  return isinstance(v,dict) and (any(k in v for k in ("$ref","$input")) or any(injection(x) for x in v.values())) or isinstance(v,list) and any(injection(x) for x in v)
 if not isinstance(spec,dict) or set(spec)-{"recipe_id","inputs"} or "inputs" not in spec or not isinstance(spec["inputs"],dict) or injection(spec["inputs"]):return out("TASK_RECIPE_REFUSED")
 data=spec["inputs"];rid=spec.get("recipe_id")
 if "recipe_id" in spec and (not isinstance(rid,str) or rid not in RECIPES):return out("TASK_RECIPE_NO_MATCH")
 if rid is None:
  q=norm(query);matches=[k for k,r in RECIPES.items() if all(any(norm(p) in q for p in group) for group in r["anchors"])]
  if len(matches)>1 or matches and re.search(r"\b(?:or|versus|vs|but)\b",query,re.I):return out("TASK_RECIPE_AMBIGUOUS",matches)
  if not matches:return out("TASK_RECIPE_NO_MATCH",sorted(RECIPES))
  rid=matches[0]
 r=RECIPES[rid];expected=r["inputs"];keys=set(data)
 missing=sorted(set(expected)-keys);invalid=sorted(keys-set(expected))
 def repair(bound_steps=None):
  # Expose only route-derived advisory schemas, never echo literal user data.
  bindings=[];checks=[]
  for t in r["steps"]:
   route=t["route"]
   if route not in executor.routes or executor.routes[route].kind!="local_compute" or route.startswith("pocket."):continue
   c=contract(executor,route)
   if not c:continue
   shape=c.get("review_shape",{});args=t["arguments"]
   direct=[]
   if set(args)=={"$input"}:direct=[(args["$input"],"",shape)]
   else:
    for k,v in args.items():
     if isinstance(v,dict) and set(v)=={"$input"}:direct.append((v["$input"],"/"+k,shape.get("properties",{}).get(k,{})))
   for name,path,review in direct:
    bindings.append({"input":name,"step":t["id"],"route":route,"argument_path":path,"review_shape":review,"source":c["source"]})
   if bound_steps:
    bound=next(x for x in bound_steps if x["id"]==t["id"])
    def hasref(v):return isinstance(v,dict) and ("$ref" in v or any(hasref(x)for x in v.values())) or isinstance(v,list) and any(hasref(x)for x in v)
    if not hasref(bound["arguments"]):
     receipt=executor.run(route,bound["arguments"],"plan")
     h=argument_hints(c,bound["arguments"])
     checks.append({"step":t["id"],"route":route,"status":"LITERAL_VALIDATED" if receipt.get("status")=="READY_TO_TEST" else "LITERAL_REFUSED","review_issues":h["schema_review"]["issues"],"review_truncated":h["schema_review"]["truncated"]})
    else:checks.append({"step":t["id"],"route":route,"status":"DERIVED_NOT_EXECUTED","review_issues":[],"review_truncated":False})
  return {"validation":"INPUT_REPAIR_ADVISORY_ONLY","input_bindings":bindings,"step_checks":checks,"authoritative":False}
 def correct(v,t):return t=="number" and type(v) in (int,float) and math.isfinite(v) or t=="boolean" and type(v)is bool or t=="integer" and type(v)is int and abs(v)<=9007199254740991 or t=="string" and isinstance(v,str) or t=="object" and isinstance(v,dict) or t=="array" and isinstance(v,list) or t=="object|null" and (v is None or isinstance(v,dict))
 invalid+=sorted(k for k in keys&set(expected) if not correct(data[k],expected[k]))
 if missing or invalid:return out("TASK_RECIPE_NEEDS_INPUT",[rid],rid,missing,invalid,plan=repair())
 def bind(v):
  if isinstance(v,dict):
   if set(v)=={"$input"}:return data[v["$input"]]
   return {k:bind(x) for k,x in v.items()}
  if isinstance(v,list):return [bind(x) for x in v]
  return v
 steps=bind(r["steps"]);controls={"outputs":r["outputs"]}
 if any(s["route"] not in executor.routes or executor.routes[s["route"]].kind!="local_compute" or s["route"].startswith("pocket.") for s in steps):return out("TASK_RECIPE_UNAVAILABLE",[rid],rid)
 p=run_workflow(executor,steps,"plan",controls)
 if p.get("status")!="WORKFLOW_PLANNED" or p.get("attempted") is not False:return out("TASK_RECIPE_PLAN_REFUSED",[rid],rid,plan=repair(steps))
 return out("TASK_RECIPE_PLANNED",[rid],rid,steps=steps,controls=controls,plan={"order":p["order"],"levels":p["levels"],"dependencies":p["dependencies"],"output_plan":p["output_plan"],"validation":"STRUCTURAL_PLAN_ONLY; execute explicitly; derived values validated on execution"})
