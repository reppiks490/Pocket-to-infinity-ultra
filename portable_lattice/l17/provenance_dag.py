"""Offline declared dataset lineage graph integrity audit."""
import collections
import heapq
import hashlib
import json
import re
import sys

MAX_NODES_PER_TYPE=10_000
MAX_REFS_PER_ROLE=256
MAX_EDGES=50_000
MAX_ID=256
MAX_INPUT_BYTES=4*1024*1024
DIGEST=re.compile(r'[0-9a-f]{64}')


def _id(v):
    if (type(v) is not str or not v.strip() or len(v)>MAX_ID
        or any(0xD800<=ord(c)<=0xDFFF for c in v)):
        raise ValueError('Invalid ID.')
    return v


def _array(v,bound):
    if type(v) is not list or len(v)>bound:
        raise ValueError('Expected bounded array.')
    return v


def _refs(v):
    result=[_id(x) for x in _array(v,MAX_REFS_PER_ROLE)]
    if len(result)!=len(set(result)):raise ValueError('Duplicate reference within role.')
    return sorted(result)


def _node(n):
    return dict(type=n[0],id=n[1])


def _finish_order(adjacency):
    seen=set(); order=[]
    for root in sorted(adjacency):
        if root in seen:continue
        seen.add(root)
        stack=[(root,iter(adjacency[root]))]
        while stack:
            current,neighbors=stack[-1]
            nxt=next(neighbors,None)
            if nxt is None:
                stack.pop();order.append(current)
            elif nxt not in seen:
                seen.add(nxt);stack.append((nxt,iter(adjacency[nxt])))
    return order


def _cycles(adjacency,reverse):
    seen=set(); cyclic=[]
    for root in reversed(_finish_order(adjacency)):
        if root in seen:continue
        seen.add(root); component={root}; stack=[root]
        while stack:
            u=stack.pop()
            for v in reverse[u]:
                if v not in seen:
                    seen.add(v);component.add(v);stack.append(v)
        if len(component)>1 or root in adjacency[root]:
            ordered=sorted(component)
            # Pick lexicographically first internal outgoing neighbor of smallest node,
            # then deterministic BFS back to that node to construct a closed edge witness.
            start=ordered[0]
            first=next(v for v in adjacency[start] if v in component)
            previous={first:None}; queue=collections.deque([first])
            while start not in previous:
                u=queue.popleft()
                for v in adjacency[u]:
                    if v in component and v not in previous:
                        previous[v]=u; queue.append(v)
            path=[]; u=start
            while u is not None:
                path.append(u);u=previous[u]
            witness=[start]+list(reversed(path))
            cyclic.append((ordered,dict(nodes=[_node(n) for n in ordered],
                                        witness=[_node(n) for n in witness])))
    return [r for _,r in sorted(cyclic,key=lambda x:x[0])]


def _topological(adjacency,reverse):
    degree={n:len(v) for n,v in reverse.items()}
    todo=[n for n,d in degree.items() if not d]
    heapq.heapify(todo);order=[]
    while todo:
        u=heapq.heappop(todo);order.append(u)
        for v in adjacency[u]:
            degree[v]-=1
            if not degree[v]:heapq.heappush(todo,v)
    return order


def audit(datasets,steps):
    """Audit only supplied declarations; never read any path or execute a step."""
    inventory={}; digests={}
    for d in _array(datasets,MAX_NODES_PER_TYPE):
        if type(d) is not dict or d.keys()!={'dataset_id','sha256','kind'}:
            raise ValueError('Invalid dataset declaration.')
        id=_id(d['dataset_id'])
        digest=d['sha256'];kind=d['kind']
        if (id in inventory or type(digest) is not str or DIGEST.fullmatch(digest) is None
            or type(kind) is not str or kind not in ('external','generated')):
            raise ValueError('Duplicate dataset or invalid kind/digest.')
        inventory[id]=kind;digests[id]=digest
    declarations={}; declared_edges=0
    for s in _array(steps,MAX_NODES_PER_TYPE):
        if type(s) is not dict or s.keys()!={'step_id','inputs','outputs'}:
            raise ValueError('Invalid step declaration.')
        id=_id(s['step_id'])
        if id in declarations:raise ValueError('Duplicate step.')
        ins,outs=_refs(s['inputs']),_refs(s['outputs'])
        declared_edges+=len(ins)+len(outs)
        if declared_edges>MAX_EDGES:raise ValueError('Too many declared references.')
        declarations[id]=(ins,outs)
    nodes={('dataset',id):[] for id in inventory}
    nodes.update({('step',id):[] for id in declarations})
    reverse={n:[] for n in nodes}
    producers=collections.defaultdict(list)
    missing=[];known_edges=0
    for sid,(ins,outs) in sorted(declarations.items()):
        step=('step',sid)
        for role,ids in (('input',ins),('output',outs)):
            for did in ids:
                if did not in inventory:
                    missing.append(dict(step_id=sid,role=role,dataset_id=did));continue
                dataset=('dataset',did)
                if role=='input': a,b=dataset,step
                else:
                    a,b=step,dataset
                    producers[did].append(sid)
                nodes[a].append(b);reverse[b].append(a);known_edges+=1
    for n in nodes:
        nodes[n].sort();reverse[n].sort()
    multiple=[]; external=[]; undeclared=[]
    for did,kind in sorted(inventory.items()):
        ids=producers[did]
        if len(ids)>1:multiple.append(dict(dataset_id=did,step_ids=ids))
        if kind=='external' and ids:external.append(dict(dataset_id=did,step_ids=ids))
        if kind=='generated' and not ids:undeclared.append(did)
    cycles=_cycles(nodes,reverse)
    valid=not any((missing,multiple,external,undeclared,cycles))
    order=_topological(nodes,reverse) if valid else None
    dataset_claims=[dict(dataset_id=id,kind=inventory[id],sha256=digests[id]) for id in sorted(inventory)]
    step_claims=[dict(step_id=id,inputs=declarations[id][0],outputs=declarations[id][1])
                 for id in sorted(declarations)]
    canonical=json.dumps(dict(datasets=dataset_claims,steps=step_claims),sort_keys=True,
                         ensure_ascii=False,separators=(',',':')).encode('utf-8')
    return dict(valid=valid,dataset_claims=dataset_claims,step_claims=step_claims,
                claims_sha256=hashlib.sha256(b'pocket-lattice-l17-claims-v1\x00'+canonical).hexdigest(),
                missing_references=missing,multiple_producers=multiple,
                external_producer_violations=external,undeclared_producer_dataset_ids=undeclared,
                cycle_components=cycles,topological_order=None if order is None else [_node(n) for n in order],
                step_order=None if order is None else [n[1] for n in order if n[0]=='step'],
                counts=dict(datasets=len(inventory),steps=len(declarations),
                            external_datasets=sum(k=='external' for k in inventory.values()),
                            generated_datasets=sum(k=='generated' for k in inventory.values()),
                            declared_edges=declared_edges,known_edges=known_edges,missing_edges=len(missing),
                            multiple_producer_datasets=len(multiple),external_producer_datasets=len(external),
                            undeclared_producer_datasets=len(undeclared),cyclic_components=len(cycles),
                            cycle_witness_edges=sum(len(c['witness'])-1 for c in cycles)))


def _object(pairs):
    result={}
    for k,v in pairs:
        if k in result:raise ValueError('Duplicate JSON key.')
        result[k]=v
    return result


def _number(_):raise ValueError('Number not permitted.')


def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT_BYTES+1)
        if len(raw)>MAX_INPUT_BYTES:raise ValueError('Input exceeds limit.')
        req=json.loads(raw.decode('utf-8'),object_pairs_hook=_object,parse_int=_number,
                       parse_float=_number,parse_constant=_number)
        if type(req) is not dict or req.keys()!={'datasets','steps'}:raise ValueError('Invalid envelope.')
        result=audit(**req)
    except (ValueError,RecursionError):
        print('{"error":{"code":"INVALID_INPUT","message":"Expected a valid L17 lineage audit request."}}',file=sys.stderr)
        return 2
    print(json.dumps(result,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False))
    return 0

if __name__=='__main__':raise SystemExit(main())
