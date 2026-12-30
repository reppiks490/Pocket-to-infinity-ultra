"""Bounded plain questions become literal parameters and verified field selections.

This module recognizes a deliberately small language. It never executes a
calculation, evaluates a Python expression, infers a missing measurement or
dispatches a model. Plans use the same catalog and Runner as ordinary flows.
"""
import csv
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from io import StringIO
import re
import unicodedata

from ultra.common import digest,encode,parse,require,Refusal
from .brief import budget,fit_response
from .flow import checked_path
from .recipes import ref

NUMBER=r"-?(?:0|[1-9][0-9]{0,11})(?:\.[0-9]{1,12})?"
DATE=r"[0-9]{4}-[0-9]{2}-[0-9]{2}"
NAME=r"[A-Za-z][A-Za-z_0-9]{0,47}"
DECIMALS=dict(zip("zero one two three four five six seven eight nine ten eleven twelve".split(),range(13)))
ORDINARY="Specify the numbers, units, dates or complete lists explicitly. No values were inferred."
UNITS={
    "length":{"m":"meter meters metre metres","cm":"centimeter centimeters centimetre centimetres",
              "mm":"millimeter millimeters millimetre millimetres","km":"kilometer kilometers kilometre kilometres",
              "in":"inch inches","ft":"foot feet","yd":"yard yards"},
    "mass":{"kg":"kilogram kilograms","g":"gram grams","mg":"milligram milligrams",
            "lb":"pound pounds lbs","oz":"ounce ounces"},
    "area":{"m2":"m²","cm2":"cm²","mm2":"mm²","in2":"in²","ft2":"ft²"},
    "volume":{"L":"liter liters litre litres","mL":"milliliter milliliters millilitre millilitres",
              "m3":"m³","cm3":"cm³"},
    "time":{"s":"sec second seconds","min":"minute minutes","h":"hr hour hours"},
    "temperature":{"C":"°C celsius","F":"°F fahrenheit","K":"kelvin"},
    "change":{"delta_C":"ΔC","delta_F":"ΔF","delta_K":"ΔK"}
}
SYMBOLS={symbol:(family,unit) for family,units in UNITS.items()
         for unit,words in units.items() for symbol in [unit,*words.split()]}
NAMES={symbol.casefold():item for symbol,item in SYMBOLS.items() if len(symbol)>3}
NAMES.update({"ml":("volume","mL"),"l":("volume","L")})
UNIT=r"(?:[A-Za-zΔ°][A-Za-z0-9²³_]{0,18})"
EXAMPLES=[
    "12 choose 4",
    "Convert 2.54 cm to inches to 3 decimal places",
    "Round 123.456 to 3 significant figures",
    "Convert FF from base 16 to base 10",
    "Count business days from 2026-01-01 through 2026-01-09 except 2026-01-02",
    "What date is 5 working days after 2026-01-05?",
    "Reading time at 180 wpm: An example sentence.",
    "Count distinct code points: eé🌱",
    "MAE for actual [4, 6, 8] and predicted [5, 6, 4]",
    "Minimax regret for payoffs [[3, 0], [4, 1], [1, 6]]",
    "Cycle rank of graph with nodes [\"A\",\"B\",\"C\"] and edges [[\"A\",\"B\"],[\"B\",\"C\"]]",
    "Peak open cases for intervals [[0,4],[1,2],[4,5]]",
    "Median of [8, 5, 19, 7]",
    "Sum of cost where team = A in this CSV:\nteam,cost\nB,9\nA,12\nA,6"
]


@dataclass(frozen=True)
class Form:
    title:str
    route:str
    inputs:dict
    path:list
    unit:str=""
    assumptions:tuple=()
    checks:tuple=()
    # Used for one vetted transformation of a CSV into a typed table.
    sheet:dict|None=None
    source_rows:int=0
    middle:tuple=()


def match(pattern,text):
    return re.fullmatch(pattern,text,re.I|re.ASCII)


def lookup_unit(name):
    item=SYMBOLS.get(name) or NAMES.get(name.casefold())
    require(item,"Use supported unit symbols and case. For example, m, mm, mL, L, C or F.")
    return item


def precision(text,default=6):
    if not text:
        return default
    if text.lower() in DECIMALS:
        return DECIMALS[text.lower()]
    require(match("[0-9]{1,2}",text) and 0<=int(text)<=12,"Use zero to twelve decimal places.")
    return int(text)


def array(text):
    try:
        value=parse(text,16000)
    except Refusal:
        raise Refusal("Use a JSON array of literal values. No expressions are interpreted.") from None
    require(type(value) is list and 1<=len(value)<=256,"Use a list of 1 through 256 items.")
    return value


def number_list(text):
    rows=array(text)
    require(all(type(v) in (int,float) and abs(v)<=1_000_000_000 for v in rows),
            "List values must be finite numbers between -1 billion and 1 billion.")
    return rows


def combinatorics(q):
    pair=match(r"([0-9]{1,3}) (choose|permute) ([0-9]{1,3})",q)
    if pair:
        n,word,k=pair.groups()
        kind="combinations" if word.lower()=="choose" else "permutations"
    else:
        groups=match(r"(?:how many )?(combinations|permutations) of ([0-9]{1,3})(?: objects)? "
                     r"(?:can be chosen |can be formed )?from ([0-9]{1,3})(?: distinct)?(?: objects)?"
                     r"( without regard to order| with order| without replacement)?",q)
        if groups:
            kind,k,n,note=groups.groups()
            kind=kind.lower()
            require(not note or note.lower()==" without replacement" or
                    (note.lower()==" without regard to order")== (kind=="combinations"),
                    "The order instruction conflicts with the requested count.")
        else:
            factorial=match(r"(?:factorial of ([0-9]{1,3})|([0-9]{1,3})!)",q)
            if not factorial:
                return None
            n=next(x for x in factorial.groups() if x)
            kind,k="factorial_n","0"
    require(0<=int(k)<=int(n)<=500,"Use 0 ≤ k ≤ n ≤ 500, with distinct objects and no replacement.")
    return Form("Factorial" if kind=="factorial_n" else kind.capitalize(),
                "math.combinatorics_counts",dict(n=int(n),k=int(k)),[kind+"_exact"],
                "count",() if kind=="factorial_n" else
                ("Distinct objects without replacement. Order "+("matters." if kind=="permutations" else "does not matter."),))


def radix(q):
    m=match(r"(?:convert )?(-?[A-Za-z0-9]{1,128}) (?:from |in )?base ([0-9]{1,2}) (?:to|into|in) "
            r"(?:base ([0-9]{1,2})|(decimal|hexadecimal|binary|octal))",q)
    if m:
        literal,src,target,word=m.groups()
    else:
        m=match(r"(?:convert |write )?(?:the )?base ([0-9]{1,2}) (?:integer |number )?(-?[A-Za-z0-9]{1,128}) "
                r"(?:in|to|into|as) (?:a |an )?(?:base ([0-9]{1,2})|(decimal|hexadecimal|binary|octal))(?: integer)?",q)
        if not m:
            return None
        src,literal,target,word=m.groups()
    src=int(src)
    end=int(target) if target else {"decimal":10,"hexadecimal":16,"binary":2,"octal":8}[word.lower()]
    require(2<=src<=36 and 2<=end<=36,"Use source and target bases from 2 to 36.")
    require(all(ch in "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"[:src] for ch in literal.lstrip("-").upper()),
            "The literal has a digit outside the declared base.")
    require(literal!="-0" and not (literal.lstrip("-").startswith("0") and len(literal.lstrip("-"))>1),
            "Enter a canonical integer without padding or negative zero.")
    return Form("Integer base conversion","math.integer_base_convert",
        dict(value=literal.upper(),from_base=src,to_base=end),["converted"],"base "+str(end))


def measurement(q):
    rounded=match(r"round ("+NUMBER+r") to ([0-9]{1,2}|[a-z]{3,6}) significant (?:figures|digits)",q)
    if rounded:
        digits=precision(rounded[2])
        require(digits>=1,"Specify at least one significant digit.")
        return Form("Significant figures","measure.significant_round",dict(value=rounded[1],digits=digits),
                    ["decimal_display"],"",("Round half to even. The displayed decimal may include trailing zeros.",))
    conversion=match(r"(?:convert |express |change )?("+NUMBER+r") ?("+UNIT+r") (?:in|to|into|as) ("+UNIT+
        r")(?:(?:\. give the (?:exact )?result|,? rounded|,? round)? to ([0-9]{1,2}|[a-z]{3,6}) (?:decimal places?|decimals?))?",q)
    if not conversion:
        return None
    value,start,end,text=conversion.groups()
    group,src=lookup_unit(start)
    other,dst=lookup_unit(end)
    require(group==other,"Choose units of the same dimension. Absolute temperatures and changes are different.")
    if group=="temperature":
        require(Decimal(value)>={"C":Decimal("-273.15"),"K":Decimal(0),"F":Decimal("-459.67")}[src],
                "Absolute temperature is below zero kelvin.")
    places=precision(text)
    assumptions=[f"Round half to even for the {places}-place display. The worker uses rational factors."]
    if not text:
        assumptions.append("Six decimal places are the default.")
    if group=="temperature":
        assumptions.append("Absolute temperature.")
    return Form("Unit conversion","measure.convert",dict(value=value,from_unit=src,to_unit=dst,places=places),
                ["converted","display"],dst,tuple(assumptions),
                (dict(path=["to_unit"],equals=dst),dict(path=["places"],equals=places)))


def calendar(q):
    core=q
    excluded=[]
    except_dates=match(r"(.+?)(?:\. exclude saturday, sunday and the holiday |,? except |,? excluding |,? skip )"
                       r"("+DATE+r"(?:, ?"+DATE+r"){0,31})",q)
    if except_dates:
        core,holiday=except_dates.groups()
        excluded=[v.strip() for v in holiday.split(",")]
        require(len(set(excluded))==len(excluded),"Each excluded date must be listed once.")
    span=match(r"(?:count |how many )?(?:business|working) days (?:from |between )?("+DATE+
               r") (?:through|to|and) ("+DATE+r")(?: inclusive)?",core)
    offset=match(r"(?:what date is )?([0-9]{1,4}) (?:working|business) days? (before|after) ("+DATE+r")",core)
    if not (span or offset):
        return None
    try:
        first=date.fromisoformat(span[1] if span else offset[3])
        last=date.fromisoformat(span[2]) if span else first
        holidays=[date.fromisoformat(holiday) for holiday in excluded]
    except ValueError:
        raise Refusal("Choose valid ISO calendar dates, for example 2026-02-28.") from None
    require(all(1970<=value.year<=2100 for value in [first,last,*holidays]),
            "This calendar worker handles dates between 1970 and 2100.")
    args=dict(start=first.isoformat(),weekend=[5,6],holidays=excluded)
    note="Saturday and Sunday are excluded. Only the listed holidays are used."
    if span:
        require(0<=(last-first).days<3660,"Use an increasing interval of at most 3,660 dates.")
        return Form("Business days","calendar.business_days",dict(args,end=last.isoformat()),
                    ["business_days"],"days",("Both endpoints included.",note),
                    (dict(path=["inclusive_calendar_days"],equals=(last-first).days+1),))
    steps=int(offset[1])
    require(1<=steps<=3660,"Use 1 to 3,660 business days.")
    delta=steps if offset[2].lower()=="after" else -steps
    return Form("Business date","calendar.business_offset",dict(args,offset=delta),["date"],"ISO date",
                ("Start date is excluded.",note),(dict(path=["result_is_business_day"],equals=True),))


def statistics(q):
    m=match(r"(sum|mean|average|minimum|maximum|min|max|count|median) (?:of |for )?(\[.*\])",q)
    if not m:
        return None
    values=number_list(m[2])
    key=m[1].lower()
    column={"average":"mean","minimum":"min","maximum":"max"}.get(key,key)
    if column=="median":
        mid=len(values)//2
        indices=(mid,) if len(values)%2 else (mid-1,mid)
        data=dict(table=dict(headers=["value"],rows=[[v] for v in values]),
                  keys=[dict(field="value",type="number",direction="asc",nulls="last")])
        return Form("Median","table.group_summary",dict(group_by=[],measure="value"),["groups",0,"mean"],
                    assumptions=("Sort in increasing order and average the central row or pair.",),
                    checks=(dict(path=["groups",0,"count"],equals=len(indices)),),
                    sheet=data,source_rows=len(values),middle=indices)
    return Form("List "+column,"table.group_summary",
        dict(table=dict(headers=["value"],rows=[[n] for n in values]),group_by=[],measure="value"),
        ["groups",0,column],"",("No missing entries. Numeric output uses the table worker's arithmetic.",),
        (dict(path=["groups",0,"count"],equals=len(values)),))


def forecast(q):
    metric=r"mean absolute error(?: \(mae\))?|mae|root mean square error(?: \(rmse\))?|rmse|bias"
    m=match(r"("+metric+r") (?:between |for |of )?actuals?[:=]? ?(\[.*?\])(?: and |, | vs | )"
            r"(?:forecast|predicted|predictions|estimates)[:=]? ?(\[.*\])",q)
    if not m:
        return None
    name,first,second=m.groups()
    actual,predicted=number_list(first),number_list(second)
    require(len(actual)==len(predicted),"Actuals and predictions must have equal lengths.")
    col="bias" if name.lower()=="bias" else "rmse" if name.lower().startswith("r") else "mae"
    return Form("Forecast "+col.upper(),"ultra.validation.point",dict(actual=actual,predicted=predicted),
                [col],"",("Errors are actual minus predicted, paired in order.",))


def regret(q):
    m=match(r"(?:smallest worst[- ]case|minimax|minimum maximum) regret (?:for|of) (?:these )?"
            r"(?:payoff rows|payoffs|payoff matrix)[:=]? ?(\[\[.*\]\])"
            r"(?:\. regret is the best in each column minus the entry\. return the minimum of the row maxima)?",q)
    if not m:
        return None
    rows=array(m[1])
    require(1<=len(rows)<=64 and all(type(r) is list and len(r)==len(rows[0]) and 1<=len(r)<=64 and
        all(type(n) is int and abs(n)<=1_000_000 for n in r) for r in rows),
        "Use a rectangular payoff matrix with up to 64 × 64 bounded integers.")
    return Form("Minimax regret","decision.regret",dict(payoffs=rows),["value"],"payoff units",
                ("Higher is better. Each row is an option. Each column is one scenario.",))


def graph(q):
    g=match(r"(cycle rank|component count|edge count|number of components|number of edges) (?:of|in) "
            r"(?:this |a |the )?(connected )?(?:undirected )?(?:simple )?graph with nodes (\[.*?\]) "
            r"and edges (\[.*\])(?:\? use edges minus nodes plus one)?",q)
    if not g:
        return None
    what,connected,nodes_text,edges_text=g.groups()
    def names(s):
        # Allow quoted identifiers in copied lists. This is not a Python literal parser.
        clean=re.sub(r"'([A-Za-z0-9_-]{1,40})'",r'"\1"',s)
        return [] if clean=="[]" else array(clean)
    nodes,edges=names(nodes_text),names(edges_text)
    require(nodes and all(type(x) is str and match(r"[a-z0-9_-]{1,40}",x) for x in nodes)
            and len(set(nodes))==len(nodes),"Use unique quoted identifiers for graph nodes.")
    seen=set()
    for e in edges:
        require(type(e) is list and len(e)==2 and all(type(x) is str and x in nodes for x in e)
                and e[0]!=e[1] and frozenset(e) not in seen,
                "Each undirected edge needs two distinct known nodes and must appear once.")
        seen.add(frozenset(e))
    col="cycle_rank" if what.lower()=="cycle rank" else "component_count" if "component" in what.lower() else "edge_count"
    checks=[dict(path=["node_count"],equals=len(nodes)),dict(path=["edge_count"],equals=len(edges))]
    if connected or q.lower().endswith("edges minus nodes plus one"):
        checks.append(dict(path=["component_count"],equals=1))
    return Form(what.capitalize(),"diagram.forest_summary",dict(diagram=dict(nodes=nodes,edges=edges)),
                [col],"count",("Simple undirected graph. Isolated listed nodes count.",),tuple(checks))


def intervals(q):
    m=match(r"(?:peak (?:number of )?open cases|maximum (?:concurrent|simultaneous) cases|"
            r"total case seconds) (?:in|for|across) (?:these )?(?:timestamped events|intervals|cases)[:=]? ?"
            r"(\[\[.*\]\])(?:\? each interval includes its start but excludes its end)?",q)
    if not m:
        return None
    spans=array(m[1])
    require(all(type(row) is list and len(row)==2 and all(type(x) is int and abs(x)<=10**10 for x in row)
                and row[0]<row[1] for row in spans),"Use increasing integer [start, end] pairs, one per case.")
    events=[dict(case=str(i),task="work",start=x,end=y,resource=None,row=i) for i,(x,y) in enumerate(spans)]
    total=q.lower().startswith("total")
    return Form("Total case time" if total else "Peak open cases","process.work_in_progress",dict(events=events),
                ["case_seconds" if total else "peak"],"seconds" if total else "cases",
                ("Each pair represents a separate case. The start is included and the end excluded.",),
                (dict(path=["peak"],min=1,max=len(events)),))


def document(text):
    first,sep,payload=text.partition(":")
    if not sep:
        return None
    first=first.strip()
    reading=match(r"(?:reading time at |read at )([0-9]{2,3}) (?:words per minute|wpm)",first)
    if not reading:
        reading=match(r"at ([0-9]{2,3}) words per minute, how many seconds of reading time does the "
                      r"following text require, rounded up to a whole second\? text",first)
    forms={
        "count words":("Word count","text.reading_estimate","word_count","words"),
        "word count":("Word count","text.reading_estimate","word_count","words"),
        "count code points":("Unicode length","text.unicode_inventory","codepoint_count","code points"),
        "count distinct code points":("Distinct Unicode values","text.unicode_inventory","unique_codepoints","code points"),
        "ari readability":("Automated Readability Index","text.ari_readability","ari_estimate","ARI"),
    }
    if not reading and first.lower() not in forms:
        return None
    # A single space after the colon separates command from data. Any other
    # leading whitespace and all inner punctuation are part of the document.
    data=payload[1:] if payload.startswith(" ") else payload
    require(data.strip(),"Provide text after the colon.")
    if reading:
        speed=int(reading[1])
        require(60<=speed<=600,"Use 60 to 600 words per minute.")
        return Form("Reading time","text.reading_estimate",dict(text=data,words_per_minute=speed),
                    ["seconds_rounded_up"],"seconds",("Round the estimated duration up to a whole second.",))
    title,route,field,unit=forms[first.lower()]
    args=dict(text=data)
    notes=("One optional separating space is removed after the colon.",)
    if field=="word_count":
        args["words_per_minute"]=240  # Required by this worker, irrelevant to word count.
        notes+=("Only the word count is used. Speed has no effect on this value.",)
    if field=="ari_estimate":
        notes+=("A text heuristic. Do not use it as proof of reading proficiency.",)
    if unit=="code points":
        notes+=("Unicode code points without normalization. A visible glyph may contain several.",)
    return Form(title,route,args,[field],unit,notes)


def grouped(text):
    sentence,separator,body=text.partition("\n")
    if not separator:
        return None
    m=match(r"(sum|mean|average|min|max|minimum|maximum|count) of ("+NAME+r") "
            r"(?:where ("+NAME+r") *= *|for group )([a-z0-9_-]{1,48})(?: only)? in (?:this |the )?csv[?:]?",sentence)
    if not m:
        return None
    metric,measure,group,term=m.groups()
    group=group or "group"
    try:
        rows=list(csv.reader(StringIO(body,newline=""),strict=True))
    except csv.Error:
        raise Refusal("Unable to read the supplied CSV. Check delimiters and quoting.") from None
    require(2<=len(rows)<=201 and 2<=len(rows[0])<=20 and len(rows[0])==len(set(rows[0]))
            and all(match(NAME,k) for k in rows[0]),"Use 1 to 200 CSV rows and simple unique header names.")
    header=rows[0]
    require(group in header and measure in header and group!=measure,
            "CSV column names are case-sensitive. Use distinct group and value columns.")
    group_col,value_col=header.index(group),header.index(measure)
    keys=[]
    integers=True
    for row in rows[1:]:
        require(len(row)==len(header) and not any("\r" in v or "\n" in v for v in row),
                "Use a rectangular CSV with one physical line per row.")
        raw=row[value_col]
        require(match(NUMBER,raw) and abs(Decimal(raw))<=10**9,"Every measured cell must contain a bounded number.")
        integers=integers and "." not in raw
        key=row[group_col]
        require(key.strip()==key and key,"Group keys must be present without surrounding spaces.")
        if key not in keys:
            keys.append(key)
    require(term in keys,"Requested group is missing. Match its spelling and case.")
    types=["text"]*len(header)
    types[value_col]="integer" if integers else "number"
    sheet=dict(text=body,types=types,delimiter=",",null_tokens=[])
    col={"average":"mean","minimum":"min","maximum":"max"}.get(metric.lower(),metric.lower())
    index=keys.index(term)
    return Form("Group "+col,"table.group_summary",dict(group_by=[group],measure=measure),
                ["groups",index,col],"",("Exact case-sensitive group match. Every measured value is required.",),
                (dict(path=["groups",index,"key"],equals=[term]),),sheet,len(rows)-1)


def interpret(question):
    require(type(question) is str and question.strip() and len(question)<=4096 and
            all(c in "\n\r\t" or unicodedata.category(c) not in ("Cf","Cc","Cs") for c in question),
            "Use one plain question without control characters, up to 4,096 characters.")
    text=question.replace("\r\n","\n")
    require("\r" not in text,"Use LF or CRLF line endings.")
    text=re.sub(r"^(?:please +)?(?:(?:what is|calculate|compute|find|give me|tell me) +(?:the +)?)?","",
                text.lstrip(),count=1,flags=re.I|re.ASCII)
    # The command boundary comes before user text. Neither the sentence nor
    # any table cell is ever spliced into the executable workflow syntax.
    literal=document(text)
    if literal:
        return literal
    sheet=grouped(text.strip())
    if sheet:
        return sheet
    q=" ".join(text.strip().split())
    q=q[:-1] if q.endswith(("?", ".")) else q
    require(len(q)<=4096,ORDINARY)
    found=[]
    for fn in (combinatorics,radix,measurement,calendar,statistics,forecast,regret,graph,intervals):
        form=fn(q)
        if form is not None:
            found.append(form)
    require(len(found)==1,"Use one unambiguous supported question. Ask for examples or use typed inputs.")
    return found[0]


class Composer:
    """Build a DAG. Identical invocations share a step, even across questions."""
    def __init__(self):
        self.inputs={}
        self.stages=[]
        self.saved={}
        self.answers=[]
        self.review=[]

    def stage(self,route,args,links,checks):
        identity=digest([route,args,links])
        if identity not in self.saved:
            sid="s"+str(len(self.stages)+1)
            fields={}
            for name,value in args.items():
                key=sid+"_"+name
                self.inputs[key]=value
                fields[name]={"$input":key}
            fields.update(links)
            step=dict(id=sid,route=route,args=fields,checks=[])
            self.stages.append(step)
            self.saved[identity]=step
        step=self.saved[identity]
        for assertion in checks:
            if assertion not in step["checks"]:
                step["checks"].append(assertion)
        return step["id"]

    def add(self,q,form):
        links={}
        if form.sheet is not None:
            stage=self.stage("table.sort_stable" if form.middle else "table.parse_delimited",
                        form.sheet,{},[dict(path=["row_count"],equals=form.source_rows)])
            if form.middle:
                links["table"]=dict(headers=["value"],rows=[
                    [ref(stage,"table","rows",i,0)] for i in form.middle])
            else:
                links["table"]=ref(stage,"table")
        stage=self.stage(form.route,form.inputs,links,form.checks)
        checked_path(form.path)
        index=len(self.answers)
        # Bind the text digest as well as the calculations, output field and
        # unit to the reviewed plan. Raw questions stay off the result.
        question_sha=digest(q)
        self.answers.append(dict(question_sha256=question_sha,value=ref(stage,*form.path),unit=form.unit))
        self.review.append(dict(title=form.title,stage=stage,route=form.route,field=form.path,unit=form.unit,
            assumptions=list(form.assumptions),path=["answers",index,"value"],question_sha256=question_sha))

    def flow(self):
        return {"inputs":self.inputs,"steps":self.stages,"return":{"answers":self.answers}}


def prepare_questions(runner,args):
    require(type(args) is dict and set(args)<={"questions","include_inputs","budget"},"Unexpected field.")
    if not args:
        return dict(status="EXAMPLES",questions=EXAMPLES,executed=0),None
    limit=budget(args.get("budget",8192))
    queries=args.get("questions")
    include=args.get("include_inputs",False)
    require(type(include) is bool and type(queries) is list and 1<=len(queries)<=8 and len(encode(queries))<=48000,
            "Use one through eight short questions.")
    composer=Composer()
    for i,q in enumerate(queries):
        try:
            form=interpret(q)
            composer.add(q,form)
        except Refusal as e:
            return dict(status="NEEDS_CLARIFICATION",executed=0,question_index=i,
                        reason=str(e),next="Complete all questions before approval. Call with no arguments for examples."),None
    flow=composer.flow()
    unavailable=sorted({s["route"] for s in composer.stages if not runner.catalog.entries[s["route"]]["available"]})
    if unavailable:
        return dict(status="RUNTIME_REQUIRED",executed=0,missing_routes=unavailable,
                    next="Check the local runtime. No fallback was requested."),None
    try:
        plan=runner.plan(flow)
    except Refusal as e:
        return dict(status="INVALID_INPUT",executed=0,reason=str(e),
                    next="Review the input bounds before planning again."),None
    result=dict(status="PLANNED",executed=0,permission="local_compute",plan_sha256=plan["plan_sha256"],
        max_seconds=plan["max_seconds"],steps=[dict(id=s["id"],route=s["route"],checks=s["checks"],
        depends=s["depends"]) for s in plan["steps"]],questions=composer.review,input_sha256=digest(composer.inputs),
        next="Review every question, unit, input and step. Call pocket_apply only after approval.")
    if include:
        result["inputs"]=composer.inputs
    if len(encode(result))>limit:
        return dict(status="BUDGET_REQUIRED",executed=0,
                    next="Increase the byte budget or use fewer questions to review the complete plan."),None
    return fit_response(result,limit),flow
