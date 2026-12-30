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


RECIPES={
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
             statistic="string",key_columns="array",required_columns="array"),typed_table_review)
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
    steps,output=build()
    return {"inputs":bound,"steps":steps,"return":output}
