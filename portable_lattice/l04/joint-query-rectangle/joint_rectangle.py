"""Exact bounded joint status geometry of two nominated bitemporal queries."""
import hashlib,json,sys,types
from pathlib import Path
BASE=Path(__file__).resolve().parent.parent
C_PIN="71051f17f885ab54e19f342b40c35cc4a03e4ec76462fda78fc469b2d3855d3d"
A_PIN="1efcbdeea5b019387ef8bcda032c694b2d68bdde6e3109267483e61994864315"
ROOT_PIN="aee211baa6714029fd29f1aa7c62335d99ccf89831cbafb8b08fec8e9095a3f0"
MAX_INPUT=2*1024*1024
MAX_OUTPUT=8*1024*1024
MAX_CELLS=2048
MAX_BOUNDARIES=64
STATES=("allowed_selected","disallowed_selected","no_selection")
WINDOW=("effective_start","effective_end","known_start","known_end")
def pin(p,length,sha):
    with p.open("rb") as f:b=f.read(length+1)
    if len(b)!=length or hashlib.sha256(b).hexdigest()!=sha:raise ValueError()
    return b
c_path=BASE/"query-rectangle"/"query_rectangle.py"
try:
    root=pin(BASE/"bitemporal.py",5147,ROOT_PIN)
    a=pin(BASE/"asof-surface"/"surface.py",9269,A_PIN)
    b=pin(c_path,8746,C_PIN)
except (OSError,ValueError):
    print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
c=types.ModuleType("reviewed_query_rectangle");c.__file__=str(c_path)
exec(compile(b,str(c_path),"exec",dont_inherit=True),c.__dict__)
del root,a,b
def check(x):
    if not x:raise ValueError("INVALID_INPUT")
def keys(v,k):check(type(v) is dict and set(v)==set(k))
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def digest(x):return hashlib.sha256(canon(x)).hexdigest()
def components(cells,nx,ny):
    pending={i for i,row in enumerate(cells) if row["left_status"]==row["right_status"]=="allowed_selected"}
    result=[]
    while pending:
        start=min(pending);pending.remove(start);todo=[start];group=[start]
        while todo:
            i=todo.pop();x,y=i%nx,i//nx
            adj=[]
            if x:adj.append(i-1)
            if x+1<nx:adj.append(i+1)
            if y:adj.append(i-nx)
            if y+1<ny:adj.append(i+nx)
            for j in adj:
                if j in pending:pending.remove(j);todo.append(j);group.append(j)
        group.sort();r=cells[start]
        result.append(dict(cell_ids=group,area_seconds_squared=sum(cells[i]["area_seconds_squared"] for i in group),
                           minimum_witness=dict(cell_id=start,effective_at=r["effective_start"],known_at=r["known_start"])))
    return result
def audit(req):
    keys(req,("surface","surface_sha256","left","right"))
    for side in ("left","right"):keys(req[side],("entity_id","allowed_revision_ids","receipt_sha256"))
    check(req["left"]["entity_id"]!=req["right"]["entity_id"])
    reports=[]
    for side in ("left","right"):
        q=req[side]
        # Both actual C audits recompute actual A, bind same surface SHA,
        # validate allowed IDs and provide exact corner-probed status cover.
        report=c.audit(dict(surface=req["surface"],surface_sha256=req["surface_sha256"],entity_id=q["entity_id"],allowed_revision_ids=q["allowed_revision_ids"]))
        check(type(q["receipt_sha256"]) is str and q["receipt_sha256"]==digest(report))
        check(report["surface_sha256"]==req["surface_sha256"])
        reports.append(report)
    left,right=reports;check(all(left[k]==right[k] for k in WINDOW))
    sec=c._SURFACE._sec;stamp=c._SURFACE._stamp
    es,ee,ks,ke=(sec(left[k]) for k in WINDOW);area=(ee-es)*(ke-ks)
    check(area==left["area_seconds_squared"]==right["area_seconds_squared"])
    ecut={es,ee};kcut={ks,ke};geometry=[]
    for rep in reports:
        side=[]
        for row in rep["cells"]:
            a,b,x,y=(sec(row[k]) for k in WINDOW);s=row["status"]
            check(es<=a<b<=ee and ks<=x<y<=ke and s in STATES and (b-a)*(y-x)==row["area_seconds_squared"])
            ecut.update((a,b));kcut.update((x,y));side.append((a,b,x,y,s))
        geometry.append(side)
    ec,kc=sorted(ecut),sorted(kcut);nx,ny=len(ec)-1,len(kc)-1
    check(max(len(ec),len(kc))<=MAX_BOUNDARIES and nx*ny<=MAX_CELLS)
    ex={x:i for i,x in enumerate(ec)};ky={x:i for i,x in enumerate(kc)}
    # Independent exact cover via bounded refinement index fill; no repeated
    # scanning of C reports per grid point and no identity/payload carried.
    covers=[]
    for side in geometry:
        cover=[None]*(nx*ny)
        for a,b,x,y,status in side:
            for j in range(ky[x],ky[y]):
                for i in range(ex[a],ex[b]):
                    h=j*nx+i;check(cover[h] is None);cover[h]=status
        check(all(v in STATES for v in cover));covers.append(cover)
    matrix={l:{r:0 for r in STATES} for l in STATES}
    witness={l:{r:None for r in STATES} for l in STATES};cells=[]
    for j,(kl,kh) in enumerate(zip(kc,kc[1:])):
        for i,(el,eh) in enumerate(zip(ec,ec[1:])):
            idx=j*nx+i;l,r=covers[0][idx],covers[1][idx];v=(eh-el)*(kh-kl)
            check(v>0);matrix[l][r]+=v
            cell=dict(cell_id=idx,effective_start=stamp(el),effective_end=stamp(eh),known_start=stamp(kl),known_end=stamp(kh),
                      area_seconds_squared=v,left_status=l,right_status=r)
            cells.append(cell)
            if witness[l][r] is None:witness[l][r]=dict(cell_id=idx,effective_at=cell["effective_start"],known_at=cell["known_start"])
    lm={l:sum(matrix[l].values()) for l in STATES};rm={r:sum(matrix[l][r] for l in STATES) for r in STATES}
    check(lm==left["areas"] and rm==right["areas"] and sum(lm.values())==sum(rm.values())==area)
    groups=components(cells,nx,ny)
    allowed=matrix["allowed_selected"]["allowed_selected"]
    check(sum(g["area_seconds_squared"] for g in groups)==allowed)
    check(sorted(i for g in groups for i in g["cell_ids"])==[r["cell_id"] for r in cells if r["left_status"]==r["right_status"]=="allowed_selected"])
    acceptance="unavailable_zero_area" if not area else "all" if allowed==area else "partial" if allowed else "none"
    out={k:left[k] for k in WINDOW}
    out.update(schema="pocket.lattice.l04.joint_query_rectangle.v1",
        scope="Exact supplied rectangle and two explicitly nominated allowed identity sets; no selected/entity IDs, payload, inferred chronology truth, or probability.",
        reviewed_c_sha256=C_PIN,reviewed_a_sha256=A_PIN,reviewed_root_sha256=ROOT_PIN,
        surface_sha256=req["surface_sha256"],left_receipt_sha256=req["left"]["receipt_sha256"],right_receipt_sha256=req["right"]["receipt_sha256"],
        area_seconds_squared=area,left_areas=lm,right_areas=rm,joint_areas=matrix,
        jointly_allowed_area_seconds_squared=allowed,acceptance=acceptance,refined_cells=len(cells),
        minimum_joint_status_witnesses=witness,cells=cells,jointly_allowed_components=groups,
        both_marginals_verified=True,actual_source_truth_verified=False)
    check(len(canon(out))+1<=MAX_OUTPUT)
    return out
def main():
    try:
        check(len(sys.argv)==1)
        raw=sys.stdin.buffer.read(MAX_INPUT+1);check(len(raw)<=MAX_INPUT)
        selector=c._SURFACE._pinned_dependency(check_disk=True)
        req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=selector._strict_object,
                       parse_constant=selector._constant,parse_float=selector._float,parse_int=selector._integer)
        res=audit(req);sys.stdout.buffer.write(canon(res)+b"\n");return 0
    except (ImportError,OSError,ValueError,TypeError,KeyError,OverflowError,RecursionError):
        print('{"error":"INVALID_INPUT"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
