"""Packing and drawing in integer units. These are geometric planning aids.
All search is deterministic and bounded. The solvers use heuristics and
identify leftover parts explicitly. No operational instructions are sent.
"""
from itertools import combinations,permutations
import math
from lab_core import tool,require,artifact

_BOARD=[240,120]
_PARTS=[[115,70],[100,50],[90,50],[70,42],[66,60],[45,36]]
_CARTON=[10,8,8]
_BOXES=[[6,4,4],[4,4,4],[5,4,4],[5,4,4],[7,3,2]]
_COLORS=['#18b6a8','#6b69df','#ec8762','#3695d6','#d5a032','#ae67bd','#49a960']


def _dimensions(row,dim):
    require(len(row)==dim and all(type(x)==int and 0<x<=1000000 for x in row),
            f"Use {dim} positive integer dimensions up to 1000000")


def _rectangles(sheet,parts,gap):
    _dimensions(sheet,2)
    require(0<=gap<=10000 and 1<=len(parts)<=96,"Use up to 96 parts and a nonnegative clearance up to 10000")
    for p in parts:
        _dimensions(p,2)


def _separate(a,b,gap=0):
    x,y,w,h=a
    u,v,s,t=b
    return x+w+gap<=u or u+s+gap<=x or y+h+gap<=v or v+t+gap<=y


def _split(holes,occupied):
    """Subtract occupied half-open rectangle, then remove covered maximal candidates."""
    l,b,w,h=occupied
    r,t=l+w,b+h
    fragments=set()
    for x,y,dx,dy in holes:
        if _separate([x,y,dx,dy],occupied):
            fragments.add((x,y,dx,dy))
            continue
        if x<l:
            fragments.add((x,y,l-x,dy))
        if b>y:
            fragments.add((x,y,dx,b-y))
        if x+dx>r:
            fragments.add((r,y,x+dx-r,dy))
        if y+dy>t:
            fragments.add((x,t,dx,y+dy-t))
    remaining=[]
    for x,y,dx,dy in sorted(fragments,key=lambda a:(-a[2]*a[3],a)):
        if not any(u<=x and v<=y and u+w>=x+dx and v+h>=y+dy for u,v,w,h in remaining):
            remaining.append((x,y,dx,dy))
    return remaining


def _nest(sheet,parts,gap,rotate,max_sheets,by_area):
    W,H=sheet
    def priority(i):
        w,h=parts[i]
        return (-w*h,-max(w,h),i) if by_area else (-max(w,h),-w*h,i)
    spaces=[]
    packed=[]
    missed=[]
    for i in sorted(range(len(parts)),key=priority):
        candidates=[]
        for page,rects in enumerate(spaces+[[(0,0,W+gap,H+gap)]]):
            if page>=max_sheets:
                break
            for x,y,fw,fh in rects:
                for w,h in (parts[i],parts[i][::-1]) if rotate else (parts[i],):
                    a,b=fw-(w+gap),fh-(h+gap)
                    if min(a,b)<0:
                        continue
                    metric=(fw*fh-w*h,min(a,b)) if by_area else (min(a,b),max(a,b))
                    candidates.append((page,*metric,y,x,w,h))
            if candidates:
                break
        if not candidates:
            missed.append(i)
            continue
        page,_,_,y,x,w,h=min(candidates)
        if page==len(spaces):
            spaces.append([(0,0,W+gap,H+gap)])
        spaces[page]=_split(spaces[page],(x,y,w+gap,h+gap))
        packed.append([i,page,x,y,w,h])
    return sorted(packed),sorted(missed),len(spaces)


@tool("layout.nest","Place rectangular parts on multiple sheets with clearance and optional rotation. Output rows are [part,sheet,x,y,width,height] from zero.",
      dict(sheet=_BOARD,parts=_PARTS,gap=2),{"placed":6,"unplaced":[]})
def nest(sheet:list[int],parts:list[list[int]],gap:int=0,rotate:bool=True,max_sheets:int=10):
    _rectangles(sheet,parts,gap)
    require(1<=max_sheets<=24)
    def score(solution):
        rows,unplaced,pages=solution
        return len(unplaced),sum(math.prod(parts[i]) for i in unplaced),pages,rows
    rows,unplaced,pages=min((_nest(sheet,parts,gap,rotate,max_sheets,s) for s in (False,True)),key=score)
    used=sum(r[4]*r[5] for r in rows)
    return dict(sheet=sheet,placements=rows,placed=len(rows),pages=pages,unplaced=unplaced,
                utilization=used/(pages*math.prod(sheet)) if pages else 0,area_used=used,
                complete=not unplaced,rotation_allowed=rotate,gap=gap,method="best of two greedy rectangle placements")


def _violations(sheet,placements,gap):
    W,H=sheet
    errors=[]
    require(0<=gap<=10000 and len(placements)<=96)
    for k,r in enumerate(placements):
        require(len(r)==6,"Placement rows are [part,page,x,y,width,height]")
        i,page,x,y,w,h=r
        if min(x,y,i,page)<0 or page>23 or min(w,h)<=0 or x+w>W or y+h>H:
            errors.append(["bounds",k])
    for (i,a),(j,b) in combinations(enumerate(placements),2):
        if a[1]==b[1] and not _separate(a[2:],b[2:],gap):
            errors.append(["overlap_or_clearance",i,j])
    return errors


@tool("layout.audit","Independently check inventory, rotations, bounds, overlaps and minimum gaps for a sheet plan",
      dict(sheet=[20,10],parts=[[10,10],[10,10]],placements=[[0,0,0,0,10,10],[1,0,10,0,10,10]]),
      {"valid":True,"missing":[]})
def layout_check(sheet:list[int],parts:list[list[int]],placements:list[list[int]],gap:int=0,rotate:bool=True):
    _rectangles(sheet,parts,gap)
    errors=_violations(sheet,placements,gap)
    seen=set()
    for k,(i,_,x,y,w,h) in enumerate(placements):
        if i in seen or not 0<=i<len(parts):
            errors.append(["invalid_part_id",k])
        elif parts[i]!=[w,h] and not (rotate and parts[i]==[h,w]):
            errors.append(["incorrect_dimensions",k])
        seen.add(i)
    missing=sorted(set(range(len(parts)))-seen)
    return dict(valid=not errors and not missing,missing=missing,error_count=len(errors),errors=errors[:64])


def _canvas(width,height,title,items):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
            f'role="img" font-family="DejaVu Sans,sans-serif"><title>{title}</title>'
            f'<rect width="100%" height="100%" fill="#f5f8fa"/>'
            f'<text x="44" y="48" font-size="24" font-weight="bold" fill="#152640">{title}</text>'
            +''.join(items)+'</svg>')


def _valid_sheet(sheet,placements):
    _dimensions(sheet,2)
    require(placements and not _violations(sheet,placements,0),"Plan is empty, overlaps or exceeds the sheet")
    require(len({r[0] for r in placements})==len(placements),"Repeated part ID")
    return sorted({r[1] for r in placements})


_PLAN=[[0,0,0,0,100,60],[1,0,102,0,120,90],[2,0,0,62,90,50]]


@tool("layout.sheet_svg","Draw a numbered multi-sheet SVG layout with dimensions and material utilization",
      dict(sheet=_BOARD,placements=_PLAN),{"sheets":1,"parts":3})
def sheet_drawing(sheet:list[int],placements:list[list[int]]):
    pages=_valid_sheet(sheet,placements)
    W,H=sheet
    scale=min(864/W,575/H)
    pitch=math.ceil(scale*H)+92
    out=[]
    for j,page in enumerate(pages):
        top=114+j*pitch
        boxes=[r for r in placements if r[1]==page]
        frac=sum(w*h for _,_,_,_,w,h in boxes)/(W*H)
        out.append(f'<text x="46" y="{top-14}" font-size="16" fill="#2a405b">Sheet {page+1}   ·   {W} × {H}   ·   {100*frac:.1f}% used</text>'
                   f'<rect x="46" y="{top}" width="{W*scale:g}" height="{H*scale:g}" fill="#e3e9ef" stroke="#9cb2c2"/>')
        for i,_,x,y,w,h in boxes:
            l,t=46+scale*x,top+scale*y
            out.append(f'<rect x="{l:g}" y="{t:g}" width="{w*scale:g}" height="{h*scale:g}" fill="{_COLORS[i%7]}" stroke="white">'
                       f'<title>Part {i+1}, {w} × {h} at {x}, {y}</title></rect>')
            if scale*w>40 and scale*h>24:
                label=f'#{i+1}' if scale*w<152 else f'#{i+1}    {w} × {h}'
                out.append(f'<text x="{l+scale*w/2:g}" y="{t+scale*h/2+4:g}" text-anchor="middle" fill="white" font-size="13">{label}</text>')
    return artifact("sheet-plan.svg","image/svg+xml",_canvas(956,len(pages)*pitch+80,"Sheet layout",out),sheets=len(pages),parts=len(placements))


@tool("layout.dxf","Write a DXF drawing with separate layers for sheet outlines and part edges in drawing units",
      dict(sheet=_BOARD,placements=_PLAN),{"segments":16,"parts":3})
def dxf(sheet:list[int],placements:list[list[int]]):
    pages=_valid_sheet(sheet,placements)
    W,H=sheet
    records=['0','SECTION','2','HEADER','9','$ACADVER','1','AC1009','0','ENDSEC','0','SECTION','2','ENTITIES']
    def draw(layer,left,bottom,w,h):
        p=[(left,bottom),(left+w,bottom),(left+w,bottom+h),(left,bottom+h),(left,bottom)]
        for (x,y),(u,v) in zip(p,p[1:]):
            records.extend(('0','LINE','8',layer,'10',str(x),'20',str(y),'30','0','11',str(u),'21',str(v),'31','0'))
    for j,page in enumerate(pages):
        offset=j*(W+max(1,W//10))
        draw("SHEETS",offset,0,W,H)
        for i,k,x,y,w,h in placements:
            if k==page:
                draw(f'PART_{i+1}',offset+x,H-y-h,w,h)
    records+=['0','ENDSEC','0','EOF']
    return artifact("layout.dxf","application/dxf",'\r\n'.join(records)+'\r\n',parts=len(placements),
                    segments=(len(placements)+len(pages))*4,units="drawing units")


def _valid_boxes(carton,boxes):
    _dimensions(carton,3)
    require(1<=len(boxes)<=32,"Use 1 to 32 boxes")
    for b in boxes:
        _dimensions(b,3)


def _cross(a,b):
    return all(a[j]<b[j]+b[j+3] and b[j]<a[j]+a[j+3] for j in range(3))


def _support(item,others):
    x,y,z,w,d,h=item
    if z==0:
        return w*d
    area=0
    for u,v,k,a,b,c in others:
        if k+c==z:
            area+=max(0,min(x+w,u+a)-max(x,u))*max(0,min(y+d,v+b)-max(y,v))
    return area


def _cargo(carton,boxes,rotate,sort_area):
    places=[]
    omitted=[]
    def order(i):
        w,d,h=boxes[i]
        return (-(w*d if sort_area else w*d*h),-max(boxes[i]),i)
    for i in sorted(range(len(boxes)),key=order):
        shapes=sorted(set(permutations(boxes[i]))) if rotate else [boxes[i]]
        best=None
        others=[r[1:] for r in places]
        for x,y,z in sorted(set([(0,0,0)]+[(r[0]+r[3],r[1],r[2]) for r in others]+
                                   [(r[0],r[1]+r[4],r[2]) for r in others]+[(r[0],r[1],r[2]+r[5]) for r in others])):
            for w,d,h in shapes:
                if x+w>carton[0] or y+d>carton[1] or z+h>carton[2]:
                    continue
                new=[x,y,z,w,d,h]
                if any(_cross(new,r) for r in others) or _support(new,others)!=w*d:
                    continue
                rank=(z+h,z,y+d,x+w,y,x,w,d,h)
                if best is None or rank<best[0]:
                    best=rank,new
        if best is None:
            omitted.append(i)
        else:
            places.append([i,*best[1]])
    return sorted(places),sorted(omitted)


@tool("layout.cargo","Pack boxes in a single carton with optional axis rotations, collision checks and full geometric support under each base",
      dict(carton=_CARTON,boxes=_BOXES),{"count":5,"complete":True})
def cargo(carton:list[int],boxes:list[list[int]],rotate:bool=True):
    _valid_boxes(carton,boxes)
    placements,unplaced=min((_cargo(carton,boxes,rotate,order) for order in (True,False)),
                            key=lambda q:(len(q[1]),sum(math.prod(boxes[i]) for i in q[1]),q[0]))
    used=sum(math.prod(r[4:]) for r in placements)
    return dict(carton=carton,count=len(placements),placements=placements,unplaced=unplaced,complete=not unplaced,
                volume_used=used,utilization=used/math.prod(carton),columns=["id","x","y","z","width","depth","height"],
                method="Greedy placement. Geometric support only. Load strength and transit safety are outside this model.")


def _check_cargo(carton,placements):
    errors=[]
    require(len(placements)<=32)
    for i,v in enumerate(placements):
        require(len(v)==7,"Cargo rows are [id,x,y,z,width,depth,height]")
        if min(v[:4])<0 or min(v[4:])<1 or any(v[j+1]+v[j+4]>carton[j] for j in range(3)):
            errors.append(["out_of_bounds",i])
    for (i,a),(j,b) in combinations(enumerate(placements),2):
        if _cross(a[1:],b[1:]):
            errors.append(["collision",i,j])
    for i,row in enumerate(placements):
        if _support(row[1:],[r[1:] for r in placements])!=row[4]*row[5]:
            errors.append(["incomplete_base",i])
    return errors


@tool("layout.cargo_audit","Verify a 3D layout against an item list and compute mass center from the supplied item weights",
      dict(carton=[4,2,2],boxes=[[2,2,2],[2,2,2]],placements=[[0,0,0,0,2,2,2],[1,2,0,0,2,2,2]],mass=[1,3]),
      {"valid":True,"mass":4,"center":[2.5,1,1]})
def audit_cargo(carton:list[int],boxes:list[list[int]],placements:list[list[int]],mass:list[float],rotate:bool=True):
    _valid_boxes(carton,boxes)
    require(len(mass)==len(boxes) and min(mass)>0)
    errors=_check_cargo(carton,placements)
    seen=set()
    for j,row in enumerate(placements):
        i=row[0]
        if i in seen or not 0<=i<len(boxes):
            errors.append(["invalid_id",j])
        elif not (sorted(boxes[i])==sorted(row[4:]) if rotate else boxes[i]==row[4:]):
            errors.append(["unexpected_shape",j])
        seen.add(i)
    missing=sorted(set(range(len(boxes)))-seen)
    valid=not missing and not errors
    center=[sum(mass[r[0]]*(r[j]+r[j+3]/2) for r in placements)/sum(mass) for j in (1,2,3)] if valid else None
    return dict(valid=valid,missing=missing,errors=errors[:64],error_count=len(errors),mass=sum(mass),center=center)


@tool("layout.cargo_svg","Render an isometric SVG packing diagram with box identifiers and projected carton frame",
      dict(carton=[8,6,6],placements=[[0,0,0,0,4,6,5],[1,4,0,0,4,5,3]]),{"boxes":2})
def cargo_svg(carton:list[int],placements:list[list[int]]):
    _dimensions(carton,3)
    require(placements and not _check_cargo(carton,placements) and len({r[0] for r in placements})==len(placements),
            "Check cargo bounds, support and collisions before plotting")
    W,D,H=carton
    s=min(760/(.866*(W+D)),520/(H+.5*(W+D)))
    def xy(x,y,z):
        return 450+.866*(x-y-(W-D)/2)*s,100+(.5*(x+y)+H-z)*s
    def verts(x,y,z,w,d,h):
        return [xy(x+w*(i&1),y+d*((i>>1)&1),z+h*((i>>2)&1)) for i in range(8)]
    def poly(pts,ids):
        return ' '.join(f"{pts[i][0]:.2f},{pts[i][1]:.2f}" for i in ids)
    frame=verts(0,0,0,W,D,H)
    out=[f'<polygon points="{poly(frame,[0,1,3,2])}" fill="#dce6ef"/>']
    for i,x,y,z,w,d,h in sorted(placements,key=lambda row:sum(row[1:4])):
        p=verts(x,y,z,w,d,h)
        for face,opacity in (([2,3,7,6],.9),([1,3,7,5],.72),([4,5,7,6],1)):
            out.append(f'<polygon points="{poly(p,face)}" fill="{_COLORS[i%7]}" opacity="{opacity}" stroke="#f4f7fa" stroke-width="1.3"/>')
        u,v=xy(x+w/2,y+d/2,z+h)
        if min(w,d)*s>19:
            out.append(f'<text x="{u:.1f}" y="{v+4:.1f}" fill="white" font-size="13" text-anchor="middle">{i+1}</text>')
    for side in ([4,5,7,6,4],[0,4],[1,5],[2,6],[3,7]):
        out.append(f'<polyline points="{poly(frame,side)}" stroke="#384d78" stroke-dasharray="5 4" stroke-width="1" fill="none"/>')
    out.append(f'<text x="44" y="662" font-size="14" fill="#2d435d">Carton   {W} × {D} × {H}      ·      {len(placements)} placed</text>')
    return artifact("carton.svg","image/svg+xml",_canvas(900,704,"Packing study",out),boxes=len(placements))


@tool("layout.select_carton","Compare cartons [width,depth,height,cost] and choose the least costly full packing demonstrated by the search",
      dict(cartons=[[3,3,3,2],[4,2,2,4],[4,4,4,7]],boxes=[[2,2,2],[2,2,2]]),{"selected":1,"cost":4})
def select_carton(cartons:list[list[int]],boxes:list[list[int]],rotate:bool=True):
    require(1<=len(cartons)<=15 and len(boxes)<=16)
    _valid_boxes(cartons[0][:3],boxes)
    choices=[]
    for i,c in enumerate(cartons):
        require(len(c)==4 and c[3]>=0)
        _dimensions(c[:3],3)
        if math.prod(c[:3])>=sum(math.prod(b) for b in boxes):
            candidate=cargo(c[:3],boxes,rotate)
            if candidate['complete']:
                choices.append((c[3],math.prod(c[:3]),i,candidate))
    if not choices:
        return dict(selected=None,detail="No full placement found. This heuristic does not prove infeasibility.")
    cost,_,key,chosen=min(choices)
    return dict(selected=key,cost=cost,packed=chosen,feasible_found=len(choices))
