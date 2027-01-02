"""L19-B: accessible static comparative evidence dashboard, no inference."""
from pathlib import Path
from html import escape
import hashlib,json,sys
PINS={
 "portable_lattice/l03/grid_coverage.py":"eaabd97615949c59808ada2d2c5e8a46a05a9d7432e96376df65b6c9d4696868",
 "portable_lattice/l03/multi/multi_coverage.py":"c180188565a044cec1936d03f91def85a7de630bbf5e877599a57b7535ea4535",
 "portable_lattice/l09/interval_ledger.py":"8df39a633a64d242854058cd0f004b2c0f708e3bd6f6c40b4a55ea3da1b98309",
 "portable_lattice/l09/capacity/capacity_audit.py":"134fe399714d9d82e322d87cdec3501ad63b519e1291ddef4198493f954b7fc5",
}
ZIP_PINS={"L03-B":"23f798d9d4c75348374682d6f3a038dde12ffbe8c0d32bdd5ac64bace92a5caa",
          "L09-B":"a8d575da1f8449d69ce5058d356ef1dc17929af3cfb8f996abb89d5985468763"}
_root=Path(__file__).resolve().parents[3]
for _n,_digest in PINS.items():
    if hashlib.sha256((_root/_n).read_bytes()).hexdigest()!=_digest:raise ValueError("reviewed_dependency_mismatch")
from portable_lattice.l03.multi import multi_coverage
from portable_lattice.l09.capacity import capacity_audit
MAX_INPUT_BYTES=2*1024*1024
MAX_OUTPUT_BYTES=32*1024*1024
NOTICE="No source completeness, independence, actual capacity or substitute timing is inferred. Observation counts and declared duration/capacity units are separate and never combined."
CSS="body{font:1rem/1.55 system-ui,sans-serif;background:#fff;color:#102235;margin:0}main{max-width:76rem;padding:clamp(1rem,3vw,2.5rem);margin:auto}section{border:2px solid #294963;padding:1rem;margin:1.5rem 0;border-radius:.5rem;background:#f5f9fc}h1,h2,h3{line-height:1.2}svg{width:100%;height:auto;max-width:46rem;display:block;background:#fff;border:1px solid #294963}table{border-collapse:collapse;width:100%;background:#fff}caption{text-align:left;font-weight:700;padding:.6rem 0}th,td{text-align:left;border:1px solid #405b70;padding:.5rem;vertical-align:top;overflow-wrap:anywhere}thead th{background:#193e58;color:white}.table-scroll{overflow-x:auto}p{max-width:75ch}.scope{font-weight:700}"
def _canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def _sha(b):return hashlib.sha256(b).hexdigest()
def _keys(v,k):
    if type(v) is not dict or set(v)!=k:raise ValueError("invalid_schema")
def _label(v):
    if type(v) is not str or not v.strip() or len(v)>128:raise ValueError("invalid_label")
    try:
        if len(v.encode("utf-8","strict"))>128 or any(ord(c)<32 or 127<=ord(c)<=159 for c in v):raise ValueError("invalid_label")
    except UnicodeEncodeError:raise ValueError("invalid_label") from None
    return v
def _display(v):
    # Caller labels always quoted so escaped control characters remain legible.
    return json.dumps(v,ensure_ascii=True) if type(v) is str else str(v)
def _cell(v):return escape(str(v),quote=True)
def _table(title,headers,rows):
    out='<div class="table-scroll"><table><caption>'+_cell(title)+'</caption><thead><tr>'
    out+=''.join('<th scope="col">'+_cell(h)+'</th>' for h in headers)+'</tr></thead><tbody>'
    if not rows:out+='<tr><th scope="row">None</th>'+('<td>—</td>'*(len(headers)-1))+'</tr>'
    for row in rows:
        out+='<tr><th scope="row">'+_cell(row[0])+'</th>'+''.join('<td>'+_cell(v)+'</td>' for v in row[1:])+'</tr>'
    return out+'</tbody></table></div>'
def _text_table(title,headers,rows):
    return title+"\n"+" | ".join(headers)+"\n"+("\n".join(" | ".join(map(str,row)) for row in rows) if rows else "None")+"\n"
def _chart(id,title,rows,denom):
    out=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 670 {44*len(rows)+24}" role="img" aria-labelledby="{id}-title {id}-desc">'
    out+=f'<title id="{id}-title">{_cell(title)}</title><desc id="{id}-desc">Each row is labeled with its exact numerator and denominator; zero denominator means no bar.</desc>'
    for i,(label,n) in enumerate(rows):
        y=14+i*44
        width=0 if denom==0 else n*295//denom
        out+=f'<text x="8" y="{y+17}" font-size="16" fill="#102235">{_cell(label)}</text>'
        out+=f'<rect x="180" y="{y+1}" width="295" height="21" fill="#dbe7ee" stroke="#294963"/>'
        if width:out+=f'<rect x="180" y="{y+1}" width="{width}" height="21" fill="#164d6c"/>'
        out+=f'<text x="487" y="{y+17}" font-size="15" fill="#102235">{n} / {denom}</text>'
    return out+"</svg>"
def render(spec:dict)->dict:
    _keys(spec,{"title","duration_unit","capacity_unit","grid","capacity"})
    title,du,cu=(_label(spec[k]) for k in ("title","duration_unit","capacity_unit"))
    _keys(spec["capacity"],{"window","intervals","capacity"})
    g=multi_coverage.audit(spec["grid"]);c=capacity_audit.audit(**spec["capacity"])
    if len(_canon(spec))>MAX_INPUT_BYTES:raise ValueError("input_too_large")
    report={"schema":"pocket-lattice-l19-comparative-v1","title":title,"duration_unit":du,"capacity_unit":cu,
            "notice":NOTICE,"component_sha256":dict(PINS),"zip_sha256":dict(ZIP_PINS),
            "grid":g,"capacity":c,"request_sha256":_sha(_canon(spec))}
    gridrows=[("Expected",g["counts"]["expected"]),("Union",g["counts"]["union"]),("Common",g["counts"]["common"]),("Uncovered",g["counts"]["uncovered"])]
    durrows=[(label,c["durations"][k]) for label,k in (("Over","over"),("At","at"),("Under","under"))]
    ex={x["source_id"]:x["count"] for x in g["source_exclusive"]}
    srcrows=[(_display(x["source_id"]),x["receipt"]["observed_buckets"],x["receipt"]["missing_buckets"],
              ex[x["source_id"]],x["receipt"]["duplicate_on_grid_observations"],x["receipt"]["off_grid_observations"],
              x["receipt"]["out_of_window_observations"]) for x in g["sources"]]
    gtables=[
      ("Exact UTC observation counts",("Measure","Grid points"),gridrows),
      ("Per-source counts (duplicates and off-grid/outside are observations)",("Source","Observed","Missing","Exclusive","Duplicates","Off-grid","Outside"),srcrows),
      ("Pairwise intersection",("Left source","Right source","Grid points"),[(_display(x["left"]),_display(x["right"]),x["intersection"]) for x in g["pairwise"]]),
      ("Source multiplicity",("Distinct source count","Grid points"),[(x["sources"],x["buckets"]) for x in g["multiplicity_histogram"]]),
      ("All-source observation gaps",("Start UTC","End UTC","Missing grid points"),[(x["start"],x["end"],x["buckets"]) for x in g["all_source_gaps"]])]
    ctables=[
      ("Declared load duration",("State","Duration ("+du+")"),durrows+[("Window",c["durations"]["window"]),("Idle",c["durations"]["idle"]),("Empty",c["durations"]["empty"]),("Zero weight only",c["durations"]["zero_weight_only"])]),
      ("Declared demand and capacity unit-time",("Measure",cu+" × "+du),[(k.replace("_"," ").capitalize(),v) for k,v in sorted(c["unit_time"].items())]),
      ("Declared capacity and peak",("Measure",cu),[("Declared capacity",c["capacity"]),("Peak supplied load",c["peak_load"])])]
    gnote="No expected grid points; union/common fractions undefined." if not g["counts"]["expected"] else "Exact grid fractions use the stated expected point count."
    cnote="No duration; load duration fractions undefined." if not c["durations"]["window"] else "Duration bars use only the caller-declared integer window duration."
    gmeta=f"UTC grid points | [{g['grid']['start']}, {g['grid']['end']}) | step {g['grid']['step_seconds']} seconds"
    cmeta=f"Caller-declared window [{c['window'][0]}, {c['window'][1]}) | duration unit: {du}; capacity unit: {cu}"
    h='<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>'+_cell(title)+'</title><style>'+CSS+'</style></head><body><main><h1>'+_cell(title)+'</h1><p class="scope">'+_cell(NOTICE)+'</p>'
    h+='<section aria-labelledby="grid-heading"><h2 id="grid-heading">UTC grid observations</h2><p>'+_cell(gmeta)+'</p><p>'+_cell(gnote)+'</p>'+_chart("grid-chart","UTC grid point counts",gridrows,g["counts"]["expected"])+''.join(_table(*t) for t in gtables)+'</section>'
    h+='<section aria-labelledby="capacity-heading"><h2 id="capacity-heading">Declared duration and capacity</h2><p>'+_cell(cmeta)+'</p><p>'+_cell(cnote)+'</p>'+_chart("capacity-chart","Declared load duration",durrows,c["durations"]["window"])+''.join(_table(*t) for t in ctables)+'</section></main></body></html>\n'
    text=title+"\n"+NOTICE+"\n\nUTC grid observations\n"+gmeta+"\n"+gnote+"\n"+''.join(f"{k}: {v} / {g['counts']['expected']}\n" for k,v in gridrows)+"\n"+'\n'.join(_text_table(*t) for t in gtables)+"\nDeclared duration and capacity\n"+cmeta+"\n"+cnote+"\n"+''.join(f"{k}: {v} / {c['durations']['window']}\n" for k,v in durrows)+"\n"+'\n'.join(_text_table(*t) for t in ctables)
    hashes={"report_sha256":_sha(_canon(report)),"html_sha256":_sha(h.encode("utf-8")),"text_sha256":_sha(text.encode("utf-8")),"source_sha256":_sha(Path(__file__).read_bytes())}
    result={"report":report,"html":h,"text":text,"hashes":hashes}
    if len(_canon(result))>MAX_OUTPUT_BYTES:raise ValueError("output_too_large")
    return result
def _unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("duplicate_json_key")
        d[k]=v
    return d
def _int(s):
    if len(s)>11:raise ValueError("integer_too_large")
    return int(s)
def _other(_):raise ValueError("unexpected_numeric")
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT_BYTES+1)
        if len(raw)>MAX_INPUT_BYTES:raise ValueError("input_too_large")
        r=render(json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_unique,parse_int=_int,parse_float=_other,parse_constant=_other))
    except (ValueError,RecursionError,UnicodeError,TypeError,OverflowError):
        r={"error":"invalid_comparative_request"};status=2
    else:status=0
    sys.stdout.buffer.write(_canon(r)+b"\n");return status
if __name__=="__main__":raise SystemExit(main())

