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
        dict(value="string",from_unit="string",to_unit="string",places="integer"),measurement)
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
    steps,output=build()
    return {"inputs":bound,"steps":steps,"return":output}
