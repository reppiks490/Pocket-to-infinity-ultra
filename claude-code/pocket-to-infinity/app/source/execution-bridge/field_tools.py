"""Offline field analysis. Formula and implementation credits in vendor/NOTICES.txt.
Dates label the local solar day. All returned timestamps are UTC.
"""
from datetime import datetime, timezone, timedelta
import heapq
import math
import re
from math import sin, cos, tan, atan2, acos, asin, pi, sqrt
from pocket_executor import Route, Refused, fields

DESCRIPTIONS = {
    'astro.sun_path': 'Approximate daily solar altitude and compass bearing by hour for an astronomy site.',
    'astro.solar_events': 'Estimate sunrise, sunset, golden hour and twilight times, including polar conditions.',
    'astro.moon_phase': 'Estimate lunar illumination, phase and distance at a supplied UTC timestamp.',
    'astro.dark_windows': 'Find moon-aware dark sky observing intervals by sampling solar and lunar altitude every ten minutes.',
    'terrain.least_cost_path': 'Route a path on a cost raster around blocked cells, minimizing total entry cost.',
    'geometry.simplify_trace': 'Reduce a planar polyline within a perpendicular error tolerance by Douglas-Peucker.',
    'geometry.interior_label': 'Place a label inside a simple polygon by maximizing clearance from the edges.',
    'stats.natural_breaks': 'Partition observations into optimal contiguous classes minimizing within-class squared error.',
}
NUM = lambda lo, hi, t='number': {'type':t,'minimum':lo,'maximum':hi}
ARR = lambda item, low, high: {'type':'array','items':item,'minItems':low,'maxItems':high}
SITE = dict(date={'type':'string','pattern':r'^20[0-9]{2}-[0-9]{2}-[0-9]{2}$'},lat=NUM(-90,90),lon=NUM(-180,180))
CELL = ARR(NUM(0,39,'integer'),2,2)
POINT = ARR(NUM(-1e6,1e6),2,2)
SCHEMAS = {
    'astro.solar_events':SITE, 'astro.sun_path':SITE, 'astro.dark_windows':SITE,
    'astro.moon_phase':dict(utc={'type':'string','pattern':r'^20[0-9]{2}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$'}),
    'terrain.least_cost_path':dict(costs=ARR(ARR(NUM(0,1000000,'integer'),1,40),1,40),start=CELL,end=CELL),
    'geometry.simplify_trace':dict(points=ARR(POINT,2,600),tolerance=NUM(0,1e6)),
    'geometry.interior_label':dict(ring=ARR(POINT,3,80),precision=NUM(.000001,1e6)),
    'stats.natural_breaks':dict(values=ARR(NUM(-1e6,1e6,'integer'),2,300),classes=NUM(2,12,'integer')),
}


def need(ok, msg='Invalid field input'):
    if not ok:
        raise Refused(msg)


def check(v, spec):
    t = spec['type']
    if t == 'array':
        need(type(v) is list and spec['minItems'] <= len(v) <= spec['maxItems'])
        for x in v:
            check(x, spec['items'])
    elif t == 'string':
        need(isinstance(v, str) and re.fullmatch(spec['pattern'], v))
        try:
            datetime.fromisoformat(v.replace('Z','+00:00'))
        except ValueError:
            raise Refused('Use a real UTC calendar date')
    else:
        need(type(v) in (int,float) and spec['minimum'] <= v <= spec['maximum']
             and (t!='integer' or int(v)==v))


def cross(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])


def validate(route,a):
    spec = SCHEMAS[route]
    fields(a,spec)
    for key,s in spec.items():
        check(a[key],s)
    if 'costs' in a:
        g = a['costs']
        need(all(len(row)==len(g[0]) for row in g),'Use a rectangular cost grid')
        for i,j in (a['start'],a['end']):
            need(i<len(g) and j<len(g[0]) and g[int(i)][int(j)]>0,'Endpoints must be passable')
        return {**a,'start':list(map(int,a['start'])),'end':list(map(int,a['end']))}
    if 'classes' in a:
        need(len(set(a['values']))>=a['classes'],'Need a distinct value per class')
    if 'ring' in a:
        pts=a['ring']
        if pts[0]==pts[-1]:
            pts=pts[:-1]
        n=len(pts)
        need(n>=3 and len(set(map(tuple,pts)))==n,'Duplicate vertices')
        span=[max(x)-min(x) for x in zip(*pts)]
        need(min(span)>0 and max(span)<=16*min(span) and max(span)/512<=a['precision']<=min(span)/4,
             'Use aspect ratio up to 16 and precision between longest side / 512 and shortest / 4')
        for i,p in enumerate(pts):
            q=pts[(i+1)%n]
            need(cross(pts[i-1],p,q)!=0,'Remove collinear or repeated vertices')
            for j in range(i+2,n):
                if not i and j==n-1:
                    continue
                r,s=pts[j],pts[(j+1)%n]
                if all(max(min(p[k],q[k]),min(r[k],s[k]))<=min(max(p[k],q[k]),max(r[k],s[k])) for k in (0,1)):
                    need(cross(p,q,r)*cross(p,q,s)>0 or cross(r,s,p)*cross(r,s,q)>0,'Self-intersecting polygon')
        return {**a,'ring':pts}
    return a


# SunCalc 1.9 orbital approximations, matching its Julian epochs and signs.
RAD=pi/180
E=23.4397*RAD
J2000=datetime(2000,1,1,12,tzinfo=timezone.utc)


def equatorial(l,b):
    return atan2(sin(l)*cos(E)-tan(b)*sin(E),cos(l)), asin(sin(b)*cos(E)+cos(b)*sin(E)*sin(l))


def solar(d):
    m=RAD*(357.5291+.98560028*d)
    l=m+RAD*(1.9148*sin(m)+.02*sin(2*m)+.0003*sin(3*m))+RAD*102.9372+pi
    return m,l,equatorial(l,0)


def lunar(d):
    m=RAD*(134.963+13.064993*d)
    l=RAD*(218.316+13.176396*d)+RAD*6.289*sin(m)
    return 385001-20905*cos(m),equatorial(l,RAD*5.128*sin(RAD*(93.272+13.22935*d)))


def illumination(d):
    _,_,(s,t)=solar(d)
    dist,(m,n)=lunar(d)
    sep=acos(min(1,max(-1,sin(t)*sin(n)+cos(t)*cos(n)*cos(s-m))))
    inc=atan2(149598000*sin(sep),dist-149598000*cos(sep))
    angle=atan2(cos(t)*sin(s-m),sin(t)*cos(n)-cos(t)*sin(n)*cos(s-m))
    return dict(illuminated_fraction=round((1+cos(inc))/2,6),
                phase=round(.5+.5*inc*(-1 if angle<0 else 1)/pi,6),distance_km=round(dist,1))


def sky(route,a):
    if 'utc' in a:
        d=(datetime.fromisoformat(a['utc'].replace('Z','+00:00'))-J2000).total_seconds()/86400
        return illumination(d)
    lon,lat=a['lon'],a['lat']*RAD
    # Center on nominal solar noon rather than local civil midnight.
    noon=datetime.fromisoformat(a['date']+'T12:00:00+00:00')
    day=(noon-J2000).days
    anchor=noon-timedelta(hours=12+lon/15)
    stamp=lambda dt:dt.strftime('%Y-%m-%dT%H:%M:%SZ')
    if route=='astro.solar_events':
        ds=.0009-lon/360+day
        m,l,(_,dec)=solar(ds)
        center=ds+.0053*sin(m)-.0069*sin(2*l)
        event=lambda days:stamp(J2000+timedelta(days=days))
        result={'solar_noon':event(center),'unreached':{}}
        for h,x,y in [(-.833,'sunrise','sunset'),(-6,'dawn','dusk'),(-12,'nautical_dawn','nautical_dusk'),
                      (-18,'astronomical_dawn','astronomical_dusk'),(6,'golden_hour_end','golden_hour_start')]:
            c=(sin(h*RAD)-sin(lat)*sin(dec))/(cos(lat)*cos(dec))
            if abs(c)>1:
                result[x]=result[y]=None
                result['unreached'][x]='above' if c < -1 else 'below'
            else:
                w=acos(c)/(2*pi)
                result[x],result[y]=event(center-w),event(center+w)
        return result

    def position(d,coord):
        ra,dec=coord
        h=RAD*(280.16+360.9856235*d)+lon*RAD-ra
        alt=asin(min(1,max(-1,sin(lat)*sin(dec)+cos(lat)*cos(dec)*cos(h))))
        bearing=atan2(sin(h),cos(h)*sin(lat)-tan(dec)*cos(lat))
        return alt,round((bearing/RAD+180)%360,4)%360

    windows,samples=[],[]
    step=60 if route=='astro.sun_path' else 10
    for minute in range(0,1440,step):
        dt=anchor+timedelta(minutes=minute)
        d=(dt-J2000).total_seconds()/86400
        alt,bearing=position(d,solar(d)[2])
        if step==60:
            samples.append({'utc':stamp(dt),'altitude_deg':round(alt/RAD,4),'bearing_deg':bearing})
            continue
        moon=position(d,lunar(d)[1])[0]
        h=max(0,moon)
        moon+=.0002967/tan(h+.00312536/(h+.08901179))
        if alt/RAD<=-18 and (moon<0 or illumination(d)['illuminated_fraction']<=.15):
            if not windows or windows[-1]['end']!=stamp(dt):
                windows.append({'start':stamp(dt),'minutes':0})
            windows[-1].update(end=stamp(dt+timedelta(minutes=10)),minutes=windows[-1]['minutes']+10)
    if samples:
        return dict(samples=samples)
    return dict(windows=windows,total_minutes=sum(w['minutes'] for w in windows),resolution_minutes=10,
                rule='Sun <= -18 degrees and moon below horizon or <= 15% illuminated during darkness')


def least_cost(costs,start,end):
    # Row-major deterministic ties, four neighbours. Zero denotes an obstacle.
    target=tuple(end)
    queue=[(0,*start)]
    parent={tuple(start):None}
    best={tuple(start):0}
    while queue:
        cost,i,j=heapq.heappop(queue)
        if cost!=best[i,j]:
            continue
        if (i,j)==target:
            path=[]
            while target is not None:
                path.append(list(target))
                target=parent[target]
            return dict(reachable=True,cost=cost,path=path[::-1])
        for x,y in [(i-1,j),(i,j-1),(i,j+1),(i+1,j)]:
            if 0<=x<len(costs) and 0<=y<len(costs[0]) and costs[x][y]:
                candidate=cost+costs[x][y]
                if candidate<best.get((x,y),math.inf):
                    best[x,y]=candidate
                    parent[x,y]=(i,j)
                    heapq.heappush(queue,(candidate,x,y))
    return dict(reachable=False,cost=None,path=[])


def sqdist(p,a,b):
    u,v=b[0]-a[0],b[1]-a[1]
    x,y=a
    if u or v:
        t=((p[0]-x)*u+(p[1]-y)*v)/(u*u+v*v)
        if t>1:
            x,y=b
        elif t>0:
            x+=u*t
            y+=v*t
    return (p[0]-x)**2+(p[1]-y)**2


def simplify(points,tolerance):
    keep={0,len(points)-1}
    stack=[(0,len(points)-1)]
    while stack:
        i,j=stack.pop()
        best,split=tolerance*tolerance,None
        for k in range(i+1,j):
            dist=sqdist(points[k],points[i],points[j])
            if dist>best:
                best,split=dist,k
        if split is not None:
            keep.add(split)
            stack.extend([(i,split),(split,j)])
    return dict(points=[points[i] for i in sorted(keep)],indices=sorted(keep),removed=len(points)-len(keep))


def pole(ring,precision):
    xs,ys=zip(*ring)
    x0,y0=min(xs),min(ys)
    size=min(max(xs)-x0,max(ys)-y0)
    queue=[]
    best=(-math.inf,0,0)

    def cell(x,y,h):
        nonlocal best
        inside=False
        minimum=math.inf
        for i,p in enumerate(ring):
            q=ring[i-1]
            if (p[1]>y)!=(q[1]>y) and x<(q[0]-p[0])*(y-p[1])/(q[1]-p[1])+p[0]:
                inside=not inside
            minimum=min(minimum,sqdist((x,y),p,q))
        d=sqrt(minimum)*(1 if inside else -1)
        if d>best[0]:
            best=(d,x,y)
        heapq.heappush(queue,(-d-h*sqrt(2),x,y,h))

    for i in range(math.ceil((max(xs)-x0)/size)):
        for j in range(math.ceil((max(ys)-y0)/size)):
            cell(x0+(i+.5)*size,y0+(j+.5)*size,size/2)
    while queue:
        neg,x,y,h=heapq.heappop(queue)
        if -neg-best[0]<=precision and best[0]>0:
            break
        need(h>size/4096 and len(queue)<30000,'Polygon too narrow for bounded search')
        for dx in (-h/2,h/2):
            for dy in (-h/2,h/2):
                cell(x+dx,y+dy,h/2)
    return dict(point=list(best[1:]),clearance=best[0],precision=precision)


def breaks(values,classes):
    # Exact integer samples. Deterministic dynamic programming over sorted prefixes.
    v=sorted(values)
    n=len(v)
    s=[0]
    sq=[0]
    for x in v:
        s.append(s[-1]+x)
        sq.append(sq[-1]+x*x)
    prev=[0]+[math.inf]*n
    splits=[]
    for k in range(1,int(classes)+1):
        now=[math.inf]*(n+1)
        back=[0]*(n+1)
        for j in range(k,n+1):
            for i in range(j-1,k-2,-1):
                loss=prev[i]+sq[j]-sq[i]-(s[j]-s[i])**2/(j-i)
                if loss<now[j]:
                    now[j]=loss
                    back[j]=i
        splits.append(back)
        prev=now
    groups=[]
    for back in reversed(splits):
        i=back[n]
        groups.append(v[i:n])
        n=i
    return dict(groups=groups[::-1],upper_bounds=[g[-1] for g in groups[::-1]],sse=round(prev[-1],6))


def compute(route,a):
    if route.startswith('astro.'):
        return {**sky(route,a),'scope':'APPROXIMATE_ORBITAL_MODEL_EDUCATIONAL_NOT_NAVIGATION_OR_SAFETY_CERTIFICATION'}
    return {'stats.natural_breaks':breaks,'geometry.simplify_trace':simplify,
            'geometry.interior_label':pole,'terrain.least_cost_path':least_cost}[route](**a)


def routes():
    return {r:Route(desc,'Pocket offline field tools · see vendor/NOTICES.txt','local_compute',
                    lambda a,_,r=r:compute(r,a),lambda a,r=r:validate(r,a),
                    input_schema=dict(type='object',properties=SCHEMAS[r],required=list(SCHEMAS[r]),additionalProperties=False))
            for r,desc in DESCRIPTIONS.items()}
