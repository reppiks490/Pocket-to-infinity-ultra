"""Fixed offline selection→anchored bytes→declared graph delta→interval frontier."""
import base64,hashlib,itertools,json,sys,types
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
PINS={'portable_lattice/l04/asof-surface/surface.py': {'bytes': 9269, 'git_blob': '18b5ac5297ff97ccab49ea9ebe98719fd4f31ccc', 'sha256': '1efcbdeea5b019387ef8bcda032c694b2d68bdde6e3109267483e61994864315'}, 'portable_lattice/l04/bitemporal.py': {'bytes': 5147, 'git_blob': '8d529e9e41b9537ab762a3f0dfe96eaef3d7b465', 'sha256': 'aee211baa6714029fd29f1aa7c62335d99ccf89831cbafb8b08fec8e9095a3f0'}, 'portable_lattice/l05/payload-chain/payload_chain.py': {'bytes': 11814, 'git_blob': 'ff8d54c5762786ab343e4450d26a6aded63244b7', 'sha256': 'eb98640ca3d664e1fb3c44fededbf97a95d62caba27485c4fe877beecf9de710'}, 'portable_lattice/l05/revision_audit.py': {'bytes': 6903, 'git_blob': '4eac213dc3d6184688b74c96226310ffaf300994', 'sha256': 'd5816edccc7fc71006387f957174c8565157c07d0adf86ade8ae879f996711e5'}, 'portable_lattice/l17/graph-delta/graph_delta.py': {'bytes': 7046, 'git_blob': 'd54172d7d44492f153a0f597fb670270d5eb2f68', 'sha256': '37f20be9220487cfa24211cffe968e4cd05a82abd2b0cee66cb93e190fcd0d3d'}, 'portable_lattice/l17/provenance_dag.py': {'bytes': 8332, 'git_blob': '6b6100c5eb0b08bcdd89bfd02e95250de1eddbe2', 'sha256': 'ae966054e98e7fceaee2b89630af0ea2c84164eec0397fdefc7c7ad7778289a6'}, 'portable_lattice/l18/frontier/frontier.py': {'bytes': 5828, 'git_blob': '4c071cf54c0c90d4ff053d69a4339b881e282a0e', 'sha256': '12459756e223d8971ee047c888820ee762b8168b49bf43a1d6e213b51668d6c0'}, 'portable_lattice/l18/intervals/bounds_audit.py': {'bytes': 6536, 'git_blob': '32a1c041f3055903865a1efc725a37fcd1206519', 'sha256': '2d2b5c13d83fc82d2ff1873639a2c9ed9ee9f6c1decb132b9fb154911e3e1cf8'}, 'portable_lattice/l18/reconcile.py': {'bytes': 5846, 'git_blob': '993fb32a81eb24ce5671811774df0b292cf19227', 'sha256': 'd8cf3106af25f4ac0679811b8f1dc6e27e1823c78f5030e81cb1f6d5439886c8'}}
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def digest(v):return sha(canon(v))
class Refused(ValueError):pass
def fail(code="INVALID_INPUT"):raise Refused(code)
# All nine reviewed exact source bytes are verified before any activation.
BUFFERS={}
try:
    for name,pin in PINS.items():
        with (ROOT/name).open("rb") as f:raw=f.read(pin["bytes"]+1)
        if len(raw)!=pin["bytes"] or sha(raw)!=pin["sha256"]:fail("DEPENDENCY_MISMATCH")
        BUFFERS[name]=raw
except (OSError,Refused):
    print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
def load(name,path):
    module=types.ModuleType(name);module.__file__=str(ROOT/path)
    exec(compile(BUFFERS[path],module.__file__,"exec",dont_inherit=True),module.__dict__)
    return module
# Fixed reviewed outer modules. Their own fixed sibling loaders also verify and
# execute the exact verified buffers, never input-selected paths or cache.
surface=load("_slice_c_l04","portable_lattice/l04/asof-surface/surface.py")
chain=load("_slice_c_l05","portable_lattice/l05/payload-chain/payload_chain.py")
graph=load("_slice_c_l17","portable_lattice/l17/graph-delta/graph_delta.py")
# L18 frontier's original literal imports are bound to exact reviewed buffers
# in this dedicated isolated CLI. Empty package search paths forbid disk fallback.
for name in ("portable_lattice","portable_lattice.l18","portable_lattice.l18.intervals"):
    if name in sys.modules:raise SystemExit(2)
    package=types.ModuleType(name);package.__path__=[];sys.modules[name]=package
    if "." in name:
        parent,child=name.rsplit(".",1);setattr(sys.modules[parent],child,package)
def install(name,path):
    m=load(name,path);sys.modules[name]=m;parent,child=name.rsplit(".",1);setattr(sys.modules[parent],child,m);return m
rec=install("portable_lattice.l18.reconcile","portable_lattice/l18/reconcile.py")
bounds=install("portable_lattice.l18.intervals.bounds_audit","portable_lattice/l18/intervals/bounds_audit.py")
saved_path=sys.path[:]
frontier=load("_slice_c_l18","portable_lattice/l18/frontier/frontier.py")
sys.path[:]=saved_path
if frontier.reconcile is not rec or frontier.bounds_audit is not bounds or bounds.reconcile is not rec:raise SystemExit(2)
del BUFFERS
MAX_INPUT=512*1024
MAX_OUTPUT=4*1024*1024
CLAIM_FIELDS={"measurement_id","window_start","window_end","unit","source_id","revision_id","lower","upper"}
PAYLOAD_FIELDS=CLAIM_FIELDS|{"lineage_input_id","lineage_input_sha256","lineage_step_id"}
def receipt(stage,source,result):return dict(stage=stage,input_sha256=digest(source),output_sha256=digest(result),receipt=result)
def node(t,i):return dict(type=t,id=i)
def strict_payload(row):
    p=row["payload"]
    if type(p) is not dict or set(p)!=PAYLOAD_FIELDS or any(type(v) is not str for v in p.values()):fail("PAYLOAD_BINDING")
    if p["source_id"]!=row["entity_id"] or p["revision_id"]!=row["revision_id"]:fail("PAYLOAD_BINDING")
    if any(not p[k].strip() or len(p[k].encode("utf-8"))>256 for k in PAYLOAD_FIELDS):fail("PAYLOAD_BINDING")
    return p
def select(req):
    try:
        surf=surface.surface(req["surface"]);ids=surface.lookup(surf,req["effective_at"],req["known_at"])
        rows=surface._pinned_dependency().retrieve(req["surface"]["revisions"],req["effective_at"],req["known_at"])["selected"]
    except (ValueError,TypeError,KeyError,OverflowError,RecursionError):fail("SELECTION_GATE")
    ref={}
    for r in req["surface"]["revisions"]:
        if r["effective_at"]<=req["effective_at"] and r["recorded_at"]<=req["known_at"]:
            e=r["entity_id"];coord=(r["effective_at"],r["recorded_at"])
            if e not in ref or coord>ref[e][0]:ref[e]=(coord,r["revision_id"])
    independent=[dict(entity_id=e,revision_id=ref[e][1]) for e in sorted(ref)]
    if ids!=independent or ids!=[dict(entity_id=r["entity_id"],revision_id=r["revision_id"]) for r in rows] or not 2<=len(rows)<=8:fail("SELECTION_GATE")
    # Do not emit the full time surface, which may include later identities.
    proof=dict(surface_sha256=digest(surf),cells=surf["cell_count"],selected=ids,effective_at=req["effective_at"],known_at=req["known_at"],pinned_corner_comparisons=surf["pinned_corner_comparisons"])
    return rows,proof
def bind_chain(rows,chains):
    if type(chains) is not list or len(chains)!=len(rows):fail("CHAIN_GATE")
    try:by={c["entity_id"]:c for c in chains}
    except (KeyError,TypeError):fail("CHAIN_GATE")
    if len(by)!=len(chains) or set(by)!={r["entity_id"] for r in rows}:fail("CHAIN_GATE")
    bindings=[];proofs=[]
    for row in rows:
        p=strict_payload(row);e=row["entity_id"];c=by[e]
        try:
            if len(c["entries"])>32:fail("CHAIN_GATE")
            a=chain.audit(c)
        except (ValueError,TypeError,KeyError,OverflowError,RecursionError):fail("CHAIN_GATE")
        if a["status"]!="complete_relative_to_supplied_anchor" or a["first_break"] is not None or not a["anchored_prefix"]["count"]:fail("CHAIN_GATE")
        ending=[x for x in c["entries"] if x["sequence"]==c["expected_end"]]
        if len(ending)!=1 or ending[0]["revision_id"]!=row["revision_id"]:fail("PAYLOAD_BINDING")
        item=ending[0];raw=base64.b64decode(item["payload_base64"],validate=True)
        h=sha(raw)
        if raw!=canon(p) or item["payload_sha256"]!=h or a["anchored_prefix"]["last_entry_sha256"]!=item["entry_sha256"]:fail("PAYLOAD_BINDING")
        bindings.append(dict(entity_id=e,revision_id=row["revision_id"],sequence=item["sequence"],payload_sha256=h,entry_sha256=item["entry_sha256"]))
        proofs.append(receipt("L05-anchored-chain",c,a))
    return bindings,proofs
def lineage(req,rows,bindings):
    gr=dict(before=req["before_graph"],after=req["after_graph"],targets=[node("dataset",r["revision_id"]) for r in rows])
    try:g=graph.audit(gr)
    except (ValueError,TypeError,KeyError,OverflowError,RecursionError):fail("LINEAGE_GATE")
    if not g["graphs_valid"]:fail("LINEAGE_GATE")
    before={d["dataset_id"]:d for d in gr["before"]["datasets"]};after={d["dataset_id"]:d for d in gr["after"]["datasets"]}
    bs={s["step_id"]:s for s in gr["before"]["steps"]};ass={s["step_id"]:s for s in gr["after"]["steps"]}
    added_nodes={(n["type"],n["id"]) for n in g["nodes"]["added"]}
    added_edges={(x["from"]["type"],x["from"]["id"],x["to"]["type"],x["to"]["id"],x["role"]) for x in g["edges"]["added"]}
    targets={t["target"]["id"]:t for t in g["targets"]}
    ids=set();steps=set()
    for row,b in zip(rows,bindings):
        p=row["payload"];r=row["revision_id"];s=p["lineage_step_id"];i=p["lineage_input_id"]
        if i in ids or s in steps or i==r:fail("LINEAGE_BINDING")
        ids.add(i);steps.add(s)
        source=dict(dataset_id=i,kind="external",sha256=p["lineage_input_sha256"])
        target=dict(dataset_id=r,kind="generated",sha256=b["payload_sha256"])
        if before.get(i)!=source or after.get(i)!=source or r in before or s in bs or after.get(r)!=target or ass.get(s)!=dict(step_id=s,inputs=[i],outputs=[r]):fail("LINEAGE_BINDING")
        if not {("dataset",r),("step",s)}<=added_nodes or not {("dataset",i,"step",s,"input"),("step",s,"dataset",r,"output")}<=added_edges:fail("LINEAGE_BINDING")
        t=targets[r]
        if t["before"]["status"]!="absent" or t["after"]["status"]!="present":fail("LINEAGE_BINDING")
        witnesses={ (w["ancestor"]["type"],w["ancestor"]["id"]):w for w in t["after"]["ancestors"]}
        if set(witnesses)!={("dataset",i),("step",s)}:fail("LINEAGE_BINDING")
        if witnesses[("dataset",i)]["path"]!=[node("dataset",i),node("step",s),node("dataset",r)] or witnesses[("step",s)]["path"]!=[node("step",s),node("dataset",r)]:fail("LINEAGE_BINDING")
    return receipt("L17-declared-delta",gr,g)
def compatibility(rows,group):
    claims=[{k:r["payload"][k] for k in CLAIM_FIELDS} for r in rows];source=dict(group_id=group,claims=claims)
    try:f=frontier.audit(source)
    except (ValueError,TypeError,KeyError,OverflowError,RecursionError,RuntimeError):fail("FRONTIER_GATE")
    # Exact independent all-subsets oracle for the bounded selected sources.
    best=0;regions=set()
    for k in range(1,len(claims)+1):
        for g in itertools.combinations(claims,k):
            lo=max(Fraction(r["lower"]) for r in g);hi=min(Fraction(r["upper"]) for r in g)
            if lo<=hi:
                if k>best:best=k;regions=set()
                if k==best:regions.add((tuple(sorted(r["source_id"] for r in g)),lo,hi))
    actual={(tuple(r["source_ids"]),Fraction(r["lower"]),Fraction(r["upper"])) for r in f["maximum_regions"]}
    if best!=f["maximum_compatible_sources"] or actual!=regions:fail("FRONTIER_GATE")
    return receipt("L18-payload-derived-frontier",source,f)
def run(req):
    if type(req) is not dict or set(req)!={"surface","effective_at","known_at","chains","before_graph","after_graph","group_id"}:fail()
    rows,s=select(req);bindings,proofs=bind_chain(rows,req["chains"])
    g=lineage(req,rows,bindings);f=compatibility(rows,req["group_id"])
    selection_input=dict(surface=req["surface"],effective_at=req["effective_at"],known_at=req["known_at"])
    output=dict(schema="pocket.lattice.l20.slice_c.v1",scope="Caller-supplied cutoffs, anchors, canonical payload bytes and declared graph context only; no source truth, chronology, graph ownership or execution.",families=["L04","L05","L17","L18"],family_count=4,selected=s["selected"],payload_bindings=bindings,dependency_pins=PINS,stages=[receipt("L04-surface-selection",selection_input,s),*proofs,g,f],frontier=f["receipt"])
    if len(canon(output))>MAX_OUTPUT:fail()
    return output
def pairs(items):
    out={}
    for k,v in items:
        if k in out:fail()
        out[k]=v
    return out
def number(t):
    if len(t)>17 or t=="-0":fail()
    return int(t)
def forbidden(_):fail()
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1)
        if len(raw)>MAX_INPUT:fail()
        req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=pairs,parse_int=number,parse_float=forbidden,parse_constant=forbidden)
        output=run(req)
    except Refused as e:
        print(canon({"error":str(e)}).decode("ascii"),file=sys.stderr);return 2
    except (ValueError,TypeError,UnicodeError,KeyError,OverflowError,RecursionError):
        print('{"error":"INVALID_INPUT"}',file=sys.stderr);return 2
    print(canon(output).decode("ascii"));return 0
if __name__=="__main__":raise SystemExit(main())
