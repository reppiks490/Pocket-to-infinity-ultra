"""L05-V3-C — compose independently anchored supplied segments without bridging."""
from __future__ import annotations
import collections
import hashlib
import json
import pathlib
import sys
import types

ROOT_SHA="d5816edccc7fc71006387f957174c8565157c07d0adf86ade8ae879f996711e5"
A_SHA="eb98640ca3d664e1fb3c44fededbf97a95d62caba27485c4fe877beecf9de710"
MAX_SEGMENTS=16
MAX_ROWS=4096
MAX_PAYLOAD_BYTES=2*1024*1024
MAX_INPUT_BYTES=6*1024*1024
MAX_OUTPUT_BYTES=4*1024*1024
_A=None

def _checked(path,size,digest):
    try:
        if path.is_symlink():raise ValueError("Pinned dependency must be literal.")
        with path.open("rb") as f:raw=f.read(size+1)
    except OSError:raise ValueError("Pinned dependency unavailable.") from None
    if len(raw)!=size or hashlib.sha256(raw).hexdigest()!=digest:
        raise ValueError("Pinned dependency mismatch.")
    return raw

def _dependency(*,check_disk=False):
    """Both reviewed literal sources checked before compiling exact A bytes."""
    global _A
    if _A is not None and not check_disk:return _A
    p=pathlib.Path(__file__).resolve().parent.parent
    root=p/"revision_audit.py";a=p/"payload-chain"/"payload_chain.py"
    if a.parent.is_symlink():raise ValueError("Pinned directory must be literal.")
    _checked(root,6903,ROOT_SHA);raw=_checked(a,11814,A_SHA)
    if _A is None:
        mod=types.ModuleType("_l05_exact_payload_chain");mod.__file__=str(a)
        exec(compile(raw,str(a),"exec",dont_inherit=True),mod.__dict__)
        _A=mod
    return _A

def _canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode("ascii")
def _sha(b):return hashlib.sha256(b).hexdigest()
def _require(ok):
    if not ok:raise ValueError("Invalid segment custody request.")
def _keys(v,fields):_require(type(v) is dict and set(v)==set(fields))

def _missing(start,end,observed):
    """Sparse inclusive missing ranges; do not expand expected sequence space."""
    cursor=start;out=[]
    for seq in sorted(observed):
        if cursor<seq:out.append([cursor,seq-1])
        cursor=seq+1
    if cursor<=end:out.append([cursor,end])
    return out
def _count_missing(ranges):return sum(b-a+1 for a,b in ranges)

def audit(request):
    """Actual A local revalidation before independent cross-segment linkage."""
    a=_dependency(check_disk=True)
    _keys(request,("entity_id","anchor","expected_end","segments"))
    entity=request["entity_id"];a._identity_bytes(entity)
    _keys(request["anchor"],("sequence","entry_sha256"))
    start0=a._anchor_number(request["anchor"]["sequence"]);global_digest=a._sha_text(request["anchor"]["entry_sha256"])
    end=a._anchor_number(request["expected_end"]);_require(start0<=end)
    segments=request["segments"];_require(type(segments) is list and len(segments)<=MAX_SEGMENTS)
    if start0==end:_require(not segments)
    _require(len(_canon(request))<=MAX_INPUT_BYTES)
    ids=set();local=[];complete=[];supplied=set();total_rows=0;total_payload=0
    observed=collections.defaultdict(list)
    for item in segments:
        _keys(item,("segment_id","chain","receipt_sha256"))
        ident=item["segment_id"];a._identity_bytes(ident);_require(ident not in ids);ids.add(ident)
        claim=a._sha_text(item["receipt_sha256"]);chain=item["chain"]
        _keys(chain,("entity_id","anchor","expected_end","entries"))
        _keys(chain["anchor"],("sequence","entry_sha256"));_require(chain["entity_id"]==entity)
        lo=a._anchor_number(chain["anchor"]["sequence"]);hi=a._anchor_number(chain["expected_end"])
        _require(start0<=lo<hi<=end)
        anchor=a._sha_text(chain["anchor"]["entry_sha256"]);rows=chain["entries"]
        _require(type(rows) is list);total_rows+=len(rows);_require(total_rows<=MAX_ROWS)
        for row in rows:
            _keys(row,("sequence","revision_id","payload_base64","payload_sha256","previous_entry_sha256","entry_sha256"))
            seq=a.root._number(row["sequence"]);_require(lo<seq<=hi)
            total_payload+=len(a._decode_payload(row["payload_base64"]));_require(total_payload<=MAX_PAYLOAD_BYTES)
            supplied.add(seq)
        receipt=a.audit(chain)
        _require(_sha(_canon(receipt))==claim)
        good=(receipt["status"]=="complete_relative_to_supplied_anchor")
        local.append(dict(segment_id=ident,anchor=chain["anchor"],expected_end=hi,
                         receipt_sha256=claim,locally_complete=good,
                         first_break=receipt["first_break"],missing_ranges=receipt["missing_ranges"],
                         anchored_prefix=receipt["anchored_prefix"],counts=receipt["counts"]))
        if not good:continue
        complete.append((ident,lo,anchor))
        _require(len(rows)==hi-lo and receipt["anchored_prefix"]["count"]==hi-lo)
        for row in rows:observed[row["sequence"]].append((ident,row))
    # A complete segments are internally anchored, but overlaps may conflict
    # globally. Require exact canonical row equality, not merely payload SHA
    # or matching entry digest. Contested coordinates are entirely withheld.
    overlap_rows=0;overlap_agree=0;conflicts=[];contested=set();revisions=collections.defaultdict(set)
    for seq,entries in sorted(observed.items()):
        for _,row in entries:revisions[row["revision_id"]].add(seq)
        if len(entries)>1:
            overlap_rows+=len(entries)-1
            if len({_canon(r) for _,r in entries})!=1:
                contested.add(seq)
                conflicts.append(dict(sequence=seq,reason="CONFLICTING_OVERLAP",
                    segment_ids=sorted(i for i,_ in entries),entry_sha256s=sorted({r["entry_sha256"] for _,r in entries})))
            else:overlap_agree+=1
    reused=[]
    for rid,seqs in sorted(revisions.items()):
        if len(seqs)>1:
            contested.update(seqs)
            reused.append(dict(revision_id_sha256=_sha(rid.encode("utf-8")),
                               sequences=sorted(seqs),reason="CROSS_SEGMENT_REVISION_ID_CONFLICT"))
    # The chosen representative is only byte-identical across all supplied
    # qualified declarations; no selection among conflicting alternatives.
    clean={seq:entries[0][1] for seq,entries in observed.items() if seq not in contested}
    mismatched_anchors=[];unresolved_anchors=[]
    for ident,lo,anchor in sorted(complete):
        prior=global_digest if lo==start0 else clean[lo]["entry_sha256"] if lo in clean else None
        if prior is None:
            unresolved_anchors.append(dict(segment_id=ident,sequence=lo,
                reason="CONTESTED_ANCHOR" if lo in contested else "UNSUPPLIED_QUALIFIED_ANCHOR"))
        elif prior!=anchor:
            mismatched_anchors.append(dict(segment_id=ident,sequence=lo,
                supplied_anchor_sha256=anchor,qualified_predecessor_sha256=prior))
    # Stitch only unambiguous adjacent and digest-linked coordinates.
    spans=[];links=[];prior_seq=start0;prior_digest=global_digest;anchored=True
    prefix_count=0;prefix_digest=global_digest
    for seq,row in sorted(clean.items()):
        adjacent=seq==prior_seq+1
        linked=adjacent and row["previous_entry_sha256"]==prior_digest
        if adjacent and not linked:
            links.append(dict(sequence=seq,previous_sequence=prior_seq,
                        supplied_previous_sha256=row["previous_entry_sha256"],
                        qualified_previous_sha256=prior_digest))
        if not linked:anchored=False
        if anchored:prefix_count+=1;prefix_digest=row["entry_sha256"]
        if linked and spans and spans[-1]["end"]==seq-1 and spans[-1]["anchored_to_expected"]==anchored:
            span=spans[-1];span["end"]=seq;span["count"]+=1;span["last_entry_sha256"]=row["entry_sha256"]
        else:
            spans.append(dict(start=seq,end=seq,count=1,anchored_to_expected=anchored,
                first_entry_sha256=row["entry_sha256"],last_entry_sha256=row["entry_sha256"]))
        prior_seq=seq;prior_digest=row["entry_sha256"]
    expected=end-start0;supplied_missing=_missing(start0+1,end,supplied);qualified_missing=_missing(start0+1,end,clean)
    _require(len(supplied)+_count_missing(supplied_missing)==expected)
    _require(len(clean)+_count_missing(qualified_missing)==expected)
    _require(len(clean)+len(contested)==len(observed))
    _require(sum(s["count"] for s in spans)==len(clean))
    prefix_end=start0+prefix_count
    first_break=None
    if prefix_count!=expected:
        seq=prefix_end+1
        if seq in contested:reason="CONTESTED_COORDINATE"
        elif seq in clean:reason="PREDECESSOR_LINK_MISMATCH"
        elif seq in supplied:reason="UNQUALIFIED_COORDINATE"
        else:reason="MISSING_COORDINATE"
        first_break=dict(sequence=seq,reason=reason)
    all_complete=len(complete)==len(segments)
    is_complete=all_complete and prefix_count==expected and not contested and not links and not mismatched_anchors and not unresolved_anchors
    out=dict(schema="pocket-lattice-l05-v3-c/1",entity_id=entity,anchor=request["anchor"],expected_end=end,
        pinned_a_sha256=A_SHA,pinned_root_sha256=ROOT_SHA,all_segments_complete=all_complete,
        complete_relative_to_expected_anchor=is_complete,
        segments=sorted(local,key=lambda s:s["segment_id"]),overlap_conflicts=conflicts,
        revision_id_conflicts=reused,contested_coordinates=sorted(contested),
        segment_anchor_mismatches=mismatched_anchors,unresolved_segment_anchors=unresolved_anchors,
        adjacent_link_mismatches=links,supplied_missing_ranges=supplied_missing,
        qualified_missing_ranges=qualified_missing,first_break=first_break,
        anchored_prefix=dict(start=start0+1 if prefix_count else None,end=prefix_end if prefix_count else None,
                             count=prefix_count,last_entry_sha256=prefix_digest),
        verified_spans=spans,
        counts=dict(expected_coordinates=expected,supplied_rows=total_rows,supplied_payload_bytes=total_payload,
            supplied_unique_coordinates=len(supplied),locally_complete_unique_coordinates=len(observed),
            overlap_extra_rows=overlap_rows,agreeing_overlap_coordinates=overlap_agree,contested_coordinates=len(contested),
            qualified_unique_coordinates=len(clean),supplied_missing_coordinates=_count_missing(supplied_missing),
            qualified_missing_coordinates=_count_missing(qualified_missing),globally_anchored_coordinates=prefix_count),
        source_authenticity_verified=False,source_completeness_verified=False,immutability_verified=False,deletion_verified=False)
    _require(len(_canon(out))+1<=MAX_OUTPUT_BYTES)
    return out

def main():
    try:
        if len(sys.argv)!=1:raise ValueError("Unexpected args.")
        a=_dependency(check_disk=True);raw=sys.stdin.buffer.read(MAX_INPUT_BYTES+1)
        _require(len(raw)<=MAX_INPUT_BYTES)
        req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=a._pairs,parse_int=a._integer,
                       parse_float=a._forbidden,parse_constant=a._forbidden)
        sys.stdout.buffer.write(_canon(audit(req))+b"\n");return 0
    except (ValueError,TypeError,KeyError,OverflowError,RecursionError,ImportError):
        sys.stderr.write('{"error":{"code":"INVALID_INPUT"}}\n');return 2
if __name__=="__main__":raise SystemExit(main())
