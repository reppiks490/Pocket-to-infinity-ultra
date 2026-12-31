"""AQ13: static offline USGS Water Data v1 continuous observation adapter."""
import datetime as dt
import decimal as D
import json, re, sys
MAX_BYTES=262144
MAX_ROWS=1000
TOKEN=re.compile(r"[A-Za-z0-9_-]{1,80}\Z")
TIME=re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-]\d{2}:\d{2})\Z")
NUM=re.compile(r"[+-]?(?:\d{1,18}(?:\.\d{1,12})?|\.\d{1,12})\Z")
class Invalid(ValueError):pass
def ident(x):
    if not isinstance(x,str) or not TOKEN.fullmatch(x):raise Invalid("invalid_identifier")
    return x
def when(x):
    if not isinstance(x,str) or not TIME.fullmatch(x):raise Invalid("invalid_time")
    try:return dt.datetime.fromisoformat(x.replace("Z","+00:00")).astimezone(dt.timezone.utc).isoformat(timespec="microseconds").replace("+00:00","Z")
    except (ValueError,OverflowError):raise Invalid("invalid_time")
def code(x):
    if not isinstance(x,str) or not re.fullmatch(r"\d{5}",x):raise Invalid("invalid_code")
    return x
def unit(x):
    if not isinstance(x,str) or not 1<=len(x)<=80 or not x.isprintable() or x!=x.strip():raise Invalid("invalid_unit")
    return x
def numeric(x):
    if x is None or x=="":raise Invalid("missing_value")
    if not isinstance(x,str) or not NUM.fullmatch(x):raise Invalid("invalid_value")
    return D.Decimal(x)
def normalize(data):
    if not isinstance(data,dict) or data.get("type")!="FeatureCollection" or not isinstance(data.get("features"),list):raise Invalid("invalid_collection")
    features=data["features"]
    if len(features)>MAX_ROWS:raise Invalid("row_limit")
    groups={}; rows=[]; rejected=[]; seen={}
    for i,f in enumerate(features):
        try:
            if not isinstance(f,dict) or f.get("type")!="Feature" or not isinstance(f.get("properties"),dict):raise Invalid("invalid_feature")
            p=f["properties"]; sid=ident(p.get("time_series_id")); instant=when(p.get("time"))
            key=(sid,instant);seen[key]=seen.get(key,0)+1
            signature=(ident(p.get("monitoring_location_id")),code(p.get("parameter_code")),code(p.get("statistic_id")),unit(p.get("unit_of_measure")))
            groups.setdefault(sid,set()).add(signature)
            rows.append((i,key,p,signature))
        except Invalid as e: rejected.append({"index":i,"reason":str(e)})
    accepted={}
    for i,key,p,signature in rows:
        sid,t=key
        try:
            if seen[key]>1:raise Invalid("duplicate_timestamp")
            if len(groups[sid])!=1:raise Invalid("conflicting_series_metadata")
            if p.get("approval_status")!="Approved":raise Invalid("not_approved")
            if "qualifier" not in p or p["qualifier"] not in (None,""):raise Invalid("qualified_or_unknown")
            v=numeric(p.get("value"))
            accepted.setdefault(sid,[]).append((t,v,signature))
        except Invalid as e:rejected.append({"index":i,"reason":str(e)})
    out=[]
    for sid,items in sorted(accepted.items()):
        items.sort(key=lambda x:x[0]); values=[x[1] for x in items];site,param,stat,measure=items[0][2]
        with D.localcontext() as ctx:
            ctx.prec=60
            avg=(sum(values)/len(values)).quantize(D.Decimal("0.000000000001"),rounding=D.ROUND_HALF_EVEN)
        out.append({"time_series_id":sid,"monitoring_location_id":site,"parameter_code":param,"statistic_id":stat,"unit_of_measure":measure,
                    "observations":[{"time_utc":t,"value":str(v),"approval_status":"Approved","qualifier":None} for t,v,_ in items],
                    "sample_statistics":{"count":len(values),"min":str(min(values)),"max":str(max(values)),"arithmetic_mean_12dp":str(avg)}})
    rejected.sort(key=lambda x:x["index"])
    return {"input_rows":len(features),"accepted_rows":sum(len(x) for x in accepted.values()),"rejected_rows":len(rejected),"rejections":rejected,"series":out,"scope":"Approved unqualified supplied observations; sample mean only, no interpolation, coverage or time-weighted inference."}
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise Invalid("duplicate_json_key")
        d[k]=v
    return d
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:raise Invalid("input_limit")
        data=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(Invalid("nonfinite_json")))
        print(json.dumps(normalize(data),sort_keys=True,allow_nan=False));return 0
    except (ValueError,UnicodeError,RecursionError,OverflowError) as e:
        print(json.dumps({"error":str(e) if isinstance(e,Invalid) else "invalid_collection"}));return 2
if __name__=="__main__":sys.exit(main())
