"""Fixed caller-choice bridge resolution, mass feasibility and declared path effects."""
import hashlib,json,math,sys,types
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[4]
PINS={'portable_lattice/l02/conflict-feasibility/conflict_feasibility.py': {'bytes': 9130, 'git_blob': 'e9aa152c0520769e8470f777e085ef035daf87db', 'sha256': '2e60165c7996c5fa9eeb7cac09b8f45207ced79d10173a48264a02172b31ead9'}, 'portable_lattice/l02/multiset_delta.py': {'bytes': 7866, 'git_blob': '8fc334e8ed0b1234b2b9be71c4f99bee16744e58', 'sha256': 'b63a26f8160254dd55408d6fcf61610be94532687bedf1f7d99405d670a4c347'}, 'portable_lattice/l02/replay/replay_delta.py': {'bytes': 6627, 'git_blob': 'c2ef3e86c6f87504ec68bb92b63f7dfeb0ed1df4', 'sha256': '7ba84d274e495285121575a397f5137c80841712eb1656b43b7dc6506e162c61'}, 'portable_lattice/l02/resolution-preview/resolution_preview.py': {'bytes': 7430, 'git_blob': 'df016a375ab21f5044157e89c526e08d5bb5d925', 'sha256': '110165b77815a222a8282a055e27bcabe42d037eb933b739286a4bb52711eac3'}, 'portable_lattice/l02/three-way/three_way.py': {'bytes': 5242, 'git_blob': '1b98891cd9151331a2201b3c3a71d2be93616bf7', 'sha256': '5ba267cd9dd8b57d6ad0eb02c67c00852a2e04ece7ea297114e2301f006409d6'}, 'portable_lattice/l07/chain-impact/chain_impact.py': {'bytes': 7117, 'git_blob': '0e62f247c10cf68105ef7c585180286d47eb47d0', 'sha256': '07eb97729b050832c32677e13e8b6a6aac6b406530908b456ceb2811119dd3f4'}, 'portable_lattice/l07/foreign_key_audit.py': {'bytes': 5004, 'git_blob': 'fc6fa769b88e99ec56abb55683e0e599ffc0813f', 'sha256': '38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17'}, 'portable_lattice/l07/typed-chain/typed_chain.py': {'bytes': 5222, 'git_blob': '24fcd22511f45f9df4d075584ebecb419bf6561d', 'sha256': '5a426c804f5c880bb1639dd5dc4667d3ddfb4229676ce3d33a21a14fadc4ecc9'}, 'portable_lattice/l08/crosswalk.py': {'bytes': 6323, 'git_blob': 'a056da58b33ca8ba78f856244b30877be5b51a52', 'sha256': 'c59e0b6c08d0a091e56973577ba83f6c73815799a64ab385aa1d91d557259bee'}, 'portable_lattice/l08/reverse-mass-bounds/reverse_mass_bounds.py': {'bytes': 7688, 'git_blob': 'd302a35de6059e08e8e03864b4f3f7b5ea82233f', 'sha256': '0385bfdbf03aa3c24993423b1d0f323fda0a81c5553d96aee1ce79eafad622c7'}}
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode("utf-8")
def digest(v):return sha(canon(v))
class Refused(ValueError):pass
def fail(code="INVALID_INPUT"):raise Refused(code)
BUFFER={}
try:
    for n,p in PINS.items():
        with (ROOT/n).open("rb") as f:b=f.read(p["bytes"]+1)
        if len(b)!=p["bytes"] or sha(b)!=p["sha256"]:fail("DEPENDENCY_MISMATCH")
        BUFFER[n]=b
except (OSError,Refused):
    print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
def load(name,path):
    m=types.ModuleType(name);m.__file__=str(ROOT/path)
    exec(compile(BUFFER[path],m.__file__,"exec",dont_inherit=True),m.__dict__)
    return m
# Each fixed outer module independently verifies/compiles its reviewed literal closure.
# L02 C's B instance is reused; never initialize a second competing package namespace.
C=load("_slice_b2_l02_c","portable_lattice/l02/conflict-feasibility/conflict_feasibility.py")
impact=load("_slice_b2_l07_b","portable_lattice/l07/chain-impact/chain_impact.py")
mass=load("_slice_b2_l08_b","portable_lattice/l08/reverse-mass-bounds/reverse_mass_bounds.py")
cross=mass._pinned_dependency(check_disk=True)
del BUFFER
MAX_INPUT=512*1024
MAX_OUTPUT=4*1024*1024
MAX_ROWS=64
MAX_CATEGORIES=8
MAX_CONFLICTS=4
def scalar(v,category=False):
    if type(v) not in (str,int,float,bool,type(None)):fail()
    if category and (v is None or type(v) is float and v==0 and math.copysign(1,v)<0):fail("MAPPING_GATE")
    if type(v) is int and abs(v)>2**53-1:fail()
    if type(v) is float and not math.isfinite(v):fail()
    if type(v) is str and len(v.encode("utf-8","strict"))>(256 if category else 4096):fail()
    return v
def typed(v):
    if type(v) is float:return ("float",v.hex())
    if v is None:return ("null",)
    return ({str:"string",int:"int",bool:"bool"}[type(v)],v)
def mapping(spec):
    try:
        if spec["cardinality"]!="many_to_one" or any(type(spec[n]) is not list or not 1<=len(spec[n])<=MAX_CATEGORIES for n in ("source_vocab","target_vocab")):fail("MAPPING_GATE")
        for v in spec["source_vocab"]+spec["target_vocab"]:scalar(v,True)
        for e in spec["edges"]:
            scalar(e["source"],True);scalar(e["target"],True)
            if e["version"]!=spec["selected_version"]:fail("MAPPING_GATE")
        audit=cross.audit(spec)
        if not audit["valid"] or not audit["selected_version_present"]:fail("MAPPING_GATE")
        m={typed(e["source"]):e["target"] for e in spec["edges"]}
        if len(m)!=len(spec["source_vocab"]) or set(m)!={typed(v) for v in spec["source_vocab"]}:fail("MAPPING_GATE")
        return m,audit
    except (ValueError,TypeError,KeyError,OverflowError):fail("MAPPING_GATE")
def validate_bridge(rows,m):
    if type(rows) is not list or len(rows)>MAX_ROWS:fail()
    for r in rows:
        if type(r) is not dict or set(r) not in ({"bridge_id","source_category"},{"bridge_id","source_category","tag"}) or r["bridge_id"] is None:fail()
        for k,v in r.items():scalar(v,k=="source_category")
        if typed(r["source_category"]) not in m:fail("MAPPING_GATE")
def project(rows,m):
    validate_bridge(rows,m)
    return [dict(r,terminal_key=m[typed(r["source_category"])]) for r in rows]
def measure(rows,cs):
    kinds={type(None):"null",bool:"boolean",int:"integer",float:"real",str:"string"}
    out=[]
    for c in cs:
        metric=c["metric"];k=c.get("field")
        out.append(sum(metric=="row_count" or (k in r and (metric=="field_present" or metric=="field_nonnull" and r[k] is not None or metric=="field_type_count" and kinds[type(r[k])]==c["kind"])) for r in rows))
    return out
def mass_binding(rows,projected,spec,bounds):
    sc=Counter(typed(r["source_category"]) for r in rows)
    tc=Counter(typed(r["terminal_key"]) for r in projected)
    src=[dict(category=v,count=sc[typed(v)]) for v in spec["source_vocab"]]
    dst=[dict(category=v,count=tc[typed(v)]) for v in spec["target_vocab"]]
    request=dict(mapping=spec,target_totals=dst,source_bounds=bounds)
    try:
        proof=mass.audit(request)
        if not proof["globally_feasible"]:fail("MASS_GATE")
        declared={typed(x["category"]):(x["lower"],x["upper"]) for x in bounds}
        attainable={}
        for g in proof["groups"]:
            for s in g["sources"]:
                tag=s["category"];attainable[canon(tag)]=(s["feasible_lower"],s["feasible_upper"])
        for row in src:
            v=row["category"];n=row["count"];lo,hi=declared[typed(v)]
            x,y=attainable[canon(mass._tag(cross._typed(v)))]
            if not lo<=n<=hi or not x<=n<=y:fail("MASS_GATE")
        if len(attainable)!=len(src) or sum(sc.values())!=sum(tc.values()) or sum(sc.values())!=len(rows) or proof["total_target_mass"]!=len(rows):fail("MASS_GATE")
    except (ValueError,TypeError,KeyError,OverflowError):fail("MASS_GATE")
    return dict(total_rows=len(rows),source_counts=src,target_counts=dst,projected_rows_sha256=digest(projected),mass_input_sha256=digest(request),mass_receipt_sha256=digest(proof),mass_receipt=proof)
def verify_impact(receipt,before,after,children,parents):
    def index(rows,field,v):
        return [i for i,r in enumerate(rows) if field in r and r[field] is not None and typed(r[field])==typed(v)]
    if len(receipt["children"])!=len(children):fail("CHAIN_GATE")
    for i,(c,out) in enumerate(zip(children,receipt["children"])):
        for side,rows in (("before",before),("after",after)):
            bi=None;pi=None
            if "bridge_ref" not in c:bs="absent"
            elif c["bridge_ref"] is None:bs="null"
            else:
                found=index(rows,"bridge_id",c["bridge_ref"])
                bs="orphan" if not found else "ambiguous" if len(found)>1 else "valid"
                if bs=="valid":bi=found[0]
            ts="blocked_upstream"
            if bi is not None:
                found=index(parents,"terminal_key",rows[bi]["terminal_key"]);ts="orphan" if not found else "ambiguous" if len(found)>1 else "valid"
                if ts=="valid":pi=found[0]
            w=out[side]
            if (w["bridge_status"],w["bridge_index"],w["terminal_status"],w["terminal_parent_index"])!=(bs,bi,ts,pi):fail("CHAIN_GATE")
            if pi is not None:
                key=parents[pi]["terminal_id"];unique=len(index(parents,"terminal_id",key))==1
                expected=sha(json.dumps([typed(key)],sort_keys=True,separators=(",",":"),ensure_ascii=True).encode("ascii")) if unique else None
                if w["terminal_identity_sha256"]!=expected or w["terminal_identity_status"]!=("valid" if unique else "ambiguous"):fail("CHAIN_GATE")
            elif w["terminal_identity_sha256"] is not None:fail("CHAIN_GATE")
def run(req):
    if type(req) is not dict or set(req)!={"resolution","constraints","mapping","source_bounds","children","parents"}:fail()
    r=req["resolution"];m,map_proof=mapping(req["mapping"])
    if type(r) is not dict or set(r)!={"base","left","right","key_fields","snapshot_sha256","receipt_sha256","choices"} or r["key_fields"]!=["bridge_id"] or type(r["choices"]) is not list or len(r["choices"])>MAX_CONFLICTS:fail("RESOLUTION_GATE")
    for s in ("base","left","right"):validate_bridge(r[s],m)
    c_request={k:v for k,v in r.items() if k!="choices"};c_request["constraints"]=req["constraints"]
    try:
        feas=C.audit(c_request)
        resolved=C.B.resolve(r)
    except (ValueError,TypeError,KeyError,RecursionError,OverflowError):fail("RESOLUTION_GATE")
    if feas["classification"]!="feasible" or feas["conflict_group_count"]>MAX_CONFLICTS:fail("CALLER_CONSTRAINT_GATE")
    merged=resolved["merged_rows"]
    values=measure(merged,req["constraints"])
    if not all(c["min"]<=v<=c["max"] for c,v in zip(req["constraints"],values)):fail("CALLER_CONSTRAINT_GATE")
    if resolved["automatic_conflict_resolution"] or resolved["external_mutation"] or not all(x["inverse_verified"] for x in resolved["merged_verification"].values()):fail("RESOLUTION_GATE")
    b=project(r["base"],m);a=project(merged,m)
    mb=mass_binding(r["base"],b,req["mapping"],req["source_bounds"]);ma=mass_binding(merged,a,req["mapping"],req["source_bounds"])
    children=req["children"];parents=req["parents"]
    if type(children) is not list or type(parents) is not list or len(children)>MAX_ROWS or len(parents)>MAX_ROWS:fail("CHAIN_GATE")
    for c in children:
        if type(c) is not dict or set(c) not in ({"child_id"},{"child_id","bridge_ref"}) or c["child_id"] is None:fail("CHAIN_GATE")
        for v in c.values():scalar(v)
    for p in parents:
        if type(p) is not dict or set(p)!={"terminal_key","terminal_id"} or p["terminal_id"] is None:fail("CHAIN_GATE")
        scalar(p["terminal_key"],True);scalar(p["terminal_id"])
        if typed(p["terminal_key"]) not in {typed(v) for v in req["mapping"]["target_vocab"]}:fail("CHAIN_GATE")
    ir=dict(children=children,child_identity_keys=["child_id"],terminal_identity_keys=["terminal_id"],child_keys=["bridge_ref"],bridge_keys=["bridge_id"],bridge_parent_keys=["terminal_key"],parent_keys=["terminal_key"],before=dict(bridges=b,parents=parents),after=dict(bridges=a,parents=parents))
    try:i=impact.audit(ir)
    except (ValueError,TypeError,KeyError,RecursionError,OverflowError):fail("CHAIN_GATE")
    verify_impact(i,b,a,children,parents)
    # C may compute a hypothetical feasible witness internally; it is not used
    # as the decision nor emitted. Only actual B caller choices are consumed.
    f_summary={k:feas[k] for k in ("classification","conflict_group_count","choice_combination_count","satisfying_combination_count","constraints")}
    f_summary["full_receipt_sha256"]=digest(feas)
    caller=dict(choices=resolved["decisions"],merged_count=len(merged),merged_multiset_sha256=resolved["merged_multiset_sha256"],full_receipt_sha256=digest(resolved),merged_verification=resolved["merged_verification"],chosen_constraint_values=values)
    result=dict(schema="pocket.lattice.l20.slice_b2.v1",scope="Fixed caller-selected synthetic whole-group bridge preview; explicit forward mapping, supplied mass bounds and declared two-hop effect only. No automatic choice, inverse, business decision, actual join/merge/mutation or source truth.",families=["L02","L08","L07"],family_count=3,input_sha256=digest(req),automatic_choice_performed=False,caller_resolution=caller,feasibility=f_summary,mapping_audit=map_proof,mapping_audit_sha256=digest(map_proof),mass_bindings={"before":mb,"after":ma},chain_input_sha256=digest(ir),chain_impact=i,chain_impact_sha256=digest(i),dependency_pins=PINS)
    if len(canon(result))>MAX_OUTPUT:fail()
    return result
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1)
        if len(raw)>MAX_INPUT:fail()
        req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=C.l02._object,parse_int=C.l02._integer,parse_float=C.l02._real,parse_constant=C.l02._constant)
        output=run(req)
    except Refused as e:
        print(canon({"error":str(e)}).decode("utf-8"),file=sys.stderr);return 2
    except (ValueError,TypeError,UnicodeError,KeyError,OverflowError,RecursionError):
        print('{"error":"INVALID_INPUT"}',file=sys.stderr);return 2
    sys.stdout.buffer.write(canon(output)+b"\n");return 0
if __name__=="__main__":raise SystemExit(main())
