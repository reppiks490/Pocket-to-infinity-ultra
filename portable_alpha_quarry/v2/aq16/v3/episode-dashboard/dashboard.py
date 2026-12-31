"""Fixed static AQ04/AQ13 episode dashboard, exact pinned producer replay."""
import hashlib,json,sys,subprocess
from datetime import datetime
from decimal import Decimal,localcontext
from fractions import Fraction as F
from pathlib import Path
from html import escape
P=Path(__file__).resolve().parent
PINS={"pinned04/disagreement.py":"86f0c6b727dd5716ecf665634a7f3ac5d20ab6d6cd99b0e79df3d0d9ff044555","pinned04/duration_rollup.py":"66308ce994be005adc0ad15c64e7278d9ff2176902dea78cf800fe7d0dc4a1ac","pinned04/duration_weighted.py":"fac1ecdbbab9e39d10facb667ea1f1f9bbf57d433366e42c159677da6595e86c","pinned04/episodes.py":"88676215e51a38b4263f93bc57a5acd4aa28088d9e159376fa2aafc4b978b905","pinned04/paired.py":"41627aa9c1337febd1b09a9160092a83242cf24a44107322d1a130f55ff93907","pinned13/discharge_volume.py":"74214ee758bf518cf1b700dc30998a4596afde52842f2ba95115a10de48eaab4","pinned13/linear_disagreement.py":"5cc45f6bb8dac3fe465ffdb39c185543da423015a9addd0929da6f1d18469930","pinned13/linear_episodes.py":"4734df1d35e8d3c94f3bb595d944b078070156cc327608041a6322fddf6187e9","pinned13/watershed.py":"15eb3198da9b020e48fc3e2be3f820050091c3c2241f3fd75dd5a9841e994485"}
SPECS={"constant":("pinned04/episodes.py","aq04.constant-exceedance-episodes.v1","861741ddccbd0830d5f040dba42d5af466398967"),"linear":("pinned13/linear_episodes.py","aq13.linear-exceedance-episodes.v1","4e5221913cdd003496e4d831de23191faf92f2c8")}
MAX_INPUT=2000000
MAX_ITEMS=600
def need(ok,e="invalid_request"):
    if not ok:raise ValueError(e)
def unique(pairs):
    d={}
    for k,v in pairs:
        need(k not in d);d[k]=v
    return d
def bad(_):raise ValueError("nonfinite")
def parse(s,dec=False):
    return json.loads(s,object_pairs_hook=unique,parse_constant=bad,parse_float=Decimal if dec else float)
def canon(q):return json.dumps(q,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)
def sha(b):return hashlib.sha256(b).hexdigest()
def fstr(x):return str(F(x))
def elapsed(a,b):
    d=datetime.fromisoformat(b.replace("Z","+00:00"))-datetime.fromisoformat(a.replace("Z","+00:00"))
    return F(d.days*86400+d.seconds)+F(d.microseconds,1000000)
def merge(spans):
    out=[]
    for a,b in sorted(spans):
        need(a<b,"span_invalid")
        if out and a<=out[-1][1]:out[-1][1]=max(b,out[-1][1])
        else:out.append([a,b])
    return out
def uncovered(common,T):
    cursor=F(0);g=[]
    for a,b in common:
        need(0<=a<b<=T,"span_outside_window")
        if cursor<a:g.append([cursor,a])
        cursor=b
    if cursor<T:g.append([cursor,T])
    return g
def serialize(spans):return [[fstr(a),fstr(b)] for a,b in spans]
def duration(spans):return sum((b-a for a,b in spans),F(0))
def replay(kind,slot):
    need(type(slot) is dict and set(slot)=={"request_json","receipt_json"})
    raw,receipt=slot["request_json"],slot["receipt_json"]
    need(type(raw) is str and type(receipt) is str)
    folder="pinned04" if kind=="constant" else "pinned13"
    expected={Path(n).name for n in PINS if n.startswith(folder+"/")}
    need({x.name for x in (P/folder).iterdir()}==expected,"pinned_source_mismatch")
    for name,d in PINS.items():
        if name.startswith(folder+"/"):
            need((P/name).is_file() and not (P/name).is_symlink() and sha((P/name).read_bytes())==d,"pinned_source_mismatch")
    path,schema,commit=SPECS[kind]
    req=parse(raw,True);observed=parse(receipt)
    proc=subprocess.run([sys.executable,"-E","-s","-B",str(P/path)],input=raw.encode(),capture_output=True,timeout=25)
    need(proc.returncode==0,"producer_refused")
    result=parse(proc.stdout.decode())
    need(result["schema"]==schema and canon(result)==canon(observed),"receipt_replay_mismatch")
    need(all(v is True for v in result["checks"].values()),"producer_checks_failed")
    return req,result,{"commit":commit,"request_raw_sha256":sha(raw.encode()),"supplied_receipt_raw_sha256":sha(receipt.encode()),"canonical_receipt_sha256":sha(canon(result).encode()),"producer_stdout_sha256":sha(proc.stdout)}
def panel(kind,slot):
    if slot is None:return {"kind":kind,"status":"unavailable"}
    req,r,pin=replay(kind,slot)
    constant=kind=="constant";summary=r["summary"];suffix="" if constant else "_exact"
    if constant:
        w=req["paired_request"];start,end=w["start"],w["end"];T=elapsed(start,end);tol=F(r["tolerance_exact"]);minimum=F(r["minimum_duration_seconds"]);unit=r["unit"]
        sides=[sorted((elapsed(start,row["start"]),elapsed(start,row["end"]),F(row["value"])) for row in w[name]["intervals"]) for name in ("left","right")]
        common=[];equality=[];i=j=0
        while i<len(sides[0]) and j<len(sides[1]):
            a,b,v=sides[0][i];c,d,z=sides[1][j];x,y=max(a,c),min(b,d)
            if x<y:
                common.append((x,y))
                if abs(v-z)==tol:equality.append((x,y))
            if b<=d:i+=1
            if d<=b:j+=1
        episodes=[{"start":fstr(elapsed(start,e["start"])),"end":fstr(elapsed(start,e["end"])),"duration":fstr(e["duration_seconds"]),"qualifies":e["qualifies"],"start_included":True,"end_included":False} for e in r["episodes"]]
        rows=[{"start":fstr(elapsed(start,b["start"])),"end":fstr(elapsed(start,b["end"])),"common_seconds":fstr(b["common_seconds"]),"below_seconds":fstr(b["below_seconds"]),"equal_seconds":fstr(b["equal_seconds"]),"above_seconds":fstr(b["above_seconds"]),"qualified_clipped_seconds":fstr(b["qualifying_above_seconds"]),"nonqualifying_clipped_seconds":fstr(b["nonqualifying_above_seconds"]),"left_only_seconds":fstr(b["left_only_seconds"]),"right_only_seconds":fstr(b["right_only_seconds"]),"neither_seconds":fstr(b["neither_seconds"])} for b in r["bins"]]
        rollup=None if r["rollup"] is None else {"target_seconds":r["rollup"]["target_seconds"],"bins":[{"start":fstr(elapsed(start,b["start"])),"end":fstr(elapsed(start,b["end"])),"qualified_clipped_seconds":fstr(b["qualifying_above_seconds"]),"equal_seconds":fstr(b["equal_seconds"]),"above_seconds":fstr(b["above_seconds"])} for b in r["rollup"]["bins"]]}
        crossings=[]
    else:
        start,end=r["window"]["start"],r["window"]["end"];T=elapsed(start,end);tol=F(r["tolerance_m3_s_exact"]);minimum=F(r["minimum_duration_seconds_exact"]);unit=r["rate_unit"]
        common=[];equality=[];crossings=set();rows=[];rollup=None
        for s in r["segments"]:
            a,b=F(s["start_offset_seconds_exact"]),F(s["end_offset_seconds_exact"]);common.append((a,b));eq=F(s["equal_seconds_exact"])
            need(eq in (0,b-a),"nonconstant_equality_duration")
            if eq:equality.append((a,b))
            crossings.update(F(x) for x in s["nonconstant_segment_threshold_offsets_from_window_start_exact"])
            rows.append({"start":fstr(a),"end":fstr(b),"common_seconds":fstr(b-a),"below_seconds":fstr(s["below_seconds_exact"]),"equal_seconds":fstr(eq),"above_seconds":fstr(s["above_seconds_exact"]),"threshold_offsets":",".join(fstr(x) for x in s["nonconstant_segment_threshold_offsets_from_window_start_exact"]) or "none"})
        crossings=sorted(crossings)
        episodes=[{"start":fstr(e["start_offset_seconds_exact"]),"end":fstr(e["end_offset_seconds_exact"]),"duration":fstr(e["duration_seconds_exact"]),"qualifies":e["qualifies"],"start_included":e["start_included"],"end_included":e["end_included"]} for e in r["episodes"]]
    common=merge(common);equality=merge(equality);unknown=uncovered(common,T)
    need(T>0 and sum(len(x) for x in (common,equality,unknown,episodes,crossings,rows,rollup["bins"] if rollup else []))<=MAX_ITEMS,"visual_item_limit")
    fields=("common_seconds","below_seconds","equal_seconds","above_seconds","qualifying_above_seconds","nonqualifying_above_seconds","left_only_seconds","right_only_seconds","neither_seconds","longest_episode_seconds")
    sm={k:fstr(summary[k+suffix]) for k in fields};sm.update({k:summary[k] for k in ("episode_count","qualifying_episode_count")})
    need(duration(common)==F(sm["common_seconds"]) and duration(equality)==F(sm["equal_seconds"]),"support_mismatch")
    need(duration(unknown)==sum((F(sm[k]) for k in ("left_only_seconds","right_only_seconds","neither_seconds")),F(0)),"unknown_duration_mismatch")
    need(sum((F(e["duration"]) for e in episodes),F(0))==F(sm["above_seconds"]),"episode_duration_mismatch")
    return {"kind":kind,"status":"verified","unit":unit,"start_utc":start,"end_utc":end,"window_seconds":fstr(T),"tolerance_exact":fstr(tol),"minimum_duration_seconds":fstr(minimum),"summary":sm,"spans":{"common":serialize(common),"unknown":serialize(unknown),"equality":serialize(equality)},"episodes":episodes,"crossings":[fstr(x) for x in crossings],"duration_rows":rows,"rollup":rollup,"source":pin}
def pixel(x):
    with localcontext() as ctx:
        ctx.prec=40
        z=Decimal(x.numerator)/Decimal(x.denominator)
        return format(z.quantize(Decimal("0.000001")),"f")
def geometry(p,y):
    k=p["kind"];title="Constant support (AQ04)" if k=="constant" else "Modeled-linear support (AQ13)"
    out=[f'<text x="15" y="{y+20}" font-size="16" font-weight="bold">{title}</text>']
    if p["status"]!="verified":return out+[f'<text x="15" y="{y+49}">Unavailable: no input and receipt supplied</text>']
    T=F(p["window_seconds"]);x=lambda t:pixel(F(120)+F(600)*F(t)/T)
    out += [f'<text x="15" y="{y+43}">Tolerance {escape(p["tolerance_exact"])} {escape(p["unit"])}; minimum duration {escape(p["minimum_duration_seconds"])} s</text>',
            f'<text x="15" y="{y+67}">Support</text>',f'<text x="15" y="{y+95}">Equality</text>',f'<text x="15" y="{y+123}">Episodes</text>',
            f'<line x1="120" x2="720" y1="{y+142}" y2="{y+142}" stroke="#222"/>',f'<text x="120" y="{y+161}">0 s</text>',f'<text x="720" y="{y+161}" text-anchor="end">{escape(p["window_seconds"])} s</text>']
    def rect(cat,a,b,yy,fill):
        w=pixel(F(600)*(F(b)-F(a))/T)
        return f'<rect data-panel="{k}" data-category="{cat}" data-start="{escape(a)}" data-end="{escape(b)}" x="{x(a)}" y="{yy}" width="{w}" height="17" fill="{fill}" stroke="#333"><title>{cat}: {escape(a)} to {escape(b)} seconds</title></rect>'
    for cat,yy,fill in (("common",y+51,"#9bbad1"),("unknown",y+51,"url(#unknown)"),("equality",y+79,"url(#equality)")):
        out.extend(rect(cat,a,b,yy,fill) for a,b in p["spans"][cat])
    for e in p["episodes"]:
        cat="qualified" if e["qualifies"] else "nonqualifying"
        out.append(rect(cat,e["start"],e["end"],y+107,"#215f8a" if e["qualifies"] else "url(#nonqualifying)"))
        for side in ("start","end"):
            included=e[side+"_included"]
            out.append(f'<circle data-panel="{k}" data-category="endpoint" data-included="{str(included).lower()}" data-side="{side}" cx="{x(e[side])}" cy="{y+115}" r="3" fill="{"#222" if included else "white"}" stroke="#222"><title>{side} {escape(e[side])} s {"included" if included else "excluded"}</title></circle>')
    for c in p["crossings"]:
        out.append(f'<line data-panel="{k}" data-category="crossing" data-offset="{escape(c)}" x1="{x(c)}" x2="{x(c)}" y1="{y+76}" y2="{y+128}" stroke="#111" stroke-dasharray="3 2"><title>Exact threshold crossing {escape(c)} seconds</title></line>')
    return out
def table(caption,items):
    if not items:return f"<p>{escape(caption)}: none.</p>"
    # Every table uses all fixed keys of its typed rows.
    headers=list(items[0]);s=f"<table><caption>{escape(caption)}</caption><thead><tr>"+''.join(f'<th scope="col">{escape(k)}</th>' for k in headers)+"</tr></thead><tbody>"
    for row in items:s+="<tr>"+''.join(f"<td>{escape(str(row[k]))}</td>" for k in headers)+"</tr>"
    return s+"</tbody></table>"
def build(q):
    need(type(q) is dict and set(q)=={"constant","linear"})
    panels=[panel(k,q[k]) for k in ("constant","linear")]
    svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 398" role="img" aria-labelledby="title desc"><title id="title">Independent declared episode time axes</title><desc id="desc">Separate normalized windows, not comparable by length. Common support blue, unknown diagonal hatch, equality dots, qualified solid, nonqualifying hatch. Open versus filled endpoint circles. Exact values in tables.</desc><defs><pattern id="unknown" patternUnits="userSpaceOnUse" width="7" height="7"><path d="M0 7L7 0" stroke="#777"/></pattern><pattern id="equality" patternUnits="userSpaceOnUse" width="7" height="7"><circle cx="3" cy="3" r="1.5" fill="#222"/></pattern><pattern id="nonqualifying" patternUnits="userSpaceOnUse" width="5" height="5"><path d="M0 0L5 5" stroke="#555"/></pattern></defs>'+''.join(''.join(geometry(p,y)) for p,y in zip(panels,(5,200)))+'</svg>'
    expl="Separate declared time axes; do not compare bar lengths across panels. Unknown means not common accepted support, not zero discrepancy. Full episode qualification is distinct from clipped constant per-bin duration (not event positions). Linear crossings are exact rational seconds; pixels rounded for display only. No observations, ranking, confidence, alert or action."
    body=["<h1>Scientific episode evidence</h1>",f"<p>{escape(expl)}</p>","<p>Legend: blue common support; diagonal hatch unknown; dots equality; solid qualified; diagonal hatch nonqualifying on episode lane; filled/open endpoint included/excluded; dashed threshold crossing.</p>",svg]
    lines=["Scientific episode evidence",expl]
    for p in panels:
        k=p["kind"];body.append(f"<h2>{escape(k)} panel</h2>");lines.append(k+" panel")
        if p["status"]!="verified":body.append("<p>Unavailable: no supplied input and receipt.</p>");lines.append("Unavailable: no supplied input and receipt.");continue
        label=f'Window {p["start_utc"]} to {p["end_utc"]}; {p["window_seconds"]} s; tolerance {p["tolerance_exact"]} {p["unit"]}; minimum {p["minimum_duration_seconds"]} s'
        body.append(f"<p>{escape(label)}</p>");lines.append(label)
        groups=[("Exact summary",[{"metric":key,"value":v} for key,v in p["summary"].items()]),("Exact support and equality offsets (s)",[{"category":cat,"start":a,"end":b} for cat,rs in p["spans"].items() for a,b in rs]),("Whole strict episodes (s)",p["episodes"]),("Threshold crossings (s)",[{"offset":c} for c in p["crossings"]]),("Constant per-bin clipped durations (s)" if k=="constant" else "Modeled-linear segment durations and exact crossing offsets (s)",p["duration_rows"])]
        if p["rollup"]:groups.append(("Constant rollup clipped durations (s)",p["rollup"]["bins"]))
        for caption,items in groups:
            body.append(table(caption,items));lines.append(caption)
            for row in items:lines.append(" | ".join(f"{a}={b}" for a,b in row.items()))
            if not items:lines.append("none")
        body.append("<p>Exact producer replay source:</p>"+table("Source identity",[p["source"]]));lines.append("Source identity "+canon(p["source"]))
    html='<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'"><title>Scientific episode evidence</title><style>body{font:1rem system-ui;max-width:76rem;margin:1rem auto;padding:1rem;color:#172333}svg{width:100%;height:auto}table{display:block;overflow:auto;border-collapse:collapse;margin-bottom:1rem}caption{font-weight:bold;text-align:left}th,td{border:1px solid #888;padding:.4rem;text-align:left;overflow-wrap:anywhere}h2{margin-top:2rem}</style></head><body>'+''.join(body)+'</body></html>'
    return {"schema":"aq16.episode-dashboard.v1","panels":panels,"svg":svg,"html":html,"text":"\n".join(lines)+"\n"}
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1);need(len(raw)<=MAX_INPUT,"input_limit")
        print(canon(build(parse(raw.decode()))));return 0
    except (ValueError,TypeError,KeyError,UnicodeError,OverflowError,RecursionError,ArithmeticError,OSError,subprocess.TimeoutExpired) as e:
        print(canon({"error":str(e) if str(e) in {"pinned_source_mismatch","producer_refused","receipt_replay_mismatch","producer_checks_failed","visual_item_limit","input_limit","support_mismatch","unknown_duration_mismatch","episode_duration_mismatch"} else "invalid_request"}));return 2
if __name__=="__main__":sys.exit(main())
