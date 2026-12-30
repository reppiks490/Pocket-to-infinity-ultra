"""Deterministic task templates. Only caller-supplied inputs are ever bound."""
from ultra.common import require


def arg(key):
    return {"$input":key}


def ref(step,*path,each=None):
    result={"$from":step,"path":list(path)}
    if each is not None:
        result["each"]=each
    return result


def step(key,route,args,*checks):
    return dict(id=key,route=route,args=args,checks=list(checks))


def quotes():
    return [
        step("retrieve","evidence.search",dict(documents=arg("documents"),query=arg("query"),limit=16),
             dict(path=["candidates"],min=1,max=100000)),
        step("diverse","evidence.diversify",dict(hits=ref("retrieve","hits"),limit=6,relevance=.7)),
        step("select","evidence.pack",dict(hits=ref("diverse","hits"),budget=arg("characters")),
             dict(path=["used"],min=1,max=4000)),
        step("verify","evidence.audit",dict(documents=arg("documents"),hits=ref("select","hits")),
             dict(path=["valid"],equals=True)),
        step("report","html.report_create",dict(title=arg("query"),sections=[
            dict(heading="Selected source passages",paragraphs=[ref("select","context")],bullets=[])])),
        step("readback","html.document_metadata",dict(html=ref("report","html")))
    ],dict(html=ref("report","html"),sources=ref("select","hits"),checks=ref("verify","checks"),
           metadata=ref("readback"),characters=ref("select","used"))


def forecasts():
    actual=ref("data","table","rows",each=[0])
    baseline=ref("data","table","rows",each=[1])
    predictions=[ref("data","table","rows",each=[i]) for i in (2,3)]
    return [
        step("data","table.parse_delimited",dict(text=arg("csv"),delimiter=",",types=["number"]*4,null_tokens=[]),
             dict(path=["table","headers"],equals=["actual","baseline","model_a","model_b"])),
        step("profile","table.profile",dict(table=ref("data","table"))),
        step("baseline","ultra.validation.point",dict(actual=actual,predicted=baseline)),
        step("blend","research.window_stack",dict(actual=actual,baseline=baseline,predictions=predictions,
             delay=arg("delay"),window=arg("window"),penalty=arg("penalty"))),
        step("score","ultra.validation.point",dict(actual=actual,predicted=ref("blend","pooled")),
             {"path":["mae"],"near":ref("blend","mae"),"tolerance":1e-8})
    ],dict(profile=ref("profile"),baseline=ref("baseline"),rolling=ref("score"),
           forecasts=ref("blend","pooled"),training=ref("blend","training_ranges"))


def compare():
    return [
        step("risk","decision.regret",dict(payoffs=arg("payoffs"))),
        step("frontier","decision.frontier",dict(values=ref("risk","regrets"),directions=arg("directions"))),
        step("value","decision.information",dict(payoffs=arg("payoffs"),counts=arg("counts")))
    ],dict(minimax=ref("risk","optimal"),regrets=ref("risk","regrets"),
           layers=ref("frontier","layers"),signal_gain=ref("value","signal_gain"),
           perfect_information_gain=ref("value","perfect_gain"))


def rollup():
    return [
        step("read","table.parse_delimited",dict(text=arg("csv"),types=arg("types"),delimiter=",",null_tokens=[""])),
        step("summary","table.group_summary",dict(table=ref("read","table"),group_by=arg("group_by"),
                                                 measure=arg("measure"))),
        step("audit","table.profile",dict(table=ref("read","table")),
             {"path":["rows"],"near":ref("read","row_count"),"tolerance":0}),
        step("fingerprint","config.json_profile",dict(data=ref("summary","groups")))
    ],dict(groups=ref("summary","groups"),columns=ref("audit","columns"),
           comparison_key=ref("fingerprint","canonical_sha256"))


def measurement():
    return [
        step("convert","measure.convert",dict(value=arg("value"),from_unit=arg("from_unit"),
             to_unit=arg("to_unit"),places=arg("places"))),
        step("report","html.report_create",dict(title="Unit conversion",sections=[
            dict(heading="Input and result",paragraphs=[],bullets=[],table=dict(
                caption="Exact fraction and rounded display",headers=["Original","From","Converted","To","Numerator","Denominator"],
                rows=[[arg("value"),arg("from_unit"),ref("convert","converted","display"),arg("to_unit"),
                       ref("convert","converted","numerator"),ref("convert","converted","denominator")]]))]),
             dict(path=["table_body_row_count"],equals=1)),
        step("check","html.extract_tables",dict(html=ref("report","html")))
    ],dict(conversion=ref("convert"),html=ref("report","html"),readback=ref("check"))


def png_contact_review():
    return [
        step("sheet","image.png_contact_sheet",dict(images=arg("images"),columns=arg("columns"),
             cell_width=arg("cell_width"),cell_height=arg("cell_height"),gap=arg("gap"),
             background_rgba=arg("background_rgba"))),
        step("palette","image.png_palette_histogram",dict(png_base64=ref("sheet","png_base64"),
             limit=arg("palette_limit")))
    ],dict(contact_sheet=ref("sheet"),palette=ref("palette"))


def png_resize_review():
    return [
        step("resize","image.png_resize_nearest",dict(png_base64=arg("png_base64"),
             width=arg("width"),height=arg("height"))),
        step("palette","image.png_palette_histogram",dict(png_base64=ref("resize","png_base64"),
             limit=arg("palette_limit")))
    ],dict(resized=ref("resize"),palette=ref("palette"))


def typed_table_review():
    return [
        step("filter","table.filter_conditions",dict(table=arg("table"),
             conditions=arg("conditions"),combine=arg("combine"))),
        step("sort","table.sort_stable",dict(table=ref("filter","table"),keys=arg("sort_keys"))),
        step("derive","table.derive_numeric",dict(table=ref("sort","table"),left=arg("left"),
             right=arg("right"),op=arg("op"),output=arg("output_column"),
             zero_division=arg("zero_division"))),
        step("running","table.group_running_sum",dict(table=ref("derive","table"),
             group_by=arg("group_by"),measure=arg("output_column"),output="running_total",
             missing=arg("missing"))),
        step("rolling","table.group_rolling_summary",dict(table=ref("derive","table"),
             group_by=arg("group_by"),measure=arg("output_column"),output="rolling_summary",
             missing=arg("missing"),window=arg("window"),min_periods=arg("min_periods"),
             statistic=arg("statistic"))),
        step("quality","table.key_quality",dict(table=arg("table"),
             key_columns=arg("key_columns"),required_columns=arg("required_columns")))
    ],dict(filtered=ref("filter"),ordered=ref("sort"),derived=ref("derive"),
           running=ref("running"),rolling=ref("rolling"),quality=ref("quality"))


def text_inspection():
    return [
        step("reading","text.reading_estimate",dict(text=arg("text"),words_per_minute=arg("words_per_minute"))),
        step("readability","text.ari_readability",dict(text=arg("text"))),
        step("unicode","text.unicode_inventory",dict(text=arg("text"))),
        step("case","text.literal_case_format",dict(words=arg("words"),style=arg("style")))
    ],dict(reading=ref("reading"),readability=ref("readability"),unicode=ref("unicode"),case=ref("case"))


def diagram_audit():
    diagram=arg("diagram")
    return [
        step("matrix","diagram.adjacency_matrix",dict(diagram=diagram)),
        step("roundtrip","diagram.from_adjacency",dict(nodes=ref("matrix","nodes"),matrix=ref("matrix","matrix"))),
        step("compare","diagram.compare_structure",dict(before=diagram,after=ref("roundtrip","diagram")),
             dict(path=["unchanged"],equals=True)),
        step("degrees","diagram.degree_summary",dict(diagram=diagram)),
        step("components","diagram.components",dict(diagram=diagram)),
        step("forest","diagram.forest_summary",dict(diagram=diagram))
    ],dict(roundtrip=ref("roundtrip","diagram"),comparison=ref("compare"),
           degrees=ref("degrees"),components=ref("components"),forest=ref("forest"))


def process_review():
    events=ref("log","events")
    stages=[
        step("log","process.build_log",dict(table=arg("table"),columns=arg("columns"),clock=arg("clock"))),
        step("paths","process.variants",dict(events=events),
             {"path":["case_count"],"near":ref("log","case_count"),"tolerance":0}),
        step("links","process.transitions",dict(events=events)),
        step("time","process.case_time",dict(events=events)),
        step("idle","process.wait_hotspots",dict(events=events),
             {"path":["wait_seconds"],"near":ref("time","wait_seconds"),"tolerance":0}),
        step("queue","process.work_in_progress",dict(events=events),
             {"path":["case_seconds"],"near":ref("time","elapsed","total"),"tolerance":0}),
        step("visits","process.rework",dict(events=events)),
        step("resources","process.resource_load",dict(events=events)),
        step("first","process.first_deviation",dict(events=events,model=arg("model"))),
        step("repair","process.align",dict(events=events,model=arg("model"),
             insert_cost=arg("insert_cost"),remove_cost=arg("remove_cost")),
             {"path":["conforming"],"near":ref("first","conforming"),"tolerance":0})
    ]
    outputs={s["id"]:ref(s["id"]) for s in stages[1:]}
    outputs["tied_start_rows"]=ref("log","tied_start_rows")
    outputs["identical_event_rows"]=ref("log","identical_event_rows")
    return stages,outputs


def process_observe():
    stages,outputs=process_review()
    return stages[:-2],{k:v for k,v in outputs.items() if k not in {"first","repair"}}


def calibration_curve():
    base={k:arg(k) for k in ("x","y","weights")}
    config={**base,"degree":arg("degree")}
    model=ref("fit","model")
    stages=[
        step("fit","instrument.polynomial",config),
        step("audit","instrument.audit",{**base,"model":model},
             dict(path=["stationary"],equals=True)),
        step("influence","instrument.influence",config),
        step("replicates","instrument.lack_of_fit",config),
        step("prediction","instrument.predict",dict(model=model,levels=arg("levels"),allow_extrapolation=False),
             dict(path=["extrapolated"],equals=0)),
        step("band","instrument.band",{**config,"levels":arg("levels"),"confidence":arg("confidence")},
             dict(path=["df"],near=ref("fit","df"),tolerance=0),
             dict(path=["rows",0,"estimate"],near=ref("prediction","rows",0,"response"),tolerance=1e-8))
    ]
    return stages,{s["id"]:ref(s["id"]) for s in stages}


def calibration_unknown():
    stages,_=calibration_curve()
    stages=stages[:2]+[step("inverse","instrument.inverse",
        dict(model=ref("fit","model"),readings=arg("readings")))]
    return stages,{s["id"]:ref(s["id"]) for s in stages}


def nonlinear_response():
    config={k:arg(k) for k in ("x","y","weights","family")}
    params=ref("fit","parameters")
    stages=[
        step("fit","response.fit",{**config,"initial":arg("initial"),"max_iterations":arg("max_iterations")},
             dict(path=["converged"],equals=True)),
        step("audit","response.audit",{**config,"parameters":params},dict(path=["stationary"],equals=True),
             dict(path=["sse"],near=ref("fit","sse"),tolerance=1e-6)),
        step("parts","response.components",dict(family=arg("family"),parameters=params,levels=arg("levels"))),
        step("band","response.band",{**config,"parameters":params,"levels":arg("levels"),"confidence":arg("confidence")},
             dict(path=["df"],near=ref("fit","df"),tolerance=0),
             dict(path=["rows",0,"estimate"],near=ref("parts","rows",0,"estimate"),tolerance=1e-8))
    ]
    return stages,{s["id"]:ref(s["id"]) for s in stages}


RECIPES={
    "calibration_curve":("Fit a weighted calibration, test stationarity, check replicate noise and estimate intervals.",
        dict(x="array",y="array",weights="array",degree="integer",levels="array",confidence="number"),calibration_curve),
    "calibration_unknown":("Infer possible levels from instrument readings without assuming the curve is one-to-one.",
        dict(x="array",y="array",weights="array",degree="integer",readings="array"),calibration_unknown),
    "nonlinear_response":("Fit a response model and independently check parameter sensitivity and pointwise intervals.",
        dict(x="array",y="array",weights="array",family="string",initial="array",max_iterations="integer",
             levels="array",confidence="number"),nonlinear_response),

    "process_observe":("Discover workflow variants, waits and resource overlaps without an expected model.",
        dict(table="object",columns="object",clock="string"),process_observe),
    "process_review":("Audit case event logs against a process model, find wait hotspots, measure rework and compute least-cost corrections.",
        dict(table="object",columns="object",clock="string",model="object",insert_cost="integer",remove_cost="integer"),process_review),
    "evidence_report":("Find and audit exact quotations in supplied documents, then produce a readable HTML report.",
        dict(query="string",documents="array",characters="integer"),quotes),
    "forecast_audit":("Read CSV actual,baseline,model_a,model_b. Test rolling forecasts and cross-check errors independently.",
        dict(csv="string",delay="integer",window="integer",penalty="number"),forecasts),
    "scenario_choice":("Rank choices by regret, Pareto dominance and the value of information in a signal.",
        dict(payoffs="array",counts="array"),compare),
    "csv_summary":("Group a CSV by named columns, sum a numeric measure and check the row count.",
        dict(csv="string",types="array",group_by="array",measure="string"),rollup),
    "unit_report":("Convert exact units and verify a formatted HTML table by reading it back.",
        dict(value="string",from_unit="string",to_unit="string",places="integer"),measurement),
    "png_contact_review":("Arrange 2–6 supplied PNG tiles in a bounded grid, then count exact RGBA colors in the generated contact sheet.",
        dict(images="array",columns="integer",cell_width="integer",cell_height="integer",gap="integer",
             background_rgba="array",palette_limit="integer"),png_contact_review),
    "png_resize_review":("Resize one supplied PNG with nearest-neighbor sampling, then count exact RGBA colors in the output.",
        dict(png_base64="string",width="integer",height="integer",palette_limit="integer"),png_resize_review),
    "typed_table_review":("Filter and stably sort a typed table, derive a numeric field, calculate grouped cumulative and rolling results, and report key quality.",
        dict(table="object",conditions="array",combine="string",sort_keys="array",left="string",
             right="string",op="string",output_column="string",zero_division="string",
             group_by="array",missing="string",window="integer",min_periods="integer",
             statistic="string",key_columns="array",required_columns="array"),typed_table_review),
    "text_inspection":("Estimate reading time, compute a heuristic readability score, inspect exact Unicode codepoints and format explicit identifiers.",
        dict(text="string",words_per_minute="integer",words="array",style="string"),text_inspection),
    "diagram_audit":("Convert a bounded simple graph to an adjacency matrix and back, then report structure, degrees, components and cycles.",
        dict(diagram="object"),diagram_audit)
}


def recipes():
    return [dict(recipe=k,description=v[0],inputs=v[1]) for k,v in RECIPES.items()]


def prepare(name,inputs):
    from .catalog import valid
    require(type(name) is str and name in RECIPES and type(inputs) is dict, "unknown recipe or input")
    _,fields,build=RECIPES[name]
    require(inputs.keys()<=fields.keys() and all(valid(fields[k],v) for k,v in inputs.items()),
            "unexpected input or type")
    missing={k:t for k,t in fields.items() if k not in inputs}
    if missing:
        return dict(status="NEEDS_INPUT",missing=missing)
    bound=dict(inputs)
    if name in ("process_review","process_observe"):
        require(inputs["clock"] in ("seconds","iso8601"),"process clock")
    if name=="process_review":
        require(all(1<=inputs[k]<=10000 for k in ("insert_cost","remove_cost")),"process review limits")
    if name=="scenario_choice":
        rows=inputs["payoffs"]
        require(rows and type(rows[0]) is list and 1<=len(rows[0])<=64, "scenario matrix required")
        bound["directions"]=["min"]*len(rows[0])
    if name=="evidence_report":
        require(1<=inputs["characters"]<=4000,"character budget")
    if name=="png_contact_review":
        require(2<=len(inputs["images"])<=6,"choose 2–6 PNG images")
        require(all(type(v) is int and 1<=v<=512 for v in
                    (inputs["columns"],inputs["cell_width"],inputs["cell_height"])) and
                type(inputs["gap"]) is int and 0<=inputs["gap"]<=32 and
                1<=inputs["palette_limit"]<=128,"contact sheet limits")
        require(type(inputs["background_rgba"]) is list and len(inputs["background_rgba"])==4 and
                all(type(v) is int and 0<=v<=255 for v in inputs["background_rgba"]),"RGBA background")
    if name=="png_resize_review":
        require(1<=inputs["width"]<=512 and 1<=inputs["height"]<=512 and
                1<=inputs["palette_limit"]<=128,"resize limits")
    if name=="typed_table_review":
        require(inputs["combine"] in ("all","any") and
                inputs["op"] in ("add","subtract","multiply","divide") and
                inputs["zero_division"] in ("null","refuse") and
                inputs["missing"] in ("skip","propagate") and
                inputs["statistic"] in ("sum","mean","min","max"),
                "table operation choice")
        require(1<=inputs["window"]<=1000 and
                1<=inputs["min_periods"]<=inputs["window"],"table window limits")
        require(type(inputs["output_column"]) is str and inputs["output_column"].strip() and
                type(inputs["conditions"]) is list and 1<=len(inputs["conditions"])<=20 and
                type(inputs["sort_keys"]) is list and 1<=len(inputs["sort_keys"])<=8,
                "table transform inputs")
    if name=="text_inspection":
        require(1<=len(inputs["text"])<=4096 and any(c.isalnum() for c in inputs["text"]),
                "text inspection expects 1–4,096 characters with at least one letter or digit")
        require(type(inputs["words"]) is list and 1<=len(inputs["words"])<=64 and
                inputs["style"] in ("snake","kebab","camel","pascal","title","upper_snake") and
                60<=inputs["words_per_minute"]<=600,"text inspection limits")
    if name=="diagram_audit":
        require(type(inputs["diagram"]) is dict,"diagram object required")
    steps,output=build()
    return {"inputs":bound,"steps":steps,"return":output}
