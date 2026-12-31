"""Offline minimized DataCite public dataset DOI singleton receipt checker."""
import datetime as dt
import json
import re
import sys

MAX_BYTES=65536
DOI=re.compile(r"10\.[0-9]{4,9}/[A-Za-z0-9._()-]+(?:/[A-Za-z0-9._()-]+)*",re.ASCII)
STAMP=re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?Z")
ROOT_KEYS={"expected_doi","request_url","retrieved_at","http_status","content_type","response"}
REQUIRED_ATTR={"doi","types","metadataVersion","state","created","updated"}
OPTIONAL_ATTR={"registered"}
class Refusal(ValueError):pass
def refuse(c):raise Refusal(c)
def exact(obj,keys,reason):
    if not isinstance(obj,dict) or set(obj)!=keys:refuse(reason)
def doi(value):
    if not isinstance(value,str) or len(value)>220 or not DOI.fullmatch(value):
        refuse("doi_format")
    parts=value.split("/")
    if any(v in (".","..") for v in parts):refuse("doi_path_segment")
    return value.lower()
def request_url(value):
    return "https://api.datacite.org/dois/"+doi(value)
def instant(s):
    if not isinstance(s,str) or not STAMP.fullmatch(s):refuse("utc_timestamp")
    try:return dt.datetime.fromisoformat(s[:-1]+"+00:00")
    except ValueError:refuse("utc_timestamp")
def canonical_time(d):
    return d.isoformat(timespec="microseconds").replace("+00:00","Z")
def check(req):
    exact(req,ROOT_KEYS,"receipt_schema")
    expected=doi(req["expected_doi"])
    url=request_url(expected)
    if req["request_url"]!=url:refuse("source_url")
    if type(req["http_status"]) is not int or req["http_status"]!=200:refuse("http_status")
    # Narrow JSON:API media envelope only; no arbitrary content type parameters.
    content=req["content_type"]
    if not isinstance(content,str) or content.lower()!="application/vnd.api+json":refuse("content_type")
    retrieval=instant(req["retrieved_at"])
    response=req["response"]
    exact(response,{"data"},"minimized_response_schema")
    data=response["data"]
    exact(data,{"id","type","attributes"},"singleton_schema")
    if data["type"]!="dois":refuse("resource_type")
    if doi(data["id"])!=expected:refuse("singleton_doi_mismatch")
    a=data["attributes"]
    if not isinstance(a,dict) or not REQUIRED_ATTR<=set(a) or not set(a)<=REQUIRED_ATTR|OPTIONAL_ATTR:
        refuse("minimized_attributes_schema")
    if doi(a["doi"])!=expected:refuse("attribute_doi_mismatch")
    exact(a["types"],{"resourceTypeGeneral"},"minimized_dataset_type")
    if a["types"]["resourceTypeGeneral"]!="Dataset":refuse("dataset_required")
    if a["state"]!="findable":refuse("public_findable_state_required")
    version=a["metadataVersion"]
    if type(version) is not int or not 0<=version<=2147483647:refuse("metadata_version")
    created=instant(a["created"]);updated=instant(a["updated"])
    registered=instant(a["registered"]) if "registered" in a and a["registered"] is not None else None
    if created>updated or registered is not None and not created<=registered<=updated:
        refuse("metadata_chronology")
    if updated>retrieval:refuse("metadata_after_retrieval")
    return {"status":"receipt_consistent","source":"DataCite Public REST API singleton (caller asserted)",
            "source_url":url,"doi":expected,"record_type":"dois","resource_type_general":"Dataset",
            "state":"findable","metadata_version":version,"created":canonical_time(created),
            "updated":canonical_time(updated),"registered":canonical_time(registered) if registered else None,
            "missing_optional_fields":[] if registered else ["registered"],
            "retrieved_at":canonical_time(retrieval),"linked_dataset_rights":"unknown",
            "dataset_content_version":"not_collected","transport_authenticated":False,
            "doi_existence_verified":False,"historical_availability_verified":False}
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:refuse("duplicate_json_key")
        d[k]=v
    return d
def main():
    def emit(v,rc=0):
        print(json.dumps(v,sort_keys=True,separators=(",",":")));return rc
    raw=sys.stdin.buffer.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:return emit({"error":"input_limit"},2)
    try:
        req=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=lambda _:refuse("nonfinite"))
        return emit(check(req))
    except Refusal as e:return emit({"error":str(e)},2)
    except (ValueError,UnicodeError,OverflowError,RecursionError,TypeError):return emit({"error":"invalid_request"},2)
if __name__=="__main__":sys.exit(main())
