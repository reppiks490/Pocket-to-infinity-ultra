"""L11-B — fixed-config group-locked partition continuity between two snapshots."""
import hashlib,json,sys
from pathlib import Path
from collections import defaultdict
PIN="3896aa041aad416c8389b14b11b05bc784e1af60572fe972a670021195221e59"
PARENT_ZIP_SHA256="96596a1cd28550393b39484bbd87ab5000ec941b5735e339c2e4f14ad543952f"
if hashlib.sha256((Path(__file__).resolve().parents[1]/"group_split.py").read_bytes()).hexdigest()!=PIN:
    raise ValueError("reviewed_dependency_mismatch")
from portable_lattice.l11 import group_split

MAX_ROWS=10000
MAX_INPUT_BYTES=4*1024*1024

def _keys(v,k):
    if type(v) is not dict or set(v)!=k:raise ValueError("invalid_schema")
def _canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode("ascii")
def _sha(v):return hashlib.sha256(_canon(v)).hexdigest()
def _text(v):
    if type(v) is not str or not v.strip() or len(v)>256 or any(0xD800<=ord(c)<=0xDFFF for c in v):
        raise ValueError("invalid_label")
def _rows(rows,budget):
    if type(rows) is not list or len(rows)>MAX_ROWS:raise ValueError("invalid_rows")
    for r in rows:
        _keys(r,{"record_id","group_id"});_text(r["record_id"]);_text(r["group_id"])
        budget-=len(_canon(r))+1
        if budget<0:raise ValueError("input_too_large")
    return budget
def _side(m):
    records=defaultdict(list);groups=defaultdict(list)
    for r in m["assignments"]:records[r["partition"]].append(r["record_id"])
    for g in m["groups"]:groups[g["partition"]].append(g["group_id"])
    witnesses=[]
    for part in m["partitions"]:
        label=part["partition"];rs=sorted(records[label]);gs=sorted(groups[label])
        if len(rs)!=part["record_count"] or len(gs)!=part["group_count"]:raise ValueError("partition_count_mismatch")
        witnesses.append({**part,"record_ids_sha256":_sha(rs),"group_ids_sha256":_sha(gs)})
    if sum(x["record_count"] for x in witnesses)!=m["counts"]["records"] or sum(x["group_count"] for x in witnesses)!=m["counts"]["groups"]:
        raise ValueError("partition_conservation_mismatch")
    return {"manifest":m,"manifest_sha256":_sha(m),"partition_witnesses":witnesses}
def audit(spec:dict)->dict:
    _keys(spec,{"before","after","salt","partitions"})
    b,a,salt,parts=spec["before"],spec["after"],spec["salt"],spec["partitions"]
    _text(salt)
    if type(parts) is not list or not 1<=len(parts)<=32:raise ValueError("invalid_partitions")
    for p in parts:
        _keys(p,{"partition","weight"});_text(p["partition"])
        if type(p["weight"]) is not int or not 1<=p["weight"]<=1000000:raise ValueError("invalid_weight")
    _rows(a,_rows(b,MAX_INPUT_BYTES))
    if len(_canon(spec))>MAX_INPUT_BYTES:raise ValueError("input_too_large")
    bm=group_split.split(b,salt,parts);am=group_split.split(a,salt,parts)
    if bm["config_sha256"]!=am["config_sha256"]:raise ValueError("inconsistent_config")
    bg={x["group_id"]:x for x in bm["groups"]};ag={x["group_id"]:x for x in am["groups"]}
    br={x["record_id"]:x for x in bm["assignments"]};ar={x["record_id"]:x for x in am["assignments"]}
    group_shared=[];group_changed=[]
    for g in sorted(bg.keys()&ag.keys()):
        old,new=bg[g],ag[g]
        stable=old["partition"]==new["partition"] and old["group_sha256"]==new["group_sha256"]
        group_shared.append({"group_id":g,"before_records":old["record_count"],"after_records":new["record_count"],
                             "before_partition":old["partition"],"after_partition":new["partition"],"stable_assignment":stable})
        if not stable:group_changed.append(g)
    record_added=sorted(ar.keys()-br.keys());record_removed=sorted(br.keys()-ar.keys())
    group_added=sorted(ag.keys()-bg.keys());group_removed=sorted(bg.keys()-ag.keys())
    stable_records=[];moved_same=[];moved_diff=[];same_group_changed=[]
    for rid in sorted(br.keys()&ar.keys()):
        old,new=br[rid],ar[rid]
        group_same=old["group_id"]==new["group_id"];part_same=old["partition"]==new["partition"]
        witness={"record_id":rid,"before_group":old["group_id"],"after_group":new["group_id"],
                 "before_partition":old["partition"],"after_partition":new["partition"]}
        if group_same and part_same:stable_records.append(rid)
        elif group_same:same_group_changed.append(witness)
        elif part_same:moved_same.append(witness)
        else:moved_diff.append(witness)
    shared_count=sum(map(len,(stable_records,moved_same,moved_diff,same_group_changed)))
    if len(br)!=len(record_removed)+shared_count or len(ar)!=len(record_added)+shared_count:
        raise ValueError("record_conservation_mismatch")
    if len(bg)!=len(group_removed)+len(group_shared) or len(ag)!=len(group_added)+len(group_shared):
        raise ValueError("group_conservation_mismatch")
    return {"schema":"pocket-lattice-l11-stability-v1","reviewed_parent_sha256":PIN,"parent_zip_sha256":PARENT_ZIP_SHA256,
            "config_sha256":bm["config_sha256"],"before":_side(bm),"after":_side(am),
            "records":{"added":record_added,"removed":record_removed,"stable_membership":stable_records,
                       "moved_group_same_partition":moved_same,"moved_group_changed_partition":moved_diff,
                       "same_group_partition_changed":same_group_changed,"counts":{"before":len(br),"after":len(ar),"shared":shared_count,
                       "added":len(record_added),"removed":len(record_removed),"stable_membership":len(stable_records),
                       "moved_group_same_partition":len(moved_same),"moved_group_changed_partition":len(moved_diff),"same_group_partition_changed":len(same_group_changed)}},
            "groups":{"added":group_added,"removed":group_removed,"shared":group_shared,"changed_assignment":group_changed,
                      "counts":{"before":len(bg),"after":len(ag),"shared":len(group_shared),"added":len(group_added),"removed":len(group_removed),"changed_assignment":len(group_changed)}},
            "shared_group_assignment_stable":not group_changed and not same_group_changed}
def _unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("duplicate_json_key")
        d[k]=v
    return d
def _int(s):
    if len(s)>8:raise ValueError("integer_too_large")
    return int(s)
def _other(_):raise ValueError("unexpected_numeric")
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT_BYTES+1)
        if len(raw)>MAX_INPUT_BYTES:raise ValueError("input_too_large")
        r=audit(json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_unique,parse_int=_int,parse_float=_other,parse_constant=_other))
    except (UnicodeError,RecursionError,json.JSONDecodeError):r={"error":"invalid_json"};status=2
    except ValueError:r={"error":"invalid_stability_request"};status=2
    else:status=0
    print(_canon(r).decode("ascii"));return status
if __name__=="__main__":raise SystemExit(main())

