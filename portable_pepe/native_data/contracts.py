"""JSON Schema descriptions for a fixed, local study server."""


def obj(properties, optional=()):
    return dict(type="object", properties=properties,
                required=[k for k in properties if k not in optional], additionalProperties=False)


def array(items, limit, minimum=0):
    return dict(type="array", items=items, minItems=minimum, maxItems=limit)


def string(n):
    return dict(type="string", minLength=1, maxLength=n)


def integer(n):
    return dict(type="integer", minimum=1, maximum=n)


ID = dict(type="string", pattern=r"^[a-zA-Z0-9_-]{1,32}$")
TASK_ID = dict(type="string", pattern=r"^[a-zA-Z0-9_-]{1,24}$")
DAY = dict(type="string", format="date")
VALUE = dict(type="number", minimum=-1e9, maximum=1e9)
THRESHOLD = dict(type="number", minimum=0, maximum=2e9)
PAIR = obj(dict(id=string(64), before=VALUE, after=VALUE))
RUN = dict(**string(100000),description="Two-column CSV text with header id,value and unique IDs.")
TASK = obj(dict(id=TASK_ID, title=string(80), owner=string(40), days=integer(30),
                depends=array(TASK_ID,39)))
PLAN = obj(dict(start=DAY, holidays=array(DAY,60), tasks=array(TASK,40,1)))
SOURCE = obj(dict(id=ID, title=string(100),
                  pages=array(obj(dict(page=integer(99999),text=string(16000))),40,1)))
CLAIM = obj(dict(id=ID, source_id=ID, claim=string(300), quote=string(500),
                 page=integer(99999), check_rate=dict(type="boolean",description=
                 "Compare one literal percentage in claim with one quoted count ratio, rounded half up.")),
            ("page","check_rate"))
EVIDENCE = dict(sources=array(SOURCE,25), claims=array(CLAIM,40))
OBJECTIVE = obj(dict(better=dict(type="string",enum=["lower","higher"]),
                     min_gain=THRESHOLD,max_regression=THRESHOLD))
SPEC = obj(dict(title=string(100),question=string(400),metric=string(50),unit=string(18),
                rows=array(PAIR,500,2), runs=obj(dict(before=RUN, after=RUN)),
                objective=OBJECTIVE, plan=PLAN, **EVIDENCE),
           ("rows","runs","objective","plan","sources","claims"))
SPEC["oneOf"] = [{"required":["runs"]},{"required":["rows"]}]
BUNDLE = obj(dict(spec=SPEC,office=dict(type="boolean",default=False,
                 description="Include editable DOCX and XLSX. Requires python-docx and XlsxWriter.")),
             ("office",))


def tool(name, description, schema):
    return dict(name=name, description=description, inputSchema=schema,
                annotations=dict(readOnlyHint=True, destructiveHint=False,
                                 idempotentHint=True, openWorldHint=False))


TOOLS = [
    tool("study_assess","Compare matched before/after data from rows or two CSV strings. "
         "Include optional objectives, sources, citations and project tasks. Local, no actions.",SPEC),
    tool("study_evidence","Audit literal page excerpts, ambiguous spans and optional count ratios. "
         "Does not verify broader claims or source reliability.",obj(EVIDENCE)),
    tool("study_plan","Schedule tasks by owner, dependencies, weekdays and supplied holidays. "
         "Return inclusive dates, waiting times and a lower bound. No bookings.",PLAN),
    tool("study_bundle","Create a downloadable ZIP as an embedded MCP resource. Includes a mobile "
         "HTML report, JSON, review notes, optional Office documents and plan diagrams.",BUNDLE),
]
