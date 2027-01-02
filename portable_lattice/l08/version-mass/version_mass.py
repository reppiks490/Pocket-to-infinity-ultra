"""L08-V3-A: offline typed two-version category mass relocation."""
from collections import defaultdict
import hashlib
import json
import pathlib
import sys
import types

PINNED_SHA="c59e0b6c08d0a091e56973577ba83f6c73815799a64ab385aa1d91d557259bee"
PINNED_BYTES=6323
MAX_INPUT_BYTES=1024*1024
MAX_OUTPUT_BYTES=2*1024*1024
MAX_CATEGORIES=256
MAX_EDGES=2048
MAX_COUNT=(1<<63)-1
FIELDS={"source_vocab","target_vocab","before_version","after_version","cardinality","edges","counts"}
_PINNED=None

def _pinned_dependency(*,check_disk=False):
    """Verify literal bounded source bytes before compiling; no pyc or lookup."""
    global _PINNED
    if _PINNED is not None and not check_disk:return _PINNED
    path=pathlib.Path(__file__).resolve().parent.parent/"crosswalk.py"
    try:
        if path.is_symlink():raise ValueError("Pinned dependency must be literal.")
        with path.open("rb") as f:raw=f.read(PINNED_BYTES+1)
    except OSError:raise ValueError("Pinned dependency unavailable.") from None
    if len(raw)!=PINNED_BYTES or hashlib.sha256(raw).hexdigest()!=PINNED_SHA:
        raise ValueError("Pinned dependency mismatch.")
    if _PINNED is None:
        module=types.ModuleType("_pocket_l08_exact_pinned")
        module.__file__=str(path)
        # Only exact reviewed SHA-pinned bytes are compiled, once.
        exec(compile(raw,str(path),"exec"),module.__dict__)
        _PINNED=module
    return _PINNED

def encode(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")

def _tag(key):
    kind,value=key
    return {"type":kind,"value":str(value) if kind=="integer" else value}

def reconcile(request):
    """Compare mass under two explicit complete valid versions, never infer a map."""
    p=_pinned_dependency(check_disk=True)
    p._keys(request,FIELDS)
    if any(type(request[k]) is not list or not 1<=len(request[k])<=MAX_CATEGORIES
           for k in ("source_vocab","target_vocab")):
        raise ValueError("Vocabulary bounds.")
    src=p._vocab(request["source_vocab"]);dst=p._vocab(request["target_vocab"])
    before=p._version(request["before_version"]);after=p._version(request["after_version"])
    if before==after:raise ValueError("Distinct versions required.")
    if type(request["cardinality"]) is not str or request["cardinality"] not in ("one_to_one","many_to_one"):
        raise ValueError("Invalid cardinality.")
    edges=request["edges"];counts=request["counts"]
    if type(edges) is not list or not 1<=len(edges)<=MAX_EDGES:
        raise ValueError("Edge bounds.")
    if type(counts) is not list or len(counts)!=len(src):
        raise ValueError("Every source must have one explicit count.")
    mass={}
    for row in counts:
        p._keys(row,{"category","count"});a=p._typed(row["category"]);n=row["count"]
        if a not in src or a in mass or type(n) is not int or not 0<=n<=MAX_COUNT:
            raise ValueError("Invalid, unknown or duplicate count.")
        mass[a]=n
    if set(mass)!=src:raise ValueError("Unallocated source domain.")
    # All supplied edges are part of this explicit two-version exercise.
    # Pinned audit validates full coverage, cardinality, duplicate edges,
    # conflicts and unknown endpoints. Never use an unvalidated other version.
    for e in edges:
        p._keys(e,{"source","target","version"})
        if p._version(e["version"]) not in (before,after):
            raise ValueError("Unexpected third version.")
        p._typed(e["source"]);p._typed(e["target"])
    if len(encode(request))>MAX_INPUT_BYTES:raise ValueError("Input size cap.")
    shared={k:request[k] for k in ("source_vocab","target_vocab","cardinality","edges")}
    audits=[p.audit({**shared,"selected_version":v}) for v in (before,after)]
    if not all(a["valid"] and a["selected_version_present"] for a in audits):
        raise ValueError("Both selected maps must be present and valid.")
    maps=[{},{}]
    for e in edges:
        i=0 if e["version"]==before else 1
        a,b=p._typed(e["source"]),p._typed(e["target"])
        # Pinned validity independently implies these checks; fail closed.
        if a not in src or b not in dst or a in maps[i]:
            raise ValueError("Validated projection inconsistency.")
        maps[i][a]=b
    if any(set(m)!=src or set(m.values())!=dst for m in maps):
        raise ValueError("Validated coverage inconsistency.")
    totals=[dict.fromkeys(dst,0),dict.fromkeys(dst,0)]
    reverse=[defaultdict(list),defaultdict(list)]
    matrix=defaultdict(int);stable=0;moved=0;stable_sources=0;source_moves=[]
    split=defaultdict(set);merge=defaultdict(set)
    for a in sorted(src):
        b,c=maps[0][a],maps[1][a];n=mass[a]
        totals[0][b]+=n;totals[1][c]+=n
        reverse[0][b].append(a);reverse[1][c].append(a)
        matrix[b,c]+=n
        split[b].add(c);merge[c].add(b)
        if b==c:stable+=n;stable_sources+=1
        else:moved+=n
        source_moves.append(dict(source=_tag(a),before_target=_tag(b),after_target=_tag(c),count=n,moved=b!=c))
    total=sum(mass.values())
    if not (stable+moved==sum(matrix.values())==sum(totals[0].values())==sum(totals[1].values())==total):
        raise ValueError("Mass conservation failure.")
    matrix_rows=[dict(before_target=_tag(b),after_target=_tag(c),mass=n) for (b,c),n in sorted(matrix.items())]
    target_rows=[dict(target=_tag(t),before=totals[0][t],after=totals[1][t],delta=totals[1][t]-totals[0][t]) for t in sorted(dst)]
    if sum(r["delta"] for r in target_rows)!=0:raise ValueError("Delta conservation failure.")
    collisions=[[dict(target=_tag(b),sources=[_tag(a) for a in aa],mass=totals[i][b])
                 for b,aa in sorted(rev.items()) if len(aa)>1] for i,rev in enumerate(reverse)]
    report=dict(schema="pocket-lattice-l08-v3-a/1",before_version=before,after_version=after,
        cardinality=request["cardinality"],pinned_audit_sha256=PINNED_SHA,
        before_audit_sha256=hashlib.sha256(encode(audits[0])).hexdigest(),
        after_audit_sha256=hashlib.sha256(encode(audits[1])).hexdigest(),
        total_mass=total,stable_mass=stable,moved_mass=moved,source_count=len(src),target_count=len(dst),
        stable_source_count=stable_sources,moved_source_count=len(src)-stable_sources,
        before_invertible=not collisions[0],after_invertible=not collisions[1],
        before_collisions=collisions[0],after_collisions=collisions[1],
        source_moves=source_moves,target_totals=target_rows,relocation_matrix=matrix_rows,
        relocation_before_splits=[dict(before_target=_tag(b),after_targets=[_tag(c) for c in sorted(cs)]) for b,cs in sorted(split.items()) if len(cs)>1],
        relocation_after_merges=[dict(after_target=_tag(c),before_targets=[_tag(b) for b in sorted(bs)]) for c,bs in sorted(merge.items()) if len(bs)>1])
    if len(encode(report))>MAX_OUTPUT_BYTES:raise ValueError("Output cap.")
    return report

def parse(raw):
    if len(raw)>MAX_INPUT_BYTES:raise ValueError("Input size cap.")
    p=_pinned_dependency(check_disk=True)
    # Preserve original 620-character lexical cap and signed-real-zero rule.
    return json.loads(raw.decode("utf-8","strict"),object_pairs_hook=p._unique,
                      parse_constant=p._nonfinite,parse_float=p._parse_float,parse_int=p._parse_int)

def main():
    try:
        if len(sys.argv)!=1:raise ValueError("Unexpected arguments.")
        result=reconcile(parse(sys.stdin.buffer.read(MAX_INPUT_BYTES+1)))
        sys.stdout.buffer.write(encode(result)+b"\n")
        return 0
    except (ValueError,TypeError,OverflowError,RecursionError):
        sys.stderr.write('{"error":{"code":"INVALID_INPUT"}}\n');return 2
if __name__=="__main__":raise SystemExit(main())
