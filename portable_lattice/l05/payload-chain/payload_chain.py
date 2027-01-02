"""Fixed supplied-payload revision chain audit relative to a caller-pinned anchor."""
from __future__ import annotations

import base64
import binascii
import collections
import hashlib
import json
from pathlib import Path
import sys
from types import ModuleType

# Literal fixed reviewed dependency. Check the exact bytes before activation.
# Compile those same verified bytes, without a second read, import-path lookup,
# or cached .pyc. No request field can select a path, module or code.
PINNED_ROOT_SHA256="d5816edccc7fc71006387f957174c8565157c07d0adf86ade8ae879f996711e5"
PINNED_ROOT_BYTES=6903

def _load_pinned_root():
    path=Path(__file__).resolve().parent.parent/"revision_audit.py"
    try:
        with path.open("rb") as source:
            reviewed=source.read(PINNED_ROOT_BYTES+1)
    except OSError:
        raise ImportError("pinned_dependency_mismatch") from None
    if len(reviewed)!=PINNED_ROOT_BYTES or hashlib.sha256(reviewed).hexdigest()!=PINNED_ROOT_SHA256:
        raise ImportError("pinned_dependency_mismatch")
    module=ModuleType("portable_lattice.l05._payload_chain_pinned_revision_audit")
    module.__file__=str(path)
    # This is the single hard-coded, byte-pinned reviewed dependency, never
    # caller-supplied or selected code. Execute exactly the verified bytes.
    exec(compile(reviewed,str(path),"exec"),module.__dict__)
    return module

try:
    root=_load_pinned_root()
except ImportError:
    if __name__=="__main__":
        print('{"error":"pinned_dependency_mismatch"}',file=sys.stderr)
        raise SystemExit(2)
    raise

DOMAIN=b"pocket.lattice.l05.payload-chain.v1\x00"
MAX_ROWS=2048
MAX_PAYLOAD_BYTES=64*1024
MAX_TOTAL_PAYLOAD_BYTES=2*1024*1024
MAX_INPUT_BYTES=4*1024*1024
MAX_OUTPUT_BYTES=2*1024*1024

class Refused(ValueError):
    """Stable error. Never echoes supplied content."""

def _require(ok):
    if not ok:raise Refused("invalid_payload_chain")

def _keys(value,keys):
    _require(type(value) is dict and set(value)==set(keys))

def _sha_text(value):
    _require(type(value) is str and root.DIGEST.fullmatch(value) is not None)
    return value

def _canon(value):
    return json.dumps(value,sort_keys=True,ensure_ascii=True,allow_nan=False,
                      separators=(",",":")).encode("ascii")

def _hash(data):
    return hashlib.sha256(data).hexdigest()

def _anchor_number(value):
    _require(type(value) is int and 0<=value<=root.MAX_SEQUENCE)
    return value

def _identity_bytes(value):
    return root._id(value).encode("utf-8","strict")

def _frame_bytes(value):
    return len(value).to_bytes(4,"big")+value

def _digest_from_payload_hash(entity,seq,rid,length,payload_digest,previous):
    return _hash(DOMAIN+_frame_bytes(entity)+seq.to_bytes(8,"big")+_frame_bytes(rid)
                 +length.to_bytes(8,"big")+bytes.fromhex(payload_digest)+bytes.fromhex(previous))

def entry_digest(entity_id,sequence,revision_id,payload,previous_entry_sha256):
    """Domain-separated digest over exact framed identity, sequence and supplied bytes."""
    a,b=_identity_bytes(entity_id),_identity_bytes(revision_id)
    seq=root._number(sequence)
    _require(type(payload) is bytes and len(payload)<=MAX_PAYLOAD_BYTES)
    prev=_sha_text(previous_entry_sha256)
    return _digest_from_payload_hash(a,seq,b,len(payload),_hash(payload),prev)

def _decode_payload(value):
    _require(type(value) is str and len(value)<=4*((MAX_PAYLOAD_BYTES+2)//3) and len(value)%4==0)
    try:
        data=base64.b64decode(value,validate=True)
    except (ValueError,binascii.Error):
        raise Refused("invalid_payload_chain") from None
    _require(len(data)<=MAX_PAYLOAD_BYTES and base64.b64encode(data).decode("ascii")==value)
    return data

def audit(request):
    """Validate supplied observations; never bridge missing or invalid coordinates.

    Input order is not chronological evidence; sequences provide declared order.
    Duplicate coordinates and globally conflicting revision IDs break continuity.
    Locally self-consistent unanchored spans are not anchored verification.
    """
    _keys(request,{"entity_id","anchor","expected_end","entries"})
    entity=request["entity_id"];entity_bytes=_identity_bytes(entity)
    _keys(request["anchor"],{"sequence","entry_sha256"})
    anchor_seq=_anchor_number(request["anchor"]["sequence"])
    anchor_digest=_sha_text(request["anchor"]["entry_sha256"])
    end=_anchor_number(request["expected_end"])
    _require(anchor_seq<=end)
    entries=request["entries"]
    _require(type(entries) is list and len(entries)<=MAX_ROWS)
    # Strict bounded canonical envelope (raw wire limit is separately enforced).
    _require(len(_canon(request))<=MAX_INPUT_BYTES)
    by_coordinate=collections.defaultdict(list)
    legacy=[];total_payload=0
    for row in entries:
        _keys(row,{"sequence","revision_id","payload_base64","payload_sha256",
                   "previous_entry_sha256","entry_sha256"})
        seq=root._number(row["sequence"])
        _require(anchor_seq<seq<=end)
        rid=row["revision_id"];rid_bytes=_identity_bytes(rid)
        claimed_payload=_sha_text(row["payload_sha256"])
        previous=_sha_text(row["previous_entry_sha256"])
        claimed_entry=_sha_text(row["entry_sha256"])
        payload=_decode_payload(row["payload_base64"])
        total_payload+=len(payload);_require(total_payload<=MAX_TOTAL_PAYLOAD_BYTES)
        actual_payload=_hash(payload)
        actual_entry=_digest_from_payload_hash(entity_bytes,seq,rid_bytes,len(payload),actual_payload,previous)
        errors=[]
        if actual_payload!=claimed_payload:errors.append("PAYLOAD_DIGEST_MISMATCH")
        if actual_entry!=claimed_entry:errors.append("ENTRY_DIGEST_MISMATCH")
        by_coordinate[seq].append({"revision_id":rid,"previous":previous,
                                   "entry":claimed_entry,"errors":errors})
        # Deliberately preserve declared digest semantics for the older auditor;
        # the new byte check can fail even when the old projection is consistent.
        legacy.append({"entity_id":entity,"sequence":seq,"revision_id":rid,
                       "payload_sha256":claimed_payload})
    windows=[{"entity_id":entity,"start":anchor_seq+1,"end":end}] if end>anchor_seq else []
    prior=root.audit(legacy,windows)
    missing=prior["entities"][0]["missing_ranges"] if windows else []
    conflicting_ids={r["revision_id"] for r in prior["revision_id_conflicts"]}
    conflicts=[];spans=[];first_break=None
    previous_seq=anchor_seq;previous_digest=anchor_digest;previous_valid=True
    anchored_active=True
    anchored_count=0;unanchored_count=0;invalid_count=0
    expected_coordinates=end-anchor_seq
    for seq in sorted(by_coordinate):
        rows=by_coordinate[seq]
        gap=seq>previous_seq+1
        if gap and first_break is None:
            first_break={"sequence":previous_seq+1,"reasons":["MISSING_COORDINATE"]}
        if gap:anchored_active=False
        errors=set(error for row in rows for error in row["errors"])
        if len(rows)>1:errors.add("DUPLICATE_COORDINATE")
        if any(row["revision_id"] in conflicting_ids for row in rows):
            errors.add("REVISION_ID_CONFLICT")
        if errors:
            reasons=sorted(errors)
            conflicts.append({"sequence":seq,"reasons":reasons,"supplied_rows":len(rows)})
            invalid_count+=1
            if first_break is None:first_break={"sequence":seq,"reasons":reasons}
            anchored_active=False;previous_valid=False;previous_seq=seq
            previous_digest=None
            continue
        row=rows[0]
        adjacent=not gap and previous_valid
        linked=adjacent and row["previous"]==previous_digest
        if not linked:
            if gap:reason="MISSING_COORDINATE"
            elif not previous_valid:reason="PREVIOUS_INVALID_COORDINATE"
            else:reason="ANCHOR_LINK_MISMATCH" if previous_seq==anchor_seq else "PREVIOUS_LINK_MISMATCH"
            if first_break is None:first_break={"sequence":seq,"reasons":[reason]}
            anchored_active=False
            start_reason=reason
        else:start_reason=None
        if linked and spans and spans[-1]["end"]==seq-1 and spans[-1]["anchored"]==anchored_active:
            span=spans[-1];span["end"]=seq;span["count"]+=1;span["last_entry_sha256"]=row["entry"]
        else:
            spans.append({"start":seq,"end":seq,"count":1,"anchored":anchored_active,
                          "first_entry_sha256":row["entry"],"last_entry_sha256":row["entry"],
                          "unanchored_start_reason":None if anchored_active else start_reason})
        if anchored_active:anchored_count+=1
        else:unanchored_count+=1
        previous_seq=seq;previous_digest=row["entry"];previous_valid=True
    if previous_seq<end and first_break is None:
        first_break={"sequence":previous_seq+1,"reasons":["MISSING_COORDINATE"]}
    missing_count=sum(b-a+1 for a,b in missing)
    observed=len(by_coordinate)
    _require(observed+missing_count==expected_coordinates)
    _require(anchored_count+unanchored_count+invalid_count==observed)
    _require(sum(s["count"] for s in spans)==anchored_count+unanchored_count)
    _require((first_break is None)==(anchored_count==expected_coordinates))
    prefix_end=anchor_seq+anchored_count
    result={"schema":"pocket.lattice.l05.payload_chain.v1","entity_id":entity,
            "anchor":{"sequence":anchor_seq,"entry_sha256":anchor_digest},"expected_end":end,
            "status":"complete_relative_to_supplied_anchor" if first_break is None else "break_detected",
            "first_break":first_break,"missing_ranges":missing,
            "anchored_prefix":{"start":anchor_seq+1 if anchored_count else None,
                               "end":prefix_end if anchored_count else None,"count":anchored_count,
                               "last_entry_sha256":spans[0]["last_entry_sha256"] if anchored_count else anchor_digest},
            "verified_spans":spans,"invalid_coordinates":conflicts,
            "counts":{"supplied_rows":len(entries),"observed_coordinates":observed,
                      "duplicate_extra_rows":len(entries)-observed,"expected_coordinates":expected_coordinates,
                      "missing_coordinates":missing_count,"anchored_coordinates":anchored_count,
                      "unanchored_self_consistent_coordinates":unanchored_count,
                      "invalid_coordinates":invalid_count,"supplied_payload_bytes":total_payload},
            "legacy_coordinate_counts":prior["counts"],"legacy_coordinate_audit_sha256":_hash(_canon(prior)),
            "scope":"supplied bytes and declared continuity relative to caller anchor only",
            "source_authenticity_verified":False,"immutability_verified":False,"deletion_verified":False,
            "source_completeness_verified":False}
    _require(len(_canon(result))+1<=MAX_OUTPUT_BYTES)
    return result

def _pairs(pairs):
    out={}
    for k,v in pairs:
        _require(k not in out);out[k]=v
    return out

def _integer(token):
    _require(len(token)<=17 and token!="-0")
    return int(token)

def _forbidden(_):raise Refused("invalid_payload_chain")

def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT_BYTES+1)
        _require(len(raw)<=MAX_INPUT_BYTES)
        request=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_pairs,
                           parse_int=_integer,parse_float=_forbidden,parse_constant=_forbidden)
        output=_canon(audit(request))+b"\n"
        _require(len(output)<=MAX_OUTPUT_BYTES)
    except (ValueError,TypeError,RecursionError,OverflowError,KeyError):
        print('{"error":"invalid_payload_chain"}',file=sys.stderr)
        return 2
    sys.stdout.buffer.write(output)
    return 0

if __name__=="__main__":raise SystemExit(main())
