"""L17-B: bounded read-only metadata impact reachability over a valid declared lineage."""
from collections import deque
import json
import re
import sys

from portable_lattice.l17.provenance_dag import audit

MAX_BYTES=2*1024*1024
MAX_NODES_PER_TYPE=512
MAX_EDGES=4096
MAX_CHANGES=32
MAX_WITNESS_NODES=50000
MAX_OUTPUT_BYTES=8*1024*1024
DIGEST=re.compile(r"[0-9a-f]{64}")
ERROR={"error":{"code":"INVALID_INPUT","message":"Expected valid bounded graph and change declarations."}}
GRAPH_ERROR={"error":{"code":"INVALID_GRAPH","message":"Declared graph failed integrity audit; no reachability result."}}


class InvalidGraph(ValueError):
    pass


def _check(condition):
    if not condition:
        raise ValueError("invalid graph or change envelope")


def _arr(value,limit):
    _check(type(value) is list and len(value)<=limit)
    return value


def _id(value):
    _check(type(value) is str and value.strip() and len(value)<=256)
    _check(len(value.encode("utf-8","strict"))<=1024)
    return value


def _dict(value,keys):
    _check(type(value) is dict and value.keys()==set(keys))
    return value


def _digest(value):
    _check(type(value) is str and DIGEST.fullmatch(value) is not None)
    return value


def _node(typed):
    return {"type":typed[0],"id":typed[1]}


def _bfs(adj,start):
    """Deterministic shortest edge distances and predecessor tree, sorted neighbors."""
    before={start:None}
    queue=deque([start])
    while queue:
        u=queue.popleft()
        for v in adj[u]:
            if v not in before:
                before[v]=u
                queue.append(v)
    return before


def _path(previous,target):
    result=[]
    while target is not None:
        result.append(target)
        target=previous[target]
    return list(reversed(result))


def impact(datasets,steps,changes):
    """Reachability only over declared metadata; does not invalidate data or run steps."""
    _arr(datasets,MAX_NODES_PER_TYPE);_arr(steps,MAX_NODES_PER_TYPE)
    edges=0
    for s in steps:
        _dict(s,("step_id","inputs","outputs"))
        edges+=len(_arr(s["inputs"],256))+len(_arr(s["outputs"],256))
        _check(edges<=MAX_EDGES)
    # Treat non-structurally valid graphs as a hard stop. No traversal for invalid graph.
    qualified=audit(datasets,steps)
    if qualified["valid"] is not True:
        raise InvalidGraph("invalid declared graph")
    inventory={d["dataset_id"]:d["sha256"] for d in qualified["dataset_claims"]}
    desired={}
    for c in _arr(changes,MAX_CHANGES):
        _dict(c,("dataset_id","before_sha256","after_sha256"))
        id=_id(c["dataset_id"])
        old,new=_digest(c["before_sha256"]),_digest(c["after_sha256"])
        _check(id in inventory and id not in desired and old==inventory[id] and old!=new)
        desired[id]={"before_sha256":old,"after_sha256":new}
    _check(bool(desired))
    adj={("dataset",id):[] for id in inventory}
    adj.update({("step",s["step_id"]):[] for s in qualified["step_claims"]})
    undirected={n:[] for n in adj}
    for s in qualified["step_claims"]:
        sn=("step",s["step_id"])
        for id in s["inputs"]:
            a,b=("dataset",id),sn
            adj[a].append(b);undirected[a].append(b);undirected[b].append(a)
        for id in s["outputs"]:
            a,b=sn,("dataset",id)
            adj[a].append(b);undirected[a].append(b);undirected[b].append(a)
    for n in adj:
        adj[n].sort();undirected[n].sort()
    per=[];ancestors={};weak=set();witness_nodes=0
    for seed in sorted(desired):
        start=("dataset",seed)
        predecessors=_bfs(adj,start)
        weak.update(_bfs(undirected,start))
        downstream=[]
        for type,id in sorted(predecessors):
            if type!="dataset" or id==seed:
                continue
            path=_path(predecessors,("dataset",id))
            witness_nodes+=len(path)
            _check(witness_nodes<=MAX_WITNESS_NODES)
            # Edges alternate dataset -> step (input) and step -> dataset (output).
            roles=["input" if a[0]=="dataset" else "output" for a in path[:-1]]
            if len(path)%2!=1 or any(a[0]==b[0] for a,b in zip(path,path[1:])):
                raise RuntimeError("invalid alternating typed witness")
            downstream.append({"dataset_id":id,"distance_edges":len(path)-1,
                               "witness_nodes":[_node(n) for n in path],"edge_roles":roles})
            ancestors.setdefault(id,set()).add(seed)
        per.append({"seed_dataset_id":seed,**desired[seed],"downstream":downstream})
    affected=sorted(ancestors)
    seeds=sorted(desired)
    not_reached=sorted(set(inventory)-set(affected)-set(seeds))
    disconnected=sorted(id for id in inventory if ("dataset",id) not in weak)
    related=sorted(set(not_reached)-set(disconnected))
    return {"schema":"pocket.lattice.l17-b.declared_lineage_impact.v1",
            "scope":"supplied_valid_declared_metadata_only","graph_claims_sha256":qualified["claims_sha256"],
            "graph_counts":qualified["counts"],"graph_integrity_valid":True,
            "actual_invalidation_verified":False,"execution_performed":False,
            "actual_file_or_dataset_changed":False,"source_completeness_verified":False,
            "seed_dataset_ids":seeds,"per_change":per,
            "affected_dataset_ids":affected,"affected_nonseed_dataset_ids":sorted(set(affected)-set(seeds)),
            "combined_affected":[{"dataset_id":id,"changed_ancestor_dataset_ids":sorted(ancestors[id]),
                                  "multiple_changed_ancestors":len(ancestors[id])>1} for id in affected],
            "not_reached_nonseed_dataset_ids":not_reached,
            "disconnected_dataset_ids":disconnected,"weakly_related_not_reached_dataset_ids":related,
            "witness_nodes_total":witness_nodes}


def _object(pairs):
    obj={}
    for k,v in pairs:
        _check(k not in obj)
        obj[k]=v
    return obj


def _number(_):
    raise ValueError("unexpected numeric input")


def run(raw):
    _check(type(raw) is bytes and len(raw)<=MAX_BYTES)
    req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_object,
                   parse_int=_number,parse_float=_number,parse_constant=_number)
    _dict(req,("datasets","steps","changes"))
    return impact(**req)


def main():
    try:
        result=run(sys.stdin.buffer.read(MAX_BYTES+1))
        payload=json.dumps(result,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode("ascii")
        _check(len(payload)<=MAX_OUTPUT_BYTES)
    except InvalidGraph:
        print(json.dumps(GRAPH_ERROR,sort_keys=True,separators=(",",":")),file=sys.stderr)
        return 2
    except (ValueError,RecursionError,OverflowError,TypeError):
        print(json.dumps(ERROR,sort_keys=True,separators=(",",":")),file=sys.stderr)
        return 2
    sys.stdout.buffer.write(payload+b"\n")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
