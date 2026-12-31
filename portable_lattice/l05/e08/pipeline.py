"""E08: qualified revision sequence heads to declared lineage reachability."""
import hashlib,json,sys
from pathlib import Path
PINS={
 "portable_lattice/l05/revision_audit.py":"d5816edccc7fc71006387f957174c8565157c07d0adf86ade8ae879f996711e5",
 "portable_lattice/l05/continuity/continuity.py":"9b27d2d3ca5f0fb85a706462ad3eb8cc3c77bcac36445233a95f14002167e1da",
 "portable_lattice/l17/provenance_dag.py":"ae966054e98e7fceaee2b89630af0ea2c84164eec0397fdefc7c7ad7778289a6",
 "portable_lattice/l17/impact/lineage_impact.py":"f644742f2a0300cd4009fb9fd6148326689aaff7714f09ef7b24911cab0c6740",
}
ZIP_PINS={"L05-B":"4e03653601c2ffc96c9617340534f9d95292b013e2ff162136c319289345540e","L17-B":"ca1cb31aebce0d9f640db42515d86f45067857990f5a98e60a24225b0b7c8218"}
_root=Path(__file__).resolve().parents[3]
for _name,_pin in PINS.items():
    if hashlib.sha256((_root/_name).read_bytes()).hexdigest()!=_pin:raise ValueError("reviewed_dependency_mismatch")
from portable_lattice.l05.continuity import continuity
from portable_lattice.l17 import provenance_dag
from portable_lattice.l17.impact import lineage_impact

MAX_INPUT_BYTES=4*1024*1024
MAX_OUTPUT_BYTES=32*1024*1024
def _keys(v,k):
    if type(v) is not dict or set(v)!=k:raise ValueError("invalid_schema")
def _arr(v,n):
    if type(v) is not list or len(v)>n:raise ValueError("invalid_array")
    return v
def _label(v):
    if type(v) is not str or not v.strip() or len(v)>256:raise ValueError("invalid_identifier")
    try:
        if len(v.encode("utf-8","strict"))>1024:raise ValueError("invalid_identifier")
    except UnicodeEncodeError:raise ValueError("invalid_identifier") from None
    return v
def _canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode("ascii")
def _sha(v):return hashlib.sha256(_canon(v)).hexdigest()
def _head(rows,entity,seq):
    found={(r["revision_id"],r["payload_sha256"]) for r in rows if r["entity_id"]==entity and r["sequence"]==seq}
    if len(found)!=1:raise ValueError("head_unavailable_or_conflicted")
    rid,digest=next(iter(found));return {"sequence":seq,"revision_id":rid,"payload_sha256":digest}
def audit(spec:dict)->dict:
    _keys(spec,{"before","after","before_windows","after_windows","mapping","datasets","steps"})
    b=spec["before"];a=spec["after"];bw=spec["before_windows"];aw=spec["after_windows"]
    _arr(b,10000);_arr(a,10000);_arr(bw,32);_arr(aw,32)
    if not bw or not aw:raise ValueError("explicit_nonempty_windows")
    # Continuity calls the reviewed L05 auditor independently for each window.
    c=continuity.audit(b,a,bw,aw)
    old={w["entity_id"]:(w["start"],w["end"]) for w in bw}
    new={w["entity_id"]:(w["start"],w["end"]) for w in aw}
    if old.keys()!=new.keys() or any(old[e][0]!=new[e][0] or old[e][1]>new[e][1] for e in old):
        raise ValueError("window_scope_changed_or_truncated")
    for snap in ("before_audit","after_audit"):
        r=c[snap]
        if r["revision_id_conflicts"] or any(e["missing_ranges"] or e["conflicted_sequences"] for e in r["entities"]):
            raise ValueError("unqualified_snapshot")
    if c["coordinate_conflicts"] or c["revision_identity_conflicts"] or any(c["categories"][k] for k in
        ("missing_in_overlap","outside_later_window","earlier_extension","newly_declared_entity","new_variant_at_prior_coordinate","prior_gap_newly_observed")):
        raise ValueError("unqualified_continuity")
    mapping={}
    for m in _arr(spec["mapping"],32):
        _keys(m,{"entity_id","dataset_id"});e=_label(m["entity_id"]);d=_label(m["dataset_id"])
        if e in mapping or d in mapping.values():raise ValueError("non_unique_mapping")
        mapping[e]=d
    if mapping.keys()!=old.keys():raise ValueError("mapping_entity_mismatch")
    datasets=_arr(spec["datasets"],512);steps=_arr(spec["steps"],512);edges=0
    for step in steps:
        _keys(step,{"step_id","inputs","outputs"});edges+=len(_arr(step["inputs"],256))+len(_arr(step["outputs"],256))
        if edges>4096:raise ValueError("too_many_edges")
    graph=provenance_dag.audit(datasets,steps)
    if graph["valid"] is not True:raise ValueError("invalid_graph")
    inventory={d["dataset_id"]:d["sha256"] for d in graph["dataset_claims"]}
    heads=[];changes=[]
    for e,d in sorted(mapping.items()):
        prior=_head(b,e,old[e][1]);later=_head(a,e,new[e][1])
        if inventory.get(d)!=prior["payload_sha256"]:raise ValueError("before_graph_head_mismatch")
        changed=prior["payload_sha256"]!=later["payload_sha256"]
        heads.append({"entity_id":e,"dataset_id":d,"before":prior,"after":later,
                      "status":"changed_payload" if changed else "unchanged_payload"})
        if changed:changes.append({"dataset_id":d,"before_sha256":prior["payload_sha256"],"after_sha256":later["payload_sha256"]})
    if len(_canon(spec))>MAX_INPUT_BYTES:raise ValueError("input_too_large")
    # The impact stage is not invoked unless every declared sequence and mapping gate passes.
    impact=lineage_impact.impact(datasets,steps,changes) if changes else None
    result={"schema":"pocket-lattice-e08-v1","scope":"declared_revision_heads_and_valid_lineage_only",
            "actual_invalidation_verified":False,"execution_performed":False,"source_completeness_verified":False,
            "component_sha256":dict(PINS),"zip_sha256":dict(ZIP_PINS),"request_sha256":_sha(spec),
            "continuity":c,"graph":graph,"heads":heads,"changes":changes,"traversal_performed":bool(changes),
            "impact":impact,"stage_sha256":{"continuity":_sha(c),"graph":_sha(graph),"impact":_sha(impact)}}
    if len(_canon(result))>MAX_OUTPUT_BYTES:raise ValueError("output_too_large")
    return result
def _unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError("duplicate_json_key")
        out[k]=v
    return out
def _int(s):
    if len(s)>17:raise ValueError("integer_too_large")
    return int(s)
def _other(_):raise ValueError("unexpected_numeric")
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT_BYTES+1)
        if len(raw)>MAX_INPUT_BYTES:raise ValueError("input_too_large")
        r=audit(json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_unique,parse_int=_int,parse_float=_other,parse_constant=_other))
    except (ValueError,RecursionError,UnicodeError,TypeError,OverflowError):
        r={"error":"unqualified_sequence_lineage_request"};status=2
    else:status=0
    sys.stdout.buffer.write(_canon(r)+b"\n");return status
if __name__=="__main__":raise SystemExit(main())

