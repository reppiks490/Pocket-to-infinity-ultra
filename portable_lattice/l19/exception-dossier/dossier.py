"""Fixed offline evidence exception dossier; no blended meaning or score."""
from __future__ import annotations
import hashlib
import html
import json
import sys
import unicodedata

from portable_lattice.l03.grid_coverage import coverage
from portable_lattice.l09.interval_ledger import analyze
from portable_lattice.l18.frontier.frontier import audit as frontier_audit

MAX_INPUT=1024*1024
MAX_OUTPUT=1024*1024
MAX_WITNESSES=32
MAX_MEMBER_IDS=8
DIMENSIONS={"grid":"utc_grid_points","interval":"caller_integer_duration_units",
            "frontier":"closed_measurement_bounds"}
TITLES={"grid":"UTC grid observation evidence","interval":"Half-open interval coverage evidence",
        "frontier":"Closed measurement compatibility evidence"}
LIMITATION=("Supplied synthetic evidence only. Point counts, duration units, and measurement bounds "
            "have separate meanings. No combined score, source truth, actual completeness, "
            "source removal, or deployment is established. Hashes bind supplied content, not authenticity.")

class Refused(ValueError):
    pass

def require(ok):
    if not ok:raise Refused("invalid_dossier")

def canon(value):
    return json.dumps(value,sort_keys=True,ensure_ascii=True,allow_nan=False,
                      separators=(",",":")).encode("ascii")

def digest(value):
    return hashlib.sha256(canon(value)).hexdigest()

def _hex(value):
    return type(value) is str and len(value)==64 and all(c in "0123456789abcdef" for c in value)

def _label(value):
    require(type(value) is str and bool(value.strip()) and len(value)<=128)
    require(len(value.encode("utf-8","strict"))<=128)
    require(not any(unicodedata.category(c) in {"Cc","Cf","Cs","Zl","Zp"} for c in value))
    return value

def _keys(value,keys):
    require(type(value) is dict and set(value)==set(keys))

def _display(value):
    if value is None:return "Unavailable"
    if type(value) is bool:return "Yes" if value else "No"
    if type(value) in (dict,list):return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"))
    return str(value)

def _table(caption,headers,rows):
    return {"caption":caption,"headers":headers,"rows":[[_display(c) for c in row] for row in rows]}

def _metrics(caption,rows):
    return _table(caption,["Metric","Value","Meaning"],rows)

def _witness_counts(total,shown):
    return {"total":total,"shown":shown,"omitted":total-shown}

def _section(section,role):
    _keys(section,{"source_id","dimension","request","source_binding_sha256","receipt_sha256"})
    sid=_label(section["source_id"])
    require(section["dimension"]==DIMENSIONS[role])
    binding={k:section[k] for k in ("source_id","dimension","request")}
    require(_hex(section["source_binding_sha256"]) and digest(binding)==section["source_binding_sha256"])
    request=section["request"]
    base={"title":TITLES[role],"source_id":sid,"dimension":DIMENSIONS[role],
          "source_binding_sha256":section["source_binding_sha256"],
          "request_sha256":None if request is None else digest(request),
          "receipt_sha256":section["receipt_sha256"]}
    if request is None:
        require(section["receipt_sha256"] is None)
        return {**base,"status":"unavailable_not_supplied","summary":None,
                "witness_counts":None,"tables":[_metrics(TITLES[role]+" status",[
                    ("Availability","Unavailable: not supplied","No observation or zero inferred")])]}
    require(_hex(section["receipt_sha256"]))
    if role=="grid":
        _keys(request,{"start","end","step_seconds","observations"})
        result=coverage(**request)
        require(result["expected_buckets"]==result["observed_buckets"]+result["missing_buckets"])
        require(result["total_observations"]==sum(result[k] for k in ("observed_buckets","duplicate_on_grid_observations","off_grid_observations","out_of_window_observations")))
        require(sum(g["buckets"] for g in result["gap_ranges"])==result["missing_buckets"])
        summary={k:result[k] for k in ("start","end","step_seconds","expected_buckets","observed_buckets",
                  "missing_buckets","observed_fraction","total_observations","duplicate_on_grid_observations",
                  "off_grid_observations","out_of_window_observations")}
        status=("no_expected_grid_points" if not result["expected_buckets"] else
                "missing_grid_points" if result["missing_buckets"] else "no_missing_grid_points")
        witnesses=result["gap_ranges"][:MAX_WITNESSES]
        w=_witness_counts(len(result["gap_ranges"]),len(witnesses))
        tables=[_metrics("UTC grid metrics (point counts, not duration)",[
            ("Window start",result["start"],"Inclusive UTC second"),("Window end",result["end"],"Exclusive UTC second"),
            ("Step seconds",result["step_seconds"],"Grid spacing only"),
            ("Expected points",result["expected_buckets"],"Declared UTC grid points"),
            ("Observed points",result["observed_buckets"],"Distinct supplied on-grid points"),
            ("Missing points",result["missing_buckets"],"Expected points with no supplied observation"),
            ("Observed fraction",result["observed_fraction"],"Unavailable if no expected points"),
            ("Duplicates",result["duplicate_on_grid_observations"],"Extra supplied on-grid observations"),
            ("Off-grid",result["off_grid_observations"],"Supplied misaligned observations"),
            ("Outside window",result["out_of_window_observations"],"Supplied outside observations"),
            ("Gap witness groups omitted",w["omitted"],"Bounded display, all counts retained")]),
            _table("Missing grid ranges (UTC boundaries, point counts)",["Start","End","Missing points"],
                   [(g["start"],g["end"],g["buckets"]) for g in witnesses])]
    elif role=="interval":
        _keys(request,{"window","intervals"})
        require(type(request["intervals"]) is list)
        for row in request["intervals"]:
            _keys(row,{"id","start","end"});_label(row["id"])
        result=analyze(**request)
        require(all(result["conservation"].values()))
        values=result["durations"]
        require(values["gap"]+values["union"]==values["window"])
        summary={**values,"window_bounds":result["window"],"counts":result["counts"],
                 "peak_concurrency":result["peak_concurrency"],
                 "covered_fraction":{"numerator":values["union"],"denominator":values["window"]} if values["window"] else None}
        status=("no_duration_window" if not values["window"] else "gaps_or_overlaps" if
                values["gap"] or values["double_covered"] else "no_gap_or_overlap")
        exceptions=[s for s in result["segments"] if s["kind"] in ("gap","overlap")]
        witnesses=exceptions[:MAX_WITNESSES];w=_witness_counts(len(exceptions),len(witnesses))
        tables=[_metrics("Interval metrics (caller integer duration units)",[
            ("Window",result["window"],"Half-open caller supplied integer bounds"),
            ("Window duration",values["window"],"Caller integer units, not UTC points"),
            ("Union duration",values["union"],"Supplied covered duration"),
            ("Gap duration",values["gap"],"No supplied active interval"),
            ("Overlap duration",values["double_covered"],"Duration with at least two active intervals"),
            ("Multiplicity duration",values["multiplicity"],"Duration weighted by active interval count"),
            ("Covered fraction",summary["covered_fraction"],"Unavailable if zero duration"),
            ("Peak concurrency",result["peak_concurrency"],"Maximum active interval count"),
            ("Exception segments omitted",w["omitted"],"Bounded display, all durations retained")]),
            _table("Interval exception segments (half-open)",["Start","End","Status","Active count","Witness IDs","Omitted IDs"],
                   [(s["start"],s["end"],s["kind"],s["count"],s["active_ids"],s["omitted_active_ids"]) for s in witnesses])]
    else:
        _keys(request,{"group_id","claims"});_label(request["group_id"])
        require(type(request["claims"]) is list)
        for row in request["claims"]:
            _keys(row,{"measurement_id","window_start","window_end","unit","source_id","revision_id","lower","upper"})
            for k in ("measurement_id","unit","source_id","revision_id"):_label(row[k])
        result=frontier_audit(request)
        n=result["source_count"];k=result["maximum_compatible_sources"]
        require(1<=k<=n and n-k==result["minimum_exclusion_cardinality"])
        require(result["tied_maximum_region_count"]==len(result["maximum_regions"]))
        require(sum(result["upstream_pair_counts"][x] for x in ("overlap","touching","disjoint"))==result["upstream_pair_counts"]["total"]==n*(n-1)//2)
        require((result["upstream_full_intersection"] is not None)==(k==n))
        summary={key:result[key] for key in ("group_id","context","source_count","maximum_compatible_sources",
                 "minimum_exclusion_cardinality","multi_source_compatibility_available","tied_maximum_region_count",
                 "upstream_pair_counts","upstream_full_intersection","source_truth_verified","actual_source_removal_performed")}
        status=("all_supplied_bounds_compatible" if k==n else "no_multi_source_compatibility" if k==1 else
                "no_full_intersection_some_compatible")
        witnesses=result["maximum_regions"][:MAX_WITNESSES];w=_witness_counts(len(result["maximum_regions"]),len(witnesses))
        tables=[_metrics("Measurement compatibility metrics (closed bounds)",[
            ("Group",result["group_id"],"Caller-declared group"),
            ("Measurement",result["context"]["measurement_id"],"Literal supplied identity"),
            ("Window start",result["context"]["window_start"],"Declared UTC measurement context"),
            ("Window end",result["context"]["window_end"],"Declared UTC measurement context"),
            ("Declared measurement unit",result["context"]["unit"],"Literal unit, no conversion or equivalence inferred"),
            ("Supplied sources",n,"Distinct literal source IDs"),
            ("Maximum compatible sources",k,"Largest simultaneous closed-bound support"),
            ("Hypothetical minimum exclusions",n-k,"Mathematical cardinality only; no source removed"),
            ("Tied maximum regions",result["tied_maximum_region_count"],"All mathematical ties counted"),
            ("Full intersection",result["upstream_full_intersection"],"Unavailable when supplied bounds have no full intersection"),
            ("Pair counts",result["upstream_pair_counts"],"Mathematical overlap/touch/disjoint; not source truth"),
            ("Maximum regions omitted",w["omitted"],"Bounded display, all region counts retained")]),
            _table("Maximum support regions (closed bounds, declared measurement unit)",
                   ["Region","Lower","Upper","Member IDs","Omitted member IDs"],
                   [(i+1,g["lower"],g["upper"],g["source_ids"][:MAX_MEMBER_IDS],
                     max(0,len(g["source_ids"])-MAX_MEMBER_IDS)) for i,g in enumerate(witnesses)])]
    require(digest(result)==section["receipt_sha256"])
    return {**base,"status":status,"summary":summary,"witness_counts":w,"tables":tables}

def _render(machine):
    esc=lambda s:html.escape(s,quote=True)
    pieces=["<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\">",
            '<meta name="viewport" content="width=device-width, initial-scale=1">',
            "<title>Evidence exception dossier</title><style>body{font:1rem/1.5 system-ui,sans-serif;color:#172033;background:#fff;margin:1rem}main{max-width:80rem;margin:auto}section{margin:2rem 0;overflow-x:auto}table{border-collapse:collapse;width:100%;margin:1rem 0}caption{text-align:left;font-weight:bold}th,td{border:1px solid #657084;padding:.45rem;text-align:left;overflow-wrap:anywhere}thead{background:#e7eef8}th[scope=row]{background:#f4f6fa}</style></head><body><main><h1>Evidence exception dossier</h1>",
            "<p>"+esc(LIMITATION)+"</p>"]
    text=["Evidence exception dossier",LIMITATION]
    for role in ("grid","interval","frontier"):
        m=machine[role]
        status=m["status"].replace("_"," ")
        ident="Source: "+m["source_id"]+" | Dimension: "+m["dimension"]+" | Status: "+status
        hashes="Binding SHA-256: "+m["source_binding_sha256"]+" | Receipt SHA-256: "+_display(m["receipt_sha256"])
        pieces.extend(["<section><h2>"+esc(m["title"])+"</h2>","<p>"+esc(ident)+"</p>","<p>"+esc(hashes)+"</p>"])
        text.extend(["",m["title"],ident,hashes])
        for t in m["tables"]:
            pieces.extend(["<table><caption>"+esc(t["caption"])+"</caption><thead><tr>"])
            pieces.extend('<th scope="col">'+esc(x)+"</th>" for x in t["headers"])
            pieces.append("</tr></thead><tbody>")
            text.extend([t["caption"],"\t".join(t["headers"])])
            for row in t["rows"]:
                pieces.append('<tr><th scope="row">'+esc(row[0])+"</th>")
                pieces.extend("<td>"+esc(x)+"</td>" for x in row[1:])
                pieces.append("</tr>")
                text.append("\t".join(row))
            pieces.append("</tbody></table>")
        pieces.append("</section>")
    pieces.append("</main></body></html>")
    return "".join(pieces),"\n".join(text)+"\n"

def report(request):
    _keys(request,DIMENSIONS)
    require(len(canon(request))<=MAX_INPUT)
    for role in DIMENSIONS:_keys(request[role],{"source_id","dimension","request","source_binding_sha256","receipt_sha256"})
    require(len({_label(request[k]["source_id"]) for k in DIMENSIONS})==3)
    machine={"schema":"pocket.lattice.l19.exception_dossier.v1","scope":LIMITATION,
             "combined_score_available":False,"source_truth_verified":False,
             "verified_source_completeness":False,"canonical_request_sha256":digest(request)}
    for role in DIMENSIONS:machine[role]=_section(request[role],role)
    html_text,plain=_render(machine)
    result={"machine":machine,"machine_sha256":digest(machine),"html":html_text,"text":plain,
            "html_sha256":hashlib.sha256(html_text.encode("utf-8")).hexdigest(),
            "text_sha256":hashlib.sha256(plain.encode("utf-8")).hexdigest()}
    require(len(canon(result))+1<=MAX_OUTPUT)
    return result

def _pairs(pairs):
    d={}
    for k,v in pairs:
        require(k not in d);d[k]=v
    return d

def _integer(token):
    require(len(token)<=11 and token!="-0")
    return int(token)

def _not_integer(_):raise Refused("invalid_dossier")

def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1)
        require(len(raw)<=MAX_INPUT)
        request=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_pairs,
                           parse_int=_integer,parse_float=_not_integer,parse_constant=_not_integer)
        output=canon(report(request))+b"\n"
    except (ValueError,TypeError,RecursionError,OverflowError,KeyError):
        print('{"error":"invalid_evidence_dossier"}',file=sys.stderr)
        return 2
    sys.stdout.buffer.write(output)
    return 0

if __name__=="__main__":raise SystemExit(main())
