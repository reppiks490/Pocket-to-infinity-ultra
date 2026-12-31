"""Offline checker for deliberately minimized Crossref exact DOI list receipts."""
import datetime as dt, json, re, sys, urllib.parse
from calendar import monthrange
MAX_BYTES=65536
FIELDS=("DOI","type","created","deposited","indexed")
DOI=re.compile(r"10\.[0-9]{4,9}/[A-Za-z0-9._()/\-]{1,200}")
ISO=re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,3})?Z")
def fail(code="invalid_request"):raise ValueError(code)
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:fail()
        d[k]=v
    return d
def doi(s):
    if type(s) is not str or not DOI.fullmatch(s):fail("doi_subset")
    return s.lower()
def request_url(s):
    return "https://api.crossref.org/works?"+urllib.parse.urlencode([("filter","doi:"+doi(s)),("rows","1"),("select",",".join(FIELDS))])
def instant(s):
    if type(s) is not str or not ISO.fullmatch(s):fail("timestamp")
    try:return dt.datetime.fromisoformat(s[:-1]+"+00:00")
    except ValueError:fail("timestamp")
def stamp(obj,receipt):
    if type(obj) is not dict or "date-time" not in obj:fail("timestamp")
    t=instant(obj["date-time"])
    if t>receipt:fail("future_metadata_timestamp")
    if "timestamp" in obj:
        epoch=dt.datetime(1970,1,1,tzinfo=dt.timezone.utc)
        delta=t-epoch
        ms=delta.days*86400000+delta.seconds*1000+delta.microseconds//1000
        if type(obj["timestamp"]) is not int or obj["timestamp"]!=ms:fail("timestamp_mismatch")
    if "date-parts" in obj:
        p=obj["date-parts"]
        if type(p) is not list or len(p)!=1 or type(p[0]) is not list or not 1<=len(p[0])<=3 or any(type(x) is not int for x in p[0]):fail("timestamp_mismatch")
        if p[0]!=[t.year,t.month,t.day][:len(p[0])]:fail("timestamp_mismatch")
    return t.isoformat(timespec="milliseconds").replace("+00:00","Z")
def check(r):
    if type(r) is not dict or set(r)!={"expected_doi","retrieved_at","request_url","http_status","content_type","response"}:fail()
    expected=doi(r["expected_doi"])
    retr=instant(r["retrieved_at"])
    if r["request_url"]!=request_url(expected):fail("source_url")
    if type(r["http_status"]) is not int or r["http_status"]!=200:fail("http_status")
    ct=r["content_type"]
    if type(ct) is not str or ct.split(";")[0].strip().lower() not in ("application/vnd.crossref-api-message+json","application/json"):fail("content_type")
    env=r["response"]
    if type(env) is not dict or env.get("status")!="ok" or env.get("message-type")!="work-list":fail("response_envelope")
    msg=env.get("message")
    if type(msg) is not dict or type(msg.get("total-results")) is not int or msg["total-results"]!=1 or type(msg.get("items")) is not list or len(msg["items"])!=1:fail("cardinality")
    item=msg["items"][0]
    if type(item) is not dict or not {"DOI","type"}<=set(item)<=set(FIELDS):fail("field_minimization")
    if doi(item["DOI"])!=expected:fail("doi_mismatch")
    ty=item["type"]
    if type(ty) is not str or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}",ty):fail("work_type")
    times={}
    for k in FIELDS[2:]:
        if k in item:times[k]=stamp(item[k],retr)
    return {"status":"contract_match","doi":expected,"type":ty,"retrieved_at":retr.isoformat(timespec="milliseconds").replace("+00:00","Z"),"request_url":request_url(expected),"metadata_times":times,"missing_metadata_times":[k for k in FIELDS[2:] if k not in times],"provenance":"caller_receipt_not_transport_authentication","rights":"minimal factual metadata only; no work or abstract license inference"}
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:fail("input_limit")
        r=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=lambda _:fail())
        out=check(r);print(json.dumps(out,separators=(",",":")));return 0
    except (ValueError,TypeError,RecursionError,UnicodeError) as e:
        # Only controlled local error labels; never echo response.
        allowed={"invalid_request","doi_subset","timestamp","future_metadata_timestamp","timestamp_mismatch","source_url","http_status","content_type","response_envelope","cardinality","field_minimization","doi_mismatch","work_type","input_limit"}
        print(json.dumps({"error":str(e) if str(e) in allowed else "invalid_request"}));return 2
if __name__=="__main__":sys.exit(main())
