"""Bounded declared fixed-clock translation comparison; no extrapolation or inferred drift."""
import hashlib,json,sys,types
from pathlib import Path
BASE=Path(__file__).resolve().parent.parent
C_PIN="71051f17f885ab54e19f342b40c35cc4a03e4ec76462fda78fc469b2d3855d3d"
A_PIN="1efcbdeea5b019387ef8bcda032c694b2d68bdde6e3109267483e61994864315"
ROOT_PIN="aee211baa6714029fd29f1aa7c62335d99ccf89831cbafb8b08fec8e9095a3f0"
MAX_INPUT=2*1024*1024
MAX_OUTPUT=8*1024*1024
MAX_OFFSET=315537897599
MAX_BOUNDARIES=64
MAX_CELLS=2048
STATES=("allowed_selected","disallowed_selected","no_selection")
WINDOW=("effective_start","effective_end","known_start","known_end")
def pin(p,n,sha):
    with p.open("rb") as f:b=f.read(n+1)
    if len(b)!=n or hashlib.sha256(b).hexdigest()!=sha:raise ValueError()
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
def check(v):
    if not v:raise ValueError("INVALID_INPUT")
def keys(v,k):check(type(v) is dict and set(v)==set(k))
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def digest(x):return hashlib.sha256(canon(x)).hexdigest()
def offset(x):
    check(type(x) is int and -MAX_OFFSET<=x<=MAX_OFFSET);return x
def components(cells,nx,ny):
    pending={i for i,row in enumerate(cells) if row["base_status"]==row["shifted_status"]=="allowed_selected"}
    out=[]
    while pending:
        start=min(pending);pending.remove(start);todo=[start];group=[start]
        while todo:
            i=todo.pop();x,y=i%nx,i//nx;adj=[]
            if x:adj.append(i-1)
            if x+1<nx:adj.append(i+1)
            if y:adj.append(i-nx)
            if y+1<ny:adj.append(i+nx)
            for j in adj:
                if j in pending:pending.remove(j);todo.append(j);group.append(j)
        group.sort();row=cells[start]
        out.append(dict(cell_ids=group,area_seconds_squared=sum(cells[i]["area_seconds_squared"] for i in group),
                        minimum_witness=dict(cell_id=start,effective_at=row["effective_start"],known_at=row["known_start"])))
    return out
def audit(req):
    keys(req,("query_request","query_receipt_sha256","effective_offset_seconds","known_offset_seconds"))
    de,dk=offset(req["effective_offset_seconds"]),offset(req["known_offset_seconds"])
    # Actual fixed C with complete A-bound request and pinned receipt;
    # no external selection table or assumed bitemporal model.
    report=c.audit(req["query_request"])
    check(type(req["query_receipt_sha256"]) is str and req["query_receipt_sha256"]==digest(report))
    sec=c._SURFACE._sec;stamp=c._SURFACE._stamp
    es,ee,ks,ke=(sec(report[k]) for k in WINDOW);area=(ee-es)*(ke-ks)
    check(area==report["area_seconds_squared"])
    # Integer translation before timestamp formatting: never construct a
    # Gregorian instant beyond the original supplied domain.
    lo_e,hi_e=max(es,es-de),min(ee,ee-de)
    lo_k,hi_k=max(ks,ks-dk),min(ke,ke-dk)
    common=max(0,hi_e-lo_e)*max(0,hi_k-lo_k)
    out_domain=area-common
    geometry=[];full=dict.fromkeys(STATES,0)
    for row in report["cells"]:
        a,b,x,y=(sec(row[k]) for k in WINDOW);status=row["status"];v=(b-a)*(y-x)
        check(es<=a<b<=ee and ks<=x<y<=ke and v==row["area_seconds_squared"] and status in STATES)
        full[status]+=v;geometry.append((a,b,x,y,status))
    check(full==report["areas"] and sum(full.values())==area)
    matrix={l:{r:0 for r in STATES} for l in STATES}
    witness={l:{r:None for r in STATES} for l in STATES};cells=[];groups=[]
    common_domain=None;base_tot=dict.fromkeys(STATES,0);shift_tot=dict.fromkeys(STATES,0)
    if common:
        common_domain=dict(zip(WINDOW,(stamp(lo_e),stamp(hi_e),stamp(lo_k),stamp(hi_k))))
        # Clip original C rectangles in base coordinates; for the shifted
        # query subtract the signed offsets first. Every retained cell is
        # inside BOTH actual declared windows, never extrapolate.
        ecut={lo_e,hi_e};kcut={lo_k,hi_k};covers=[]
        for delta_e,delta_k,totals in ((0,0,base_tot),(de,dk,shift_tot)):
            cover=[]
            for a,b,x,y,status in geometry:
                l,h=max(lo_e,a-delta_e),min(hi_e,b-delta_e)
                u,v=max(lo_k,x-delta_k),min(hi_k,y-delta_k)
                if l<h and u<v:
                    ecut.update((l,h));kcut.update((u,v));cover.append((l,h,u,v,status))
                    totals[status]+=(h-l)*(v-u)
            check(sum(totals.values())==common);covers.append(cover)
        ec,kc=sorted(ecut),sorted(kcut);nx,ny=len(ec)-1,len(kc)-1
        check(max(len(ec),len(kc))<=MAX_BOUNDARIES and nx*ny<=MAX_CELLS)
        ex={v:i for i,v in enumerate(ec)};ky={v:i for i,v in enumerate(kc)};mapped=[]
        for side in covers:
            vals=[None]*(nx*ny)
            for l,h,u,v,s in side:
                for j in range(ky[u],ky[v]):
                    for i in range(ex[l],ex[h]):
                        idx=j*nx+i;check(vals[idx] is None);vals[idx]=s
            check(all(v in STATES for v in vals));mapped.append(vals)
        for j,(kl,kh) in enumerate(zip(kc,kc[1:])):
            for i,(el,eh) in enumerate(zip(ec,ec[1:])):
                idx=j*nx+i;l,r=mapped[0][idx],mapped[1][idx];v=(eh-el)*(kh-kl)
                check(v>0 and es<=el+de<eh+de<=ee and ks<=kl+dk<kh+dk<=ke)
                matrix[l][r]+=v
                cell=dict(cell_id=idx,effective_start=stamp(el),effective_end=stamp(eh),known_start=stamp(kl),known_end=stamp(kh),base_status=l,shifted_status=r,area_seconds_squared=v)
                cells.append(cell)
                if witness[l][r] is None:witness[l][r]=dict(cell_id=idx,effective_at=cell["effective_start"],known_at=cell["known_start"],shifted_effective_at=stamp(el+de),shifted_known_at=stamp(kl+dk))
        groups=components(cells,nx,ny)
    left={l:sum(matrix[l].values()) for l in STATES};right={r:sum(matrix[l][r] for l in STATES) for r in STATES}
    check(left==base_tot and right==shift_tot and sum(left.values())==sum(right.values())==common)
    outside_base={s:full[s]-left[s] for s in STATES};outside_shift={s:full[s]-right[s] for s in STATES}
    check(all(v>=0 for v in outside_base.values()) and all(v>=0 for v in outside_shift.values()))
    check(sum(outside_base.values())==sum(outside_shift.values())==out_domain)
    robust=matrix["allowed_selected"]["allowed_selected"]
    check(sum(x["area_seconds_squared"] for x in groups)==robust)
    check(sorted(i for g in groups for i in g["cell_ids"])==[x["cell_id"] for x in cells if x["base_status"]==x["shifted_status"]=="allowed_selected"])
    acceptance="unavailable_zero_common_area" if not common else "all" if robust==common else "partial" if robust else "none"
    out=dict(schema="pocket.lattice.l04.clock_offset_robustness.v1",
        scope="One explicitly fixed signed clock offset on supplied declared query geometry, common base-coordinate domain only. No guessed drift, probability, extrapolation or chronology truth.",
        reviewed_c_sha256=C_PIN,reviewed_a_sha256=A_PIN,reviewed_root_sha256=ROOT_PIN,
        surface_sha256=report["surface_sha256"],query_receipt_sha256=req["query_receipt_sha256"],
        original_window={k:report[k] for k in WINDOW},
        effective_offset_seconds=de,known_offset_seconds=dk,common_domain=common_domain,
        original_area_seconds_squared=area,common_area_seconds_squared=common,outside_domain_area_seconds_squared=out_domain,
        full_original_areas=full,base_areas=left,shifted_areas=right,base_outside_areas=outside_base,shifted_outside_areas=outside_shift,
        joint_areas=matrix,robust_allowed_area_seconds_squared=robust,acceptance=acceptance,
        minimum_joint_status_witnesses=witness,refined_cells=len(cells),cells=cells,robust_allowed_components=groups,
        status_conservation_verified=True,actual_source_truth_verified=False)
    check(len(canon(out))+1<=MAX_OUTPUT);return out
def main():
    try:
        check(len(sys.argv)==1);raw=sys.stdin.buffer.read(MAX_INPUT+1);check(len(raw)<=MAX_INPUT)
        s=c._SURFACE._pinned_dependency(check_disk=True)
        req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=s._strict_object,parse_int=s._integer,parse_float=s._float,parse_constant=s._constant)
        res=audit(req);sys.stdout.buffer.write(canon(res)+b"\n");return 0
    except (ImportError,OSError,ValueError,TypeError,KeyError,OverflowError,RecursionError):
        print('{"error":"INVALID_INPUT"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
