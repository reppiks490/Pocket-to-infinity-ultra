"""One-currency cashbook. All authoritative amounts are signed integer cents.

Reference numbers identify the input record, starting at one after the CSV
header. No automatic deduplication, currency conversion or bank connection.
"""
import base64
import csv
from collections import defaultdict, deque
from datetime import date
from hashlib import sha256
from html import escape
import io
import re

from lab_core import MAX_INPUT, artifact, canonical, require, tool


_SOURCE = (
    "date,description,amount,category\n"
    "2026-01-02,Studio,1200.00,Income\n"
    "2026-01-05,Northstar,-12.50,Services\n"
    "2026-01-14,Green Market,-45.70,Groceries\n"
    "2026-02-02,Studio,1200.00,Income\n"
    "2026-02-05,Northstar,-12.50,Services\n"
    "2026-02-12,Lakeside,-28.30,Travel\n"
    "2026-02-12,Lakeside,-28.30,Travel\n"
    "2026-02-14,Lakeside,+28.30,Travel\n"
    "2026-03-02,Studio,1250.00,Income\n"
    "2026-03-05,Northstar,-12.50,Services\n"
)
_CENTS = 10**9
_FIELDS = {"date", "description", "category", "cents"}


def _label(s, limit):
    require(type(s) is str and s.strip() == s and 0 < len(s) <= limit
            and not re.search(r"[\x00-\x1f\x7f-\x9f\ud800-\udfff\ufffe\uffff]", s),
            "Use short printable labels without surrounding spaces")
    return s


def _checked(entries):
    require(type(entries) is list and 1 <= len(entries) <= 240, "Choose 1–240 transactions")
    for e in entries:
        require(type(e) is dict and e.keys() == _FIELDS, "Use entries from cashbook.read")
        _label(e["description"], 160)
        _label(e["category"], 64)
        require(type(e["cents"]) is int and abs(e["cents"]) <= _CENTS,
                "Amounts must be integer cents up to 1,000,000,000 in magnitude")
        try:
            s = e["date"]
            require(type(s) is str and len(s) == 10 and date.fromisoformat(s).isoformat() == s)
        except ValueError:
            require(False, "Use dates such as 2026-03-01")
    require(len(canonical(entries)) <= MAX_INPUT-256, "Use a smaller ledger to fit downstream inputs")
    return entries


def _parse_cents(value):
    m = re.fullmatch(r"([+-]?)([0-9]{1,8})(?:\.([0-9]{1,2}))?", value)
    require(m, "Use signed amounts with a decimal point and up to two decimal places, without currency symbols")
    return (-1 if m[1] == "-" else 1) * (int(m[2])*100 + int((m[3] or "").ljust(2, "0")))


def _chronological(entries):
    return sorted(enumerate(_checked(entries), 1), key=lambda pair: pair[1]["date"])


def _key(e):
    return " ".join(e["description"].casefold().split())


def _flows(rows):
    income = sum(max(0, r["cents"]) for r in rows)
    spent = sum(max(0, -r["cents"]) for r in rows)
    return dict(count=len(rows), inflow_cents=income, outflow_cents=spent, net_cents=income-spent)


@tool("cashbook.read",
      "Parse single-currency transaction CSV with date (YYYY-MM-DD), description, signed amount and optional "
      "category into integer cents. Positive amounts are inflows. Up to 240 rows and 32 KiB expanded.",
      {"text": _SOURCE}, {"count": 10, "inflow_cents": 367830, "outflow_cents": 13980, "net_cents": 353850})
def read(text: str):
    require(type(text) is str and len(text.encode()) <= MAX_INPUT, "Choose a small UTF-8 CSV")
    entries = []
    try:
        rows = csv.reader(io.StringIO(text.removeprefix("\ufeff"), newline=""), strict=True)
        header = [h.strip().lower() for h in next(rows, [])]
        require(len(header) == len(set(header)) and
                {"date","description","amount"} <= set(header) <= {"date","description","amount","category"},
                "Use date, description, amount and optional category headers")
        for row in rows:
            if not row:
                continue
            require(len(row) == len(header) and len(entries) < 240, "Check record widths and the 240-row limit")
            r = dict(zip(header, (v.strip() for v in row)))
            entries.append(dict(date=r["date"], description=r["description"], category=r.get("category") or "Other",
                                cents=_parse_cents(r["amount"])))
    except csv.Error:
        require(False, "Check the CSV quoting")
    return dict(entries=_checked(entries), **_flows(entries))


_EXAMPLE = {"entries": read(_SOURCE)["entries"]}


@tool("cashbook.monthly", "Summarize cash inflows, outflows and net changes for each observed month in cents.",
      _EXAMPLE, {"month_count": 3, "net_cents": 353850, "outflow_cents": 13980})
def monthly(entries: list[dict]):
    groups = defaultdict(list)
    for e in _checked(entries):
        groups[e["date"][:7]].append(e)
    months = [dict(month=k, **_flows(groups[k])) for k in sorted(groups)]
    return dict(months=months, month_count=len(months), **_flows(entries))


@tool("cashbook.categories",
      "Break down gross spending by category with inflows shown separately and expense shares in basis points.",
      _EXAMPLE, {"category_count": 4, "largest_expense_category": "Travel"})
def categories(entries: list[dict]):
    groups = defaultdict(list)
    for e in _checked(entries):
        groups[e["category"]].append(e)
    amounts = [dict(category=k, **_flows(v)) for k,v in groups.items()]
    amounts.sort(key=lambda r: (-r["outflow_cents"], r["category"]))
    total = sum(r["outflow_cents"] for r in amounts)
    for r in amounts:
        r["share_bps"] = (10000*r["outflow_cents"] + total//2)//total if total else 0
    return dict(categories=amounts, category_count=len(groups), outflow_cents=total,
                largest_expense_category=amounts[0]["category"] if total else None)


@tool("cashbook.balances", "Rebuild balances after each transaction in date order, reporting lows and negative balances. "
      "Same-day entries retain input order. Opening balance defaults to zero cents.",
      {**_EXAMPLE, "opening_cents": 5000}, {"closing_cents": 358850, "minimum_cents": 5000, "negative_count": 0})
def balances(entries: list[dict], opening_cents: int = 0):
    require(type(opening_cents) is int and abs(opening_cents) <= 10**11)
    running = low = opening_cents
    trail, negatives = [], []
    for i,e in _chronological(entries):
        running += e["cents"]
        low = min(low, running)
        trail.append(dict(record=i, date=e["date"], balance_cents=running))
        if running < 0:
            negatives.append(i)
    return dict(opening_cents=opening_cents, closing_cents=running, minimum_cents=low,
                negative_count=len(negatives), negative_records=negatives, trail=trail)


@tool("cashbook.duplicates", "Flag possible duplicate transactions by date, signed amount and case- and "
      "space-normalized description. No records are discarded.",
      _EXAMPLE, {"groups": [[6, 7]], "extra_count": 1, "extra_net_cents": -2830})
def duplicates(entries: list[dict]):
    seen = defaultdict(list)
    for i,e in enumerate(_checked(entries), 1):
        seen[e["date"], _key(e), e["cents"]].append(i)
    groups = [v for v in seen.values() if len(v) > 1]
    extras = [i for group in groups for i in group[1:]]
    return dict(groups=groups, extra_count=len(extras), extra_net_cents=sum(entries[i-1]["cents"] for i in extras))


@tool("cashbook.merchants", "Rank merchants by gross charges, normalizing description case and whitespace. "
      "Include average charge, most recent payment and share of spending covered by the selection.",
      _EXAMPLE, {"merchant_count": 3, "covered_cents": 13980})
def merchants(entries: list[dict], limit: int = 10):
    require(type(limit) is int and 1 <= limit <= 240)
    groups = defaultdict(list)
    for e in _checked(entries):
        if e["cents"] < 0:
            groups[_key(e)].append(e)
    rows = []
    for charges in groups.values():
        n = len(charges)
        total = -sum(e["cents"] for e in charges)
        rows.append(dict(merchant=charges[0]["description"], count=n, outflow_cents=total,
                         average_cents=(total+n//2)//n, last=max(e["date"] for e in charges)))
    rows.sort(key=lambda r: (-r["outflow_cents"], r["merchant"]))
    return dict(merchants=rows[:limit], merchant_count=len(rows), covered_cents=sum(r["outflow_cents"] for r in rows[:limit]),
                total_cents=sum(r["outflow_cents"] for r in rows))


@tool("cashbook.budget", "Compare gross expenses over the whole input against category caps in cents. "
      "Separate uncapped spending and treat inflows separately from expenses.",
      {**_EXAMPLE,"limits_cents":{"Travel":5000,"Groceries":6000}}, {"over_count": 1, "over_cents": 660, "uncapped_cents": 3750})
def budget(entries: list[dict], limits_cents: dict):
    require(type(limits_cents) is dict and 1 <= len(limits_cents) <= 240)
    actual = {r["category"]:r["outflow_cents"] for r in categories(entries)["categories"]}
    rows = []
    for name in sorted(limits_cents):
        _label(name, 64)
        cap = limits_cents[name]
        require(type(cap) is int and 0 <= cap <= 10**11, "Use a nonnegative limit in cents")
        spent = actual.pop(name, 0)
        rows.append(dict(category=name, limit_cents=cap, spent_cents=spent, remaining_cents=cap-spent))
    excess = [-r["remaining_cents"] for r in rows if r["remaining_cents"] < 0]
    return dict(budgets=rows, over_count=len(excess), over_cents=sum(excess), uncapped_cents=sum(actual.values()))


@tool("cashbook.refunds", "Find possible refunds by matching a credit to the earliest unmatched prior charge of "
      "the same magnitude and normalized description within a day window. Each transaction is used at most once.",
      _EXAMPLE, {"matches": [{"charge": 6, "credit": 8, "days": 2, "cents": 2830}], "matched_cents": 2830})
def refunds(entries: list[dict], max_days: int = 60):
    require(type(max_days) is int and 0 <= max_days <= 366)
    buckets = defaultdict(deque)
    matches = []
    for i,e in _chronological(entries):
        d = date.fromisoformat(e["date"])
        cents = e["cents"]
        pool = buckets[_key(e), abs(cents)]
        while pool and (d-pool[0][0]).days > max_days:
            pool.popleft()
        if cents < 0:
            pool.append((d,i))
        elif cents > 0 and pool:
            then,j = pool.popleft()
            matches.append(dict(charge=j, credit=i, days=(d-then).days, cents=cents))
    return dict(matches=matches, matched_cents=sum(r["cents"] for r in matches))


def _cadence(a,b):
    delta = (b-a).days
    if abs(delta-7) <= 1:
        return "weekly"
    if abs(delta-14) <= 1:
        return "fortnightly"
    if 12*(b.year-a.year)+b.month-a.month == 1 and abs(a.day-b.day) <= 3:
        return "monthly"
    return None


@tool("cashbook.recurring", "Detect possible repeated debits with the same normalized merchant and amount on at least "
      "three successive charge dates. Weekly or fortnightly gaps allow one day drift, consecutive months allow "
      "three days of day-of-month drift. Multiple same-day charges count once.",
      _EXAMPLE, {"series_count": 1, "observed_cents": 3750})
def recurring(entries: list[dict]):
    groups = defaultdict(dict)
    for i,e in _chronological(entries):
        if e["cents"] < 0:
            groups[_key(e), -e["cents"]].setdefault(date.fromisoformat(e["date"]), i)
    series = []
    for (_,amount), dates in groups.items():
        days = list(dates)
        first = 0
        while first+2 < len(days):
            rhythm = _cadence(days[first],days[first+1])
            end = first+1
            while rhythm and end+1 < len(days) and _cadence(days[end],days[end+1]) == rhythm:
                end += 1
            if end-first >= 2:
                records = [dates[d] for d in days[first:end+1]]
                series.append(dict(merchant=entries[records[0]-1]["description"], charge_cents=amount,
                                   cadence=rhythm, records=records))
                first = end+1
            else:
                first += 1
    return dict(series=series, series_count=len(series),
                observed_cents=sum(s["charge_cents"]*len(s["records"]) for s in series))


@tool("cashbook.table", "Prepare an Excel-ready ledger sorted by date, preserving input record numbers and "
      "showing signed amounts in cents alongside cumulative net changes.",
      _EXAMPLE, {"row_count": 10, "closing_cents": 353850})
def table(entries: list[dict]):
    ledger = balances(entries)
    rows = []
    for pos in ledger["trail"]:
        n = pos["record"]
        e = entries[n-1]
        rows.append([n,e["date"],e["description"],e["category"],e["cents"],pos["balance_cents"]])
    return dict(headers=["Record","Date","Description","Category","Amount (cents)","Cumulative net (cents)"],
                rows=rows, row_count=len(rows), closing_cents=ledger["closing_cents"])


def _money(cents):
    return ("−" if cents < 0 else "") + f"{abs(cents)//100:,}.{abs(cents)%100:02d}"


@tool("cashbook.report", "Make a private, self-contained HTML cashbook with linked spending charts, "
      "text search, month and transaction filters, and review flags. Includes all transaction data.",
      _EXAMPLE, {"file":{"name":"cashbook.html"}, "net_cents":353850, "count":10, "possible_duplicates":1})
def report(entries: list[dict], title: str = "Cash flow"):
    _label(title, 100)
    entries = _checked(entries)
    summary = _flows(entries)
    flags = [[] for _ in entries]
    dup = duplicates(entries)
    for group in dup["groups"]:
        for n in group:
            flags[n-1].append("Possible duplicate")
    for row in recurring(entries)["series"]:
        for n in row["records"]:
            flags[n-1].append(row["cadence"].capitalize()+" pattern")
    for pair in refunds(entries)["matches"]:
        for key,other in (("charge","credit"),("credit","charge")):
            flags[pair[key]-1].append("Possible refund pair #"+str(pair[other]))
    payload = [dict(e, record=i, flags=flags[i-1]) for i,e in _chronological(entries)]
    data = canonical(payload).decode().replace("<", r"\u003c")
    pin = base64.b64encode(sha256(_SCRIPT.encode()).digest()).decode()
    fallback = " · ".join([f"{len(entries)} transactions", "Net "+_money(summary["net_cents"]),
                           "In "+_money(summary["inflow_cents"]), "Out "+_money(summary["outflow_cents"])])
    html = (_PAGE.replace("HASH", pin).replace("FALLBACK", fallback).replace("TITLE", escape(title)) +
            data + "</script><script>" + _SCRIPT + "</script></body></html>")
    return artifact("cashbook.html", "text/html", html, **summary, possible_duplicates=dup["extra_count"])


_PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'sha256-HASH'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>TITLE · Pocket</title><style>
:root{color-scheme:dark;--ink:#f0f5ff;--low:#a9bdd8;--panel:#111f37;--rule:#2b405d;--up:#6ee9c3;--down:#ffad89}
*{box-sizing:border-box;min-width:0}
body{font:16px/1.45 system-ui,sans-serif;font-variant-numeric:tabular-nums;color:var(--ink);background:#091427;
margin:auto;max-width:1150px;padding:clamp(16px,4vw,50px);overflow-wrap:anywhere}
h1,h2,p{margin:0}h1{font-size:clamp(2rem,5vw,3.6rem);font-weight:620;letter-spacing:-.04em;line-height:1.1;margin:16px 0 8px}
h2{font-size:1.16rem;font-weight:610;margin-bottom:6px}header{border-top:2px solid var(--up);padding:17px 0}
header b{font-size:.76rem;letter-spacing:.18em;color:var(--up)}
small,label,p,output{color:var(--low);font-size:.88rem}small{display:block}
section,article{background:var(--panel);border:1px solid var(--rule);border-radius:16px;padding:18px}
#filters,#stats,#charts{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(min(100%,210px),1fr));margin:16px 0}
#charts{grid-template-columns:repeat(auto-fit,minmax(min(100%,370px),1fr))}
#filters{align-items:end;grid-template-columns:2fr 1fr 1.2fr auto}
select,input,button{border:1px solid var(--rule);border-radius:10px;font:inherit;font-size:1rem;min-height:44px;color:inherit;background:var(--panel);padding:9px;width:100%}
select,input{color:var(--ink);display:block;margin-top:5px}button{cursor:pointer}button:hover,button:focus-visible{outline:2px solid var(--up)}
#reset{color:var(--up);padding-inline:17px}#stats strong{display:block;font-size:clamp(1.45rem,3vw,2rem);letter-spacing:-.04em;font-weight:590}
#stats article:first-child{background:linear-gradient(120deg,#20345a,#222d46);border-color:#3e5989}
.bar{margin-top:12px;text-align:left;border:none;padding:4px 0;display:block}
.bar span,.row{display:flex;gap:14px;align-items:center;justify-content:space-between}
.bar span b,.row b,.row strong{font-weight:560}.bar i{display:block;height:7px;border-radius:8px;margin-top:5px}
.bar[aria-pressed=true]{box-shadow:0 0 0 2px var(--up);padding-inline:8px}
.in{color:var(--up)}.out{color:var(--down)}i.in,i.out{background:currentColor}
.row{border-top:1px solid var(--rule);margin-top:12px;padding-top:12px}
.row em{font-size:.78rem;color:#ffdf9d;font-style:normal;display:block}
.row strong{flex-shrink:0;max-width:50%;text-align:right}
footer{margin-top:18px}#selection{display:block;margin-bottom:10px}
@media(max-width:740px){#filters{grid-template-columns:1fr 1fr}#qbox{grid-column:1/-1}#reset{grid-column:1/-1}}
@media(max-width:420px){#filters{grid-template-columns:1fr}#stats article{padding:12px 16px}section{padding:14px}}
@media print{*{--ink:black;--low:#333;--up:#09543c;--down:#902b00;--rule:#aaa;color:var(--ink)!important}
body,section,article,button{background:white!important}#filters{display:none}.bar i{display:none}.row,.bar,article{break-inside:avoid}section{border:none;padding:0}body{padding:0}}
</style></head><body>
<header><b>POCKET &nbsp; / &nbsp; CASHBOOK</b><h1>TITLE</h1><p id="period">FALLBACK</p></header>
<div id="filters" role="search">
<label id="qbox">Description or category<input type="search" id="query" autocomplete="off" placeholder="Search transactions"></label>
<label>Month<select id="month"><option value="">All months</option></select></label>
<label>Show<select id="review"><option value="">All transactions</option><option value="out">Outflows</option>
<option value="in">Inflows</option><option value="duplicate">Possible duplicates</option><option value="refund">Refund pairs</option>
<option value="pattern">Repeating charges</option></select></label>
<button id="reset">Reset</button></div>
<output id="selection" aria-live="polite"></output>
<div id="stats"></div><div id="charts">
<section><h2>Monthly cash flow</h2><p><span class="in">Inflows</span> and <span class="out">outflows</span> share one scale. Tap a month to focus.</p><div id="months"></div></section>
<section><h2>Spending by category</h2><p>Gross outflows only. Tap a category to filter or clear it.</p><div id="categories"></div></section>
</div>
<section><h2>Transaction ledger</h2><p>Numbers refer to the original records. Flags use the full ledger.</p><div id="ledger"></div></section>
<footer><p>Amounts assume one currency, with two decimal places. Repeats, possible duplicate charges and refund matches are estimates. No entries have been removed. This file contains all original transaction fields, including rows hidden by the filters.</p></footer>
<script type="application/json" id="records">"""


_SCRIPT = """'use strict';
const node=id=>document.getElementById(id),rows=JSON.parse(node('records').textContent);
const month=node('month'),query=node('query'),review=node('review');
const period=r=>r.date.slice(0,7),money=v=>(v<0?'−':'')+Math.floor(Math.abs(v)/100).toLocaleString('en-US')+'.'+String(Math.abs(v)%100).padStart(2,'0');
const add=(host,tag,value='',style='')=>{const el=document.createElement(tag);el.textContent=value;el.className=style;host.append(el);return el};
const months=[...new Set(rows.map(period))];
months.forEach(m=>month.add(new Option(m,m)));
node('period').textContent=rows[0].date+' through '+rows.at(-1).date+' · '+rows.length+' transactions';
let category='';
function bar(host,label,value,active,fn){
 const btn=add(host,'button','','bar'),line=add(btn,'span');
 btn.setAttribute('aria-pressed',String(active));btn.onclick=fn;
 add(line,'b',label);add(line,'small',value);return btn
}
function strip(btn,v,max,cls){add(btn,'i','',cls).style.width=(max?v*100/max:0)+'%'}
function draw(){
 const q=query.value.trim().toLowerCase(),kind=review.value;
 const match=rows.filter(r=>(r.description+' '+r.category).toLowerCase().includes(q)&&
   (!kind||(kind==='out'?r.cents<0:kind==='in'?r.cents>0:r.flags.some(f=>f.toLowerCase().includes(kind)))));
 const selected=match.filter(r=>!month.value||period(r)===month.value);
 const data=selected.filter(r=>!category||r.category===category);
 for(const id of ['stats','months','categories','ledger'])node(id).replaceChildren();
 const totals=rs=>rs.reduce(([a,b],r)=>[a+Math.max(0,r.cents),b+Math.max(0,-r.cents)],[0,0]);
 const [credit,debit]=totals(data);
 node('selection').textContent=[data.length+' of '+rows.length+' records',month.value,category,kind?review.selectedOptions[0].text:'',q?'Search “'+q+'”':''].filter(Boolean).join(' · ');
 for(const [title,n,cls] of [['Net change',credit-debit,''],['Inflows',credit,'in'],['Outflows',debit,'out']]){
   const card=add(node('stats'),'article');add(card,'small',title);add(card,'strong',money(n),cls)
 }
 const across=match.filter(r=>!category||r.category===category);
 const series=months.map(m=>[m,...totals(across.filter(r=>period(r)===m))]);
 const max=Math.max(1,...series.flatMap(m=>m.slice(1)));
 for(const [m,a,b] of series){
   const btn=bar(node('months'),m,'+'+money(a)+' / −'+money(b),month.value===m,()=>{month.value=month.value===m?'':m;draw()});
   strip(btn,a,max,'in');strip(btn,b,max,'out')
 }
 const groups=new Map();
 for(const r of selected)if(r.cents<0)groups.set(r.category,(groups.get(r.category)||0)-r.cents);
 if(category&&!groups.has(category))groups.set(category,0);
 if(!groups.size)add(node('categories'),'small','No expenses in this selection.');
 for(const [k,v] of [...groups].sort((a,b)=>b[1]-a[1])){
   const btn=bar(node('categories'),k,money(v),category===k,()=>{category=category===k?'':k;draw()});
   strip(btn,v,Math.max(...groups.values()),'out')
 }
 if(!data.length)add(node('ledger'),'p','No matching records. Reset the filters to see all entries.');
 for(const r of data){
   const line=add(node('ledger'),'div','','row'),desc=add(line,'div');
   add(desc,'b',r.description);add(desc,'small',r.date+' · '+r.category+' · #'+r.record);
   if(r.flags.length)add(desc,'em',r.flags.join(' · '));
   add(line,'strong',money(r.cents),r.cents<0?'out':r.cents>0?'in':'')
 }
}
month.onchange=review.onchange=query.oninput=draw;
node('reset').onclick=()=>{month.value=query.value=review.value=category='';draw()};
draw();"""
