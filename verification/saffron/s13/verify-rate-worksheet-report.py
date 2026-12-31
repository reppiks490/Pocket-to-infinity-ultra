"""Fixed synthetic worksheet-to-document workflow with explicit source lineage."""
from pathlib import Path
import csv,hashlib,html,io,json,subprocess,sys
here=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
pins={"outline.py":"c3e79c24d642956f7d3ad611b6d1ac25e53b7e18485433782bce4de0bc22a106",
 "worksheet.csv":"da45c49c3b29ffbd23e846a7312c5b65e5cd294f8ef53f125002599748075b3e",
 "logical_pages_html.py":"5bf12f3c0ff6eca02aad3f09e11aa35593d34463a37b3ea93095c97994d491f6"}
for f,h in pins.items():assert sha((here/f).read_bytes())==h
from logical_pages_html import render
raw=(here/"worksheet.csv").read_bytes()
rows=list(csv.DictReader(io.StringIO(raw.decode(),newline="")))
assert len(rows)==10
lookup={x["parameter"]:x["exact_fraction"] for x in rows}
assert lookup["total"]=="29/6" and lookup["mean_rate"]=="29/30"
md=["# Exact rate worksheet report","Source: synthetic S12 worksheet, SHA-256 "+sha(raw),
    "## Results","Total net quantity: 29/6 m.","Duration: 5 s.","Mean rate: 29/30 m/s.",
    "## Calculation rows"]
for row in rows:md.append(f'{row["parameter"]}: {row["exact_fraction"]} {row["unit"]} ({row["definition"]})')
md+=["## Limitations","Fixed synthetic case. Formula definitions are text; no external worksheet execution.",
     "The round-first counterexample is intentionally wrong, not a recommended value."]
body=("\n".join(md)+"\n").encode()
outline=json.loads(subprocess.check_output([sys.executable,str(here/"outline.py")],input=body))
assert outline["findings"]==[] and [h["title"] for h in outline["headings"]]==["Exact rate worksheet report","Results","Calculation rows","Limitations"]
markers=[{"heading":h["title"],"page":1,"line":h["line"]} for h in outline["headings"]]
lines=list(md)
for h in outline["headings"]:lines[h["line"]-1]=h["title"]
receipt={"pages":[lines],"heading_locations":markers,"text":"\n".join(lines),"scope":"prewrapped logical lines; not physical print measurement"}
out=render({"title":"Exact rate worksheet report","receipt":receipt})
assert out["html_sha256"]==sha(out["html"].encode())
for row in rows:
    exact=f'{row["parameter"]}: {row["exact_fraction"]} {row["unit"]} ({row["definition"]})'
    assert exact in lines and html.escape(exact) in out["html"]
(here/"report.md").write_bytes(body)
(here/"report.html").write_bytes(out["html"].encode())
print(json.dumps({"grade":"actual isolated fixed Markdown outline and v10 direct static HTML render; no viewport",
 "source_hashes":pins,"rows_preserved":len(rows),"headings":markers,
 "markdown_sha256":sha(body),"html_sha256":out["html_sha256"],"line_count":out["line_count"],
 "actual_provenance_label_matches":sha(raw) in out["html"],"physical_render":"NOT_RUN"},indent=2,sort_keys=True))
