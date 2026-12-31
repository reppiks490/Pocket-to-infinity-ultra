"""L01-V3-A: fixed verification of schema counts against supplied exact byte partitions."""
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from portable_lattice.l01 import schema_drift
from portable_lattice.l01.chunks import schema_chunks
from portable_lattice.l16.custody import custody

MAX_INPUT=8*1024*1024
MAX_OUTPUT=4*1024*1024
MAX_SOURCE=2*1024*1024
SIDES=("before","after")

def _check(condition):
    if not condition:raise ValueError("invalid partition proof request")
def _sha(raw):return hashlib.sha256(raw).hexdigest()
def _canon(value):return schema_chunks._stable(value)
def _keys(v,keys):_check(type(v) is dict and set(v)==set(keys))
def _count(v,lo,hi):_check(type(v) is int and lo<=v<=hi);return v

def _scan(raw):
    inv=custody.split(raw)
    if custody.restore(inv)!=raw:raise RuntimeError("custody restoration mismatch")
    offsets=[0]
    for line in inv["lines"]:offsets.append(offsets[-1]+line["length"])
    if offsets[-1]!=len(raw):raise RuntimeError("byte conservation mismatch")
    return inv,offsets

def _summary(raw,inv):
    q=inv["receipt"]
    counts=q["counts"]
    if counts["lines"]!=counts["accepted"]+counts["rejected"]:raise RuntimeError("line conservation mismatch")
    return dict(source_sha256=_sha(raw),source_length=len(raw),**counts,
                quarantine_receipt_sha256=_sha(_canon(q)))

def audit(req):
    """Verify caller receipts using exact byte sources and ordinal spans; no authenticity claim."""
    _keys(req,("policy","before_base64","after_base64","chunks"))
    _check(type(req["policy"]) is str and req["policy"] in ("strict","accepted_only"))
    chunks=req["chunks"]
    _check(type(chunks) is list and 1<=len(chunks)<=schema_chunks.MAX_CHUNKS)
    raw=[custody._decode(req[s+"_base64"],MAX_SOURCE) for s in SIDES]
    scanned=[_scan(b) for b in raw];whole=[x[0] for x in scanned]
    summary=[_summary(b,i) for b,i in zip(raw,whole)]
    if req["policy"]=="strict":_check(all(not x["rejected"] for x in summary))
    rows=[[x["record"] for x in i["receipt"]["accepted"]] for i in whole]
    # Validate *all* L16-accepted rows against exact L01 limits. An out-of-domain
    # L16 accepted row cannot be silently reclassified as rejected by this workflow.
    monolithic=schema_drift.compare(*rows)
    seen=set()
    ordinal=[1,1]
    receipts=[]
    profiles=[]
    assigned=[dict(lines=0,accepted=0,rejected=0),dict(lines=0,accepted=0,rejected=0)]
    for item in chunks:
        _keys(item,("chunk_id","before","after","receipt"))
        cid=schema_chunks._text(item["chunk_id"],nonblank=True)
        _check(cid not in seen);seen.add(cid)
        chunk_rows=[];details={};is_nonempty=False
        for w,s in enumerate(SIDES):
            span=item[s];_keys(span,("byte_start","byte_end","ordinal_start","ordinal_end","sha256"))
            inv,offsets=scanned[w];n=len(inv["lines"])
            lo=_count(span["ordinal_start"],1,n+1);hi=_count(span["ordinal_end"],lo,n+1)
            _check(lo==ordinal[w]);ordinal[w]=hi
            start=_count(span["byte_start"],0,len(raw[w]));end=_count(span["byte_end"],start,len(raw[w]))
            _check(start==offsets[lo-1] and end==offsets[hi-1])
            part=raw[w][start:end];_check(type(span["sha256"]) is str and _sha(part)==span["sha256"])
            is_nonempty |= (hi>lo)
            part_inv,_=_scan(part)
            expected=inv["lines"][lo-1:hi-1]
            got=part_inv["lines"]
            if len(got)!=len(expected):raise RuntimeError("partition line mismatch")
            for j,(x,y) in enumerate(zip(got,expected),1):
                if x["ordinal"]!=j or y["ordinal"]!=lo+j-1 or any(x[k]!=y[k] for k in ("length","sha256","classification","base64")):
                    raise RuntimeError("partition custody mismatch")
            local_receipt=part_inv["receipt"]
            for kind in ("accepted","rejected"):
                expected_entries=[dict(x,line=x["line"]-lo+1) for x in inv["receipt"][kind] if lo<=x["line"]<hi]
                if not custody._same(expected_entries,local_receipt[kind]):
                    raise RuntimeError("partition quarantine classification mismatch")
            chunk_rows.append([x["record"] for x in local_receipt["accepted"]])
            counts=local_receipt["counts"]
            for k in assigned[w]:assigned[w][k]+=counts[k]
            details[s]=dict(span,**counts,quarantine_receipt_sha256=_sha(_canon(local_receipt)))
        _check(is_nonempty or (len(chunks)==1 and not raw[0] and not raw[1]))
        receipt=schema_chunks.produce(cid,*chunk_rows)
        # Compare complete independently rederived canonical receipt, never just
        # caller-supplied digest or equality that conflates bool and int.
        _check(custody._same(receipt,item["receipt"]) and _canon(receipt)==_canon(item["receipt"]))
        receipts.append(receipt)
        profiles.append(dict(chunk_id=cid,**details,schema_receipt_sha256=receipt["receipt_sha256"]))
    for w in range(2):
        _check(ordinal[w]==len(whole[w]["lines"])+1)
        if any(assigned[w][k]!=summary[w][k] for k in assigned[w]):
            raise RuntimeError("chunk/global count conservation failed")
    merged=schema_chunks.merge([x["chunk_id"] for x in chunks],receipts)
    if _canon(merged["result"])!=_canon(monolithic):raise RuntimeError("monolithic and merged schema mismatch")
    return dict(schema="pocket.lattice.l01.partition_proof.v1",
        policy=req["policy"],partition_proof_verified=True,
        scope="supplied exact bytes only; L16 accepted scalar rows must satisfy L01 limits",
        source_authenticity_verified=False,external_source_completeness_verified=False,
        exact_ordered_disjoint_byte_and_ordinal_coverage_verified=True,
        recomputed_all_chunk_receipts=True,quarantine_conservation_verified=True,
        monolithic_schema_equivalence_verified=True,
        before=summary[0],after=summary[1],chunks=profiles,
        schema_result=monolithic,schema_result_sha256=_sha(_canon(monolithic)))

def run(raw):
    _check(type(raw) is bytes and len(raw)<=MAX_INPUT)
    req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=custody._unique,
                   parse_int=custody._int,parse_float=custody._float,parse_constant=custody._constant)
    return audit(req)

def main():
    try:
        result=_canon(run(sys.stdin.buffer.read(MAX_INPUT+1)))
        _check(len(result)<=MAX_OUTPUT)
    except (ValueError,TypeError,RecursionError,OverflowError):
        print('{"error":{"code":"INVALID_INPUT","message":"Expected a bounded exact supplied-byte schema partition proof."}}',file=sys.stderr)
        return 2
    sys.stdout.buffer.write(result+b"\n")
    return 0

if __name__=="__main__":raise SystemExit(main())
