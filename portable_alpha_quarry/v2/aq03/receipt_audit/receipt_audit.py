"""Audit and compare only AQ03-V2 streaming CSV QA receipt NDJSON."""
import json,re,sys
MAX_BYTES=16*1024*1024
MAX_CHUNKS=50000
MAX_COUNT=(1<<63)-1
H=re.compile(r"[0-9a-f]{64}")
COUNTS=("rows","width_mismatch","numeric_cells","missing","nonfinite","invalid_numeric",
        "parse_anomalies","encoding_anomalies","limit_anomalies")
SUMMARY=set(COUNTS)|{"type","status","reason","complete","header_sha256","chunk_rows","chunks","physical_lines_read","bytes_read"}
CHUNK={"type","index","rows","sha256"}
class Refusal(ValueError):pass
def refuse(code):raise Refusal(code)
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:refuse("duplicate_json_key")
        d[k]=v
    return d
def decode(s):
    return json.loads(s,object_pairs_hook=unique,parse_constant=lambda _:refuse("nonfinite"))
def integer(v):return type(v) is int and 0<=v<=MAX_COUNT
def hash_ok(v):return isinstance(v,str) and H.fullmatch(v) is not None
def receipt(s):
    if not isinstance(s,str):refuse("receipt_type")
    lines=s.splitlines()
    if not lines or len(lines)>MAX_CHUNKS+1:refuse("receipt_line_limit")
    chunks=[];summary=None
    for line in lines:
        if not line:refuse("blank_line")
        event=decode(line)
        if not isinstance(event,dict):refuse("event_schema")
        if summary is not None:refuse("event_after_summary")
        if event.get("type")=="chunk":
            if set(event)!=CHUNK:refuse("chunk_schema")
            if not integer(event["index"]) or event["index"]!=len(chunks)+1:refuse("chunk_index")
            if not integer(event["rows"]) or event["rows"]<1 or not hash_ok(event["sha256"]):refuse("chunk_value")
            chunks.append(event)
        elif event.get("type")=="summary":
            if set(event)!=SUMMARY:refuse("summary_schema")
            summary=event
        else:refuse("event_type")
    if summary is None:refuse("missing_summary")
    q=summary
    if any(not integer(q[k]) for k in (*COUNTS,"chunk_rows","chunks","physical_lines_read","bytes_read")):
        refuse("summary_count")
    if not 1<=q["chunk_rows"]<=1000000:refuse("chunk_rows")
    if q["chunks"]!=len(chunks) or q["rows"]!=sum(c["rows"] for c in chunks):refuse("summary_chunk_total")
    if any(c["rows"]!=q["chunk_rows"] for c in chunks[:-1]) or chunks and chunks[-1]["rows"]>q["chunk_rows"]:
        refuse("chunk_partition")
    status=q["status"];reason=q["reason"]
    if type(q["complete"]) is not bool or q["complete"]!=(status=="complete"):refuse("complete_flag")
    anomaly=(q["parse_anomalies"],q["encoding_anomalies"],q["limit_anomalies"])
    if status=="complete":
        if reason is not None or anomaly!=(0,0,0) or not hash_ok(q["header_sha256"]):refuse("complete_summary")
    elif status=="partial":
        expected={"csv_parse":(1,0,0),"utf8":(0,1,0),"record_limit":(0,0,1)}
        if not isinstance(reason,str) or reason not in expected or anomaly!=expected[reason]:refuse("partial_summary")
        if q["header_sha256"] is not None and not hash_ok(q["header_sha256"]):refuse("header_hash")
    elif status=="refused":
        if reason not in ("missing_header","invalid_header","invalid_numeric_columns") or anomaly!=(0,0,0) or q["header_sha256"] is not None:
            refuse("refused_summary")
        if reason=="missing_header" and (q["bytes_read"] or q["physical_lines_read"]):refuse("missing_header_counts")
    else:refuse("summary_status")
    if q["header_sha256"] is None and any(q[k] for k in ("rows","width_mismatch","numeric_cells","missing","nonfinite","invalid_numeric")):
        refuse("headerless_counts")
    if q["width_mismatch"]>q["rows"]:refuse("width_count")
    good=q["rows"]-q["width_mismatch"]; cells=q["numeric_cells"]
    if cells>good*1024 or (good and cells%good) or q["missing"]+q["nonfinite"]+q["invalid_numeric"]>cells:
        refuse("numeric_counts")
    # Physical line counts include a possibly partial failing physical line.
    minimum_lines=q["rows"]+(q["header_sha256"] is not None)+(status=="partial" or status=="refused" and reason!="missing_header")
    if q["physical_lines_read"]>q["bytes_read"] or q["physical_lines_read"]<minimum_lines or bool(q["physical_lines_read"])!=bool(q["bytes_read"]):
        refuse("physical_counts")
    return chunks,q
def compare(left,right):
    lc,l=left;rc,r=right
    mismatch=[];ambiguous=[];prefix_rows=0;prefix_chunks=0;prefix=True
    fields=[k for k in (*COUNTS,"physical_lines_read","bytes_read","complete","status","reason") if l[k]!=r[k]]
    def response(status):
        return {"status":status,"left_status":l["status"],"right_status":r["status"],
                "matching_claimed_prefix_chunks":prefix_chunks,"matching_claimed_prefix_rows":prefix_rows,
                "mismatched_chunk_indexes":mismatch,"ambiguous_length_indexes":ambiguous,
                "missing_from_right_indexes":list(range(len(rc)+1,len(lc)+1)) if comparable else [],
                "extra_in_right_indexes":list(range(len(lc)+1,len(rc)+1)) if comparable else [],
                "summary_difference_fields":fields,
                "raw_byte_authenticity_verified":False,"automatic_resume_supported":False,
                "numeric_column_identity_verified":False}
    comparable=False
    if l["header_sha256"] is None or r["header_sha256"] is None:return response("header_unavailable")
    if l["header_sha256"]!=r["header_sha256"]:return response("header_changed")
    if l["chunk_rows"]!=r["chunk_rows"]:return response("partition_changed")
    comparable=True
    for a,b in zip(lc,rc):
        if a["rows"]!=b["rows"]:
            # Cannot compare hashes across lengths. A shorter terminal chunk
            # does not certify whether its rows are a prefix of the longer one.
            ambiguous.append(a["index"]);prefix=False
        elif a["sha256"]!=b["sha256"]:
            mismatch.append(a["index"]);prefix=False
        elif prefix:
            prefix_chunks+=1;prefix_rows+=a["rows"]
    if l["complete"] and r["complete"]:
        status="complete_equal" if prefix and len(lc)==len(rc) else "complete_changed"
    elif mismatch:
        status="incomplete_with_hash_difference"
    elif ambiguous:
        status="incomplete_ambiguous_tail"
    else:
        status="incomplete_prefix_only"
    return response(status)
def audit(req):
    if not isinstance(req,dict) or set(req)!={"left","right"}:refuse("request_schema")
    records=[]
    for side in ("left","right"):
        try:records.append(receipt(req[side]))
        except Refusal as e:refuse(side+":"+str(e))
        except (ValueError,RecursionError,TypeError):refuse(side+":invalid_json")
    return compare(*records)
def main():
    def emit(d,code=0):
        print(json.dumps(d,sort_keys=True,separators=(",",":")));return code
    raw=sys.stdin.buffer.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:return emit({"error":"input_limit"},2)
    try:return emit(audit(decode(raw.decode("utf-8"))))
    except Refusal as e:return emit({"error":str(e)},2)
    except (ValueError,TypeError,UnicodeError,RecursionError):return emit({"error":"invalid_request"},2)
if __name__=="__main__":sys.exit(main())
