"""Offline CSV analysis. Row numbers exclude the header and refer to CSV records."""
import base64
from collections import Counter
import csv
from datetime import date
from decimal import Decimal
from hashlib import sha256
from html import escape
import io
import math
import re

from lab_core import MAX_INPUT, artifact, canonical, require, tool


_EXAMPLE = ("Site,Days,Units,Visits\nMarsh,1,12,84\nGrove,2,14,97\nGrove,3,16,120\n"
            "Delta,4,18,136\nDelta,5,20,148\nMarsh,6,22,153\nGrove,7,90,\nGrove,7,90,\n")
_NUMBER = re.compile(r'[+-]?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[Ee][+-]?[0-9]{1,3})?')
_CODE = re.compile(r'(?:^|[^A-Za-z])(?:id|code|zip|phone|postcode|sku|serial)(?:$|[^A-Za-z])', re.I)
_EXAMPLE_ARGS = {"text": _EXAMPLE}


def _read(text):
    require(len(text.encode()) <= MAX_INPUT, "Choose a CSV within the 32 KiB input limit")
    require(not re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', text), "Remove control characters from the CSV")
    try:
        reader = csv.reader(io.StringIO(text.removeprefix('\ufeff'), newline=""), strict=True)
        names = next(reader, [])
        require(1 <= len(names) <= 24 and all(n.strip() and len(n) <= 96 for n in names)
                and len({n.strip().casefold() for n in names}) == len(names),
                "Use 1–24 distinct nonblank headers of at most 96 characters")
        rows = []
        for row in reader:
            require(len(row) == len(names), f"Check the number of cells in data record {len(rows)+1}")
            rows.append(row)
            require(len(rows) <= 500 and len(rows)*len(names) <= 4000,
                    "Select up to 500 rows and 4000 cells")
    except csv.Error:
        require(False, "Check the CSV quotes and separators")
    require(rows, "Include at least one data record after the header")
    return names, rows


def _number(s):
    if len(s) <= 32 and _NUMBER.fullmatch(s):
        x = Decimal(s)
        if x == 0:
            return Decimal(0)
        if Decimal('1e-12') <= abs(x) <= 10**12 and len(x.as_tuple().digits) <= 15:
            return x
    return None


def _date(s):
    try:
        return len(s) == 10 and date.fromisoformat(s).isoformat() == s
    except ValueError:
        return False


def _quartile(values, k):
    i, remainder = divmod((len(values)-1)*k, 4)
    return values[i] + (values[min(i+1, len(values)-1)]-values[i])*remainder/4


def _analyze(text):
    names, rows = _read(text)
    seen, issues, fields, measured = {}, [{} for _ in rows], [], {}
    for i, row in enumerate(rows):
        first = seen.setdefault(tuple(row), i)
        if first != i:
            issues[i]["duplicate_of"] = first+1
    for j, name in enumerate(names):
        items = {}
        for i, row in enumerate(rows):
            cell = row[j].strip()
            if cell:
                items[i] = cell
            else:
                issues[i].setdefault("missing", []).append(j+1)
        numbers = {i: v for i, item in items.items() if (v := _number(item)) is not None}
        field = dict(name=name, missing=len(rows)-len(items), distinct=len(set(items.values())))
        fields.append(field)
        if not items:
            field["kind"] = "empty"
        elif _CODE.search(name) or any(re.fullmatch(r'0[0-9]+', item) for item in items.values()):
            field["kind"] = "identifier"
        elif len(items) == len(numbers):
            measured[j] = numbers
            values = sorted(numbers.values())
            q1, median, q3 = [_quartile(values, k) for k in (1, 2, 3)]
            fence = (q3-q1)*Decimal("1.5")
            count = 0
            if len(values) >= 5:
                for i, value in numbers.items():
                    if value < q1-fence or value > q3+fence:
                        issues[i].setdefault("outlier", []).append(j+1)
                        count += 1
            field.update(kind="number", minimum=float(values[0]), maximum=float(values[-1]),
                         mean=float(sum(values)/len(values)), median=float(median), q1=float(q1),
                         q3=float(q3), outliers=count)
        elif all(_date(v) for v in items.values()):
            field.update(kind="date", first=min(items.values()), last=max(items.values()))
        elif len(numbers) >= 3 and 4*len(numbers) >= 3*len(items):
            field.update(kind="mixed", nonnumeric=len(items)-len(numbers))
            for i in items.keys()-numbers.keys():
                issues[i].setdefault("mixed", []).append(j+1)
        else:
            field["kind"] = "category"
        if field["kind"] in ("category", "mixed"):
            field["frequent"] = [list(entry) for entry in Counter(items.values()).most_common(5)]
    profile = dict(row_count=len(rows), column_count=len(names), fields=fields,
                   missing_cells=sum(f["missing"] for f in fields),
                   repeated_rows=len(rows)-len(seen), flagged_rows=sum(map(bool, issues)),
                   numeric_columns=len(measured))
    return profile, rows, issues, measured


@tool("insights.csv_profile",
      "Profile a header CSV with field types, frequent categories, ISO date spans, quartiles, means, "
      "missing cells and repeated rows. Leading-zero codes stay text. Up to 500 rows, 24 fields, 4000 cells.",
      _EXAMPLE_ARGS, {"row_count": 8, "column_count": 4, "missing_cells": 2, "numeric_columns": 3})
def csv_profile(text: str):
    return _analyze(text)[0]


@tool("insights.csv_exceptions",
      "Extract original CSV records with blanks, exact repeats after first occurrence, mixed values in "
      "mostly numeric fields or 1.5 IQR outliers for n ≥ 5. Source row and field indices start at 1.",
      _EXAMPLE_ARGS, {"flagged_rows": 2, "row_count": 2, "headers": ["Site", "Days", "Units", "Visits"]})
def csv_exceptions(text: str):
    profile, rows, issues, _ = _analyze(text)
    return dict(headers=[f["name"] for f in profile["fields"]],
                rows=[r for r, issue in zip(rows, issues) if issue],
                issues=[dict(source_row=i+1, **issue) for i, issue in enumerate(issues) if issue],
                row_count=profile["flagged_rows"], flagged_rows=profile["flagged_rows"],
                source_count=len(rows))


def _ranks(series, indices):
    # Twice the centered midrank keeps all intermediate products integral, even with ties.
    counts = Counter(series[i] for i in indices)
    rank, offset = {}, -len(indices)
    for item in sorted(counts):
        rank[item] = offset + counts[item]
        offset += 2*counts[item]
    return [rank[series[i]] for i in indices]


def _associations(profile, measured, minimum_pairs):
    require(type(minimum_pairs) is int and 3 <= minimum_pairs <= 500, "Use minimum_pairs between 3 and 500")
    pairs = []
    insufficient = constant = 0
    for j, x in measured.items():
        for k, y in measured.items():
            if j >= k:
                continue
            shared = sorted(x.keys() & y.keys())
            if len(shared) < minimum_pairs:
                insufficient += 1
                continue
            a, b = _ranks(x, shared), _ranks(y, shared)
            scale = math.sqrt(sum(v*v for v in a)*sum(v*v for v in b))
            if not scale:
                constant += 1
                continue
            rho = sum(u*v for u, v in zip(a, b))/scale
            pairs.append(dict(left=profile["fields"][j]["name"], right=profile["fields"][k]["name"],
                              n=len(shared), rho=round(rho, 10)))
    pairs.sort(key=lambda p: -abs(p["rho"]))
    return dict(pairs=pairs, pair_count=len(pairs), minimum_pairs=minimum_pairs, insufficient=insufficient,
                constant=constant, numeric_columns=len(measured),
                method="Spearman correlation on complete pairs, tied values use midranks. Exploratory only.")


@tool("insights.csv_associations",
      "Rank all measured CSV column pairs by absolute Spearman correlation. Recompute tied ranks for "
      "each shared sample and count insufficient and constant pairs. Exploratory, no significance test.",
      _EXAMPLE_ARGS, {"pair_count": 3, "minimum_pairs": 5, "constant": 0})
def csv_associations(text: str, minimum_pairs: int = 5):
    profile, _, _, measured = _analyze(text)
    return _associations(profile, measured, minimum_pairs)


@tool("insights.csv_report",
      "Create a self-contained offline analyst HTML report from a header CSV with automatic field charts, "
      "rank correlations, quality flags, interactive row search and sorting. The file contains all source cells.",
      {"text": _EXAMPLE, "title": "Visitor study"}, {"file": {"name": "insights.html"}, "flagged_rows": 2})
def csv_report(text: str, title: str = "Data overview"):
    require(title.strip() and len(title) <= 120 and not re.search(r"[\x00-\x1f]", title),
            "Supply a title of 1–120 printable characters")
    profile, rows, issues, measured = _analyze(text)
    pairs = _associations(profile, measured, 5)["pairs"][:4]
    # Point to the first matching row for category labels. This keeps long values
    # in one place, even for a report with only one very large text field.
    for col, field in enumerate(profile["fields"]):
        if "frequent" in field:
            field["frequent"] = [[next(i for i,r in enumerate(rows) if r[col].strip() == value), n]
                                 for value, n in field["frequent"]]
    # User cells are inert JSON. Escape the HTML parser's tag delimiter even in raw-text elements.
    data = canonical(dict(profile=profile, rows=rows, issues=issues, pairs=pairs)).decode().replace("<", r"\u003c")
    script_hash = base64.b64encode(sha256(_SCRIPT.encode()).digest()).decode()
    fallback = (f'{len(rows)} records · {profile["column_count"]} fields · '
                f'{profile["missing_cells"]} missing cells · {profile["flagged_rows"]} records to inspect.')
    html = (_PAGE.replace("HASH", script_hash).replace("SUMMARY", fallback).replace("TITLE", escape(title)) +
            data + "</script><script>" + _SCRIPT + "</script></body></html>")
    return artifact("insights.html", "text/html", html, row_count=len(rows), column_count=profile["column_count"],
                    flagged_rows=profile["flagged_rows"], source_sha256=sha256(text.encode()).hexdigest())


_PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'sha256-HASH'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>TITLE · Pocket</title>
<style>
:root{color-scheme:dark;--paper:#101e32;--text:#f0f7ff;--quiet:#aec1d5;--mint:#73ecd3;--blue:#91beff;--line:#2a405a;--gold:#ffcf87}
*{box-sizing:border-box}body{margin:auto;max-width:1190px;background:#081425;color:var(--text);font:16px/1.55 system-ui,sans-serif;padding:clamp(16px,4vw,50px);overflow-wrap:anywhere}
header{padding-top:10px;border-top:2px solid var(--mint)}header b{letter-spacing:.16em;color:var(--mint);font-size:.76rem}
h1,h2,h3,p{margin:0}h1{line-height:1.05;font-size:clamp(2.15rem,5vw,4rem);font-weight:650;margin:24px 0 12px;letter-spacing:-.04em}
h2{margin-top:36px;font-size:1.4rem;letter-spacing:-.02em}h3{font-size:1.15rem}p,small,summary,output,.sub{color:var(--quiet)}small,.sub{font-size:.87rem}
#metrics,#fields,#pairs{display:grid;gap:12px;margin-top:16px;grid-template-columns:repeat(auto-fit,minmax(min(100%,270px),1fr))}
#metrics{grid-template-columns:repeat(4,minmax(0,1fr));gap:1px;background:var(--line);border-radius:16px;overflow:hidden}
#metrics div,article,#pairs div{background:var(--paper);padding:18px}#metrics strong{display:block;font-size:1.8rem;line-height:1.12;font-variant-numeric:tabular-nums}
#metrics small{display:block;margin-top:5px}article,#pairs div{border-radius:14px;border:1px solid var(--line);break-inside:avoid}
article small{display:block;margin-top:.2em}article p{margin-top:12px;font-size:.9rem}article p.warn,.warn{color:var(--gold)}
article b,#pairs b{color:var(--blue)}#pairs b{display:block;font-size:1.35rem}#pairs small{display:block}
button,input,select{background:var(--paper);font:inherit;color:inherit;border:1px solid var(--line);border-radius:9px;padding:.56rem .8rem;max-width:100%}
button,select,summary{cursor:pointer}button:hover,button[aria-pressed=true],button:focus-visible{color:var(--mint);border-color:var(--mint)}
button:focus-visible,select:focus-visible,input:focus-visible,summary:focus-visible{outline:2px solid var(--mint);outline-offset:2px}
.hist{display:flex;align-items:stretch;gap:4px;height:106px;margin-top:10px}
.hist button{flex:1;min-width:0;padding:0 2px 2px;display:flex;flex-direction:column;justify-content:flex-end;gap:3px;font-size:.8rem}
.hist i,.freq i{background:var(--mint);border-radius:4px;display:block}.hist button[aria-pressed=true] i,.freq button[aria-pressed=true] i{background:var(--gold)}
.range,.freq span{display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap}.range{font-size:.83rem;color:var(--quiet)}
.freq{margin-top:9px}.freq button{text-align:left;display:block;width:100%;font-size:.9rem;padding:4px 7px;margin:3px 0}.freq i{background:var(--blue);height:4px;margin-top:4px}
details{padding-top:15px}details p{font-size:.9rem;margin-top:.4rem}
form{display:flex;flex-wrap:wrap;gap:8px;align-items:end;margin:16px 0}
label{font-size:.88rem;color:var(--quiet);display:grid;gap:3px;min-width:0}label:first-child{flex:1 1 200px}input,select{color:var(--text);font-size:1rem;width:100%}
#selection{display:block;color:var(--mint);font-size:.95rem}output{display:block;margin-bottom:12px}
#slice{border-left:2px solid var(--mint);margin:15px 0;padding:4px 14px}#slice label{display:flex;align-items:center;flex-wrap:wrap;gap:10px}
#measure{width:auto;max-width:100%}#stats{margin:10px 0 0;display:flex;gap:8px 20px;flex-wrap:wrap}
#stats div{display:grid}#stats small{font-variant-numeric:tabular-nums;color:var(--mint);font-size:1.05rem}
.scroll{overflow:auto;max-height:65vh;border:1px solid var(--line);border-radius:12px}
table{border-collapse:separate;border-spacing:0;width:100%;text-align:left;font-variant-numeric:tabular-nums}
th,td{padding:8px 12px;vertical-align:top;border-bottom:1px solid var(--line);font-size:.92rem;min-width:94px;max-width:320px}
td{white-space:pre-wrap}thead th{position:sticky;top:0;background:var(--paper);z-index:1;vertical-align:middle;padding:6px}
th button{border-color:transparent;white-space:nowrap}.id{min-width:46px;width:46px;color:var(--quiet);padding:10px}
tbody tr:hover{background:#14324a}td.warn{background:#443727}.note{min-width:140px;color:var(--gold);font-size:.84rem}
footer{margin:30px 0;color:var(--quiet);font-size:.85rem}
@media(max-width:680px){#metrics{grid-template-columns:1fr 1fr}#metrics div{padding:14px}form label{width:100%}}
@media print{*{color:#111!important;background:white!important}i{background:#456!important;print-color-adjust:exact}.scroll{overflow:visible;max-height:none}form,details{display:none}td,th,th button{font-size:9pt;white-space:normal;min-width:0;padding:2px}body{padding:0}}
</style></head><body>
<header><b>POCKET &nbsp; / &nbsp; DATA REPORT</b><h1>TITLE</h1>
<p>All records are embedded in this file. Search and sorting work offline.</p></header>
<noscript>SUMMARY Enable JavaScript to explore the report.</noscript>
<div id="metrics"></div>
<h2>Field guide</h2><p>Charts cover the full file. Select a bar to inspect matching records below.</p>
<section id="fields"></section>
<section id="relationships" hidden><h2>Strongest rank relationships</h2>
<p>Spearman’s ρ measures how consistently two fields rise or fall together. These patterns are exploratory.</p>
<div id="pairs"></div></section>
<details><summary>How this report reads your data</summary>
<p>Record numbers start at 1 after the header. Exact repeats are marked after their first appearance. A blank or whitespace-only cell counts as missing. The table retains original text. Summaries trim spaces and count distinct nonblank strings.</p>
<p>Measured fields use decimal point notation with up to 15 significant digits and magnitudes from 10⁻¹² to 10¹², plus zero. Named codes and zero-padded integers are treated as identifiers. Check inferred types before drawing conclusions.</p>
<p>Summary values display up to six significant digits. Quartiles use linear interpolation at (n − 1) × p. At least five observations are needed to flag values beyond the quartiles by more than 1.5 times the interquartile range. A flag invites review and never removes data. Fields with at least three numbers and 75% numeric entries flag remaining nonblank values as mixed.</p>
<p>The report shows up to four pairs by absolute rank correlation. Each pair uses its own complete observations and average ranks for ties. Constant fields and pairs with fewer than five observations are excluded. No significance tests are applied.</p>
</details>
<h2 id="records">Record explorer</h2><p>Sort with a field heading. Search and review filters combine with the selected bar.</p>
<form id="controls"><label>Search all fields<input type="search" id="query" autocomplete="off" placeholder="Find a value"></label>
<label>Review<select id="review"><option value="">All records</option><option value="any">All flagged records</option>
<option value="missing">Missing values</option><option value="duplicate_of">Repeated records</option>
<option value="outlier">Possible outliers</option><option value="mixed">Mixed values</option></select></label>
<button type="reset">Reset</button></form>
<span id="selection"></span><output id="result" aria-live="polite"></output>
<section id="slice" hidden><label>Within these records<select id="measure"></select></label>
<output id="stats" aria-live="polite"></output></section>
<div class="scroll" tabindex="0" role="region" aria-label="Source records"><table><thead><tr id="head"></tr></thead><tbody id="body"></tbody></table></div>
<footer>Review the complete file before sharing. The current filters change the view only.</footer>
<script id="payload" type="application/json">"""


_SCRIPT = r"""
'use strict';
const byId = id => document.getElementById(id);
const {profile:p,rows,issues,pairs} = JSON.parse(byId('payload').textContent);
const add = (host,tag,text,cls) => {
  const el=document.createElement(tag);
  if (text !== undefined) el.textContent=text;
  if (cls) el.className=cls;
  host.append(el);
  return el
};
const fmt = n => Number(n.toPrecision(6)).toString();
let bar=null, sort=-1, direction=1;
function select(btn,description,predicate) {
  const same=bar && bar.btn===btn;
  if(bar) bar.btn.setAttribute('aria-pressed','false');
  bar=same?null:{btn,description,predicate};
  if(bar) btn.setAttribute('aria-pressed','true');
  showRows();
  byId('records').scrollIntoView({block:'start'})
}
function action(el,label,filter) {
  el.title=label;
  el.setAttribute('aria-label',label);
  el.setAttribute('aria-pressed','false');
  el.onclick=()=>select(el,label,filter)
}
for(const [label,n] of [['Records',p.row_count],['Fields',p.column_count],['Missing cells',p.missing_cells],['Flagged records',p.flagged_rows]]) {
  const box=add(byId('metrics'),'div');
  add(box,'strong',n);add(box,'small',label)
}
for(const [col,f] of p.fields.entries()) {
  const card=add(byId('fields'),'article');
  add(card,'h3',f.name);
  add(card,'small',f.kind+' · '+f.distinct+' distinct · '+f.missing+' missing');
  if(f.kind==='number') {
    add(card,'p','Median '+fmt(f.median)+' · Mean '+fmt(f.mean));
    const lo=f.minimum, hi=f.maximum, count=hi===lo?1:Math.min(7,Math.ceil(Math.sqrt(rows.length-f.missing)));
    const bins=Array(count).fill(0);
    const bucket=r=>!r[col].trim()?-1:count===1?0:Math.min(count-1,Math.floor((Number(r[col])-lo)/(hi-lo)*count));
    for(const r of rows) if(bucket(r)>=0) bins[bucket(r)]++;
    const bars=add(card,'div',undefined,'hist');
    bins.forEach((n,i)=>{
      const btn=add(bars,'button',n);
      btn.disabled=!n;
      const lower=lo+(hi-lo)*i/count,upper=i===count-1?hi:lo+(hi-lo)*(i+1)/count;
      const label=f.name+' · '+n+' in ['+lower+', '+upper+(i===count-1?']':')');
      action(btn,label,r=>bucket(r)===i);
      add(btn,'i').style.height=74*n/Math.max(...bins)+'%'
    });
    const range=add(card,'div',undefined,'range');
    add(range,'span',fmt(lo));add(range,'span',fmt(hi));
    if(f.outliers) add(card,'p','Possible outliers · '+f.outliers,'warn')
  } else if(f.frequent) {
    const freq=add(card,'div',undefined,'freq');
    for(const [index,n] of f.frequent) {
      const value=rows[index][col].trim();
      const btn=add(freq,'button'), line=add(btn,'span');
      add(line,'span',value);add(line,'b',n);
      action(btn,f.name+' · '+value,r=>r[col].trim()===value);
      add(btn,'i').style.width=100*n/(p.row_count-f.missing)+'%'
    }
    if(f.distinct>5) add(card,'small','Five most frequent values');
    if(f.nonnumeric) add(card,'p','Non-numeric entries · '+f.nonnumeric,'warn')
  } else if(f.kind==='date') add(card,'p',f.first+' to '+f.last);
  else add(card,'p',f.kind==='empty'?'No recorded values':'Preserved as text')
}
byId('relationships').hidden=!pairs.length;
for(const pair of pairs){
  const cell=add(byId('pairs'),'div');
  add(cell,'b','ρ '+fmt(pair.rho));
  add(cell,'span',pair.left+' × '+pair.right);
  add(cell,'small',pair.n+' paired records')
}
const headers=[];
add(byId('head'),'th','#','id');
for(const [i,f] of p.fields.entries()) {
  if(f.kind==='number') {
    add(byId('measure'),'option',f.name).value=String(i);
    byId('slice').hidden=false
  }
  const th=add(byId('head'),'th'), btn=add(th,'button');
  headers.push(btn);
  btn.onclick=()=>{direction=sort===i?-direction:1;sort=i;showRows()}
}
add(byId('head'),'th','Review');
function summarize(ids) {
  if(!p.numeric_columns) return;
  const col=Number(byId('measure').value), box=byId('stats');
  const values=ids.map(i=>rows[i][col].trim()).filter(Boolean).map(Number).sort((a,b)=>a-b);
  box.replaceChildren();
  const n=values.length;
  if(!n){box.textContent='No measured values in these records.';return}
  const median=(values[Math.floor((n-1)/2)]+values[Math.floor(n/2)])/2;
  for(const [label,value] of [['Measured',n],['Missing',ids.length-n],['Minimum',values[0]],['Median',median],['Maximum',values[n-1]]]) {
    const item=add(box,'div',label);
    add(item,'small',fmt(value))
  }
}
function showRows(){
  headers.forEach((btn,i)=>{
    btn.textContent=p.fields[i].name+(sort===i?(direction===1?' ↑':' ↓'):' ↕');
    btn.parentNode.setAttribute('aria-sort',sort===i?(direction===1?'ascending':'descending'):'none')
  });
  const q=byId('query').value.trim().toLowerCase(), type=byId('review').value;
  const ids=rows.map((r,i)=>i).filter(i=>(!bar||bar.predicate(rows[i])) &&
    (!type||(type==='any'?Object.keys(issues[i]).length:issues[i][type])) &&
    (!q||rows[i].some(x=>x.toLowerCase().includes(q))));
  if(sort>=0) ids.sort((a,b)=>{
    const x=rows[a][sort].trim(), y=rows[b][sort].trim();
    if(!x||!y) return Number(!x)-Number(!y);
    return direction*(p.fields[sort].kind==='number'?Number(x)-Number(y):x.localeCompare(y))
  });
  byId('selection').textContent=bar?bar.description:'';
  byId('result').textContent=ids.length+' of '+rows.length+' records · '+p.repeated_rows+' repeats in the full file';
  summarize(ids);
  const tbody=byId('body');tbody.replaceChildren();
  for(const i of ids) {
    const row=add(tbody,'tr'), flags=issues[i], notes=[];
    add(row,'th',i+1,'id');
    if(flags.duplicate_of) notes.push('Repeat of #'+flags.duplicate_of);
    rows[i].forEach((value,j)=>{
      const key=['missing','mixed','outlier'].find(k=>flags[k]?.includes(j+1));
      if(key) notes.push(p.fields[j].name+' · '+key);
      add(row,'td',key==='missing'?'—':value,key?'warn':'')
    });
    add(row,'td',notes.join('\n'),'note')
  }
}
byId('query').oninput=byId('measure').onchange=byId('review').onchange=showRows;
byId('controls').onsubmit=e=>e.preventDefault();
byId('controls').onreset=e=>{
  e.preventDefault();byId('query').value='';byId('review').value='';
  if(bar) bar.btn.setAttribute('aria-pressed','false');
  bar=null;sort=-1;direction=1;showRows()
};
showRows();
"""
