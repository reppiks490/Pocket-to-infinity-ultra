"""Connect in-memory Office packages to the existing reviewed reader and writer contracts."""
import base64
import re

SHEETS=("xlsx","ods")
OFFICE=(*SHEETS,"docx","odt","pptx")
MAX_PACKAGE=23*1024
FORMATS={
    "xlsx":r"\b(?:xlsx|excel)\b","ods":r"\b(?:ods|opendocument spreadsheet)\b",
    "csv":r"\bcsv\b","tsv":r"\btsv\b","markdown":r"\b(?:markdown|md)\b",
    "pdf":r"\bpdf\b","docx":r"\b(?:word(?: document)?|docx)\b(?! (?:budget|limit|count|summary))",
    "pptx":r"\b(?:pptx|powerpoint)\b","odt":r"\bodt\b",
    "text":r"\b(?:txt|plain text|text file)\b",
}


def package(kind,data):
    if kind not in OFFICE or type(data) is not str or len(data)>4*((MAX_PACKAGE+2)//3):
        raise ValueError()
    raw=base64.b64decode(data,validate=True)
    if len(raw)>MAX_PACKAGE or not raw.startswith(b"PK\x03\x04") or base64.b64encode(raw).decode()!=data:
        raise ValueError()
    return {"kind":kind,"data":data}


def _target(goal,kind):
    # Match the target clause, so "convert XLSX to ODS" has only one output.
    suffix=re.split(r"\b(?:as|to|into)\b",goal)
    found={k for k,v in FORMATS.items() if re.search(v,suffix[-1])}
    if len(suffix)==1 and (len(found)>1 or not re.search(r"\b(?:make|create|convert|write|export|save)\b",goal)):
        found.discard(kind)
    return found


def compose_office(plan,args,explicit=None):
    src=args.get("office")
    try:
        if type(src) is not dict or set(src)!={"kind","data"}:
            raise ValueError()
        info=package(**src)
    except (ValueError,TypeError):
        plan.missing("one Office file up to 23 KiB, as raw base64 with its kind")
        return
    goal=plan.goal
    kind=info["kind"]
    sheet=kind in SHEETS
    route="doc."+kind+"_read"
    allowed={"office","sheet"} if sheet else {"office","title","budget"}
    if set(args)-allowed or (explicit and (explicit!=route or set(args)-{"office","sheet"})):
        plan.missing("a matching file and one compatible operation")
        return
    if re.search(r"\b(?:formulas?|macros?|calculate|evaluate|recalculate|formatting|images?|all sheets|every sheet|charts?|translate|merge|rewrite|amend|delete|modify|replace|filter|sort|add|remove|edit|redact|repair)\b",goal):
        plan.missing("a content-only task. Extract values or text first for further editing")
        return
    summary=bool(re.search(r"\b(?:summary|summari[zs]e|condense|compress|digest)\b",goal))
    if sheet and not explicit:
        from local_files import insight_action, analytics, link
        action=insight_action(goal)
        if action:
            plan.out["domains"]=["data","document"]
            plan.out["findings"].append("One sheet of stored values. The first row supplies the column names.")
            read=plan.add(route,{"data":info["data"],**({"sheet":args["sheet"]} if "sheet" in args else {})},"read")
            table=plan.add("table.sheet_records",{"headers":link(read,"headers"),"rows":link(read,"rows")},"records")
            csv=plan.add("data.csv_render",{"columns":link(table,"columns"),"rows":link(table,"rows")},"csv")
            analytics(plan,action,link(csv,"text"),read)
            return
    requested=_target(goal,kind) if not explicit else set()
    can_read=re.search(r"\b(?:read|inspect|extract|open|show|review|preview|view|list|display)\b",goal)
    if len(requested)>1 or (not requested and not (summary or can_read or explicit)):
        plan.missing("one clear output, or say Read this file")
        return
    target=next(iter(requested),"read")
    if sheet and (summary or target not in ("read","xlsx","ods","csv","tsv","markdown")):
        plan.missing("one spreadsheet output such as Excel, CSV, TSV, ODS or Markdown")
        return
    if not sheet and (target not in ("read","pdf","docx","odt","text")
                      or ("budget" in args and not summary)
                      or ("title" in args and target in ("text","read"))):
        plan.missing("one text output such as a summary, Word document, ODT or PDF")
        return
    params={"data":info["data"]}
    if "sheet" in args:
        params["sheet"]=args["sheet"]
    plan.out["domains"]=["data","document"] if sheet else ["document"]
    source=plan.add(route,params,"read")
    def get(key):
        return {"$ref":source,"path":"/"+key}
    if sheet:
        if target=="read":
            return
        plan.out["findings"].append("Only stored values from one sheet transfer. The first row supplies the headers.")
        data={"headers":get("headers"),"rows":get("rows")}
        if target in ("csv","tsv"):
            data["delimiter"]="tab" if target=="tsv" else "comma"
            plan.add("doc.delimited_file",data,"export")
        else:
            plan.add("doc.markdown_table" if target=="markdown" else "doc."+target+"_create",data,"export")
        return
    text=get("text")
    if summary:
        words=re.search(r"\b(\d{1,5})[ -]words?\b",goal)
        budget=args.get("budget",int(words[1]) if words else 120)
        if type(budget) is not int or not 1<=budget<=8192 or (words and int(words[1])!=budget):
            plan.missing("one word budget between 1 and 8192")
            return
        step=plan.add("knowledge.compress",{"text":text,"budget":budget},"summary")
        text={"$ref":step,"path":"/summary"}
    if target in ("read","text"):
        return
    plan.out["findings"].append("The new document contains body text. Layout, images and speaker notes are omitted.")
    title=args.get("title","Summary" if summary else "Extracted text")
    if not isinstance(title,str) or not title.strip() or len(title)>(42 if target=="pdf" else 128):
        plan.missing("a short document title")
        return
    if target=="odt":
        if title in ("$ref","__proto__","prototype","constructor"):
            plan.missing("a plain document heading")
            return
        data={"sections":{title:text}}
    else:
        data={"title":title,"paragraphs":[text] if summary or kind=="pptx" else get("paragraphs")}
    plan.add("doc."+target+"_create",data,"export")

