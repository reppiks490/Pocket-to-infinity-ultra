"""E07: fixed raw JSONL custody plus exact typed accepted-row multiset/inverse replay."""
import base64
import binascii
from collections import Counter
import hashlib
import json
import sys

from portable_lattice.l16.custody.custody import split,restore
from portable_lattice.l02.multiset_delta import compare
from portable_lattice.l02.replay.replay_delta import replay

MAX_BYTES=2*1024*1024
MAX_RAW_BYTES=512*1024
MAX_OUTPUT_BYTES=2*1024*1024
FIELDS={"before_base64","after_base64","key_fields","policy"}
COUNT_FIELDS=("rows_before","rows_after","unchanged_rows","removed_rows","added_rows",
              "duplicate_key_groups","unique_changed_groups")
ERROR={"error":{"code":"INVALID_INPUT","message":"Expected bounded canonical-base64 snapshots and portable key fields."}}


class StrictRejection(ValueError):
    """A strict-policy rejection; carries only safe custody summary counts/reasons."""
    def __init__(self,custody):
        super().__init__("Strict quarantine policy refused comparison.")
        self.summary={name:{"counts":value["counts"],"rejected_lines":value["rejected_lines"]}
                      for name,value in custody.items()}


def _check(condition):
    if not condition:
        raise ValueError("invalid custody/replay request")


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _canonical(obj):
    return json.dumps(obj,sort_keys=True,ensure_ascii=False,allow_nan=False,
                      separators=(",",":")).encode("utf-8")


def _digest(obj):
    return _sha(_canonical(obj))


def _decode_base64(text):
    _check(type(text) is str and len(text)<=4*((MAX_RAW_BYTES+2)//3))
    try:
        raw=base64.b64decode(text,validate=True)
    except (ValueError,binascii.Error):
        raise ValueError("invalid base64") from None
    _check(len(raw)<=MAX_RAW_BYTES and base64.b64encode(raw).decode("ascii")==text)
    return raw


def _keys(keys):
    _check(type(keys) is list and 1<=len(keys)<=8)
    for key in keys:
        _check(type(key) is str and len(key)<=128 and len(key.encode("utf-8","strict"))<=128)
    _check(len(set(keys))==len(keys))


def _custody(raw):
    inventory=split(raw)
    restored=restore(inventory)
    if restored!=raw or inventory["source_sha256"]!=_sha(raw):
        raise RuntimeError("exact byte custody invariant failed")
    receipt=inventory["receipt"]
    counts=receipt["counts"]
    if (counts["lines"]!=counts["accepted"]+counts["rejected"] or
            len(receipt["accepted"])!=counts["accepted"] or len(receipt["rejected"])!=counts["rejected"]):
        raise RuntimeError("quarantine count invariant failed")
    summary={
        "source_sha256":_sha(raw),"restored_sha256":_sha(restored),"source_length":len(raw),
        "split_inventory_sha256":_digest(inventory),"quarantine_receipt_sha256":_digest(receipt),
        "exact_byte_restore_verified":True,"counts":counts,
        "rejected_lines":[{"line":r["line"],"reason":r["reason"]} for r in receipt["rejected"]],
    }
    return [x["record"] for x in receipt["accepted"]],summary


def _counter(rows):
    # Independent exact typed canonical row-token multiset, never Python
    # object equality (which would conflate 1, 1.0 and True).
    return Counter(_canonical(row) for row in rows)


def _multiset_digest(counter):
    ordered=b"["+b",".join(token for token in sorted(counter) for _ in range(counter[token]))+b"]"
    return _sha(ordered)


def workflow(before_base64,after_base64,key_fields,policy):
    """Restore both originals, then conditionally compare accepted rows and replay."""
    _check(type(policy) is str and policy in ("strict","accepted-only"))
    _keys(key_fields)
    before,bs=_custody(_decode_base64(before_base64))
    after,af=_custody(_decode_base64(after_base64))
    custody={"before":bs,"after":af}
    partial=bool(bs["counts"]["rejected"] or af["counts"]["rejected"])
    if partial and policy=="strict":
        raise StrictRejection(custody)
    # L02 validates every accepted row and exact portable key; no accepted
    # row is discarded even if it fails L02's narrower scalar constraints.
    delta=compare(before,after,key_fields)
    proof=replay(before,key_fields,delta)
    b,a=_counter(before),_counter(after)
    target,inverse=_counter(proof["target"]),_counter(proof["inverse"])
    bh,ah,th,ih=map(_multiset_digest,(b,a,target,inverse))
    if (proof["inverse_verified"] is not True or target!=a or inverse!=b or
            proof["original_row_multiset_sha256"]!=bh or proof["target_row_multiset_sha256"]!=th or
            proof["forward_report_sha256"]!=_digest(delta) or
            delta["rows_before"]!=len(before) or delta["rows_after"]!=len(after) or
            delta["unchanged_rows"]+delta["removed_rows"]!=len(before) or
            delta["unchanged_rows"]+delta["added_rows"]!=len(after)):
        raise RuntimeError("typed multiset replay invariant failed")
    return {
        "schema":"pocket.lattice.e07.raw_custody_inverse_replay.v1","policy":policy,
        "scope":"accepted_rows_only_partial" if partial else "supplied_rows_only",
        "source_completeness_verified":False,"source_authenticity_verified":False,
        "hashes_assure_privacy":False,"raw_values_emitted":False,
        "row_order_preserved_by_multiset_replay":False,"stage_digest_format":"compact_sorted_UTF8_JSON",
        "custody":custody,
        "delta":{"report_sha256":_digest(delta),"counts":{k:delta[k] for k in COUNT_FIELDS},
                 "accepted_row_count_conservation_verified":True},
        "replay":{"result_sha256":_digest(proof),
                  "original_accepted_before_multiset_sha256":bh,
                  "actual_accepted_after_multiset_sha256":ah,
                  "reconstructed_target_multiset_sha256":th,"inverse_multiset_sha256":ih,
                  "inverse_report_sha256":proof["inverse_report_sha256"],"counts":proof["counts"]},
        "inverse_verified":True,"target_matches_actual_accepted_after":True,
    }


def _object(pairs):
    obj={}
    for k,v in pairs:
        _check(k not in obj)
        obj[k]=v
    return obj


def _number(_):
    raise ValueError("unexpected numeric envelope value")


def run(raw):
    _check(type(raw) is bytes and len(raw)<=MAX_BYTES)
    req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_object,
                   parse_int=_number,parse_float=_number,parse_constant=_number)
    _check(type(req) is dict and req.keys()==FIELDS)
    result=workflow(**req)
    result["request_sha256"]=_sha(raw)
    return result


def main():
    try:
        result=run(sys.stdin.buffer.read(MAX_BYTES+1))
        data=json.dumps(result,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode("ascii")
        _check(len(data)<=MAX_OUTPUT_BYTES)
    except StrictRejection as ex:
        print(json.dumps({"error":{"code":"QUARANTINE_REJECTED","message":"Strict policy refused before delta or replay."},
                          "custody":ex.summary},sort_keys=True,separators=(",",":")),file=sys.stderr)
        return 2
    except (ValueError,RecursionError,OverflowError,TypeError):
        print(json.dumps(ERROR,sort_keys=True,separators=(",",":")),file=sys.stderr)
        return 2
    sys.stdout.buffer.write(data+b"\n")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
