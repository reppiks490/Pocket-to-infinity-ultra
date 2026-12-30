"""Compile a small set of typed offline workflows. Text is data, never a command."""
from dataclasses import dataclass
import re

from .local import ROUTES, normalized
from . import fact_tasks
from .local.contracts import Refused, canonical, digest, fields, inspect_input


@dataclass(frozen=True)
class Ref:
    step: str
    key: str
    expected: type


@dataclass(frozen=True)
class Step:
    name: str
    route: str
    arguments: dict
    guards: tuple = ()

    def describe(self):
        return {"id": self.name, "route": self.route, "kind": "local_compute",
                "depends_on": sorted(set(self.guards) | {v.step for v in self.arguments.values() if isinstance(v, Ref)}),
                "inputs": {k: ({"from":v.step, "field":v.key, "type":v.expected.__name__} if isinstance(v, Ref)
                               else {"type":type(v).__name__}) for k,v in self.arguments.items()}}

    def resolve(self, outputs):
        args = {}
        for key, value in self.arguments.items():
            if isinstance(value, Ref):
                out = outputs.get(value.step, {}).get(value.key)
                if type(out) is not value.expected:
                    raise Refused("Missing or invalid upstream output.")
                args[key] = out
            else:
                args[key] = value
        return args


BLOCK = re.compile(
    r"\b(?:deploy|publish|push|delete|install|upload|submit|transfer|buy|sell|trade|trading|"
    r"email|send|pay|place (?:a |an |live )?order|execute code|run (?:tests?|code|commands?)|"
    r"api key|credential|password|connect to|live data|shell|terminal|private repository)\b", re.I)
NEGATION = re.compile(r"\b(?:avoid|except|without|not|never|don['’]t|instead of|exclude)\b", re.I)
CHARTS = {
    "bar_chart":r"bar (?:graph|chart|plot)", "line_chart":r"line (?:chart|graph|plot)",
    "scatter_plot":r"scatter(?: ?plot)?", "box_plot":r"box[ -]?plot|box and whisker",
    "histogram":"histogram", "heatmap":r"heat[ -]?map", "donut":"do(?:ugh)?nut",
    "sankey":"sankey", "candlestick":r"candlesticks?|ohlc", "violin":"violin",
    "stacked_area":r"stacked[ -]area"
}


def pick(a, keys):
    return {k:a[k] for k in keys.split() if k in a}


def require(test, message):
    if not test:
        raise Refused(message)


def table(a, add):
    fields(a, ["csv","group","value"])
    add("totals","table.totals",a)
    add("audit","table.check_totals",{**a,"groups":Ref("totals","groups",list)})
    add("chart","viz.bar_chart",{"labels":Ref("totals","labels",list),
                                 "values":Ref("totals","values",list),
                                 "title":(a["value"]+" by "+a["group"])[:96]}, ("audit",))


def documents(a, add, goal):
    fields(a, ["documents"], ["query","limit","field","quotes","questions","threshold"])
    if not any(k in a for k in ("query","questions","field","quotes","threshold")) and not re.search(r"\b(?:duplicates?|deduplicate)\b", goal):
        raise Refused("Supply a query, a measurement field, questions or exact quotes with your documents.")
    if "limit" in a and "query" not in a:
        raise Refused("Supply a query when limiting passages.")
    if "query" in a:
        if re.search(r"\b(?:exact phrase|concordance|verbatim)\b",goal):
            add("passages","docs.concordance",pick(a,"documents query limit"))
        else:
            method = "docs.search" if re.search(r"\b(?:rank|search|bm25)\b", goal) else "docs.digest"
            add("passages",method,pick(a,"documents query limit"))
            add("evidence","docs.verify_quotes",dict(documents=a["documents"],quotes=Ref("passages","quotes",list)))
    for key, op in (("field","measurements"),("quotes","verify_quotes"),("questions","coverage")):
        if key in a:
            add(op, "docs."+op, {"documents":a["documents"],key:a[key]})
    if "threshold" in a or re.search(r"\b(?:duplicates?|deduplicate)\b", goal):
        add("duplicates","docs.duplicates",pick(a,"documents threshold"))


def ledger(a, add):
    fields(a, ["left","right"], ["days","left_control","right_control"])
    for side in ("left","right"):
        add(side, "ledger.normalize", {"rows":a[side]})
    if "left_control" in a or "right_control" in a:
        normalized("ledger.prove",dict(left=a["left"],right=a["right"],pairs=[],**pick(a,"left_control right_control")))
    require(a["left"] or a["right"], "At least one statement needs a row.")
    pair = dict(left=Ref("left","rows",list),right=Ref("right","rows",list),days=a.get("days",0))
    require(type(pair["days"]) is int and 0 <= pair["days"] <= 31,"Use a day tolerance between 0 and 31.")
    add("matching", "ledger.match", pair)
    add("controls","ledger.prove",dict(**pair,pairs=Ref("matching","pairs",list),
                                        **pick(a,"left_control right_control")))


def software(a, add, goal):
    fields(a, ["files"], ["changed","tests"])
    add("imports","dev.import_map",{"files":a["files"]})
    graph = dict(nodes=Ref("imports","nodes",list),edges=Ref("imports","edges",list))
    add("build_order","dev.module_boundaries",graph)
    if "changed" in a or "tests" in a or re.search(r"\b(?:impact|tests?|affected)\b",goal):
        require("changed" in a and "tests" in a, "Name the changed files and candidate tests.")
        # Check the supplied path references before any operation runs.
        normalized("dev.change_tests",dict(nodes=[x["path"] for x in a["files"]],edges=[],
                                          changed=a["changed"],tests=a["tests"]))
        add("coverage","dev.change_tests",dict(**graph,changed=a["changed"],tests=a["tests"]))


def series(a, add):
    fields(a,["values"],["period","horizon","holdout"])
    add("evaluation","series.backtest",pick(a,"values period holdout"))
    require(type(a.get("horizon",1)) is int and 1 <= a.get("horizon",1) <= 30, "Use a horizon of 1 to 30.")
    add("projection","series.project",dict(method=Ref("evaluation","winner",str),**pick(a,"values period horizon")))
    add("chart","viz.line_chart",dict(series=Ref("projection","series",list),title="Observed and projected samples"))


def compile_task(request):
    fields(request, ["goal","inputs"], ["execute_authorized","permissions","reviewed_workflow_sha256"])
    inspect_input(request)
    goal=request["goal"]
    require(isinstance(goal,str) and 1<=len(goal.strip())<=512, "Provide a clear task goal.")
    goal=goal.lower()
    require(not BLOCK.search(goal), "Only offline analysis is available. No external action is permitted.")
    require(not NEGATION.search(goal), "Clarify the operation using one positive instruction.")
    require(type(request.get("execute_authorized",False)) is bool,"Invalid execution authorization.")
    permissions=request.get("permissions",{})
    fields(permissions, [], ["allow_local_compute","allow_public_reads","approved_routes"])
    require(permissions.get("allow_local_compute",True) is True,"Local computation is denied.")
    require(permissions.get("allow_public_reads",False) is False, "Public reads are unavailable on this interface.")
    approved=permissions.get("approved_routes")
    if "approved_routes" in permissions:
        require(type(approved) is list and all(type(x) is str for x in approved),"Use a route allowlist.")
    steps=[]

    def add(name, route, args, guards=()):
        require(len(steps)<16 and all(s.name!=name for s in steps),"Split this task into smaller requests.")
        require(route in ROUTES and (approved is None or route in approved), "Route unavailable or denied by allowlist: "+route)
        if not any(isinstance(v,Ref) for v in args.values()):
            normalized(route,args)
        steps.append(Step(name, route, args, guards))

    a=request["inputs"]
    require(type(a) is dict, "Use named task inputs.")
    charts = [key for key,pattern in CHARTS.items() if re.search(r"\b(?:"+pattern+r")\b",goal)]
    require(not re.search(r"\b(?:browse|internet|on the web|online|real[ -]?time|download|look up live|video games?|mobile app|order now)\b",goal),
            "This workflow only supports analysis of supplied data and local artifacts.")
    if "library" in a or "documents" in a:
        require(re.search(r"\b(?:documents?|notes?|brief|sources?|research|digest|summari[sz]e|report|evidence|cit(?:e|ations?)|"
                          r"rank|search|find|questions?|compare|verif\w*|quotes?|quotations?|exact phrase|concordance|"
                          r"measurements?|contradict\w*|check|deduplicate|duplicates?|conflicts?|agree\w*)\b",goal),
                "Specify a cited brief, source comparison or evidence check.")
    if "table" in a or "csv" in a:
        require(not re.search(r"\b(?:variance|deviation|percentiles?|regression|correlation|forecasts?|averages?|medians?|mean|maximum|minimum)\b",goal),
                "This report calculates grouped sums and row counts. Specify that analysis.")
    if "files" in a:
        require(not charts and re.search(r"\b(?:debug|map|dependencies|imports?|modules?|tests?|affected|impact|code|build order|cycles?|graph|analy[sz]e|review|rebuild|changes?)\b",goal),
                "Specify import mapping, build order or change impact. Files are analyzed as text.")
        require(not re.search(r"\b(?:fix|implement|rewrite|generate|compile|build (?:a|my|this|the))\b",goal),
                "This workflow analyzes source and selects tests. Supply a static analysis goal.")
    if (not a or {"quantity","amount","places","month"} & a.keys() or
            set(a)=={"start","end"} or ("points" in a and not charts)):
        fact_tasks.plan(a,goal,add,Ref,charts)
    elif "schema" in a or "records" in a:
        require(not charts and re.search(r"\b(?:validator|validation|validate|check records)\b",goal)
                and not re.search(r"\b(?:javascript|java|typescript|ruby|csharp|rust|kotlin|scala)\b",goal),
                "Specify a Python record validator with a schema and sample records.")
        fields(a,["schema","records"])
        add("validator","dev.build_validator",a)
        add("validator_audit","dev.check_validator",dict(**a,source=Ref("validator","source",str),
                                                          expected=Ref("validator","expected",list)))
    elif "library" in a or "table" in a:
        fields(a,["library","table"])
        require(type(a["library"]) is dict and type(a["table"]) is dict,"Supply the library and table as objects.")
        documents(a["library"],add,goal)
        require(steps,"Provide a research query, questions or field.")
        require(not charts or charts==["bar_chart"], "Combined briefs support grouped bar charts.")
        table(a["table"],add)
    elif "documents" in a:
        require(not charts,"Supply a table and library together to include a bar chart.")
        documents(a,add,goal)
    elif "files" in a:
        software(a,add,goal)
    elif "left" in a or "right" in a:
        require(not charts and re.search(r"\b(?:reconcile|reconciliation|statement[s]?|ledgers?|match)\b",goal),
                "Specify ledger reconciliation with left and right statements.")
        ledger(a,add)
    elif "as_of" in a and "rows" in a:
        require(not charts and re.search(r"\b(?:ag[eiy]\w*|due|overdue|invoice[s]?|arrears|buckets?)\b",goal), "Specify invoice aging.")
        add("aging","ledger.aging",a)
    elif "csv" in a:
        require(not charts or charts==["bar_chart"],"For CSV use a grouped bar chart with group and value names.")
        require(re.search(r"\b(?:totals?|sum|aggregate|report|chart|breakdown|analyze|analyse)\b",goal),
                "Specify grouped totals or a bar chart.")
        table(a,add)
    elif re.search(r"\b(?:forecast|projection|project|backtest|predict)\b",goal) and "values" in a:
        require(not charts or charts==["line_chart"],"Projections support a line chart.")
        series(a,add)
    elif charts:
        require(len(charts)==1, "Select one visualization per standalone chart request.")
        add("chart","viz."+charts[0],a)
    require(steps,"Supply supported inputs. Use examples for the exact fields.")
    plan={"version":1,"goal":goal,"inputs":a,"permissions":permissions,"steps":[s.describe() for s in steps]}
    if any(s.route.startswith("facts.") for s in steps):
        plan["dataset_manifest"]=fact_tasks.facts.MANIFEST
    workflow_sha256=digest(plan)
    if "reviewed_workflow_sha256" in request:
        require(request["reviewed_workflow_sha256"]==workflow_sha256,"The reviewed plan changed. Plan again.")
    return steps, workflow_sha256
