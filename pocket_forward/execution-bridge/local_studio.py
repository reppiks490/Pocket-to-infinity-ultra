"""Typed imports and explicit local file goals. The execution graph is built from fixed route IDs."""
import datetime
import re
from local_packs import specify

# Each mapping is step id -> exported filename. These names enter the review digest.
PACKS={
    "md": ("Book",{"reader":"reader.html","docx":"book.docx","epub":"book.epub","review":"review.json",
                   "brief":"brief.json","index":"index.json"}),
    "cashbook": ("Cashbook",{"report":"cashbook.html","monthly":"monthly.json","categories":"categories.json",
                            "recurring":"recurring.json","duplicates":"duplicates.json","refunds":"refunds.json","excel":"ledger.xlsx"}),
    "project": ("Project",{"board":"board.html","gantt":"gantt.svg","calendar":"schedule.ics","workload":"workload.json",
                            "schedule":"schedule.json","excel":"schedule.xlsx"}),
    "srt": ("Captions",{"reader":"captions.html","webvtt":"track.vtt","transcript_doc":"transcript.docx",
                         "audit":"issues.json","coverage":"coverage.json","speakers":"speakers.json"})
}
EXPORTS={
    "md":{"book_zip":"Build a book pack","reader_html":"Make an HTML reader","docx":"Export as Word",
          "epub":"Make an EPUB","narration_srt":"Estimate narration captions"},
    "cashbook":{"cashbook_zip":"Build a cashbook pack","report_html":"Make a cashbook report","excel":"Export as Excel"},
    "project":{"project_zip":"Build a project pack","board_html":"Make a project board","gantt_svg":"Make a Gantt chart",
               "calendar_ics":"Create an ICS calendar","excel":"Export as Excel"},
    "srt":{"captions_zip":"Build a captions pack","review_html":"Make a caption reader","webvtt":"Convert to WebVTT",
           "transcript_docx":"Make a Word transcript"}
}
MATCH={
    "md":{"reader":"reader|html|web page","docx":"docx|word","epub":"epub|ebook|e-book",
          "review":"review|quality|check|proofread","index":"index","schedule":"reading plan|reading sessions|schedule",
          "srt":"subtitles?|captions?|srt","brief":"brief|summaries|summary|summarize"},
    "cashbook":{"monthly":"monthly|month by month|cash flow","categories":"categories|by category|category spending",
          "recurring":"recurring|subscriptions?|repeat charges","balances":"balances?|running total",
          "duplicates":"duplicates?|double charges","merchants":"merchants?|payees?",
          "refunds":"refunds?|reversals","report":"report|html|dashboard","excel":"excel|xlsx"},
    "project":{"board":"board|html","gantt":"gantt|svg","calendar":"calendar|ics",
          "workload":"workload|conflicts?|overload|overlaps?","excel":"excel|xlsx",
          "level":"level|levelled|leveled|balance resources|balance workloads"},
    "srt":{"reader":"reader|html|review sheet","webvtt":"webvtt|vtt","transcript_doc":"word|docx|transcript",
          "coverage":"coverage|gaps|silence","speakers":"speakers?|dialogue","audit":"audit|issues|quality|errors?",
          "repair":"repair overlaps|clear overlaps|fix overlaps"}
}
READERS={"md":("manuscript.read","sections"),"cashbook":("cashbook.read","entries"),
         "project":("timeline.read","tasks"),"srt":("caption.srt_read","cues")}


def date_ok(value):
    if type(value) is not str or not re.fullmatch(r"\d{4}-\d\d-\d\d",value):
        return False
    try:
        datetime.date.fromisoformat(value)
    except ValueError:
        return False
    return True


def compose_studio(plan,args):
    # Avoid intercepting established task forms such as project:{durations,...}.
    keys={"md":"md","srt":"srt","cashbook":"cashbook","project_csv":"project"}
    selected=args.keys() & keys.keys()
    goal=plan.goal
    if selected:
        key=sorted(selected)[0]
        kind=keys[key]
    elif "csv" in args and re.search(r"\b(cashbook|ledger|subscriptions|recurring charges|cash flow)\b",goal):
        key,kind="csv","cashbook"
    elif "csv" in args and re.search(r"\b(project pack|project board|gantt|project schedule)\b",goal):
        key,kind="csv","project"
    else:
        return False
    allowed={key,"start"} if kind=="project" else {key}
    if set(args)-allowed or type(args[key]) is not str or not args[key].strip():
        plan.missing("one nonempty "+kind+" input")
        return True
    want_pack=bool(re.search(r"\b(pack|bundle|zip)\b",goal))
    matches=[action for action,rx in MATCH[kind].items() if re.search(r"\b(?:"+rx+r")\b",goal)]
    if want_pack:matches.append("pack")
    if not matches and kind=="project" and re.search(r"\b(schedule|critical path|timeline)\b",goal):
        matches.append("schedule")
    if not matches and re.search(r"\b(read|inspect|parse|open|preview)\b",goal):
        matches.append("read")
    if (len(matches)!=1 or re.search(r"\b(pdf|pptx|odt|rtf|email|upload|post|publish|delete|payment|transfer|send|share|install)\b",goal)
        or (kind not in ("project","cashbook") and re.search(r"\b(excel|xlsx)\b",goal))
        or (kind not in ("md","srt") and re.search(r"\b(word|docx|epub)\b",goal))):
        plan.missing("one supported "+kind+" action. Use the full pack for several outputs")
        return True
    action=matches[0]
    if want_pack and not plan.local_delivery:
        plan.missing("the local file export interface for a ZIP")
        return True
    reader,field=READERS[kind]
    plan.out["domains"]=[{"md":"document","srt":"document","cashbook":"data","project":"project"}[kind]]
    def ref(step,k):return {"$ref":step,"path":"/"+k}
    source=plan.add(reader,{"text":args[key]},"source")
    if action=="read":return True
    payload={field:ref(source,field)}
    prefix=reader.split(".")[0]+"."
    if kind=="project":
        dates=re.findall(r"\b\d{4}-\d\d-\d\d\b",goal)
        start=args.get("start",dates[0] if dates else "")
        if (not date_ok(start) or dates and dates!=[start] or
                re.search(r"\b(tomorrow|today|yesterday|holidays?|weekends?)\b",goal)):
            plan.missing("one project start date in YYYY-MM-DD. For holidays use timeline.schedule directly")
            return True
        plan.out["findings"].append("Start "+start+". Monday through Friday, inclusive dates. The default schedule permits parallel tasks.")
        step=plan.add(prefix+("level" if action=="level" else "schedule"),dict(payload,start=start),"schedule")
        if action in ("schedule","level"):return True
        payload={"scheduled":ref(step,"scheduled")}
    if kind=="cashbook":
        plan.out["findings"].append("One currency. Debits are negative. Totals use integer cents. Recurring charges and refund matches are candidates.")
    if kind=="md":
        plan.out["findings"].append("Uses the supported Markdown subset. Review the finished formatting and any timing estimates.")
    if kind=="srt":
        plan.out["findings"].append("The review uses milliseconds. Exported transcripts combine cues separated by short pauses.")
    name,files=PACKS[kind]
    for target in (files if want_pack else [action]):
        if target=="schedule" and kind=="project":
            continue
        if target=="excel":
            table=plan.add(prefix+"table",payload,"table")
            plan.add("doc.xlsx_create",{"headers":ref(table,"headers"),"rows":ref(table,"rows")},target)
        elif target=="transcript_doc":
            tr=plan.add("caption.transcript",payload,"transcript")
            plan.add("doc.docx_create",{"title":"Transcript","paragraphs":ref(tr,"paragraphs")},target)
        elif target=="repair":
            fixed=plan.add("caption.clear_overlaps",payload,"trimmed")
            plan.add("caption.srt_create",{"cues":ref(fixed,"cues")},"fixed")
        else:
            plan.add(prefix+target,payload,target)
    if want_pack:specify(plan,"Pocket-"+name,files)
    return True
