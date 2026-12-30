"""Bound-only, explainable routing. Recommendations never execute or grant access."""
import re
from functools import lru_cache
from pocket_executor import Refused, canonical
from routing_contracts import contract, argument_hints

STOP=set("a an and are as at be by can could do for from how i in is it me of on or please the to use using want what which with would you".split())
ALIASES={
 "math.summary":["descriptive statistics","average numbers","mean median","sample summary","standard deviation"],
 "math.returns":["percent change","percentage returns","log return"],
 "math.quantile":["sample percentile","percentile","quartile"],
 "math.correlation":["pearson correlation","linear association"],
 "stats.spearman":["rank correlation","monotone association","spearman"],
 "math.linear_fit":["linear regression","least squares"],
 "math.moving_average":["moving average","rolling mean"],
 "math.ema":["exponential moving average","ema"],
 "math.sha256":["hash text","sha256","checksum text"],
 "math.drawdown":["maximum drawdown","peak to trough"],
 "data.csv_parse":["parse csv","read csv","csv to rows"],
 "data.csv_render":["write csv text","rows to csv","render csv"],
 "data.json_pointer":["json pointer","extract json path"],
 "data.json_diff":["compare json","json changes"],
 "data.join":["join tables","merge tables","inner join","left join"],
 "data.deduplicate":["remove duplicate records","deduplicate rows"],
 "graph.shortest_path":["shortest path","least cost path","dijkstra"],
 "graph.toposort":["topological sort","dependency order"],
 "graph.critical_path":["critical path","project scheduling"],
 "graph.components":["connected components","graph clusters"],
 "optimize.knapsack":["knapsack","capacity selection"],
 "optimize.schedule":["weighted interval scheduling","maximum value schedule"],
 "forecast.holt":["trend forecast","holt smoothing"],
 "forecast.errors":["forecast evaluation","forecast error","rmse mae"],
 "forecast.seasonal_naive":["seasonal naive forecast","seasonal baseline"],
 "numerics.solve":["solve linear system","linear equations"],
 "numerics.integrate":["trapezoid integration","integrate samples"],
 "signal.spectrum":["frequency spectrum","discrete fourier transform","frequency analysis"],
 "geometry.convex_hull":["convex hull"],
 "geometry.polygon":["polygon area","polygon perimeter"],
 "geo.great_circle":["great circle","distance between coordinates","geographic distance"],
 "github.repository":["github repository metadata","public repo information"],
 "github.pull_request":["pull request state","pull request metadata","github pr"],
 "github.workflow_runs":["github actions runs","github ci runs"],
 "github.check_runs":["github check runs","commit checks"],
 "pypi.project":["python package metadata","pypi package information"],
 "pypi.version":["python package release","pypi version"],
 "npm.latest":["npm latest version","javascript package latest"],
 "huggingface.model":["hugging face model metadata","model information"],
 "huggingface.dataset":["hugging face dataset metadata","dataset information"],
 "crossref.work":["doi metadata","crossref work"],
 "crossref.search":["search crossref","academic paper search"],
 "europepmc.search":["europe pmc","biomedical paper search"],
 "usgs.earthquake_query":["earthquake search","earthquake events"],
 "worldbank.series":["world bank time series","world bank indicator series"],
 "openai.search_docs":["search openai documentation","openai docs"],
 "microsoft.search_docs":["search microsoft docs","microsoft documentation"],
 "aws.search_docs":["search aws docs","aws documentation"],
 "context7.query_docs":["library documentation","context7 docs"],
 "deepwiki.ask":["ask repository documentation","deepwiki question"],
 "pocket.search":["search pocket catalog","find capability record"],
}
ALIASES.update({'math.normalize': ['min max normalization', 'scale sample range'], 'graph.scc': ['strongly connected components', 'directed cyclic components'], 'graph.transitive_reduction': ['transitive reduction', 'minimal dag reachability'], 'graph.minimum_cut': ['maximum flow minimum cut', 'network cut certificate'], 'graph.articulation': ['articulation vertices', 'bridge edges'], 'graph.euler_trail': ['euler trail', 'directed euler walk'], 'graph.greedy_coloring': ['dsatur coloring', 'greedy graph coloring'], 'optimize.assignment': ['hungarian assignment', 'minimum cost assignment'], 'optimize.interval_partition': ['interval partition', 'minimum concurrent resources'], 'linear.cholesky': ['cholesky factorization'], 'linear.qr_factor': ['qr factorization'], 'linear.symmetric_eigen': ['symmetric eigen decomposition'], 'numerics.cubic_spline': ['cubic spline interpolation'], 'numerics.simpson': ['simpson integration'], 'units.convert': ['dimension aware conversion', 'convert physical units'], 'uncertainty.linear_covariance': ['covariance propagation'], 'stats.kendall_tau_b': ['kendall tau b'], 'stats.cohen_d': ['cohen d effect size'], 'stats.theil_sen': ['theil sen slope'], 'stats.bootstrap_mean_ci': ['bootstrap mean confidence interval'], 'stats.winsorized_mean': ['winsorized mean'], 'forecast.conformal_radius': ['conformal prediction radius'], 'data.schema_infer': ['infer table schema'], 'data.schema_validate': ['validate table schema'], 'data.reconcile_keys': ['reconcile record keys'], 'dev.semver_compare': ['semantic version comparison'], 'dev.license_policy': ['license policy classification'], 'research.citation_links': ['citation link extraction'], 'research.revision_diff': ['compare source revisions']})
ALIASES.update({'graph.all_pairs_distance': ['all pairs shortest distances', 'signed graph distance matrix', 'floyd warshall'], 'graph.dag_path_counts': ['exact dag path counts', 'count paths in acyclic graph'], 'optimize.coin_change': ['minimum coin change', 'fewest coins for target'], 'linear.pivot_rank': ['matrix pivot rank', 'rank by elimination'], 'linear.slogdet': ['signed log determinant', 'log absolute determinant'], 'linear.tridiagonal_solve': ['tridiagonal linear solve', 'thomas algorithm'], 'linear.conjugate_gradient': ['conjugate gradient solve'], 'numerics.polynomial_calculus': ['polynomial derivative integral'], 'numerics.barycentric': ['barycentric interpolation'], 'numerics.richardson': ['richardson extrapolation'], 'signal.cross_correlation': ['lagged cross correlation'], 'research.identifiers': ['extract scholarly identifiers'], 'research.bibliography_collision': ['bibliography identity collision'], 'research.publication_interval': ['publication uncertainty interval'], 'research.attestation_history': ['attestation revision history'], 'research.citation_coverage': ['citation evidence coverage'], 'data.composite_unique': ['composite key uniqueness'], 'data.functional_dependency': ['functional dependency audit'], 'data.foreign_key_check': ['foreign key integrity'], 'data.decolumnarize': ['columnar table to rows'], 'data.interval_overlap_audit': ['interval overlap audit'], 'data.schema_compatibility': ['schema compatibility audit'], 'stats.mann_whitney': ['mann whitney u test'], 'stats.welch_t': ['welch unequal variance t test'], 'stats.paired_t': ['paired samples t test'], 'stats.fisher_exact': ['fisher exact test'], 'stats.ljung_box': ['ljung box portmanteau test'], 'forecast.pinball': ['quantile pinball loss'], 'forecast.ensemble_crps': ['ensemble crps score'], 'forecast.rolling_seasonal': ['rolling seasonal baseline'], 'dev.patch_lines': ['patch line count'], 'dev.declaration_diff': ['declaration change diff'], 'dev.api_contract_diff': ['api contract change diff'], 'federalregister.document': ['federal register document number'], 'federalregister.search': ['search federal register'], 'federalregister.agency': ['federal register agency metadata'], 'datacite.doi': ['datacite doi metadata']})
ALIASES.update({"data.asof_lookup":["backward as of lookup","asof lookup","backward timestamp lookup"],"data.group_lag":["grouped ordered lag","ordered group lag"],"data.interval_coverage":["interval coverage gaps","interval union coverage"]})

# Practical intent phrases are reviewed for exact bound operation semantics; analysis only.
for _route,_phrases in {'data.schema_validate': ['required table schema', 'records that fail schema'], 'dev.lock_diff': ['lockfile integrity drift', 'dependency lockfile comparison', 'same version checksum changes'], 'dev.api_contract_diff': ['api signature changes', 'public api changes'], 'dev.semver_conflict_core': ['dependency version requirements', 'dependency version conflicts'], 'dev.path_portability_audit': ['windows portability issues', 'windows filename portability'], 'research.publication_interval': ['paper dates straddle', 'research cutoff date uncertainty'], 'research.citation_coverage': ['unresolved bibliography references', 'unresolved bibliography identifiers'], 'research.query_overlap': ['scholarly search result lists', 'scholarly search result overlap'], 'text.metrics': ['count words and characters', 'word count and characters']}.items():
    ALIASES.setdefault(_route,[]).extend(_phrases)
# Conjunctive local concepts require all independent intent anchors. They never grant execution.
CONCEPTS={'dev.path_portability_audit': [['windows'], ['path', 'paths', 'filename', 'filenames', 'file names'], ['archive', 'bundle', 'package', 'packaging', 'portability', 'collision', 'collisions', 'trouble', 'conflict'], ['check', 'audit', 'trouble', 'collision', 'collisions', 'conflict', 'conflicts', 'portability', 'portable', 'issues', 'problem', 'problems']], 'data.join_cardinality': [['table', 'tables', 'rows', 'records'], ['join', 'joined', 'joining', 'match', 'matched', 'matching'], ['pairs', 'pair count', 'cardinality', 'cartesian', 'multiplicity'], ['too many', 'blow up', 'count', 'budget', 'estimate', 'predict', 'expected', 'potential']], 'data.interval_coverage': [['interval', 'intervals', 'shift', 'shifts', 'time slots', 'time windows', 'meeting slots'], ['gap', 'gaps', 'downtime', 'uncovered', 'uncovered time'], ['between', 'coverage', 'downtime', 'covered', 'remaining', 'union']], 'dev.checksum_list_parse': [['checksum', 'checksums', 'sha256', 'sha 256', 'sha512', 'sha 512'], ['listing', 'list', 'manifest', 'records'], ['read', 'parse', 'extract', 'normalize', 'normalized']], 'dev.lock_version_inventory': [['package', 'packages', 'dependency', 'dependencies'], ['version', 'versions'], ['location', 'locations', 'tree', 'occurrence', 'occurrences', 'paths'], ['duplicate', 'duplicates', 'multiple', 'repeated', 'different']], 'research.source_agreement': [['source', 'sources', 'source labels', 'indexes'], ['agree', 'agreement', 'disagree', 'disagreement', 'compare', 'matching'], ['hash', 'hashes', 'digest', 'digests'], ['cutoff', 'observed', 'recorded', 'timestamp']], 'text.edit_distance': [['edit', 'edits', 'insertions', 'deletions', 'substitutions'], ['letter', 'letters', 'character', 'characters', 'single letter'], ['typo', 'typos', 'word', 'words', 'string', 'strings'], ['how many', 'count', 'distance', 'minimum', 'needed', 'number', 'steps']]}
DENIED=re.compile(r"\b(?:private\s+(?:repository|repo|account|data|files)|(?:place|submit|execute)\s+(?:a\s+)?(?:live\s+)?(?:trade|order)|(?:delete|push|merge)\s+(?:a\s+)?(?:github\s+)?(?:repository|repo|branch|pull request)|run\s+(?:a\s+)?(?:shell|terminal)\s+(?:command|script)|send\s+(?:an?\s+)?(?:email|message)|extract\s+(?:a\s+)?(?:password|secret|credential))\b",re.I)
PRIVATE_KEY=re.compile(r"(?:password|authorization|cookie|api[_-]?key|access[_-]?token|client[_-]?secret|credential)",re.I)
def norm(s):
    return " ".join(re.findall(r"[a-z0-9]+",s.lower()))
def terms(s):
    return {x for x in norm(s).split() if x not in STOP}
def phrase(q,p):return bool(p) and (" "+norm(p)+" ") in (" "+norm(q)+" ")
# The working set includes every bound route, including bundled catalog operations.
# A cache smaller than one full pass evicts every entry on each subsequent query.
@lru_cache(maxsize=8192)
def _route_terms(route,description,aliases):
    # Static reviewed route definitions only. Never cache user query or arguments.
    names=frozenset(terms(route));common=names|frozenset(terms(description))
    phrases=tuple((bool(p),norm(p),frozenset(terms(p))) for p in aliases)
    return names,common,phrases
def validate_request(query,options):
    if not isinstance(query,str) or not 1<=len(query.strip())<=512 or len(query.encode())>2048:raise Refused("invalid bounded intent")
    if not isinstance(options,dict) or set(options)-{"route_arguments","allow_public","limit","workflow_intents","resolve_by_schema","discover_by_schema","task_recipe"}:raise Refused("invalid routing options")
    if len(canonical(options))>32768:raise Refused("routing arguments too large")
    if "route_arguments" in options and not isinstance(options["route_arguments"],dict):raise Refused("route_arguments must be an object")
    if type(options.get("allow_public",False)) is not bool or type(options.get("resolve_by_schema",False)) is not bool or type(options.get("discover_by_schema",False)) is not bool:raise Refused("boolean routing option required")
    if type(options.get("limit",5)) is not int or not 1<=options.get("limit",5)<=8:raise Refused("limit must be 1..8")
    def secret(v,depth=0):
        if depth>24:raise Refused("routing arguments too deeply nested")
        if isinstance(v,dict):
            if any(PRIVATE_KEY.search(k) for k in v):raise Refused("secret-like argument names are not accepted by routing")
            for x in v.values():secret(x,depth+1)
        elif isinstance(v,list):
            for x in v:secret(x,depth+1)
    secret(options)
    if "task_recipe" in options and set(options)!={"task_recipe"}:raise Refused("task recipe mode is exclusive")
    if "workflow_intents" in options and ("route_arguments" in options or "discover_by_schema" in options):raise Refused("choose one recommendation mode")
    if options.get("discover_by_schema") and ("route_arguments" not in options or options.get("resolve_by_schema") or "workflow_intents" in options):raise Refused("schema discovery requires explicit direct arguments and no schema resolution")
ROUTE_ID=re.compile(r"(?<![a-z0-9_.-])[a-z][a-z0-9_-]*(?:\.[a-z][a-z0-9_-]*)+(?![a-z0-9_-])",re.I)
def explicit_routes(query,rows):
    # Recognize dotted route IDs only in registered route namespaces, not arbitrary domains.
    names={row["route"] for row in rows};namespaces={n.split(".")[0] for n in names}
    mentioned=set()
    for match in ROUTE_ID.finditer(query.lower()):
        name=match.group().rstrip(".")
        if name.split(".")[0] in namespaces and (name in names or name.split(".")[-1] not in {"com","org","net","io","gov","edu"}):mentioned.add(name)
    return mentioned,names

def schema_discovery(executor,rows,options,semantic_candidates):
    """Bounded local schema exploration. A valid input shape is not task intent."""
    args=options["route_arguments"];keys=set(args)
    def has_ref(v):
        return isinstance(v,dict) and ("$ref" in v or any(has_ref(x) for x in v.values())) or isinstance(v,list) and any(has_ref(x) for x in v)
    def out(status,candidates,eligible,validated,attempted):
        limit=options.get("limit",5)
        return {"status":status,"attempted":False,"selected":None,"candidates":candidates[:limit],"requires_explicit_execute":True,
                "schema_discovery":{"basis":"VALIDATED_INPUT_SHAPE_NOT_TASK_INTENT","requires_explicit_route_selection":True,"eligible_count":eligible,"validated_count":validated,
                                    "plan_validations":attempted,"validation_cap":16,"truncated":len(candidates)>limit}}
    if not keys or has_ref(args):return out("SCHEMA_DISCOVERY_NEEDS_INPUT",[],0,0,0)
    eligible=[];scores={c[1]:c[0] for c in semantic_candidates}
    for row in rows:
        route=row["route"]
        if row["kind"]!="local_compute" or route.startswith("pocket."):continue
        c=contract(executor,route)
        if c and c["closed"] is True and set(c["required"])<=keys<=set(c["fields"]):eligible.append((route,c))
    if len(eligible)>16:return out("SCHEMA_DISCOVERY_TOO_BROAD",[],len(eligible),0,0)
    valid=[]
    for route,c in sorted(eligible,key=lambda x:(-scores.get(x[0],0),x[0])):
        p=executor.run(route,args,"plan")
        if p.get("status")=="READY_TO_TEST" and p.get("attempted") is False:
            hints=argument_hints(c,args);hints["schema_review"]["validator_state"]="VALIDATED";hints["schema_review"]["disagrees_with_success"]=bool(hints["schema_review"]["issues"])
            valid.append({"route":route,"score":scores.get(route,0),"reasons":["validated input shape; intent unconfirmed"],"availability":"AVAILABLE_TO_PLAN",
                          "arguments_state":"VALIDATED","required_fields":hints["required_fields"],"argument_hints":hints,"explicit_selector":"route:"+route})
    return out("SCHEMA_CANDIDATES_NEED_SELECTION" if valid else "SCHEMA_NO_VALIDATED_CANDIDATES",valid,len(eligible),len(valid),len(eligible))

def recommendation(executor,query,options=None):
    options={} if options is None else options
    workflow_mode=isinstance(options,dict) and "workflow_intents" in options
    recipe_mode=isinstance(options,dict) and "task_recipe" in options
    def result(status,candidates=None,selected=None):
        if recipe_mode:return {"status":status,"attempted":False,"requires_explicit_execute":True,"recipe_id":None,"recipe_candidates":[],"missing_fields":[],"invalid_fields":[],"steps":[],"controls":None,"plan":None,"scope":"REVIEWED_LOCAL_TEMPLATE_ONLY"}
        if workflow_mode:return {"status":status,"attempted":False,"requires_explicit_execute":True,"diagnostics":[],"steps":[],"plan":None}
        return {"status":status,"attempted":False,"selected":selected,"candidates":candidates or [],"requires_explicit_execute":True}
    try:validate_request(query,options)
    except (Refused,ValueError,TypeError,RecursionError,OverflowError):
        if workflow_mode or recipe_mode:return result("REFUSED")
        return {"status":"REFUSED","attempted":False,"detail":"Invalid bounded intent or routing options"}
    if DENIED.search(query):return result("OUT_OF_SCOPE")
    if re.search(r"\b(?:not|never|avoid|exclude|without|don.t|except|rather than|instead of)\b",query,re.I):return result("AMBIGUOUS")
    if recipe_mode:
        if re.match(r"^(route|catalog)\s*:",query.strip(),re.I):return result("REFUSED")
        from task_recipes import task_recipe_plan
        return task_recipe_plan(executor,query,options["task_recipe"])
    # Explicit selectors separate operations from catalog references. No lookup
    # or provider call happens here; catalog membership is not an execution grant.
    selector=re.match(r"^(route|catalog)\s*:(.*)$",query.strip(),re.I|re.S)
    if selector:
        if workflow_mode or options.get("discover_by_schema"):return result("REFUSED")
        mode,payload=selector[1].lower(),selector[2].strip()
        if not payload:return result("REFUSED")
        if mode=="catalog":
            if "route_arguments" in options or options.get("resolve_by_schema"):return result("REFUSED")
            kinds={"any","tool","skill","repository","plugin","mcp","ecosystem","model","space","dataset","workflow","adapter","frontier","recipe","plugin_lead"}
            kind="any"
            if ":" in payload:
                kind,payload=payload.split(":",1);kind=kind.strip().lower();payload=payload.strip()
            if kind not in kinds or not payload or len(payload)>512 or any(ord(c)<32 for c in payload):return result("REFUSED")
            return {**result("REFERENCE_LOOKUP_REQUIRED"),"reference_lookup":{"existence_verified":False,"execution_binding_verified":False,
                     "host_tool":"pocket_to_infinity","host_arguments":{"operation":"search","query":payload,"kind":kind,"limit":options.get("limit",5)},
                     "portable_route":"pocket.search","portable_arguments":{"query":payload,"kind":kind,"limit":options.get("limit",5)}}}
        if re.search(r"\b(?:and|then|also|or|versus|vs|but)\b",payload,re.I):return result("AMBIGUOUS")
        route=payload.lower()
        if not re.fullmatch(r"[a-z][a-z0-9_-]*(?:\.[a-z][a-z0-9_-]*)+",route):return result("REFUSED")
        if route not in executor.routes:return result("NO_MATCH")
        rec=recommendation(executor,route,options)
        # One exact selector has one candidate; never suggest unrelated routes.
        rec["candidates"]=[c for c in rec.get("candidates",[]) if c["route"]==route]
        return rec
    if "workflow_intents" in options:return recommend_intent_workflow(executor,options)
    query_norm=norm(query);query_phrase=" "+query_norm+" ";ts={x for x in query_norm.split() if x not in STOP}
    if not ts:return result("NO_MATCH")
    rows=executor.list(); candidates=[]; exact=query.strip().lower(); matches=[]
    mentioned,bound=explicit_routes(query,rows)
    if len(mentioned)>1:return result("AMBIGUOUS")
    if mentioned-bound:return result("NO_MATCH")
    explicit=next(iter(mentioned),None)
    concept_hits={}
    for route,groups in CONCEPTS.items():
        hits=[next((p for p in group if (" "+norm(p)+" ") in query_phrase),None) for group in groups]
        if all(hits):concept_hits[route]=set().union(*(terms(p) for p in hits))
    for row in rows:
        route=row["route"]; desc=row["description"]
        names,vocabulary,normalized_aliases=_route_terms(route,desc,tuple(ALIASES.get(route,())))
        common=ts & vocabulary
        if not normalized_aliases and len(common)<2 and explicit!=route and route not in concept_hits:
            continue
        phrases=[tokens for present,p,tokens in normalized_aliases if present and (" "+p+" ") in query_phrase]
        alias=max(map(len,phrases),default=0)
        concept=concept_hits.get(route)
        if alias or concept:matches.append((route,(max(phrases,key=len) if alias else set()) | (concept or set())))
        # A generic word (e.g. 'data') alone is not a semantic match.
        if explicit==route:score=100;why=["exact route" if exact==route else "explicit route identifier"]
        elif any(query_norm==p for _,p,_ in normalized_aliases):score=80;why=["exact intent phrase"]
        elif concept:score=42+len(concept)+len(common);why=["conjunctive local intent anchors"]
        elif alias:score=15+3*alias+3*len(ts&names)+len(common);why=["intent phrase"]
        elif len(common)>=2:score=3*len(ts&names)+len(common);why=["shared intent terms"]
        else:continue
        candidates.append((score,route,row,why))
    candidates.sort(key=lambda x:(-x[0],x[1]))
    if not candidates:
        if options.get("discover_by_schema") and not explicit and not re.search(r"\b(?:then|also|or|versus|vs|but)\b",query,re.I):return schema_discovery(executor,rows,options,candidates)
        return result("NO_MATCH")
    multi=len(concept_hits)>1 or any(r!=s and not a&b for i,(r,a) in enumerate(matches) for s,b in matches[i+1:])
    explicit_multi=bool(explicit and re.search(r"\b(?:and|then|also|or|versus|vs|but)\b",query,re.I) and any(r!=explicit for r,_ in matches))
    def has_ref(v):
        if isinstance(v,dict):return "$ref" in v or any(has_ref(x) for x in v.values())
        return isinstance(v,list) and any(has_ref(x) for x in v)
    def annotate(candidate):
        score,route,row,why=candidate
        local=row["kind"]=="local_compute"; availability="AVAILABLE_TO_PLAN" if local or options.get("allow_public",False) else "PUBLIC_READ_NOT_SELECTED"
        state="NOT_PROVIDED"
        if "route_arguments" in options and availability=="AVAILABLE_TO_PLAN":
            if has_ref(options["route_arguments"]):state="UNRESOLVED_REFERENCE"
            else:
                plan=executor.run(route,options["route_arguments"],"plan")
                state="VALIDATED" if plan.get("status")=="READY_TO_TEST" and plan.get("attempted") is False else "INVALID_INPUT"
        hints=argument_hints(contract(executor,route),options.get("route_arguments"))
        if hints is not None:
            review=hints["schema_review"];review["validator_state"]=state
            review["disagrees_with_success"]=state=="VALIDATED" and bool(review["issues"])
        return {"route":route,"score":score,"reasons":why,"availability":availability,"arguments_state":state,"required_fields":hints["required_fields"] if hints else None,"argument_hints":hints}
    limit=options.get("limit",5);shown=[annotate(c) for c in candidates[:limit]]
    top=shown[0]
    # Opt-in schema disambiguation is local-only, never an authorization grant.
    # Inspect every near contender (not only visible results) and abstain if
    # semantic evidence is weak, multiple intents, unknown/open schema, public
    # availability, or unresolved references make the comparison unsafe.
    if options.get("resolve_by_schema") and "route_arguments" in options and not explicit and not multi and not re.search(r"\b(?:and|then|also|or|versus|vs|but)\b",query,re.I) and not has_ref(options["route_arguments"]) and top["score"]>=8:
        near=[c for c in candidates if top["score"]-c[0]<4]
        if 2<=len(near)<=8 and all(c[2]["kind"]=="local_compute" and not c[1].startswith("pocket.") and (contract(executor,c[1]) or {}).get("closed") is True for c in near):
            checked=[annotate(c) for c in near];valid=[r for r in checked if r["arguments_state"]=="VALIDATED"]
            if len(valid)==1:
                winner={**valid[0],"reasons":[*valid[0]["reasons"],"schema disambiguation"]}
                visible=[winner,*[r for r in shown if r["route"]!=winner["route"]]][:limit]
                return result("MATCH_READY",visible,winner["route"])
    if explicit_multi or candidates[0][0]!=100 and (multi or candidates[0][0]<12 or (len(candidates)>1 and candidates[0][0]-candidates[1][0]<4)):
        if options.get("discover_by_schema") and not explicit and not multi and not re.search(r"\b(?:then|also|or|versus|vs|but)\b",query,re.I):return schema_discovery(executor,rows,options,candidates)
        return result("AMBIGUOUS",shown)
    if top["availability"]!="AVAILABLE_TO_PLAN":return result("PUBLIC_READ_NOT_SELECTED",shown)
    if top["arguments_state"]!="VALIDATED":return result("NEEDS_INPUT",shown)
    return result("MATCH_READY",shown,top["route"])


def recommend_intent_workflow(executor,options):
    """Compose only explicit user intent steps; call existing workflow planner, never execute."""
    import re
    from workflow import run_workflow
    def out(status,diagnostics=None,steps=None,plan=None):
        return {"status":status,"attempted":False,"requires_explicit_execute":True,
                "diagnostics":diagnostics or [],"steps":steps or [],"plan":plan}
    entries=options["workflow_intents"]
    if not isinstance(entries,list) or not 1<=len(entries)<=12:return out("REFUSED")
    seen=set(); diagnostics=[];steps=[]
    def has_ref(value):
        if isinstance(value,dict):return "$ref" in value or any(has_ref(x) for x in value.values())
        return isinstance(value,list) and any(has_ref(x) for x in value)
    for item in entries:
        if (not isinstance(item,dict) or set(item)!={"id","intent","arguments"} or
            not isinstance(item["id"],str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}",item["id"]) or item["id"] in seen or not isinstance(item["intent"],str) or not isinstance(item["arguments"],dict)):
            return out("REFUSED")
        seen.add(item["id"]);args=item["arguments"];derived=has_ref(args)
        opt={"allow_public":options.get("allow_public",False),"limit":options.get("limit",5)}
        if not derived:
            opt["route_arguments"]=args
            opt["resolve_by_schema"]=options.get("resolve_by_schema",False)
        rec=recommendation(executor,item["intent"],opt)
        route=rec.get("selected")
        state=rec["status"]
        literal_constraints=[]
        if derived and state=="NEEDS_INPUT":
            proposed=rec["candidates"][0]["route"]
            c=contract(executor,proposed)
            hint=argument_hints(c,args)
            literal_constraints=hint["constraint_mismatches"] if hint else []
            if executor.routes[proposed].kind!="local_compute" or proposed.startswith("pocket."):
                state="DERIVED_PUBLIC_REFUSED"
            elif hint is None or hint["missing_required"] or hint["unexpected_fields"]:
                state="NEEDS_INPUT"
            elif any(not has_ref(args[k]) for k in hint["type_mismatches"]) or hint["constraint_mismatches"]:
                state="NEEDS_INPUT"
            else:route=proposed;state="DEFERRED_REFERENCE_VALIDATION"
        diagnostics.append({"id":item["id"],"status":state,"selected":route,
                            "arguments_state":"DEFERRED_TO_EXECUTION" if derived and route else rec.get("candidates",[{}])[0].get("arguments_state") if rec.get("candidates") else None,
                            **({"constraint_mismatches":literal_constraints} if literal_constraints else {})})
        if route:steps.append({"id":item["id"],"route":route,"arguments":args})
    if len(steps)!=len(entries):return out("INTENT_WORKFLOW_NEEDS_INPUT",diagnostics)
    plan=run_workflow(executor,steps,"plan")
    if plan.get("status")!="WORKFLOW_PLANNED" or plan.get("attempted") is not False:
        return out("INTENT_WORKFLOW_REFUSED",diagnostics)
    return out("INTENT_WORKFLOW_PLANNED",diagnostics,steps,
               {"order":plan["order"],"dependencies":plan["dependencies"],"validation":"STRUCTURAL_PLAN_ONLY; references and provider results are checked at explicit execution"})
