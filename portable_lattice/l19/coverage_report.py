"""L19: offline static coverage report for validated L03 and L09 receipts."""
import datetime as dt
import hashlib
import html
import json
import re
import sys
from collections import Counter

MAX_BYTES=8*1024*1024
MAX_OUTPUT_BYTES=12*1024*1024
MAX_ENDPOINT=(1<<31)-1
MIN_ENDPOINT=-(1<<31)
GRID_SCHEMA="pocket.lattice.l03.utc_grid_coverage.v1"
INTERVAL_SCHEMA="pocket.lattice.l09.interval_conflict_ledger.v1"
STAMP=re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")
ERROR='{"error":{"code":"INVALID_INPUT","message":"Expected internally conserving L03 and L09 coverage receipts."}}'


def _check(condition):
    if not condition:
        raise ValueError("receipt invariant failed")


def _integer(v,lo=0,hi=(1<<53)-1):
    _check(type(v) is int and lo<=v<=hi)
    return v


def _array(v,limit):
    _check(type(v) is list and len(v)<=limit)
    return v


def _dict(v,keys):
    _check(type(v) is dict and set(v)==set(keys))
    return v


def _stable(v):
    return json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(",",":"))


def _equal(a,b):
    _check(_stable(a)==_stable(b))


def _seconds(delta):
    return delta.days*86400+delta.seconds


def _time(v):
    _check(type(v) is str and STAMP.fullmatch(v) is not None)
    return dt.datetime.fromisoformat(v[:-1]+"+00:00")


def _grid(g):
    keys=("schema","observation_only","start","end","step_seconds","expected_buckets","observed_buckets",
          "missing_buckets","observed_fraction","total_observations","duplicate_on_grid_observations",
          "off_grid_observations","out_of_window_observations","observed_points","off_grid_points",
          "out_of_window_points","gap_ranges")
    _dict(g,keys)
    _check(g["schema"]==GRID_SCHEMA and g["observation_only"] is True)
    begin,end=_time(g["start"]),_time(g["end"])
    duration=_seconds(end-begin)
    step=_integer(g["step_seconds"],1,366*86400)
    _check(duration>=0)
    expected=(duration+step-1)//step
    _check(expected<=10000)
    obs,off,out={}, {}, {}
    for name, bucket in [("observed_points",obs),("off_grid_points",off),("out_of_window_points",out)]:
        for row in _array(g[name],20000):
            _dict(row,("timestamp","count","side") if bucket is out else ("timestamp","count"))
            stamp=row["timestamp"]
            instant=_time(stamp)
            n=_integer(row["count"],1,20000)
            delta=_seconds(instant-begin)
            if bucket is out:
                _check(not 0<=delta<duration)
                side="before_start" if delta<0 else "at_or_after_end"
                _check(row["side"]==side)
                key=(stamp,side)
            elif bucket is off:
                _check(0<=delta<duration and delta%step!=0)
                key=stamp
            else:
                _check(0<=delta<duration and delta%step==0)
                key=delta//step
            _check(key not in bucket)
            bucket[key]=n
    def at(index):
        return (begin+dt.timedelta(seconds=min(duration,index*step))).isoformat(timespec="seconds").replace("+00:00","Z")
    gaps=[]; cursor=0
    for i in sorted(obs):
        if i>cursor:
            gaps.append({"start":at(cursor),"end":at(i),"buckets":i-cursor})
        cursor=i+1
    if cursor<expected:
        gaps.append({"start":at(cursor),"end":at(expected),"buckets":expected-cursor})
    observed=len(obs)
    total=sum(obs.values())+sum(off.values())+sum(out.values())
    _check(total<=20000)
    reconstructed={
        "schema":GRID_SCHEMA,"observation_only":True,"start":g["start"],"end":g["end"],"step_seconds":step,
        "expected_buckets":expected,"observed_buckets":observed,"missing_buckets":expected-observed,
        "observed_fraction":{"numerator":observed,"denominator":expected} if expected else None,
        "total_observations":total,"duplicate_on_grid_observations":sum(obs.values())-observed,
        "off_grid_observations":sum(off.values()),"out_of_window_observations":sum(out.values()),
        "observed_points":[{"timestamp":at(i),"count":obs[i]} for i in sorted(obs)],
        "off_grid_points":[{"timestamp":s,"count":off[s]} for s in sorted(off)],
        "out_of_window_points":[{"timestamp":s,"count":out[(s,side)],"side":side} for s,side in sorted(out)],
        "gap_ranges":gaps,
    }
    _equal(g,reconstructed)
    return reconstructed


def _interval(i):
    keys=("conservation","counts","duration_by_concurrency","durations","input_duration_accounting",
          "intervals","peak_concurrency","schema","scope","segments","window")
    _dict(i,keys)
    _check(i["schema"]==INTERVAL_SCHEMA and i["scope"]=="supplied_intervals_only")
    win=_array(i["window"],2); _check(len(win)==2)
    lo,hi=[_integer(v,MIN_ENDPOINT,MAX_ENDPOINT) for v in win]
    _check(lo<=hi)
    maximum=MAX_ENDPOINT-MIN_ENDPOINT
    events={lo:([],[]),hi:([],[])}
    ids=set(); counts=dict(input=0,fully_inside=0,clipped=0,outside=0,zero_length=0)
    inside_total=outside_total=raw_total=0
    rows=[]
    for row in _array(i["intervals"],2000):
        _dict(row,("id","input_duration","inside","inside_duration","outside_duration","status"))
        label=row["id"]
        _check(type(label) is str and label.strip() and len(label)<=128 and len(label.encode("utf-8","strict"))<=128 and label not in ids)
        ids.add(label)
        raw,inside,outside=[_integer(row[k],0,maximum) for k in ("input_duration","inside_duration","outside_duration")]
        _check(raw==inside+outside)
        clipped=row["inside"]
        if inside:
            _array(clipped,2); _check(len(clipped)==2)
            a,b=[_integer(v,MIN_ENDPOINT,MAX_ENDPOINT) for v in clipped]
            _check(lo<=a<b<=hi and b-a==inside)
            # A longer underlying interval must meet a clipping boundary.
            _check(not outside or a==lo or b==hi)
            events.setdefault(a,([],[]))[0].append(label)
            events.setdefault(b,([],[]))[1].append(label)
        else:
            _check(clipped is None)
        status="zero_length" if raw==0 else "outside" if inside==0 else "fully_inside" if outside==0 else "clipped"
        _check(row["status"]==status)
        counts["input"]+=1; counts[status]+=1
        raw_total+=raw;inside_total+=inside;outside_total+=outside
        rows.append(row)
    active=set(); positions=sorted(events); hist=Counter(); segments=[]
    for j,a in enumerate(positions):
        starts,ends=events[a]
        active.difference_update(ends);active.update(starts)
        if j+1==len(positions):
            break
        b=positions[j+1];n=len(active);hist[n]+=b-a
        selected=sorted(active)[:8]
        segments.append({"start":a,"end":b,"count":n,
                         "kind":"gap" if n==0 else "covered" if n==1 else "overlap",
                         "active_ids":selected,"omitted_active_ids":n-len(selected)})
    gap=hist.get(0,0);union=sum(d for n,d in hist.items() if n);double=sum(d for n,d in hist.items() if n>=2)
    multi=sum(n*d for n,d in hist.items())
    _check(not active and gap+union==hi-lo and multi==inside_total and raw_total==inside_total+outside_total)
    reconstructed={"schema":INTERVAL_SCHEMA,"scope":"supplied_intervals_only","window":win,"counts":counts,
        "conservation":{"interval_partition":True,"multiplicity":True,"window_partition":True},
        "durations":{"window":hi-lo,"gap":gap,"union":union,"double_covered":double,
                     "multiplicity":multi,"excess_multiplicity":multi-union},
        "input_duration_accounting":{"inside":inside_total,"outside":outside_total,"raw":raw_total},
        "duration_by_concurrency":[{"count":n,"duration":hist[n]} for n in sorted(hist)],
        "peak_concurrency":max(hist,default=0),"segments":segments,"intervals":sorted(rows,key=lambda x:x["id"])}
    _equal(i,reconstructed)
    return reconstructed


def _table(caption,headers,rows):
    e=lambda s:html.escape(str(s),quote=True)
    head=''.join('<th scope="col">'+e(x)+'</th>' for x in headers)
    body=''.join('<tr><th scope="row">'+e(row[0])+'</th>'+
                 ''.join('<td>'+e(x)+'</td>' for x in row[1:])+'</tr>' for row in rows)
    markup='<table><caption>'+e(caption)+'</caption><thead><tr>'+head+'</tr></thead><tbody>'+body+'</tbody></table>'
    text="\n".join([caption,"\t".join(headers),*["\t".join(map(str,row)) for row in rows]])
    return markup,text


def _sha(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def render(grid,interval):
    g,i=_grid(grid),_interval(interval)
    gkeys=("expected_buckets","observed_buckets","missing_buckets","total_observations",
           "duplicate_on_grid_observations","off_grid_observations","out_of_window_observations")
    gs=[(k.replace("_"," "),g[k]) for k in gkeys]
    gap_rows=[(x["start"],x["end"],x["buckets"],"Missing grid points") for x in g["gap_ranges"]]
    isummary=[(k.replace("_"," "),v) for k,v in i["durations"].items()]
    isummary.extend((k.replace("_"," ")+" intervals",v) for k,v in i["counts"].items())
    isummary.append(("peak concurrency",i["peak_concurrency"]))
    segment_rows=[(s["start"],s["end"],s["kind"].capitalize(),s["count"],
                  _stable(s["active_ids"]),s["omitted_active_ids"]) for s in i["segments"]]
    tables=[
        _table("UTC grid points — observation counts",("Measure","Count"),gs),
        _table("Grid point gap ranges",("Start UTC","End UTC (exclusive)","Missing grid points","Status"),gap_rows),
        _table("Interval duration — caller-declared integer units",("Measure","Value"),isummary),
        _table("Interval spans",("Start","End (exclusive)","Status","Concurrency","Witness IDs (JSON)","Omitted IDs"),segment_rows)]
    disclaimer="Observation-only. Source completeness unverified. Internal count consistency verified; underlying sources and timestamps are not independently verified."
    gridlabel=f"UTC grid points: [{g['start']}, {g['end']}); step {g['step_seconds']} seconds. "+("No expected grid points." if not g["expected_buckets"] else f"{g['observed_buckets']} of {g['expected_buckets']} observed.")
    intlabel=f"Interval duration: [{i['window'][0]}, {i['window'][1]}); units are caller-declared, not assumed UTC seconds. "+("Empty interval window." if not i["durations"]["window"] else "Double-covered counts duration with concurrency at least two.")
    e=lambda s:html.escape(s,quote=True)
    page=('<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><title>Coverage report</title>'
          '</head><body><main><h1>Coverage report</h1><p>'+e(disclaimer)+'</p>'
          '<h2>UTC grid points</h2><p>'+e(gridlabel)+'</p>'+tables[0][0]+tables[1][0]+
          '<h2>Interval duration</h2><p>'+e(intlabel)+'</p>'+tables[2][0]+tables[3][0]+'</main></body></html>\n')
    plain="\n".join(["Coverage report",disclaimer,gridlabel,tables[0][1],tables[1][1],intlabel,tables[2][1],tables[3][1]])+"\n"
    _check(len(page.encode())+len(plain.encode())<=MAX_OUTPUT_BYTES)
    return {"schema":"pocket.lattice.l19.coverage_report.v1","external_completeness_verified":False,
            "observation_only":True,"internal_consistency_verified":True,
            "grid_counts":{k:g[k] for k in gkeys},"interval_durations":i["durations"],
            "html":page,"html_sha256":_sha(page),"text":plain,"text_sha256":_sha(plain)}


def _object(pairs):
    obj={}
    for k,v in pairs:
        _check(k not in obj);obj[k]=v
    return obj


def _parse_int(token):
    _check(len(token)<=17)
    return int(token)


def _reject(_):
    raise ValueError("invalid JSON number")


def decode(raw):
    _check(type(raw) is bytes and len(raw)<=MAX_BYTES)
    parsed=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_object,parse_int=_parse_int,
                      parse_float=_reject,parse_constant=_reject)
    return _dict(parsed,("grid","interval"))


def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        result=render(**decode(raw))
        result["request_sha256"]=hashlib.sha256(raw).hexdigest()
        payload=_stable(result).encode("ascii")
        _check(len(payload)<=MAX_OUTPUT_BYTES*2)
    except (ValueError,RecursionError,OverflowError,TypeError):
        print(ERROR,file=sys.stderr)
        return 2
    sys.stdout.buffer.write(payload+b"\n")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
