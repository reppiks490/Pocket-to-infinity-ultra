"""Review-bound file exports over stdio. Inputs are content only, never a path or URL."""
import re
from local_delivery import run_local_task
from pocket_executor import Refused
from local_studio import EXPORTS, date_ok

TABLE={"analysis_zip":"Build an analysis pack","report_html":"Create an analyst report"}
ACTIONS={
    "csv":{**TABLE, "excel":"Turn this CSV into Excel"},
    "xlsx":{**TABLE, "csv":"Export as CSV"},
    "ods":{**TABLE, "csv":"Export as CSV"},
    "ics":{"agenda_zip":"Build an agenda pack","busy_ics":"Export freebusy",
           "agenda_html":"Printable agenda","excel":"Export as Excel"},
    "gpx":{"trip_zip":"Build a trip pack","map_svg":"Map this track","geojson":"Export as GeoJSON",
           "elevation_svg":"Draw elevation profile","excel":"Export as Excel"},
    "png":{"image_zip":"Build an image pack","trace_svg":"Trace this PNG to editable SVG"},
    **EXPORTS,
}
FILE_SCHEMA={
    "type":"object","required":["format","text","output"],"additionalProperties":False,
    "description":"Local only. Use one input and output combination. "+
                  " | ".join(k+" → "+", ".join(items) for k,items in ACTIONS.items()),
    "properties":{
        "format":{"type":"string","enum":list(ACTIONS)},
        "output":{"type":"string","enum":sorted(set().union(*ACTIONS.values()))},
        "text":{"type":"string","minLength":1,"maxLength":61440,
                "description":"UTF-8 content. Use cashbook for transaction CSV, project for task CSV, md for Markdown, srt for SubRip. PNG, XLSX or ODS need standard base64."},
        "start":{"type":"string","format":"date","description":"Required only for project. Use YYYY-MM-DD."},
        "sheet":{"type":"string","maxLength":128,"description":"XLSX or ODS sheet name. Defaults to the first."},
        "review":{"type":"string","pattern":"^[0-9a-f]{64}$",
                  "description":"Require the review_sha256 from the plan on execution."},
    }
}


def export(engine, request, mode, capture):
    if (type(request) is not dict or mode not in ("plan","execute")
            or not set(FILE_SCHEMA["required"]) <= request.keys() <= FILE_SCHEMA["properties"].keys()
            or type(request["text"]) is not str or not 1<=len(request["text"])<=61440
            or type(request["format"]) is not str or type(request["output"]) is not str):
        raise Refused("Use the declared local_file contract")
    kind=request["format"]
    goal=ACTIONS.get(kind,{}).get(request["output"])
    if kind=="project" and not date_ok(request.get("start")) or kind!="project" and "start" in request:
        raise Refused("Supply start in YYYY-MM-DD only for project CSV")
    if not goal or ("sheet" in request and kind not in ("xlsx","ods")):
        raise Refused("Choose an output for the selected file format")
    if mode=="execute" and not re.fullmatch("[a-f0-9]{64}",str(request.get("review",""))):
        return dict(status="TASK_BLOCKED",attempted=False,next_action="Plan first, then pass local_file.review from review_sha256.")
    if mode=="plan" and "review" in request:
        raise Refused("Review is only accepted for execution")
    message={k:v for k,v in request.items() if k!="output"}
    result=run_local_task(engine,dict(message,goal=goal,mode=mode),capture_flow=capture)
    if result.get("workflow_sha256"):
        result.setdefault("review_sha256",result["workflow_sha256"])
    if result["status"]=="TASK_PLANNED":
        result["next_action"]="Review the steps. Repeat with mode=execute and local_file.review set to review_sha256."
    return result
