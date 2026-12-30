"""Check recorded paired trials and render an offline drill-down report on stdout."""
import argparse
from collections import Counter
from decimal import Decimal
import hashlib
from html import escape
import json
from pathlib import Path
import re
import statistics
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/"tests"))
from cpu_tasks import examples,SEED
from orbit_cpu.assets import REPO,REVISION,require
from ultra.common import digest,parse

ARMS=("model","assisted","projection")
LABELS=("Text alone","Text with checked value","Checked value")
RUNS=("first-run","reviewed-12","reviewed-96","decimal")
NUMERIC=re.compile(r"[-+]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:[eE][+-]?\d+)?")


def verdict(item,expected):
    values=NUMERIC.findall(item["text"])
    if len(values)!=1:
        return "NO_SINGLE_NUMBER",None
    n=Decimal(values[0].replace(",",""))
    return ("CORRECT" if n==Decimal(expected) else "INCORRECT"),str(n)


def audit(ledger,cases,sha,limit):
    rows=ledger["cases"]
    require(ledger["fixture_sha256"]==sha and ledger["seed"]==SEED and ledger["host"]==REPO
            and ledger["model_revision"]==REVISION and ledger["max_tokens"]==limit)
    require(ledger["network_calls"]==ledger["paid_calls"]==0 and len(rows)==len(cases)==60)
    families={r["family"]:{arm:0 for arm in ARMS} for r in rows}
    transitions=Counter()
    for c,row in zip(cases,rows):
        require(c["id"]==row["id"] and c["family"]==row["family"] and c["expected"]==row["expected"])
        require(c["permitted_focus"]==row["expected_focus"] and digest(c["request"])==row["request_sha256"])
        tool=row["projection"]
        if "value" in tool:
            require(row["selected"]==row["expected_focus"] and row["plan_status"]=="PLANNED")
            require(tool["outcome"]==("CORRECT" if Decimal(tool["value"])==Decimal(c["expected"]) else "INCORRECT"))
            possible=[tool["value"],float(tool["value"])]
            if re.fullmatch(r"[+-]?[0-9]+",tool["value"]):
                possible.append(int(tool["value"]))
            require(tool["node_sha256"] in {digest(x) for x in possible})
            require(re.fullmatch(r"[0-9a-f]{64}",tool["result_sha256"]) and 1<=tool["steps"]<=16)
        else:
            require(tool["outcome"] in ("REFUSED","UNSELECTED") and row["assisted"]["outcome"]==tool["outcome"])
        for key in ("model","assisted"):
            item=row[key]
            if "text" not in item:
                require(key=="assisted" and "value" not in tool)
                continue
            require(0<=item["output_tokens"]<=limit and 0<item["input_tokens"]<=1024)
            require(item["finish"] in ("STOP","LENGTH") and not item["used_tools"])
            require(item["finish"]!="LENGTH" or item["output_tokens"]==limit)
            require((item["outcome"],item["parsed"])==verdict(item,c["expected"]))
            if ledger.get("output_grammar")=="decimal":
                require(re.fullmatch(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?",item["text"]))
        for key in ARMS:
            require(row[key]["ms"]>=0)
            families[row["family"]][key]+=int(row[key]["outcome"]=="CORRECT")
        direct,aided=[row[key]["outcome"]=="CORRECT" for key in ARMS[:2]]
        transitions["both_correct" if direct and aided else "both_failed" if not direct and not aided
                    else "improved" if aided else "regressed"]+=1
    require(families==ledger["by_family"] and all(transitions[k]==v for k,v in ledger["paired"].items())
            and sum(ledger["paired"].values())==len(cases))
    for k in ARMS:
        result=ledger["summary"][k]
        times=[r[k]["ms"] for r in rows]
        outcomes=Counter(r[k]["outcome"] for r in rows)
        n=len(rows)
        correct=outcomes["CORRECT"]
        completed=correct+outcomes["INCORRECT"]
        require(result["tasks"]==n and result["correct"]==correct and result["outcomes"]==dict(outcomes))
        require(result["completion_rate"]==completed/n and result["accuracy"]==correct/n and
            result["failure_rate"]==(n-correct)/n and result["numeric_answers"]==completed and
            result["unanswered_or_error"]==n-completed and result["provider_fees_usd"]==0)
        require(result["median_ms"]==statistics.median(times) and result["total_ms"]==round(sum(times),3))
        for col in ("input_tokens","output_tokens"):
            require(result[col]==sum(r[k].get(col,0) for r in rows))
    return ledger


def load():
    raw=(ROOT/"examples/orbit-cpu-benchmark.json").read_bytes()
    cases=parse(raw)
    require(cases==examples())
    sha=hashlib.sha256(raw).hexdigest()
    records=[]
    for run in RUNS:
        path=ROOT/"reports/receipts"/("t318-cpu-"+run+".json")
        r=audit(parse(path.read_bytes(),2_000_000),cases,sha,96 if run.endswith("-96") else 12)
        require((run=="decimal")==(r.get("output_grammar")=="decimal"))
        records.append(r)
    return cases,records


STYLE="""
*{box-sizing:border-box}
body{margin:0;background:#101625;color:#f1f3fc;font:16px/1.58 system-ui,sans-serif}
main{width:min(100% - 32px,1000px);margin:32px auto 80px;overflow-wrap:anywhere}h1,h2,h3{line-height:1.16;letter-spacing:-.025em}
h1{font-size:clamp(2rem,6vw,3.8rem);margin:12px 0}h2{font-size:1.45rem;margin:36px 0 14px}
h3{font-size:1.05rem;color:#b2caff}p{max-width:76ch}small,.muted{color:#b9c7dd}
.eyebrow{color:#70e0ca;letter-spacing:.12em;font-size:.8rem;font-weight:700}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(260px,100%),1fr));gap:12px}
article,details,.notice{border:1px solid #364664;border-radius:16px;background:#182238;padding:16px}
article h3{margin:0 0 6px}strong.score{font-size:2rem;display:block;line-height:1.3}
.bar{background:#364664;height:8px;border-radius:6px;margin:16px 0}
.bar i{display:block;height:100%;background:#75e2c5;border-radius:6px}
label{display:flex;flex-direction:column;min-width:0;gap:3px;font-size:.85rem;color:#bfcee6}
select,input{width:100%;min-height:46px;border:1px solid #4d6486;border-radius:10px;background:#141e33;color:inherit;padding:7px 9px;font-size:16px}
.controls{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(215px,100%),1fr));gap:10px}
details{margin:.65rem 0;padding:0;overflow-wrap:anywhere}summary{cursor:pointer;font-weight:600;padding:16px;min-height:54px}
details[open] summary{border-bottom:1px solid #364664}.body{padding:0 16px 12px}
pre{font:14px/1.5 ui-monospace,monospace;white-space:pre-wrap;overflow-wrap:anywhere;margin:.3em 0 .85em}
.warning{color:#ffd498}.success{color:#73e1c2}code{overflow-wrap:anywhere}summary:focus-visible,select:focus-visible,input:focus-visible{outline:3px solid #70e0ca}
@media (max-width:480px){main{margin:22px auto}h2{margin-top:24px}article{padding:14px}summary{font-size:.95rem}}
@media print{body,*{color:#000!important;background:white!important}details:not([open]),.controls{display:none}}
"""

JS="""
const $=id=>document.getElementById(id);
function update(){
  const round=$('trial').value,family=$('family').value,outcome=$('outcome').value,q=$('term').value.toLowerCase().trim();
  let n=0;
  for(const section of document.querySelectorAll('section[data-run]')){
    section.hidden=section.dataset.run!==round;
    for(const d of section.querySelectorAll('details')){
      d.hidden=Boolean((family&&d.dataset.family!==family)||(outcome&&!d.dataset.flags.split(' ').includes(outcome))||(q&&!d.textContent.toLowerCase().includes(q)));
      if(!section.hidden&&!d.hidden)n++;
    }
  }
  $('visible').textContent=n+' of 60 questions shown. Totals describe this entire run.';
}
document.querySelectorAll('input,select').forEach(c=>c.addEventListener('input',update));update();
"""


def report(cases,records):
    def safe(value):
        return escape(str(value),quote=True)
    def card(title,arm,result,rows):
        correct=result["correct"]
        n=result["tasks"]
        capped=sum(1 for r in rows if r[arm].get("finish")=="LENGTH")
        details=(str(capped)+" at token cap" if arm!="projection" else "No model generation")
        return f"""<article><h3>{safe(title)}</h3>
        <strong class="score">{correct} / {n}</strong>correct · {100*result['failure_rate']:.1f}% failed
        <div class="bar"><i style="width:{100*correct/n:.2f}%"></i></div>
        <div>{result['numeric_answers']} numeric answers</div>
        <div>{result['median_ms']:.1f} ms median</div>
        <small>{details}</small></article>"""
    def entry(c,r):
        parts=[]
        flags=[]
        for arm,label in zip(ARMS,LABELS):
            payload=r[arm]
            good=payload["outcome"]=="CORRECT"
            klass="success" if good else "warning"
            if good:
                flags.append(arm)
            if payload.get("finish")=="LENGTH":
                flags.append("capped")
            if arm=="projection":
                notes=f'{payload.get("steps",0)} steps'
                value=payload.get("value","No selected value")
            else:
                notes=f'{payload.get("output_tokens",0)} tokens · {payload.get("finish","skipped")}'
                value=payload.get("text","No generation")
            parts.append(f'<b>{safe(label)}</b> · <span class="{klass}">{safe(payload["outcome"].lower().replace("_"," "))}</span>'
                         f' · {safe(notes)} · {payload["ms"]:.1f} ms<pre>{safe(value)}</pre>')
        if "projection" in flags and "assisted" not in flags:
            flags.append("lost")
        if "projection" not in flags:
            flags.append("missed")
        if "assisted" in flags and "model" not in flags:
            flags.append("gained")
        if "model" in flags and "assisted" not in flags:
            flags.append("regressed")
        status=" · ".join("✓" if k in flags else "×" for k in ARMS)
        request=c["request"]
        return f"""<details data-family="{safe(c['family'])}" data-flags="{' '.join(flags)}">
        <summary>{safe(c['id'])} &nbsp; {status} &nbsp; <small>Expected {safe(c['expected'])}</small></summary>
        <div class="body"><p>{safe(request['task'])}</p>
        <p class="muted">Selected <code>{safe(r['selected'])}</code> · Path <code>{safe(json.dumps(request['path']))}</code></p>
        {''.join(parts)}<p>Inputs</p><pre>{safe(json.dumps(request['inputs'],ensure_ascii=False,indent=2))}</pre>
        <small>Result SHA-256 &nbsp;{safe(r['projection'].get('result_sha256','unavailable'))}</small></div></details>"""
    titles=["Initial selection · 12 tokens","Updated selection · 12 tokens","Updated selection · 96 tokens",
            "Decimal grammar · 12 tokens"]
    options="".join(f'<option value="{i}"'+(' selected' if i==3 else '')+'>'+t+'</option>' for i,t in enumerate(titles))
    families="".join(f'<option>{safe(t)}</option>' for t in sorted(set(c["family"] for c in cases)))
    sections=[]
    for i,record in enumerate(records):
        rows=record["cases"]
        cards="".join(card(name,k,record["summary"][k],rows) for k,name in zip(ARMS,LABELS))
        questions="".join(entry(c,r) for c,r in zip(cases,rows))
        pairs=record["paired"]
        sections.append(f"""<section data-run="{i}"><h2>{titles[i]}</h2><div class="cards">{cards}</div>
            <p>{pairs['improved']} gained and {pairs['regressed']} lost when the model saw the checked value.
            {pairs['both_correct']} were correct in both text runs. Provider fees were $0. Hardware and power were unpriced.</p>
            <p class="muted">Each row shows text alone, assisted text and the calculation in that order. Select a question to see all outputs.</p>
            {questions}</section>""")
    return f"""<!doctype html><html lang="en"><head><meta charset="UTF-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
    <title>Pocket · Paired CPU trials</title><style>{STYLE}</style></head><body><main>
    <div class="eyebrow">POCKET TO INFINITY · OFFLINE TRIALS</div>
    <h1>Can a small model keep the answer?</h1>
    <p>Compare three outputs for the same 60 synthetic questions. The first is the model's text alone.
    The second shows what the model wrote after seeing a checked value. The third comes directly from Pocket.</p>
    <p class="notice">SmolLM2 135M on CPU · Greedy decoding · Ten task families<br>
    The assisted client receives structured inputs and a field path. The model sees only the question, answer instruction and, in the assisted run, the checked number. Only one matching numeric occurrence counts. Longer explanations with multiple numbers fail this rule. The decimal trial gives both model runs the same output grammar, which permits just one signed decimal.</p>
    <h2>Inspect the evidence</h2>
    <div class="controls">
    <label>Run<select id="trial">{options}</select></label>
    <label>Family<select id="family"><option value="">Every family</option>{families}</select></label>
    <label>Filter<select id="outcome"><option value="">Every outcome</option>
    <option value="gained">Model gained a correct answer</option>
    <option value="regressed">Model lost a correct answer</option>
    <option value="lost">Checked, then misstated or omitted</option>
    <option value="capped">At least one token cap</option>
    <option value="missed">No correct calculation</option></select></label>
    <label>Search cases<input id="term" type="search" autocomplete="off" placeholder="Text, value or route"></label>
    </div><p class="muted" id="visible" role="status"></p>
    {''.join(sections)}
    <h2>Reproduce this page</h2><p>Run <code>python3 -IBS scripts/orbit_benchmark_report.py</code> in the source directory.
    It rechecks the fixture, scoring and totals against the recorded completions. See reports/ORBIT-CPU.md for the full rerun commands and limits.</p>
    <small>Fixture SHA-256 &nbsp;{safe(records[-1]['fixture_sha256'])}</small>
    </main><script>{JS}</script></body></html>"""


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    args=parser.parse_args()
    cases,records=load()
    if args.check:
        print(json.dumps({name:{k:r["summary"][k]["correct"] for k in ARMS} for name,r in zip(RUNS,records)},indent=2))
    else:
        print(report(cases,records))
