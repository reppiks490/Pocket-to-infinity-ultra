"""Symbolic simultaneous availability gain/loss stress with exact marginal producer receipts."""
import hashlib,json,sys,types
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS={'portable_lattice/l06/availability-certificates/availability_certificates.py': {'bytes': 7101, 'git_blob': 'b47efc7ba4f07253fbe0db9f1c2a93eaea28f874', 'sha256': '385372312490f9353d1e80462e709f8d875ba3229380365d1a4b2759288b7e43'}, 'portable_lattice/l06/availability-robustness/availability_robustness.py': {'bytes': 9543, 'git_blob': 'e54f028fa721a26ac4d023e97360be804ba0817e', 'sha256': '8f9da8512fd63f0f39a3c65612a31e02ccfb7dae9ab41983d17596ba00a8eb84'}, 'portable_lattice/l06/missingness.py': {'bytes': 6459, 'git_blob': '5480f583f5a1188ffa47b9cbc346a259677da936', 'sha256': 'ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7'}, 'portable_lattice/l06/observed-frontier/observed_frontier.py': {'bytes': 8842, 'git_blob': '8656165fdf1dadb0ec93febbdee6c7414e33d269', 'sha256': 'dcbe2e69008415d6f51a960e7ff0dad069be6f469476d25d0ecb1aad717a68ce'}, 'portable_lattice/l06/observed-support-fragility/observed_support_fragility.py': {'bytes': 8835, 'git_blob': '5f92163dee506ecfb5d84db9a725469c2d40cfdf', 'sha256': '62dae8158238c205f8da069e61e7a357c8f84867279427ab089988e0f2860ba6'}}
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)
def digest(v):return hashlib.sha256(canon(v).encode("ascii")).hexdigest()
class Refused(ValueError):pass
def bad(code="INVALID_INPUT"):raise Refused(code)
buffers={}
try:
    for path,pin in PINS.items():
        with (ROOT/path).open("rb") as f:b=f.read(pin["bytes"]+1)
        if len(b)!=pin["bytes"] or hashlib.sha256(b).hexdigest()!=pin["sha256"]:bad("DEPENDENCY_MISMATCH")
        buffers[path]=b
except (OSError,Refused):
    print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
def activate(path,name):
    mod=types.ModuleType(name);mod.__file__=str(ROOT/path)
    exec(compile(buffers[path],mod.__file__,"exec",dont_inherit=True),mod.__dict__)
    return mod
d=activate("portable_lattice/l06/availability-certificates/availability_certificates.py","_reviewed_gain_certificate")
e=activate("portable_lattice/l06/observed-support-fragility/observed_support_fragility.py","_reviewed_loss_fragility")
del buffers
def audit(req):
    if type(req) is not dict or set(req)!={"gain_request","loss_request","gain_receipt_sha256","loss_receipt_sha256"}:bad()
    if len(canon(req).encode("ascii"))>524288:bad("INPUT_CAP")
    dq,eq=req["gain_request"],req["loss_request"]
    if type(dq) is not dict or type(eq) is not dict:bad()
    dr,er=dq["availability_request"],eq["availability_request"]
    if type(dr) is not dict or type(er) is not dict:bad()
    gs,ls=dr["uncertain_cells"],eq["nominated_observed_cells"]
    if type(gs) is not list or type(ls) is not list or len(gs)+len(ls)>6:bad("JOINT_CAP")
    if canon(dr["snapshot"])!=canon(er["snapshot"]) or dr["snapshot_sha256"]!=er["snapshot_sha256"] or er["uncertain_cells"]!=[]:bad("BASELINE_GATE")
    if type(dq["selected_optional_columns"]) is not list or type(eq["selected_optional_columns"]) is not list or sorted(dq["selected_optional_columns"])!=sorted(eq["selected_optional_columns"]):bad("SUBSET_GATE")
    try:gain=d.audit(dq);loss=e.audit(eq)
    except (d.Refused,e.Refused) as exc:bad(str(exc))
    if digest(gain)!=req["gain_receipt_sha256"] or digest(loss)!=req["loss_receipt_sha256"]:bad("RECEIPT_BINDING")
    if gain["snapshot_sha256"]!=loss["snapshot_sha256"] or gain["snapshot_sha256"]!=digest(dr["snapshot"]) or gain["selected_optional_columns"]!=loss["selected_optional_columns"]:bad("INVARIANT_FAILURE")
    cols=gain["selected_optional_columns"];s=dr["snapshot"];original=digest(s)
    fields=set(s["required_columns"]+cols);groups=sorted(s["strata"],key=lambda r:r["stratum_id"]);counts=[len(g["rows"]) for g in groups]
    g_cells=gain["uncertain_cells"];l_cells=loss["nominated_observed_cells"];G=1<<len(g_cells);L=1<<len(l_cells)
    gt={(c["stratum_id"],c["row_index"],c["column"]):j for j,c in enumerate(g_cells)}
    lt={(c["stratum_id"],c["row_index"],c["column"]):j for j,c in enumerate(l_cells)}
    if len(gt)!=len(g_cells) or len(lt)!=len(l_cells) or set(gt)&set(lt) or G*L>64:bad("INVARIANT_FAILURE")
    # No values manufactured or rows modified. Each row stores just required
    # missing nominated-gain bits, fixed missing flag and relevant loss bits.
    rows=[]
    for st in groups:
        block=[]
        for i,row in enumerate(st["rows"]):
            fixed=False;gb=lb=0
            for k in fields:
                addr=(st["stratum_id"],i,k)
                if row.get(k) is None:
                    if addr in gt:gb|=1<<gt[addr]
                    else:fixed=True
                elif addr in lt:lb|=1<<lt[addr]
            block.append((fixed,gb,lb))
        rows.append(block)
    base=[sum(not fixed and not gb for fixed,gb,lb in block) for block in rows]
    if base!=gain["support_vectors"][0] or base!=loss["baseline_support"] or base!=loss["support_vectors"][0]:bad("INVARIANT_FAILURE")
    def evaluate(gm,lm):
        # Newly gain-complete rows subsequently blocked by loss drive all
        # negative interaction; originally complete rows contribute additively.
        support=[];blocked=[]
        for block in rows:
            n=b=0
            for fixed,gb,lb in block:
                complete=not fixed and gb&gm==gb
                knocked=bool(lb&lm)
                n+=complete and not knocked
                b+=complete and bool(gb) and knocked
            support.append(n);blocked.append(b)
        return support,blocked
    data={}
    for gm in range(G):
        for lm in range(L):data[gm,lm]=evaluate(gm,lm)
    ga=[data[gm,0][0] for gm in range(G)];la=[data[0,lm][0] for lm in range(L)]
    if ga!=gain["support_vectors"] or la!=loss["support_vectors"]:bad("INVARIANT_FAILURE")
    scenarios=[];edges=0;threshold=[g["minimum_complete"] for g in groups]
    for gm in range(G):
        for lm in range(L):
            v,blocked=data[gm,lm]
            inter=[z-u-w+b for z,u,w,b in zip(v,ga[gm],la[lm],base)]
            if inter!=[-n for n in blocked] or any(not 0<=z<=n for z,n in zip(v,counts)):bad("INVARIANT_FAILURE")
            good=[z>=t for z,t in zip(v,threshold)]
            scenarios.append(dict(gain_mask=gm,loss_mask=lm,support=v,interaction=inter,blocked_newly_gain_complete_rows=blocked,stratum_feasible=good,all_strata_feasible=all(good)))
            for j in range(len(g_cells)):
                if not gm&(1<<j):
                    nxt=data[gm|(1<<j),lm][0];edges+=1
                    if any(not 0<=b-a<=1 for a,b in zip(v,nxt)) or sum(nxt)-sum(v)>1:bad("INVARIANT_FAILURE")
            for j in range(len(l_cells)):
                if not lm&(1<<j):
                    nxt=data[gm,lm|(1<<j)][0];edges+=1
                    if any(not 0<=a-b<=1 for a,b in zip(v,nxt)) or sum(v)-sum(nxt)>1:bad("INVARIANT_FAILURE")
    def summary(flags):
        n=sum(flags);return dict(feasible_count=n,infeasible_count=G*L-n,status="never" if n==0 else "always" if n==G*L else "sometimes")
    global_summary=summary([v["all_strata_feasible"] for v in scenarios])
    strata=[dict(stratum_id=g["stratum_id"],row_count=counts[j],threshold=threshold[j],support_lower=min(v["support"][j] for v in scenarios),support_upper=max(v["support"][j] for v in scenarios),**summary([v["stratum_feasible"][j] for v in scenarios])) for j,g in enumerate(groups)]
    if digest(s)!=original:bad("INVARIANT_FAILURE")
    out=dict(schema="pocket.lattice.l06.joint_availability_stress.v1",scope="Exact conditional symbolic gain/loss masks on supplied complete-case criteria; no joint producer execution, source modification, fabricated value, actual inference, probability or recommendation.",snapshot_sha256=original,gain_receipt_sha256=digest(gain),loss_receipt_sha256=digest(loss),selected_optional_columns=cols,gain_cell_count=len(g_cells),loss_cell_count=len(l_cells),gain_canonical_nomination_sha256=digest(g_cells),loss_canonical_nomination_sha256=digest(l_cells),completion_count=G*L,baseline_support=base,gain_axis_support=ga,loss_axis_support=la,monotone_edges_checked=edges,global_summary=global_summary,strata=strata,scenarios=scenarios,dependency_pins=PINS)
    if len(canon(out).encode("ascii"))>4*1024*1024:bad("OUTPUT_CAP")
    return out
def main():
    try:
        raw=sys.stdin.buffer.read(524289)
        if len(raw)>524288:bad()
        m=d.up.up.missingness
        req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=m._object,parse_int=m._integer,parse_float=m._real,parse_constant=m._constant)
        result=audit(req)
    except Refused as x:
        print(canon({"error":str(x)}),file=sys.stderr);return 2
    except (ValueError,TypeError,RuntimeError,UnicodeError,KeyError,RecursionError,OverflowError):
        print('{"error":"INVALID_INPUT"}',file=sys.stderr);return 2
    print(canon(result));return 0
if __name__=="__main__":raise SystemExit(main())
