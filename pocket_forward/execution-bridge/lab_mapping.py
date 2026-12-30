"""Geographic and planar measurements. Geographic pairs use [longitude, latitude].
Small-area results are approximations in metres, unsuitable for navigation or cadastral use.
"""
from bisect import bisect_right, bisect_left
from itertools import combinations
from heapq import heappop,heappush
import math
from math import sin,cos,asin,acos,tan,sqrt,atan2,radians as rad,degrees as deg
from lab_core import require,tool,artifact

_A=6378137.
_F=1/298.257223563
_E=_F*(2-_F)
_K=.9996
_R=6371008.8
_RING=[[0,0],[8,0],[8,6],[0,6]]
_PATH=[[0,1],[2,1],[2,3],[3,3],[3,2],[7,2]]
_TRACK=[[-122.42,37.77],[-122.41,37.775],[-122.40,37.78]]


def _xy(x,n=1,limit=512):
    require(n<=len(x)<=limit and all(len(p)==2 for p in x),"Supply a bounded list of two-dimensional points")


def _geo(x):
    require(len(x)==2 and -180<=x[0]<=180 and -90<=x[1]<=90,"Use [longitude,latitude] in degrees")


def _delta(value):
    return (value+180)%360-180


def _dist(p,q):
    a,b=rad(p[1]),rad(q[1])
    h=sin((b-a)/2)**2+cos(a)*cos(b)*sin(rad(_delta(q[0]-p[0]))/2)**2
    return 2*_R*asin(sqrt(min(1,max(0,h))))


def _zone(lon,lat):
    n=min(60,int((lon+180)//6)+1)
    if 56<=lat<64 and 3<=lon<12:
        n=32
    if 72<=lat<=84 and 0<=lon<42:
        n=31+2*bisect_right([9,21,33],lon)
    return n


def _meridian(phi):
    e=_E
    return _A*((1-e/4-3*e**2/64-5*e**3/256)*phi-
               (3*e/8+3*e**2/32+45*e**3/1024)*sin(2*phi)+
               (15*e**2/256+45*e**3/1024)*sin(4*phi)-35*e**3/3072*sin(6*phi))


def _project(lon,lat,zone):
    # Truncated transverse Mercator series on WGS 84. Bounded to a single zone.
    p=rad(lat)
    a=cos(p)*rad(lon-(zone*6-183))
    t=tan(p)**2
    ep=_E/(1-_E)
    c=ep*cos(p)**2
    n=_A/sqrt(1-_E*sin(p)**2)
    east=500000+_K*n*(a+(1-t+c)*a**3/6+(5-18*t+t*t+72*c-58*ep)*a**5/120)
    north=_K*(_meridian(p)+n*tan(p)*(a**2/2+(5-t+9*c+4*c*c)*a**4/24+
                                     (61-58*t+t*t+600*c-330*ep)*a**6/720))
    return east,north


@tool("mapping.utm","Project [longitude,latitude] in degrees to WGS84 UTM metres with Norway and Svalbard exceptions",
      dict(point=[3,0]),{"zone":31,"hemisphere":"N","easting":500000,"northing":0})
def utm(point:list[float]):
    _geo(point)
    lon,lat=point
    require(-80<=lat<=84,"UTM covers 80 south through 84 north")
    zone=_zone(lon,lat)
    x,y=_project(lon,lat,zone)
    return dict(zone=zone,hemisphere="N" if lat>=0 else "S",easting=x,northing=y+(10000000 if lat<0 else 0),
                epsg=(32600 if lat>=0 else 32700)+zone,method="WGS84 approximate transverse Mercator")


@tool("mapping.from_utm","Invert a WGS84 UTM grid coordinate and check its forward residual in metres",
      dict(zone=31,hemisphere="N",easting=500000,northing=0),{"point":[3,0],"residual_m":0})
def from_utm(zone:int,hemisphere:str,easting:float,northing:float):
    require(1<=zone<=60 and hemisphere in ("N","S") and 100000<=easting<=900000 and 0<=northing<=10000000)
    north=northing-(10000000 if hemisphere=="S" else 0)
    lon=zone*6-183.
    lat=north/111000
    for _ in range(10):
        require(-81<=lat<=85,"Use supported UTM latitudes")
        x,y=_project(lon,lat,zone)
        if math.hypot(x-easting,y-north)<1e-6:
            break
        scale=.00001
        x1,y1=_project(lon+scale,lat,zone)
        x2,y2=_project(lon,lat+scale,zone)
        a,b=(x1-x)/scale,(x2-x)/scale
        c,d=(y1-y)/scale,(y2-y)/scale
        det=a*d-b*c
        lon+=((easting-x)*d-(north-y)*b)/det
        lat+=((north-y)*a-(easting-x)*c)/det
    x,y=_project(lon,lat,zone)
    residual=math.hypot(x-easting,y-north)
    require(-180.000001<=lon<=180.000001 and -80.000001<=lat<=84.000001 and
            abs(lon-(zone*6-183))<=6.000001 and residual<.001,"Outside supported grid or convergence failed")
    return dict(point=[max(-180,min(180,lon)),lat],residual_m=residual)


@tool("mapping.local_grid","Map nearby WGS84 points to approximate local east and north metres from an origin across the date line",
      dict(origin=[179.99,0],points=[[-179.99,0]]),{"xy":[[2226.389815866,0]]})
def grid(origin:list[float],points:list[list[float]]):
    _geo(origin)
    _xy(points)
    p=rad(origin[1])
    d=1-_E*sin(p)**2
    sx=rad(_A*cos(p)/sqrt(d))
    sy=rad(_A*(1-_E)/d**1.5)
    require(abs(origin[1])<=85,"Use a nonpolar origin")
    xy=[]
    for pt in points:
        _geo(pt)
        dx,dy=_delta(pt[0]-origin[0]),pt[1]-origin[1]
        require(max(abs(dx),abs(dy))<=1,"Local grid covers one degree from its origin")
        xy.append([dx*sx,dy*sy])
    return dict(xy=xy,metres_per_degree=[sx,sy],origin=origin)


@tool("mapping.route_slice","Extract the section of a geographic track between two metre marks, interpolating its endpoints",
      dict(track=[[0,0],[.02,0]],start_m=100,end_m=1100),{"length_m":1000,"start_segment":0,"end_segment":0})
def slice_route(track:list[list[float]],start_m:float,end_m:float):
    _xy(track,2)
    distances=[0.]
    _geo(track[0])
    for a,b in zip(track,track[1:]):
        _geo(b)
        delta=_dist(a,b)
        require(0<delta<=50000,"Adjacent samples must be distinct and within 50 km")
        distances.append(distances[-1]+delta)
    require(0<=start_m<end_m<=distances[-1],"Set endpoints inside the track")
    def loc(d):
        j=min(len(track)-2,bisect_right(distances,d)-1)
        frac=(d-distances[j])/(distances[j+1]-distances[j])
        a,b=track[j:j+2]
        return j,[_delta(a[0]+_delta(b[0]-a[0])*frac),a[1]+(b[1]-a[1])*frac]
    i,first=loc(start_m)
    j,last=loc(end_m)
    return dict(track=[first]+track[i+1:bisect_left(distances,end_m)]+[last],length_m=end_m-start_m,
                total_m=distances[-1],start_segment=i,end_segment=j,model="Spherical lengths with local linear interpolation")


@tool("mapping.radius_box","Compute tight latitude and longitude bounds for a spherical search radius, splitting at the antimeridian",
      dict(center=[179.9,10],radius_m=30000),{"crosses_date_line":True,"polar":False})
def radius_box(center:list[float],radius_m:float):
    _geo(center)
    require(0<radius_m<=math.pi*_R)
    lon,lat=center
    d=radius_m/_R
    lo,hi=max(-90,lat-deg(d)),min(90,lat+deg(d))
    polar=hi==90 or lo==-90
    if polar:
        boxes=[[-180,lo,180,hi]]
    else:
        width=deg(asin(min(1,sin(d)/cos(rad(lat)))))
        l,r=_delta(lon-width),_delta(lon+width)
        boxes=[[l,lo,r,hi]] if l<=r else [[l,lo,180,hi],[-180,lo,r,hi]]
    return dict(boxes=boxes,crosses_date_line=len(boxes)>1,polar=polar)


@tool("mapping.sphere_area","Spherical area of a nonpolar geographic ring and optional cutouts, including antimeridian crossings",
      dict(rings=[[[0,0],[1,0],[1,1],[0,1]]]),{"km2":12363.718145180046})
def sphere_area(rings:list[list[list[float]]]):
    require(0<len(rings)<=40)
    areas=[]
    perimeter=0
    for ring in rings:
        _xy(ring,3)
        for p in ring:
            _geo(p)
        widths=[_delta(b[0]-a[0]) for a,b in zip(ring,ring[1:]+ring[:1])]
        require(abs(sum(widths))<1e-6 and all(abs(v)<180 for v in widths),"Use a nonpolar ring with unambiguous edges")
        pieces=[]
        for a,b,dx in zip(ring,ring[1:]+ring[:1],widths):
            pieces.append(rad(dx)*(sin(rad(a[1]))+sin(rad(b[1]))))
            perimeter+=_dist(a,b)
        areas.append(abs(math.fsum(pieces))*_R**2/2)
    value=areas[0]-sum(areas[1:])
    require(0<value<=2*math.pi*_R**2,"Check outer ring and cutout areas")
    return dict(km2=value/1e6,area_m2=value,perimeter_m=perimeter,
                assumptions="Simple outer ring, disjoint interior holes. Latitude trapezoids on a sphere.")


def _point_segment(p,a,b):
    vx,vy=b[0]-a[0],b[1]-a[1]
    d=vx*vx+vy*vy
    s=max(0,min(1,((p[0]-a[0])*vx+(p[1]-a[1])*vy)/d)) if d>0 else 0
    return math.hypot(p[0]-a[0]-s*vx,p[1]-a[1]-s*vy)


@tool("mapping.track_budget","Reduce a planar path to a fixed vertex budget by splitting at the largest residual, returning original indices and error",
      dict(points=[[0,0],[1,0],[2,4],[3,0],[4,0]],budget=3),{"indices":[0,2,4]})
def budget_path(points:list[list[float]],budget:int):
    _xy(points,2)
    require(2<=budget<=len(points))
    chosen=[0,len(points)-1]
    heap=[]
    def submit(a,b):
        if b>a+1:
            residual,i=min((-_point_segment(points[k],points[a],points[b]),k) for k in range(a+1,b))
            heappush(heap,(residual,i,a,b))
    submit(*chosen)
    for _ in range(budget-2):
        error,i,a,b=heappop(heap)
        chosen.append(i)
        submit(a,i)
        submit(i,b)
    chosen.sort()
    return dict(points=[points[i] for i in chosen],indices=chosen,max_segment_error=-heap[0][0] if heap else 0)


def _box(b):
    require(len(b)==4 and b[0]<b[2] and b[1]<b[3],"Use [left,bottom,right,top]")


def _segment(a,b,box):
    start,end=0.,1.
    dx,dy=b[0]-a[0],b[1]-a[1]
    for divisor,offset in ((-dx,a[0]-box[0]),(dx,box[2]-a[0]),(-dy,a[1]-box[1]),(dy,box[3]-a[1])):
        if not divisor:
            if offset<0:return None
        elif divisor<0:
            start=max(start,offset/divisor)
        else:
            end=min(end,offset/divisor)
    if start>=end or a==b:return None
    return [list(a) if start==0 else [a[0]+start*dx,a[1]+start*dy],
            list(b) if end==1 else [a[0]+end*dx,a[1]+end*dy]]


@tool("mapping.clip_path","Clip a planar polyline to a viewport, preserving separate visible runs and their lengths",
      dict(points=[[-1,2],[3,2],[5,2],[3,1]],box=[0,0,4,3]),{"runs":2,"paths":[[[0,2],[3,2],[4,2]],[[4,1.5],[3,1]]]})
def clip_path(points:list[list[float]],box:list[float]):
    _xy(points,2)
    _box(box)
    paths=[]
    for a,b in zip(points,points[1:]):
        result=_segment(a,b,box)
        if result:
            p,q=result
            if paths and paths[-1][-1]==p and p==a:
                paths[-1].append(q)
            else:
                paths.append([p,q])
    return dict(paths=paths,runs=len(paths),length=sum(math.dist(a,b) for path in paths for a,b in zip(path,path[1:])))


def _det(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])


def _signed_area(ring):
    return math.fsum(_det(ring[0],ring[j-1],ring[j]) for j in range(2,len(ring)))/2


def _ring(ring):
    _xy(ring,3,160)
    r=ring[:-1] if ring[-1]==ring[0] else ring[:]
    require(len(set(map(tuple,r)))==len(r)>=3 and _signed_area(r)!=0,"Use distinct vertices around a simple closed area")
    def intersects(a,b,c,d):
        if any(max(a[i],b[i])<min(c[i],d[i]) or max(c[i],d[i])<min(a[i],b[i]) for i in (0,1)):
            return False
        return _det(a,b,c)*_det(a,b,d)<=0 and _det(c,d,a)*_det(c,d,b)<=0
    for i,j in combinations(range(len(r)),2):
        if j!=i+1 and (i or j!=len(r)-1):
            require(not intersects(r[i-1],r[i],r[j-1],r[j]),"Self-intersecting ring")
    return r


def _signed_distance(p,ring):
    sign=-1
    d=math.inf
    for a,b in zip(ring,ring[1:]+ring[:1]):
        if (a[1]>p[1])!=(b[1]>p[1]) and p[0]<(p[1]-a[1])*(b[0]-a[0])/(b[1]-a[1])+a[0]:
            sign=-sign
        d=min(d,_point_segment(p,a,b))
    return d*sign


@tool("mapping.label_point","Place a map label inside a planar ring by maximizing clearance to all edges with a bounded error estimate",
      dict(ring=[[0,0],[4,0],[4,4],[0,4]],precision=.01),{"point":[2,2],"clearance":2})
def label(ring:list[list[float]],precision:float):
    pts=_ring(ring)
    xs,ys=zip(*pts)
    w,h=max(xs)-min(xs),max(ys)-min(ys)
    require(precision>=max(w,h)/1e6 and precision>0)
    todo=[]
    best=(0.,pts[0])
    probes=0
    def push(x,y,dx,dy):
        nonlocal probes,best
        probes+=1
        d=_signed_distance([x,y],pts)
        if d>best[0]:
            best=d,[x,y]
        upper=min(d+math.hypot(dx,dy),min(w,h)/2)
        heappush(todo,(-upper,x,y,dx,dy))
    push(min(xs)+w/2,min(ys)+h/2,w/2,h/2)
    while todo and -todo[0][0]>best[0]+precision and probes*len(pts)<360000:
        _,x,y,a,b=heappop(todo)
        if a>=b:
            push(x-a/2,y,a/2,b)
            push(x+a/2,y,a/2,b)
        else:
            push(x,y-b/2,a,b/2)
            push(x,y+b/2,a,b/2)
    bound=max(0,-todo[0][0]-best[0])
    require(best[0]>0,"No interior point resolved. Check shape and scale.")
    return dict(point=best[1],clearance=best[0],error_bound=bound,precision_met=bound<=precision,probes=probes)


@tool("mapping.triangulate","Tessellate a simple planar polygon into counterclockwise indexed triangles with an independent area check",
      dict(ring=[[0,0],[6,0],[6,5],[3,3],[0,5]]),{"face_count":3,"area":24})
def triangulate(ring:list[list[float]]):
    pts=_ring(ring)
    expected=_signed_area(pts)
    v=list(range(len(pts)))
    if expected<0:v.reverse()
    faces=[]
    while len(v)>3:
        for j,b in enumerate(v):
            a,c=v[j-1],v[(j+1)%len(v)]
            A,B,C=pts[a],pts[b],pts[c]
            if _det(A,B,C)<=0:
                continue
            if any(min(_det(A,B,pts[i]),_det(B,C,pts[i]),_det(C,A,pts[i]))>=0
                   for i in v if i not in (a,b,c)):
                continue
            faces.append([a,b,c])
            v.pop(j)
            break
        else:
            require(False,"Numerically degenerate polygon")
    faces.append(v)
    areas=[_det(pts[a],pts[b],pts[c])/2 for a,b,c in faces]
    area=math.fsum(areas)
    require(min(areas)>0 and math.isclose(area,abs(expected),rel_tol=1e-8),"Triangulation area mismatch")
    return dict(vertices=pts,triangles=faces,area=area,face_count=len(faces),areas=areas)


@tool("mapping.spatial_join","Assign planar points to all containing simple regions with boundary inclusion and counts by polygon",
      dict(points=[[1,1],[20,3],[2,2]],regions=[_RING,[[2,2],[4,2],[4,4],[2,4]]]),{"regions_by_point":[[0],[],[0,1]],"counts":[2,1]})
def spatial_join(points:list[list[float]],regions:list[list[list[float]]]):
    _xy(points,1,250)
    require(1<=len(regions)<=40 and sum(map(len,regions))<=1000)
    rings=[_ring(r) for r in regions]
    rows=[[] for _ in points]
    counts=[]
    for j,r in enumerate(rings):
        xs,ys=zip(*r)
        a,b,c,d=min(xs),min(ys),max(xs),max(ys)
        count=0
        for i,(x,y) in enumerate(points):
            if a<=x<=c and b<=y<=d and _signed_distance([x,y],r)>=0:
                rows[i].append(j)
                count+=1
        counts.append(count)
    return dict(regions_by_point=rows,counts=counts,unmatched=[i for i,r in enumerate(rows) if not r])


@tool("mapping.window_queries","Evaluate many bounding-box searches over a static collection with an x-sorted candidate index",
      dict(boxes=[[0,0,2,2],[1,2,4,5],[9,10,12,14]],windows=[[1,1,2,3],[8,8,13,16]]),
      {"matches":[[0,1],[2]],"counts":[2,1]})
def window_queries(boxes:list[list[float]],windows:list[list[float]]):
    require(boxes and windows and len(boxes)*len(windows)<=18000)
    for b in boxes+windows:
        _box(b)
    order=sorted(range(len(boxes)),key=lambda i:boxes[i][0])
    left=[boxes[i][0] for i in order]
    results=[]
    for l,b,r,t in windows:
        candidates=order[:bisect_right(left,r)]
        results.append(sorted(i for i in candidates if boxes[i][2]>=l and boxes[i][1]<=t and boxes[i][3]>=b))
    return dict(matches=results,counts=[len(row) for row in results])


@tool("mapping.voronoi","Partition a rectangle into nearest-site cells using half-plane intersections and check the total area",
      dict(sites=[[1,2],[5,2]],box=[0,0,6,4]),{"areas":[12,12],"total":24})
def voronoi(sites:list[list[float]],box:list[float]):
    _xy(sites,1,60)
    _box(box)
    x,y,u,v=box
    require(len(set(map(tuple,sites)))==len(sites) and all(x<=a<=u and y<=b<=v for a,b in sites))
    cells=[]
    areas=[]
    for p in sites:
        poly=[[x,y],[u,y],[u,v],[x,v]]
        for q in sites:
            if q==p:continue
            dx,dy=q[0]-p[0],q[1]-p[1]
            def value(a):
                return dx*(a[0]-p[0]-dx/2)+dy*(a[1]-p[1]-dy/2)
            out=[]
            for a,b in zip(poly,poly[1:]+poly[:1]):
                s,t=value(a),value(b)
                if s<=0:out.append(a)
                if s*t<0:
                    out.append([a[j]+(b[j]-a[j])*s/(s-t) for j in (0,1)])
            poly=out
        require(len(poly)>=3,"Numerical collapse. Rescale site coordinates.")
        cells.append(poly)
        areas.append(abs(_signed_area(poly)))
    require(math.isclose(sum(areas),(u-x)*(v-y),rel_tol=1e-7),"Area check failed. Rescale coordinates.")
    return dict(cells=cells,areas=areas,total=sum(areas))

