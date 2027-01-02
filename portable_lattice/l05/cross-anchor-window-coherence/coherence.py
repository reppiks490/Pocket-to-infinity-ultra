"""Exact cross-anchor complete supplied custody window coherence."""
import base64,hashlib,itertools,json,os,re,struct,subprocess,sys,tempfile
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
MAX_INPUT=12*1024*1024+1024
MAX_OUTPUT=4*1024*1024
MAX_NOMINATED=4
PINS=(
    ("portable_lattice/l05/revision_audit.py",6903,"d5816edccc7fc71006387f957174c8565157c07d0adf86ade8ae879f996711e5"),
    ("portable_lattice/l05/payload-chain/payload_chain.py",11814,"eb98640ca3d664e1fb3c44fededbf97a95d62caba27485c4fe877beecf9de710"),
    ("portable_lattice/l05/segment-custody/segment_custody.py",11278,"3b82031605db30555cb9ed8630fa074aa4a48fb2d6e0a7175c10e786378b76f1"),
)
ENTRY="portable_lattice/l05/segment-custody/segment_custody.py"
class Refused(ValueError):pass
class PinError(ValueError):pass
def require(x):
    if not x:raise Refused("INVALID_CROSS_ANCHOR_WINDOW")
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
    out={}
    for k,v in pairs:
        require(k not in out);out[k]=v
    return out
def integer(s):
    require(s!="-0" and len(s)<=17);n=int(s);require(abs(n)<=(1<<53)-1);return n
def nope(_):raise Refused("INVALID_CROSS_ANCHOR_WINDOW")
def pinned():
    files=[]
    for rel,size,d in PINS:
        try:
            with (ROOT/rel).open("rb") as f:b=f.read(size+1)
        except OSError:raise PinError("DEPENDENCY_MISMATCH") from None
        if len(b)!=size or sha(b)!=d:raise PinError("DEPENDENCY_MISMATCH")
        files.append((rel,b))
    return files
def evaluate(root,c):
    p=subprocess.run([sys.executable,"-I","-B",str(root/ENTRY)],input=canon(c),capture_output=True,
                     cwd=root,env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},timeout=30)
    require(p.returncode==0 and not p.stderr and len(p.stdout)<=MAX_OUTPUT+1)
    r=json.loads(p.stdout)
    require(canon(r)+b"\n"==p.stdout)
    require(r["schema"]=="pocket-lattice-l05-v3-c/1" and r["anchor"]==c["anchor"] and r["expected_end"]==c["expected_end"])
    return r,sha(p.stdout)
def frame(b):return struct.pack(">I",len(b))+b
def original_rows(c):
    """Independent baseline exact framed digest + copy consensus, once."""
    entity=c["entity_id"].encode("utf-8");lo=c["anchor"]["sequence"];hi=c["expected_end"]
    rows={};rev={};cache={}
    for segment in c["segments"]:
        data=[]
        for r in segment["chain"]["entries"]:
            seq=r["sequence"];raw=base64.b64decode(r["payload_base64"],validate=True)
            require(base64.b64encode(raw).decode("ascii")==r["payload_base64"] and sha(raw)==r["payload_sha256"])
            digest=sha(b"pocket.lattice.l05.payload-chain.v1"+bytes([0])+frame(entity)+struct.pack(">Q",seq)
                +frame(r["revision_id"].encode("utf-8"))+struct.pack(">Q",len(raw))+hashlib.sha256(raw).digest()
                +bytes.fromhex(r["previous_entry_sha256"]))
            require(digest==r["entry_sha256"] and lo<seq<=hi)
            row_key=canon(r)
            if seq in rows:require(rows[seq][0]==row_key)
            else:rows[seq]=(row_key,r,len(raw))
            rid=r["revision_id"];require(rid not in rev or rev[rid]==seq);rev[rid]=seq
            data.append(seq)
        cache[segment["segment_id"]]=tuple(data)
    require(len(rows)==hi-lo)
    prior=c["anchor"]["entry_sha256"];pseq=lo
    for seq,(_,r,size) in sorted(rows.items()):
        require(seq==pseq+1 and r["previous_entry_sha256"]==prior)
        pseq=seq;prior=r["entry_sha256"]
    require(pseq==hi)
    for s in c["segments"]:
        anchor=s["chain"]["anchor"];pred=c["anchor"]["entry_sha256"] if anchor["sequence"]==lo else rows[anchor["sequence"]][1]["entry_sha256"]
        require(anchor["entry_sha256"]==pred)
    return rows,cache
def sparse_ranges(points,lo,hi):
    cursor=lo;gaps=[]
    for x in sorted(points):
        if x>cursor:gaps.append([cursor,x-1])
        cursor=x+1
    if cursor<=hi:gaps.append([cursor,hi])
    return gaps
def derive(c,rows,cache):
    start=c["anchor"]["sequence"];end=c["expected_end"];anchor=c["anchor"]["entry_sha256"]
    counts=Counter(x for s in c["segments"] for x in cache[s["segment_id"]])
    retained=sorted(counts);missing=sparse_ranges(retained,start+1,end)
    qualified=len(retained);missing_count=sum(hi-lo+1 for lo,hi in missing)
    require(qualified+missing_count==end-start)
    # Global original is complete; retained rows are exact subsets of that
    # validated chain. Consecutive surviving coordinates still link exactly.
    groups=[]
    for seq in retained:
        r=rows[seq][1]
        if groups and seq==groups[-1][-1]+1:
            require(r["previous_entry_sha256"]==rows[groups[-1][-1]][1]["entry_sha256"]);groups[-1].append(seq)
        else:groups.append([seq])
    spans=[]
    for j,g in enumerate(groups):
        first,last=g[0],g[-1]
        anchored=j==0 and first==start+1 and rows[first][1]["previous_entry_sha256"]==anchor
        spans.append(dict(start=first,end=last,count=len(g),anchored_to_expected=anchored,
                          first_entry_sha256=rows[first][1]["entry_sha256"],last_entry_sha256=rows[last][1]["entry_sha256"]))
    prefix=spans[0]["count"] if spans and spans[0]["anchored_to_expected"] else 0
    anchored=dict(start=start+1 if prefix else None,end=start+prefix if prefix else None,
                  count=prefix,last_entry_sha256=rows[start+prefix][1]["entry_sha256"] if prefix else anchor)
    unresolved=[]
    for segment in sorted(c["segments"],key=lambda s:s["segment_id"]):
        a=segment["chain"]["anchor"];seq=a["sequence"]
        if seq==start:require(a["entry_sha256"]==anchor)
        elif seq not in counts:
            unresolved.append(dict(segment_id=segment["segment_id"],sequence=seq,reason="UNSUPPLIED_QUALIFIED_ANCHOR"))
        else:require(a["entry_sha256"]==rows[seq][1]["entry_sha256"])
    full=prefix==end-start and not unresolved
    all_counts=dict(expected_coordinates=end-start,supplied_rows=sum(counts.values()),
        supplied_payload_bytes=sum(rows[x][2]*n for x,n in counts.items()),supplied_unique_coordinates=qualified,
        locally_complete_unique_coordinates=qualified,overlap_extra_rows=sum(n-1 for n in counts.values()),
        agreeing_overlap_coordinates=sum(n>1 for n in counts.values()),contested_coordinates=0,
        qualified_unique_coordinates=qualified,supplied_missing_coordinates=missing_count,
        qualified_missing_coordinates=missing_count,globally_anchored_coordinates=prefix)
    return all_counts,anchored,spans,missing,unresolved,full
def verify_detached(c,r,h,removed,rows,cache):
    counts,prefix,spans,gaps,unresolved,complete=derive(c,rows,cache)
    require(r["counts"]==counts and r["anchored_prefix"]==prefix and r["verified_spans"]==spans
            and r["supplied_missing_ranges"]==r["qualified_missing_ranges"]==gaps
            and r["unresolved_segment_anchors"]==unresolved and r["complete_relative_to_expected_anchor"] is complete
            and r["all_segments_complete"] is True and not r["contested_coordinates"]
            and not r["overlap_conflicts"] and not r["revision_id_conflicts"] and not r["adjacent_link_mismatches"]
            and not r["segment_anchor_mismatches"])
    start=c["anchor"]["sequence"]
    want=None if complete else dict(sequence=start+prefix["count"]+1,reason="MISSING_COORDINATE")
    require(r["first_break"]==want)
    require(r["source_completeness_verified"] is False and r["source_authenticity_verified"] is False)
    return dict(omitted_segment_ids=list(removed),detached_request_sha256=sha(canon(c)),c_stdout_sha256=h,
                retained_segment_count=len(c["segments"]),qualified_coordinate_count=counts["qualified_unique_coordinates"],
                qualified_missing_ranges=gaps,anchored_prefix=prefix,verified_spans=spans,counts=counts,
                complete_relative_to_expected_anchor=complete,unresolved_segment_anchor_count=len(unresolved),
                unresolved_segment_anchor_coordinates=sorted(x["sequence"] for x in unresolved),
                source_completeness_verified=False)
def audit(q):
    require(type(q) is dict and set(q)=={"left_request","right_request","left_expected_anchor","right_expected_anchor",
        "left_stdout_sha256","right_stdout_sha256"} and len(canon(q))<=MAX_INPUT)
    parts=[]
    for side in ("left","right"):
        c=q[side+"_request"];a=q[side+"_expected_anchor"];pin=q[side+"_stdout_sha256"]
        require(type(c) is dict and len(canon(c))<=6*1024*1024 and type(a) is dict and set(a)=={"sequence","entry_sha256"}
                and type(a["sequence"]) is int and 0<=a["sequence"]<=(1<<53)-1
                and type(a["entry_sha256"]) is str and re.fullmatch("[0-9a-f]{64}",a["entry_sha256"]) is not None
                and canon(a)==canon(c.get("anchor")) and type(pin) is str and re.fullmatch("[0-9a-f]{64}",pin) is not None)
        parts.append((c,pin))
    require(type(parts[0][0]["entity_id"]) is str and parts[0][0]["entity_id"]==parts[1][0]["entity_id"]
            and parts[0][0]["anchor"]["sequence"]!=parts[1][0]["anchor"]["sequence"])
    parts.sort(key=lambda x:x[0]["anchor"]["sequence"])
    source=pinned();verified=[]
    with tempfile.TemporaryDirectory(prefix="l05-cross-anchor-") as tmp:
        root=Path(tmp)
        for f,b in source:
            path=root/f;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b)
        for c,pin in parts:
            receipt,h=evaluate(root,c)
            require(h==pin and receipt["complete_relative_to_expected_anchor"] is True and receipt["all_segments_complete"] is True)
            rows,cache=original_rows(c)
            # Reuse previously reviewed independent exact full-coordinate
            # conservation, overlap-copy and anchored span verification.
            proof=verify_detached(c,receipt,h,(),rows,cache)
            require(proof["complete_relative_to_expected_anchor"] is True and proof["qualified_coordinate_count"]==len(rows))
            verified.append((c,pin,rows))
    (early,ep,er),(late,lp,lr)=verified
    eend=early["expected_end"];la=late["anchor"]["sequence"];lend=late["expected_end"]
    match=None if la>eend else er[la][1]["entry_sha256"]==late["anchor"]["entry_sha256"]
    prior=None if la>eend else er[la][1]["entry_sha256"]
    coords=sorted(er.keys()&lr.keys());require(len(coords)==max(0,min(eend,lend)-la))
    payload_equal=entry_equal=0;first=None;first_payload_difference=None
    for seq in coords:
        a,b=er[seq][1],lr[seq][1]
        same_payload=base64.b64decode(a["payload_base64"],validate=True)==base64.b64decode(b["payload_base64"],validate=True)
        same_entry=er[seq][0]==lr[seq][0]
        require(not same_entry or same_payload)
        payload_equal+=same_payload;entry_equal+=same_entry
        if not same_entry and first is None:
            first=dict(sequence=seq,earlier_entry_sha256=a["entry_sha256"],later_entry_sha256=b["entry_sha256"],
                earlier_payload_sha256=a["payload_sha256"],later_payload_sha256=b["payload_sha256"],payload_equal=same_payload)
        if not same_payload and first_payload_difference is None:first_payload_difference=seq
    # Same revision ID at different coordinates is a cross-window collision,
    # even if each window is internally complete. Never choose or combine.
    eri={v[1]["revision_id"]:k for k,v in er.items()};lri={v[1]["revision_id"]:k for k,v in lr.items()}
    collisions=[dict(revision_sha256=sha(k.encode("utf-8")),earlier_sequence=eri[k],later_sequence=lri[k])
                for k in eri.keys()&lri.keys() if eri[k]!=lri[k]]
    collisions.sort(key=lambda x:(x["earlier_sequence"],x["later_sequence"],x["revision_sha256"]))
    if match is None:classification="gap_unverified"
    elif not match:classification="anchor_mismatch"
    elif first is not None:classification="overlap_divergence"
    elif collisions:classification="cross_window_revision_conflict"
    elif not lr:classification="linked_anchor_only"
    elif la==eend:classification="linked_adjacency"
    else:classification="linked_overlap"
    geometry="later_contained" if lend<=eend else "later_extends"
    result=dict(schema="pocket.lattice.l05.cross_anchor_window_coherence.v1",request_sha256=sha(canon(q)),
        entity_sha256=sha(early["entity_id"].encode("utf-8")),earlier=dict(anchor=early["anchor"],expected_end=eend,
            coordinate_count=len(er),c_stdout_sha256=ep),
        later=dict(anchor=late["anchor"],expected_end=lend,coordinate_count=len(lr),c_stdout_sha256=lp),
        classification=classification,geometry=geometry,later_anchor_matches_earlier=match,
        earlier_entry_at_later_anchor_sha256=prior,unverified_gap_coordinate_count=max(0,la-eend),
        overlap=dict(start=coords[0] if coords else None,end=coords[-1] if coords else None,coordinate_count=len(coords),
            equal_payload_count=payload_equal,different_payload_count=len(coords)-payload_equal,equal_entry_count=entry_equal,
            different_entry_count=len(coords)-entry_equal,first_entry_difference=first,first_payload_difference_sequence=first_payload_difference),
        cross_window_revision_conflict_count=len(collisions),cross_window_revision_conflict_witnesses=collisions[:8],
        omitted_conflict_witnesses=max(0,len(collisions)-8),merged_chain_emitted=False,source_truth_verified=False,
        source_authenticity_verified=False,source_completeness_verified=False,deletion_verified=False)
    require(len(canon(result))+1<=1024*1024)
    return result
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
        q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique,parse_int=integer,parse_float=nope,parse_constant=nope)
        out=canon(audit(q))+b"\n"
    except PinError:
        print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,struct.error,subprocess.TimeoutExpired):
        print('{"error":"INVALID_CROSS_ANCHOR_WINDOW"}',file=sys.stderr);return 2
    sys.stdout.buffer.write(out);return 0
if __name__=="__main__":raise SystemExit(main())
