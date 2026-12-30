"""Offline timed-text editing. All ranges are half-open milliseconds."""
import html
import re
from lab_core import artifact, require, tool
from lab_files_time import _cues, _clock, audit

EXAMPLE = [[0,1800,"On the ridge."],[1600,3800,"Look south."],[5200,6800,"There it is."]]


@tool("caption.coverage","Measure actual subtitle coverage, simultaneous speech, reading density and gaps in milliseconds.",
      {"cues":EXAMPLE},{"occupied_ms":5400,"overlap_ms":200,"silence_ms":1400,"peak":2})
def coverage(cues:list, duration_ms:int=0, minimum_gap:int=500):
    rows=_cues(cues)
    end=max(b for a,b,t in rows)
    require(duration_ms==0 or end<=duration_ms<=360000000)
    require(0<=minimum_gap<=360000000)
    duration=duration_ms or end
    events={0:0,duration:0}
    for a,b,_ in rows:
        events[a]=events.get(a,0)+1
        events[b]=events.get(b,0)-1
    active=peak=prev=busy=overlap=0
    gaps=[]
    for at,delta in sorted(events.items()):
        span=at-prev
        if active:busy+=span
        elif span and span>=minimum_gap:gaps.append([prev,at])
        if active>1:overlap+=span
        active+=delta
        peak=max(peak,active)
        prev=at
    words=sum(len(s.split()) for _,_,s in rows)
    return dict(occupied_ms=busy,overlap_ms=overlap,silence_ms=duration-busy,peak=peak,
                duration_ms=duration,coverage_percent=round(100*busy/duration,3),words=words,
                words_per_covered_minute=round(60000*words/busy,2),gaps=gaps)


@tool("caption.cut","Clip subtitles to one time range, keep intersecting cues and optionally reset the clip clock.",
      {"cues":EXAMPLE,"start_ms":1700,"end_ms":5000},{"cues":[[0,100,"On the ridge."],[0,2100,"Look south."]],"kept":[1,2]})
def cut(cues:list,start_ms:int,end_ms:int,rebase:bool=True):
    require(0<=start_ms<end_ms<=360000000)
    offset=start_ms if rebase else 0
    result=[]; kept=[]
    for i,(a,b,t) in enumerate(_cues(cues),1):
        if a<end_ms and b>start_ms:
            result.append([max(a,start_ms)-offset,min(b,end_ms)-offset,t])
            kept.append(i)
    require(result,"No caption intersects that interval")
    return dict(cues=result,kept=kept,duration_ms=end_ms-start_ms)


@tool("caption.clear_overlaps","Truncate overlapping subtitles at the following cue. Reject ambiguous starts or unusably short changes.",
      {"cues":EXAMPLE,"gap_ms":80},{"changed":[1],"removed_ms":280})
def clear_overlaps(cues:list,gap_ms:int=0,min_duration_ms:int=200):
    require(0<=gap_ms<=2000 and 1<=min_duration_ms<=60000)
    rows=_cues(cues); changed=[]; out=[]; lost=0
    for i,(a,b,s) in enumerate(rows):
        end=min(b,rows[i+1][0]-gap_ms) if i+1<len(rows) else b
        if end!=b:
            require(end-a>=min_duration_ms,"Review simultaneous or closely spaced speech manually")
            changed.append(i+1);lost+=b-end
        out.append([a,end,s])
    return dict(cues=out,changed=changed,removed_ms=lost)


@tool("caption.frames","Align subtitle boundaries to nearest frame using a rational frame rate. Report frame indices and rounding error.",
      {"cues":[[25,125,"Hello"]],"numerator":24,"denominator":1},{"frames":[[1,3]],"cues":[[42,125,"Hello"]]})
def frames(cues:list,numerator:int=30000,denominator:int=1001):
    require(1<=denominator<=10000 and denominator<=numerator<=240*denominator)
    def nearest(n,d):return (2*n+d)//(2*d)
    out=[]; indexes=[]; worst=0
    for a,b,text in _cues(cues):
        i,j=[nearest(t*numerator,1000*denominator) for t in (a,b)]
        require(i<j,"Cue shorter than one frame after rounding")
        t,u=[nearest(x*1000*denominator,numerator) for x in (i,j)]
        require(u<360000000)
        worst=max(worst,abs(t-a),abs(u-b))
        indexes.append([i,j]);out.append([t,u,text])
    return dict(cues=out,frames=indexes,max_error_ms=worst,numerator=numerator,denominator=denominator)


@tool("caption.speakers","Attribute labelled dialogue, cue counts, words and union of speaking intervals to each speaker.",
      {"cues":[[0,1800,"Jo: A map."],[1600,3800,"Jo: North."],[5200,6800,"Who?"]]},
      {"unlabelled":1,"speakers":[{"speaker":"Jo","cues":2,"words":3,"duration_ms":3800}]})
def speakers(cues:list):
    parts={}; other=0
    for a,b,t in _cues(cues):
        m=re.fullmatch(r"([^\n:]{1,40}):[ \t]+(.+)",t,re.S)
        if not m or not m[1].strip() or not m[2].strip():
            other+=1;continue
        name=m[1].strip()
        p=parts.setdefault(name,dict(speaker=name,cues=0,words=0,duration_ms=0,last=0))
        p["cues"]+=1;p["words"]+=len(m[2].split())
        p["duration_ms"]+=max(0,b-max(a,p["last"]));p["last"]=max(b,p["last"])
    for p in parts.values():del p["last"]
    return dict(unlabelled=other,speakers=list(parts.values()))


@tool("caption.reader","Create an offline searchable, printable subtitle review sheet with timing flags and a visual timeline.",
      {"cues":EXAMPLE},{"cue_count":3,"flagged":1})
def reader(cues:list):
    rows=_cues(cues)
    flags=audit(cues)
    totals=coverage(cues)
    n=totals["duration_ms"]
    body=[]; markers=[]
    for i,(a,b,t) in enumerate(rows,1):
        reasons=[label for field,label in [('overlap','Overlap'),('brief','Short'),('longLine','Long line'),('fast','Fast')] if i in flags[field]]
        markers.append(f'<i style="left:{100*a/n:.4f}%;width:{100*(b-a)/n:.4f}%"></i>')
        body.append(f'<li class="{"issue" if reasons else "ok"}"><time>{_clock(a)}<br>{_clock(b)}</time>'
                    f'<div><p>{html.escape(t)}</p><small>{" · ".join(reasons)}</small></div></li>')
    page="""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Caption review</title><style>
body{font:16px/1.45 system-ui;margin:auto;max-width:780px;padding:18px;color:#1b2540;background:#f6f6f1}
h1{letter-spacing:-.05em;font-size:clamp(30px,6vw,55px);margin:.3em 0}header{font-weight:700;color:#206b67;letter-spacing:.16em}
ul{list-style:none;padding:0}li{display:grid;grid-template-columns:98px minmax(0,1fr);gap:8px;padding:16px 6px;border-top:1px solid #c6cec9}
p{margin:0;white-space:pre-wrap;overflow-wrap:anywhere}time{font:12px/1.8 monospace;color:#3e5b66}
small{color:#9e331f;font-weight:bold}input{box-sizing:border-box;display:block;padding:13px;width:100%;font:inherit;border:1px solid #889995;border-radius:8px;margin:12px 0}
nav{position:relative;background:#d3d9d7;height:14px;margin:24px 0}i{position:absolute;top:0;bottom:0;background:#087b71aa}
[hidden]{display:none}@media print{form{display:none}li{break-inside:avoid}}
</style><header>POCKET / TIMED TEXT</header><h1>Caption review</h1>"""
    page+=f'{len(rows)} cues · {totals["words"]} words · {totals["coverage_percent"]}% coverage<nav>{"".join(markers)}</nav>'
    page+='<form><input id="q" type="search" aria-label="Search captions" placeholder="Search captions"><label><input id="flag" type="checkbox" style="display:inline;width:auto"> Flagged cues only</label> · <output aria-live="polite"></output></form><ul>'+''.join(body)+'</ul>'
    page+="""<script>
const q=document.querySelector('#q'),flag=document.querySelector('#flag');
function refresh(){let n=0;for(const r of document.querySelectorAll('li')){
r.hidden=(flag.checked&&!r.classList.contains('issue'))||!r.querySelector('p').textContent.toLowerCase().includes(q.value.trim().toLowerCase());if(!r.hidden)n++}
document.querySelector('output').textContent=n+' shown'}
document.querySelector('form').onsubmit=e=>e.preventDefault();q.oninput=flag.onchange=refresh;refresh()
</script></html>"""
    return artifact("captions.html","text/html; charset=utf-8",page,cue_count=len(rows),flagged=len(flags["flagged"]))
