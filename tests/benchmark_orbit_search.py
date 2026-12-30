"""Fixed discovery comparison. No model, network or provider access."""
import hashlib
import json
from pathlib import Path
import re
import statistics
import sys
from time import perf_counter_ns

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from orbit.search import search

# Written after examining descriptors. Relevance labels are subjective and
# nonexhaustive. Each row accepts any one of its whitespace-separated IDs.
CASES = [
    ("Can you read a spreadsheet's first sheet?", "doc.xlsx_read"),
    ("Make a spreadsheet chart that stays editable", "pocket_native_workbook_chart"),
    ("Present the board update in PowerPoint", "doc.pptx_create"),
    ("Convert my rows into a comma separated file", "doc.delimited_file"),
    ("Build a printable set of revision cards", "study.flashcards"),
    ("How do I create a fill in the blank exercise?", "study.cloze"),
    ("Build a calendar invite for the workshop", "doc.ics_events"),
    ("Check subtitle reading speed", "caption.audit"),
    ("Fix the offset of my SRT captions", "caption.retime"),
    ("Where is there spare time between my meetings?", "calendar.free_windows"),
    ("Convert a timestamp to another time zone", "calendar.timezone_convert"),
    ("What date is 8 working days later?", "calendar.business_offset"),
    ("List workdays excluding holidays", "calendar.business_days"),
    ("Identify the critical path in our project", "project.critical_path"),
    ("Extract headings from the HTML", "html.outline"),
    ("Give me the contents of an HTML table", "html.extract_tables"),
    ("Produce a Word document with a repeating header row", "pocket_native_docx_table"),
    ("Graph a forest plot of the studies", "pocket_native_plot_forest"),
    ("Compare versions of my essay line by line", "text.diff_lines"),
    ("Check if these quotations really exist in the source", "text.verify_quotes"),
    ("Summarize each group's average and count", "table.group_summary"),
    ("Reshape wide to long", "table.unpivot"),
    ("Join product keys to their matching inventory rows", "table.join_exact"),
    ("Decode a CSV into typed records", "table.parse_delimited"),
    ("Check JSON against this schema", "config.schema_check"),
    ("List the Python imports and classes without running the code", "code.python_outline"),
    ("Find an integral of a smooth curve between bounds", "ultra.calculus.quadrature"),
    ("Recover Taylor coefficients from my function", "ultra.calculus.jet"),
    ("Evaluate RMSE and MAE of my forecasts", "ultra.validation.point"),
    ("Do these probability predictions look calibrated?", "ultra.validation.reliability"),
    ("Evaluate forecast coverage for an interval", "ultra.validation.interval"),
    ("Find pinball loss across my prediction quantiles", "ultra.validation.quantiles"),
    ("Pool study correlations using Fisher z", "ultra.synthesis.correlations"),
    ("Check results for reporting bias with Egger", "ultra.synthesis.egger"),
    ("Compare the distribution drift between tables", "ultra.reconcile.drift"),
    ("Create an SVG color scheme", "pocket_native_palette"),
    ("Verify overlapping subttiles", "caption.audit"),
    ("How can I profile a tablle for nulls?", "table.profile"),
    ("What does the pyhton module declare?", "code.python_outline"),
    ("Make a word serach worksheet", "study.word_search"),
    ("Plot a watefrall chart", "pocket_native_plot_waterfall"),
    ("Look for calorie counts in a live food database", ""),
    ("Book me a bus ticket", ""),
    ("Call the nearest dentist", ""),
    ("Please do it", ""),
    ("Write a post to my socials", ""),
    ("xzkqvqj tlblrb", ""),
    ("Renew my subscription", ""),
]


def descriptors():
    d={}
    for group,rows in json.loads((ROOT/'portable_unified/manifest.json').read_text()).items():
        for x in rows:
            inputs={k:v.get('type','any') for k,v in x['inputSchema'].get('properties',{}).items()}
            d[x['name']]=dict(route=x['name'],description=x['description'],inputs=inputs,
                              outputs={},available=True,engine=group)
    for x in json.loads((ROOT/'offline/manifest.json').read_text())['tools']:
        r=d.setdefault(x['id'],dict(route=x['id'],description='',inputs={},outputs={},
                                     available=True,engine='offline'))
        r['description']=(x['title']+' '+r['description']).strip()
    return list(d.values())


# Additional prompts written after development ranking was frozen.
# No prompts are hidden or independently authored.
AUDIT = [
    ("I need to recover typed rows from an Excel attachment", "doc.xlsx_read"),
    ("Wrap these slides in a printable HTML presentation", "doc.slide_deck"),
    ("How do I make a subscription-free PDF from a report?", "pocket_native_pdf"),
    ("Show hourly overlap on the team's calendars without calling anyone", "calendar.free_windows"),
    ("Make a KML file from my planned route", "exchange.kml_route"),
    ("I need to read a newline delimited JSON log", "exchange.jsonl_read"),
    ("Check if my rows contain empty strings", "table.profile"),
    ("Look for differences between PNGs", "pocket_native_png_compare"),
    ("Are the statistics for my classifier using a well calibrated Brier score?", "ultra.validation.reliability"),
    ("How do I find Krippendorff alpha for my coders?", "ultra.reconcile.agreement"),
    ("Calculate the length of a parametric arc", "ultra.calculus.arc"),
    ("What can I use to pool a network of study estimates?", "ultra.synthesis.network"),
    ("Plan minimum inventory before expiry", "ultra.logistics.perishables"),
    ("Check an ICS weekly recurring date pattern", "calendar.recurrence_preview"),
    ("Save the lesson plan as editable docx", "pocket_native_docx"),
    ("I need to correct clock drift in subtitles", "caption.retime"),
    ("Read my Twitter feed", ""),
    ("Schedule a vaccination for my cat", ""),
    ("Tune the TV to my favorite channel", ""),
    ("Water the plants", ""),
]


def words(text):
    return set(re.findall(r"[a-z0-9]+",text.casefold()))


def baseline(entries,q,limit):
    # Same scoring policy as ultra.runtime.ranked, adapted to the row shape.
    query=words(q)
    scored=[]
    for entry in entries:
        route=entry['route']
        name=words(route)
        body=words(entry['description'])
        fields=words(' '.join(entry['inputs']))
        hits=query & (body|name|fields)
        if hits:
            score=(10000*(route.casefold()==q.casefold())+20*len(hits)
                   +5*len(query&name)+2*len(query&fields)+len(query&body))
            scored.append((score,route))
    return [dict(route=r) for _,r in sorted(scored,key=lambda x:(-x[0],x[1]))[:limit]]


def benchmark(entries,cases=CASES):
    available={x['route'] for x in entries}
    if any(answer and not set(answer.split())&available for _,answer in cases):
        raise ValueError("benchmark requires all labelled routes")
    def digest(x):
        return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,
                                        separators=(',',':')).encode()).hexdigest()
    # No query results may be used to execute an operation.
    report=dict(rows=len(entries),inventory_sha256=digest(sorted(entries,key=lambda r:r['route'])),
                cases_sha256=digest(cases),queries=len(cases),provider_calls=0,
                api_cost_usd=0,cases=[])
    for query,expected in cases:
        report['cases'].append(dict(query=query,expected=expected.split()))
    n=sum(bool(y) for _,y in cases)
    for key,fn in [('keyword',baseline),('orbit',search)]:
        top=shortlist=abstained=0
        times=[]
        for index,(query,answer) in enumerate(cases):
            before=perf_counter_ns()
            ranks=fn(entries,query,3)
            times.append(perf_counter_ns()-before)
            names=[m['route'] for m in ranks]
            report['cases'][index][key]=names
            if answer:
                top+=bool(set(names[:1])&set(answer.split()))
                shortlist+=bool(set(names)&set(answer.split()))
            else:
                abstained+=not names
        report[key]=dict(answerable=n,top1=top,top3=shortlist,top3_misses=n-shortlist,
                         unsupported=len(cases)-n,abstained_correctly=abstained,
                         median_ms=round(statistics.median(times)/1e6,4),
                         total_ms=round(sum(times)/1e6,4))
    return report


if __name__=='__main__':
    rows=json.load(sys.stdin) if sys.argv[1:]==['-'] else descriptors()
    report=benchmark(rows)
    report['audit']=benchmark(rows,AUDIT)
    report['algorithm_sha256']=hashlib.sha256((ROOT/'orbit/search.py').read_bytes()).hexdigest()
    report['benchmark_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    print(json.dumps(report,ensure_ascii=False,indent=2))
