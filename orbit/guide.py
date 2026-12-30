"""Task-directed, local-only selection and explicit review for small hosts.

No task text is ever interpreted as a program or used as a route argument.
A proposal stores a bounded copy of the exact flow in this MCP session.
"""
from collections import OrderedDict
import re
import time
import unicodedata

from ultra.common import Refusal, digest, encode, parse, require
from .brief import budget, concise, fit_response, readback
from .catalog import validate
from .recipes import RECIPES, prepare
from .questions import prepare_questions
from .search import search

# These terms describe task outcomes. The value of a user's input, pasted
# documents and typed table cells are never sent to the ranker.
PURPOSE = {
    "process_review":"workflow conformance deviations repair missing extra steps compare expected route compliance support ticket history",
    "process_observe":"case logs lead cycle time backlog idle bottleneck queue delays open work handoffs overlap rework",
    "calibration_curve":"calibrate polynomial measurement curve standards instrument replicate uncertainty residual plot prediction interval",
    "calibration_unknown":"inverse calibration unknown measurements recover level from sensor readings multiple roots ambiguous solutions",
    "nonlinear_response":"fit nonlinear saturating signal peaks Gaussian decay attenuation logistic model parameter confidence estimates",
    "scenario_choice":"choose option alternatives decision worst case tradeoff scenarios expected loss regret probability information",
    "evidence_report":"source citations quote passages evidence verify references extractive grounded summary short brief",
    "forecast_audit":"forecast predictions errors compare baseline rolling bias accuracy prediction model evaluation history",
    "csv_summary":"summarize CSV grouped totals count average grouped statistics breakdown by category",
    "typed_table_review":"clean filter calculate derived column sort quality missing values rolling cumulative window table",
    "unit_report":"unit conversion exact measurement inches length distance convert rounded report",
    "text_inspection":"text reading time readability Unicode codepoints word formatting identifier case",
    "diagram_audit":"diagram graph connectivity isolated nodes components cycles round trip adjacency matrix",
    "png_contact_review":"several photos thumbnails arrange image grid contact sheet palette PNG collage",
    "png_resize_review":"resize one PNG image nearest pixel palette dimensions",
}
# At least two concept groups must match. Unclear ties prompt selection.
CONCEPTS={
    "process_review":("log case process workflow ticket trace activity activities order","expected conformance compliant compliance deviation skipped missing extra repair align correction"),
    "process_observe":("log case process workflow ticket trace activity activities backlog","wait waiting idle delay delays slow queue overlap duration bottleneck bottlenecks handoffs rework"),
    "calibration_curve":("polynomial calibrate calibration instrument measurements regression","fit uncertainty confidence levels reference errors predict prediction residuals curve standards interval"),
    "calibration_unknown":("reading readings instrument calibration sensor response","invert inverse recover unknown possible ambiguous roots"),
    "nonlinear_response":("nonlinear saturating saturation decay logistic gaussian peaks exponential","fit response regression signal estimate curve parameters"),
    "scenario_choice":("scenario scenarios payoff payoffs options decision uncertainty alternatives","regret choose compare loss worst minimax information"),
    "evidence_report":("citations cite evidence passage passages sources documents quotes quotations sources","audit check cite cited summary verify brief report support grounded traceable"),
    "forecast_audit":("forecast forecasts prediction predictions","accuracy compare baseline error errors rolling audit evaluate score bias"),
    "csv_summary":("csv delimited","sum average group grouped total totals summarize category mean breakdown"),
    "typed_table_review":("table rows data column columns","filter sort rolling derived quality cumulative"),
    "unit_report":("convert conversion units measurement","length distance cm mm inch inches precision report exact round rounded"),
    "text_inspection":("text paragraph essay reading","readability unicode codepoints time inspect minutes"),
    "diagram_audit":("graph diagram network","connectivity cycle cycles matrix isolated components audit structural"),
    "png_contact_review":("images png photos pictures","grid sheet thumbnails contact collage arrange"),
    "png_resize_review":("image png photo picture","resize rescale dimensions scale shrink"),
}
_EXTERNAL=re.compile(r"\b(?:send|upload|publish|buy|purchase|deploy|post to|transfer money|place an order|"
                     r"execute trades?|live trading|make a payment|delete (?:my |the )?(?:files?|account)|"
                     r"email (?:this|the|my|it|them|to)|book (?:a|an|the|my)|write to (?:a |the )?server)\b")
_NEGATED=re.compile(r"\b(?:without|never|do not|don t|no)\s+(?:sending|send|uploading|upload|publishing|publish|posting|deploying|deploy)\b")


def plain(query):
    require(type(query) is str and query.strip() and len(query)<=512,"Give a task of at most 512 characters.")
    return " ".join(re.findall(r"[^\W_]+",unicodedata.normalize("NFKC",query).casefold()))


def make_entries(catalog):
    entries=dict(catalog.entries)
    for key,(description,inputs,build) in RECIPES.items():
        name="recipe."+key
        stages,_=build()
        available=all(catalog.entries.get(t["route"],{}).get("available") for t in stages)
        entries[name]=dict(route=name,description=description+" "+PURPOSE.get(key,""),
                           engine="recipe",inputs=inputs,required=list(inputs),outputs={},
                           available=available)
    return entries


def schema_for(catalog,item):
    if item["engine"]=="recipe":
        return dict(type="object",required=item["required"],additionalProperties=False,
                    properties={k:dict(type=t) for k,t in item["inputs"].items()})
    return catalog.schemas[item["route"]]


def input_state(catalog,item,inputs):
    schema=schema_for(catalog,item)
    props=schema.get("properties",{})
    missing=[key for key in schema.get("required",[]) if key not in inputs]
    extra=len(inputs.keys()-props.keys()) if schema.get("additionalProperties") is False else 0
    wrong=[]
    for key in sorted(inputs.keys()&props.keys()):
        try:
            validate(props[key],inputs[key])
        except Refusal:
            wrong.append(key)
    return missing,extra,wrong


def resolve_flow(catalog,name,inputs):
    if name.startswith("recipe."):
        return prepare(name[7:],inputs)
    # All values remain literal data, including strings and objects beginning with $.
    require(not any(k.startswith("$") for k in inputs),"Arguments must be named contract fields.")
    return {"inputs":inputs,"steps":[dict(id="answer",route=name,args={k:{"$input":k} for k in inputs})],
            "return":{"$from":"answer","path":[]}}


def rank(catalog,entries,query,inputs,focus=None):
    text=plain(query)
    if _EXTERNAL.search(_NEGATED.sub("",text)):
        return "EXTERNAL_ACTION",[]
    direct=focus if focus is not None else query.strip()
    require(type(direct) is str and direct.strip() and len(direct)<=512)
    target=direct if direct in entries else "recipe."+direct
    if target in entries:
        return "EXACT",[(target,"explicit selection",1.)]
    require(focus is None,"Select an exact ID from the candidate list.")
    if not text or not set(text.split()).difference(
            "please just do this that it something now help can you me make run the thing a for i need to with".split()):
        return "NO_MATCH",[]
    tokens=set(text.split())
    hints={"recipe."+key for key,groups in CONCEPTS.items() if "recipe."+key in entries and
           all(tokens.intersection(words.split()) for words in groups)}
    # Generic 'fit' or 'response' may describe different mathematical models.
    if "recipe.calibration_unknown" in hints:
        hints.discard("recipe.calibration_curve")
    if "recipe.nonlinear_response" in hints:
        hints.discard("recipe.calibration_curve")
    if "recipe.process_review" in hints and not re.search(r"\b(?:without|no) (?:an? )?(?:model|expected)",text):
        hints.discard("recipe.process_observe")
    elif re.search(r"\b(?:without|no) (?:an? )?(?:model|expected)",text):
        hints.discard("recipe.process_review")
    try:
        lexical=search(list(entries.values()),query,30)
    except ValueError:
        raise Refusal("Give a valid task description.") from None
    matches={row["route"]:row for row in lexical}
    scores=[]
    best=lexical[0]["score"] if lexical else 1.
    for name in matches.keys()|hints:
        item=entries[name]
        known=set(item["inputs"])
        supplied=inputs.keys()
        required=set(item["required"])
        coverage=len(supplied&required)/max(1,len(required))
        precision=len(supplied&known)/max(1,len(supplied))
        cues=name in hints
        hit=matches.get(name)
        relevance=hit["score"]/best if hit and best else 0.
        score=relevance+1.8*cues
        reasons=["task concepts"] if cues else ["description"]
        if supplied:
            score+=1.5*precision+.65*coverage
            if not (required-supplied) and supplied<=known:
                # A workflow may match several words but require additional
                # measurements. Prefer an equally relevant self-contained
                # operation when every provided argument satisfies its schema.
                _,_,invalid=input_state(catalog,item,inputs)
                score+=1.4 if invalid else 1.95
                reasons.append("complete field set")
            elif precision:
                reasons.append("matching input fields")
            if not precision:
                score-=1.
        if not item["available"]:
            reasons.append("runtime missing")
        scores.append((name,", ".join(reasons),score))
    scores.sort(key=lambda row:(-row[2],row[0]))
    if not scores or scores[0][2]<=0:
        return "NO_MATCH",[]
    top=scores[0][0]
    close=len(scores)>1 and scores[0][2]-scores[1][2]<.23
    if len(hints)>1 and not inputs:
        close=True
    confident=(top in hints or bool(inputs) and scores[0][2]>=3.5)
    return ("CHOOSE" if close or not confident else "SUGGESTED"),scores[:5]


def suggest(catalog,entries,runner,args):
    require(type(args) is dict and {"task"}<=args.keys()<={"task","inputs","focus","budget"})
    limit=budget(args.get("budget",4096))
    inputs=args.get("inputs",{})
    require(type(inputs) is dict and len(inputs)<=128 and len(encode(inputs))<=400000,
            "Use an object with at most 128 fields and 400 KB.")
    if "focus" in args:
        require(type(args["focus"]) is str,"Select an exact ID.")
    how,ranking=rank(catalog,entries,args["task"],inputs,args.get("focus"))
    response=dict(status=how,executed=0,permission="local_compute")
    candidates=[]
    flow=None
    if not ranking:
        response["next"]=("External writes and account actions are outside this local planner. Request only the local calculation."
            if how=="EXTERNAL_ACTION" else "Describe one output and the kind of data available.")
        return response,None
    for name,reason,_ in ranking:
        entry=entries[name]
        desc=RECIPES[name[7:]][0] if entry["engine"]=="recipe" else entry["description"]
        candidates.append(dict(id=name,available=entry["available"],purpose=desc[:150],reason=reason))
    if how=="CHOOSE":
        response["next"]="Choose a candidate by exact focus ID. No input was guessed."
    else:
        name=ranking[0][0]
        entry=entries[name]
        missing,extra,wrong=input_state(catalog,entry,inputs)
        response.update(focus=name,selection=how.lower(),purpose=candidates[0]["purpose"])
        if not entry["available"]:
            response.update(status="RUNTIME_REQUIRED",next="Inspect the local runtime. No provider will be called as a fallback.")
            if entry.get("on_device"):
                response["alternative"]="Export Atlas and run this calculation on a supported browser."
        elif extra or wrong:
            response.update(status="INVALID_INPUT",unexpected_fields=extra,invalid_fields=wrong,
                            next="Correct the named fields and remove unsupported fields. Values were not converted.")
            response["accepted"]=entry["inputs"]
        elif missing:
            response.update(status="NEEDS_INPUT",missing={k:entry["inputs"].get(k,"any") for k in missing},
                next="Supply the missing fields and repeat the request with this focus.")
        elif how!="EXACT" and not inputs:
            response.update(status="CHOOSE",next="Confirm an exact focus. Some routes have runtime-only schemas.")
        else:
            try:
                flow=resolve_flow(catalog,name,inputs)
                plan=runner.plan(flow)
            except Refusal as e:
                flow=None
                response.update(status="INVALID_INPUT",reason=str(e),next="Review the contract or the recipe limits before retrying.")
            else:
                response.update(status="PLANNED",plan_sha256=plan["plan_sha256"],
                    max_seconds=plan["max_seconds"],input_bytes=len(encode(inputs)),
                    steps=[dict(route=t["route"],checks=t["checks"]) for t in plan["steps"]],
                    next="Review all operations and inputs. Only after approval call pocket_apply with plan_sha256, a fresh request_id and execute_authorized=true.")
                candidates=[]
    # Never truncate the operations under review. Invite a larger request instead.
    response["candidates"]=candidates if how=="CHOOSE" else candidates[1:4]
    while response["candidates"] and len(encode(response))>limit:
        response["candidates"].pop()
    if not response["candidates"]:
        del response["candidates"]
    if len(encode(response))>limit or response["status"]=="CHOOSE" and "candidates" not in response:
        return dict(status="BUDGET_REQUIRED",executed=0,next="Increase the response budget to review the complete selection."),None
    return fit_response(response,limit),flow


class Guide:
    """Per-process proposals. Values and task descriptions never go to disk."""
    def __init__(self,catalog,runner,clock=time.monotonic):
        self.runner=runner
        self.catalog=catalog
        self.entries=make_entries(catalog)
        self.proposals=OrderedDict()
        self.clock=clock

    def expire(self):
        now=self.clock()
        for key,record in list(self.proposals.items()):
            if now>=record["until"]:
                self.proposals.pop(key)

    def plan(self,args):
        self.expire()
        response,flow=suggest(self.catalog,self.entries,self.runner,args)
        return self.save(response,flow)

    def questions(self,args):
        self.expire()
        return self.save(*prepare_questions(self.runner,args))

    def save(self,response,flow):
        if flow is not None:
            key=response["plan_sha256"]
            self.proposals.pop(key,None)
            self.proposals[key]=dict(payload=encode(flow),until=self.clock()+600)
            while len(self.proposals)>12 or sum(len(x["payload"]) for x in self.proposals.values())>2000000:
                self.proposals.popitem(last=False)
        return response

    def apply(self,args):
        self.expire()
        fields={"plan_sha256","request_id","execute_authorized"}
        require(type(args) is dict and fields<=args.keys()<=fields|{"resume","budget"})
        limit=budget(args.get("budget",4096))
        key=args["plan_sha256"]
        require(args["execute_authorized"] is True,"Explicit approval required.")
        require(type(key) is str and key in self.proposals,"Proposal unavailable in this process. Review a new plan.")
        flow=parse(self.proposals[key]["payload"],500000)
        # The runner recomputes the complete plan digest and source revision.
        record=self.runner.run(flow,key,args["request_id"],args.get("resume",False))
        return concise(record,limit)

    def result(self,args):
        self.expire()
        return readback(self.runner,args)

    def forget(self,args):
        require(type(args) is dict and set(args)=={"plan_sha256"})
        key=args["plan_sha256"]
        require(type(key) is str and re.fullmatch("[0-9a-f]{64}",key))
        proposal=self.proposals.pop(key,None)
        ids=[request_id for request_id,v in self.runner.cache.items() if v["plan"]==key]
        for i in ids:
            self.runner.cache.pop(i)
        return dict(status="FORGOTTEN",proposal_removed=proposal is not None,records_removed=len(ids))
