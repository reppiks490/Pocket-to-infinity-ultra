"""Explicit same-domain revision history typed payload comparison."""
import hashlib
import json
from pathlib import Path
import sys
from types import ModuleType
ROOT=Path(__file__).resolve().parents[3]
PINS=(
("portable_lattice/l04/asof-surface-delta/surface_delta.py",9378,"45f115238d494e9912fd53297ee7f26b7884c5707d30a44a64cc2ff4b036574b"),
("portable_lattice/l04/query-rectangle/query_rectangle.py",8746,"71051f17f885ab54e19f342b40c35cc4a03e4ec76462fda78fc469b2d3855d3d"),
("portable_lattice/l04/asof-surface/surface.py",9269,"1efcbdeea5b019387ef8bcda032c694b2d68bdde6e3109267483e61994864315"),
("portable_lattice/l04/bitemporal.py",5147,"aee211baa6714029fd29f1aa7c62335d99ccf89831cbafb8b08fec8e9095a3f0"))
MAX_INPUT=4*1024*1024
MAX_OUTPUT=8*1024*1024
WINDOW=("effective_start","effective_end","known_start","known_end")
STATUSES=("allowed_selected","disallowed_selected","no_selection")
CLASSES=("same_identity_equal_payload","same_identity_different_payload","changed_identity_equal_payload","changed_identity_different_payload","withheld")
def require(ok):
    if not ok:raise ValueError("INVALID_HISTORY_PAYLOAD_CONCORDANCE")
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(x):return hashlib.sha256(canon(x)).hexdigest()
def pins():
    out=[]
    for rel,n,h in PINS:
        p=ROOT/rel;require(not p.is_symlink())
        with p.open("rb") as f:b=f.read(n+1)
        require(len(b)==n and hashlib.sha256(b).hexdigest()==h);out.append((p,b))
    return out
def load(p,b,name):
    m=ModuleType(name);m.__file__=str(p);exec(compile(b,str(p),"exec",dont_inherit=True),m.__dict__);return m
try:
    checked=pins()
    B=load(*checked[0],"_l04_fixed_B");C=load(*checked[1],"_l04_fixed_C")
except (ValueError,ImportError,OSError,SyntaxError):
    if __name__=="__main__":print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
    raise
def exact(r,keys):require(type(r) is dict and set(r)==set(keys))
def hex64(x):return type(x) is str and len(x)==64 and all(c in "0123456789abcdef" for c in x)
def status(row,allowed):
    return "no_selection" if row is None else "allowed_selected" if row["revision_id"] in allowed else "disallowed_selected"
def choose(rows,e,k):
    return max((r for r in rows if r["effective_at"]<=e and r["recorded_at"]<=k),key=lambda r:(r["effective_at"],r["recorded_at"]),default=None)
def fill(cells,ec,kc,extract):
    ei={x:i for i,x in enumerate(ec)};ki={x:i for i,x in enumerate(kc)}
    nx=len(ec)-1;ny=len(kc)-1
    out={}
    sec=C._SURFACE._sec
    for c in cells:
        a,b,d,f=(sec(c[k]) for k in WINDOW)
        require(c["area_seconds_squared"]==(b-a)*(f-d))
        val=extract(c)
        for y in range(ki[d],ki[f]):
            for x in range(ei[a],ei[b]):
                i=y*nx+x;require(i not in out);out[i]=val
    require(len(out)==nx*ny);return out
def audit(req):
    pins()
    exact(req,("before_query","after_query","before_query_receipt_sha256","after_query_receipt_sha256","identity_delta_receipt_sha256"))
    require(len(canon(req))<=MAX_INPUT)
    q=[req[s+"_query"] for s in ("before","after")]
    c=[]
    for side,d in zip(("before","after"),q):
        h=req[side+"_query_receipt_sha256"];require(hex64(h))
        r=C.audit(d);require(sha(r)==h);c.append(r)
    require(q[0]["entity_id"]==q[1]["entity_id"])
    require(all(c[0][k]==c[1][k] for k in WINDOW))
    entity=q[0]["entity_id"];br={}
    for side,d in zip(("before","after"),q):
        br[side]=d["surface"];br[side+"_surface_sha256"]=d["surface_sha256"]
    h=req["identity_delta_receipt_sha256"];require(hex64(h))
    b=B.audit(br);require(sha(b)==h)
    sec=C._SURFACE._sec;stamp=C._SURFACE._stamp
    es,ee,ks,ke=(sec(c[0][k]) for k in WINDOW)
    area=(ee-es)*(ke-ks);require(b["area_seconds_squared"]==c[0]["area_seconds_squared"]==c[1]["area_seconds_squared"]==area)
    ecut={es,ee};kcut={ks,ke}
    for report in [*c,b]:
        for cell in report["cells"]:
            ecut.update(sec(cell[k]) for k in WINDOW[:2]);kcut.update(sec(cell[k]) for k in WINDOW[2:])
    ec,kc=sorted(ecut),sorted(kcut);nx=len(ec)-1;ny=len(kc)-1;n=nx*ny
    require(max(len(ec),len(kc))<=96 and n<=2048)
    rows=[[r for r in d["surface"]["revisions"] if r["entity_id"]==entity] for d in q]
    require(n*4*max(1,sum(map(len,rows)))<=2_000_000)
    allowed=[set(d["allowed_revision_ids"]) for d in q]
    cfill=[fill(r["cells"],ec,kc,lambda x:(x["revision_id"],x["status"])) for r in c]
    def trans(cell):
        hits=[r for r in cell["transitions"] if r["entity_id"]==entity];require(len(hits)<=1)
        if not hits:return (None,None,"unchanged_absent")
        t=hits[0];return t["before_revision_id"],t["after_revision_id"],t["category"]
    bf=fill(b["cells"],ec,kc,trans)
    matrix={s:{t:0 for t in STATUSES} for s in STATUSES};totals={k:0 for k in CLASSES};cells=[];wit={};probes=0
    bc={k:0 for k in B.CATEGORIES}
    for y in range(ny):
        for x in range(nx):
            i=y*nx+x;el,eh=ec[x:x+2];kl,kh=kc[y:y+2]
            chosen=None
            for e,k in sorted({(el,kl),(eh-1,kl),(el,kh-1),(eh-1,kh-1)}):
                selected=[choose(r,stamp(e),stamp(k)) for r in rows]
                # Identity is unique in each validated history; if same ID,
                # exact actual row cannot vary within the declared history.
                identities=tuple(r["revision_id"] if r else None for r in selected)
                require(all(cfill[j][i]==(identities[j],status(selected[j],allowed[j])) for j in (0,1)))
                require(bf[i][:2]==identities)
                if chosen is None:chosen=selected
                probes+=1
            left,right=chosen;s,t=status(left,allowed[0]),status(right,allowed[1]);p,v=bf[i][:2]
            cat="unchanged_absent" if p is None and v is None else "gained" if p is None else "lost" if v is None else "unchanged_selected" if p==v else "changed"
            require(cat==bf[i][2])
            da=(eh-el)*(kh-kl);bc[cat]+=da;matrix[s][t]+=da
            label="withheld"
            if s==t=="allowed_selected":
                label=("same_identity" if p==v else "changed_identity")+("_equal_payload" if canon(left["payload"])==canon(right["payload"]) else "_different_payload")
            totals[label]+=da
            cell=dict(effective_start=stamp(el),effective_end=stamp(eh),known_start=stamp(kl),known_end=stamp(kh),
                      area_seconds_squared=da,before_status=s,after_status=t,concordance=label)
            cells.append(cell);wit.setdefault(label,dict(effective_at=stamp(el),known_at=stamp(kl)))
    expected=[r["areas"] for r in b["entities"] if r["entity_id"]==entity]
    require(len(expected)<=1 and bc==(expected[0] if expected else dict.fromkeys(B.CATEGORIES,0)|{"unchanged_absent":area}))
    require(all(sum(matrix[s].values())==c[0]["areas"][s] and sum(matrix[t][s] for t in STATUSES)==c[1]["areas"][s] for s in STATUSES))
    require(sum(totals.values())==sum(sum(v.values()) for v in matrix.values())==area)
    eligible=matrix["allowed_selected"]["allowed_selected"]
    require(eligible==area-totals["withheld"])
    result={k:c[0][k] for k in WINDOW}
    result.update(schema="pocket.lattice.l04.history_payload_concordance.v1",scope="Explicit same-entity same-window two supplied histories, typed payload agreement only where both caller allow sets admit selected revision.",
                  input_sha256=sha(req),identity_delta_receipt_sha256=h,before_query_receipt_sha256=req["before_query_receipt_sha256"],after_query_receipt_sha256=req["after_query_receipt_sha256"],
                  area_seconds_squared=area,eligible_comparison_area=eligible,status_joint_areas=matrix,concordance_areas=totals,refined_cell_count=n,independent_corner_pairs=probes,cells=cells,minimum_witness_coordinates=wit,
                  availability="unavailable_zero_area" if not area else "unavailable_no_jointly_allowed" if not eligible else "complete" if eligible==area else "partial",
                  actual_source_truth_verified=False,source_ranking_performed=False,chronology_inferred=False)
    require(len(canon(result))+1<=MAX_OUTPUT)
    return result
def main():
    try:
        require(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
        p=C._SURFACE._pinned_dependency(check_disk=True)
        req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=p._strict_object,parse_int=p._integer,parse_float=p._float,parse_constant=p._constant)
        sys.stdout.buffer.write(canon(audit(req))+b"\n");return 0
    except (ValueError,TypeError,KeyError,ImportError,OSError,OverflowError,RecursionError):
        print('{"error":"INVALID_HISTORY_PAYLOAD_CONCORDANCE"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
