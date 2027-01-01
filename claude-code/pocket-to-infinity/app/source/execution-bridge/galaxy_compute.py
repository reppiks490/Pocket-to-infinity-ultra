"""Bounded deterministic computations for user-supplied JSON. No external I/O."""
import json
import math
from pathlib import Path
from pocket_executor import Refused, Route, canonical, fields

CASES = json.loads(Path(__file__).with_name("galaxy-cases.json").read_text(encoding="utf-8"))
SPECS = {c["route"]: c for c in CASES}


def check(ok, message="Invalid numeric input or incompatible dimensions"):
    if not ok:
        raise Refused(message)


def integer(value, hi, lo=0):
    return (type(value) in (float, int) and lo <= value <= hi and int(value) == value)


def schema(example):
    def shape(v):
        if isinstance(v, str):
            return {"type": "string", "maxLength": 256}
        if isinstance(v, list):
            return {"type": "array", "maxItems": 256, "items": shape(v[0])}
        return {"type": "number", "minimum": -1e12, "maximum": 1e12}
    return {"type": "object", "properties": {k: shape(v) for k, v in example.items()},
            "required": list(example), "additionalProperties": False}


def numeric(x):
    check(type(x) in (float, int) and abs(x) <= 1e12)
    return float(x)


def compute(route, args):
    from p04p_building import NAMES as p04_wave17, compute as p04p_compute
    if route in p04_wave17:return p04p_compute(route,args)
    from p04o_inertia import NAMES as p04_wave16, compute as p04o_compute
    if route in p04_wave16:return p04o_compute(route,args)
    from p04n_optics import NAMES as p04_wave14, compute as p04n_compute
    if route in p04_wave14:return p04n_compute(route,args)
    from p04m_solar import NAMES as p04_wave13, compute as p04m_compute
    if route in p04_wave13:return p04m_compute(route,args)
    from p04l_acoustics import NAMES as p04_wave12, compute as p04l_compute
    if route in p04_wave12:return p04l_compute(route,args)
    from p04k_engineering import NAMES as p04_wave11, compute as p04k_compute
    if route in p04_wave11:return p04k_compute(route,args)
    from p04j_engineering import NAMES as p04_wave10, compute as p04j_compute
    if route in p04_wave10:return p04j_compute(route,args)
    from p04i_engineering import NAMES as p04_wave9, compute as p04i_compute
    if route in p04_wave9:return p04i_compute(route,args)
    from p04h_science import NAMES as p04_wave8, compute as p04h_compute
    if route in p04_wave8:return p04h_compute(route,args)
    from p04g_science import NAMES as p04_wave7, compute as p04g_compute
    if route in p04_wave7:return p04g_compute(route,args)
    from p04f_science import NAMES as p04_wave6, compute as p04f_compute
    if route in p04_wave6:return p04f_compute(route,args)
    from p04e_science import NAMES as p04_wave5, compute as p04e_compute
    if route in p04_wave5:return p04e_compute(route,args)
    from p04d_science import NAMES as p04_wave4, compute as p04d_compute
    if route in p04_wave4:return p04d_compute(route,args)
    from p04c_numeric import NAMES as p04_wave3, compute as p04c_compute
    if route in p04_wave3:return p04c_compute(route,args)
    from p04_numerical import NAMES as p04_wave2, compute as p04_compute
    if route in p04_wave2:
        return p04_compute(route,args)
    from science_compute import FIELDS as science_fields, compute as science_compute
    if route in science_fields:
        return science_compute(route, args)
    spec = SPECS[route]["args"]
    from p03_site_artifacts import NAMES as SITE_NAMES, compute as site_compute
    if route in SITE_NAMES:return site_compute(route,args,spec)
    from p12p_statistics import NAMES as NAMES_P, compute as p12p_compute
    if route in NAMES_P:return p12p_compute(route,args,spec)
    from p12o_statistics import NAMES as NAMES_O, compute as p12o_compute
    if route in NAMES_O:return p12o_compute(route,args,spec)
    from p12n_statistics import NAMES as NAMES_N, compute as p12n_compute
    if route in NAMES_N:return p12n_compute(route,args,spec)
    from p12m_statistics import NAMES as NAMES_M, compute as p12m_compute
    if route in NAMES_M:return p12m_compute(route,args,spec)
    from p12l_statistics import NAMES as NAMES_L, compute as p12l_compute
    if route in NAMES_L:return p12l_compute(route,args,spec)
    from p12k_statistics import NAMES as NAMES_K, compute as p12k_compute
    if route in NAMES_K:return p12k_compute(route,args,spec)
    from p12j_statistics import NAMES as NAMES_J, compute as p12j_compute
    if route in NAMES_J:return p12j_compute(route,args,spec)
    from p12i_statistics import NAMES as NAMES_I, compute as p12i_compute
    if route in NAMES_I:return p12i_compute(route,args,spec)
    from p12h_statistics import NAMES as NAMES_H, compute as p12h_compute
    if route in NAMES_H:return p12h_compute(route,args,spec)
    from p12g_statistics import NAMES as NAMES_G, compute as p12g_compute
    if route in NAMES_G:return p12g_compute(route,args,spec)
    from p12f_statistics import NAMES as NAMES_F, compute as p12f_compute
    if route in NAMES_F:return p12f_compute(route,args,spec)
    from p12e_statistics import NAMES as NAMES_E, compute as p12e_compute
    if route in NAMES_E:return p12e_compute(route,args,spec)
    from p12d_statistics import NAMES as NAMES_D, compute as p12d_compute
    if route in NAMES_D:return p12d_compute(route,args,spec)
    from p12c_statistics import NAMES as NAMES_C, compute as p12c_compute
    if route in NAMES_C:return p12c_compute(route,args,spec)
    from p12b_statistics import NAMES as NAMES_B, compute as p12b_compute
    if route in NAMES_B:return p12b_compute(route,args,spec)
    from p12_statistics import NAMES, compute as p12_compute
    if route in NAMES:
        return p12_compute(route, args, spec)
    fields(args, spec)
    a = {}
    for key, sample in spec.items():
        value = args[key]
        if type(sample) is str:
            check(isinstance(value, str) and len(value) <= 256)
            a[key] = value
        elif type(sample) is list:
            check(isinstance(value, list) and (0 if key == "edges" else 1) <= len(value) <= (24 if key == "matrix" else 256))
            if isinstance(sample[0], list):
                width = len(value) if key == "matrix" else len(sample[0])
                check(all(isinstance(row, list) and len(row) == width for row in value))
                a[key] = [[numeric(z) for z in row] for row in value]
            else:
                a[key] = [numeric(z) for z in value]
        else:
            a[key] = numeric(value)
    for key in ("horizon", "period", "min_segment", "lags", "zoom", "capacity", "nodes", "start", "end", "successes", "trials"):
        if key in a:
            check(integer(a[key], 1e12))
            a[key] = int(a[key])
    if "horizon" in a:
        check(1 <= a["horizon"] <= 128)
    if "x" in a:
        check(len(a["x"]) == len(a["y"]) >= 2)
    if "actual" in a:
        check(len(a["actual"]) == len(a["predicted"]))
    try:
        result = solve(route, a)
        canonical(result)  # Refuse non-finite output as part of input validation.
        return result
    except Refused:
        raise
    except (ValueError, ArithmeticError):
        raise Refused("Invalid or out-of-range result") from None


def mean(v):
    return sum(v) / len(v)


def solve(route, a):
    x, y, v = a.get("x"), a.get("y"), a.get("values")
    pts = a.get("points")
    if route == "stats.wilson":
        n, z = a["trials"], 1.959963984540054
        check(n >= 1 and a["successes"] <= n)
        rate = a["successes"] / n
        d = 1 + z*z/n
        center = (rate + z*z/(2*n)) / d
        margin = z * math.sqrt((rate*(1-rate) + z*z/(4*n))/n) / d
        return dict(rate=rate, lower=max(0, center-margin), upper=min(1, center+margin))
    if route == "stats.entropy":
        t = a["counts"]
        n = sum(t)
        check(n > 0 and min(t) >= 0)
        bits = -sum(u/n * math.log2(u/n) for u in t if u > 0)
        return dict(bits=bits, effective_categories=2**bits)
    if route == "stats.classification":
        pairs = list(zip(a["actual"], a["predicted"]))
        check(all(t in (0, 1) for pair in pairs for t in pair))
        tp, tn, fp, fn = [pairs.count(p) for p in [(1, 1), (0, 0), (0, 1), (1, 0)]]
        def div(n, d):
            return n/d if d else None
        return dict(tp=tp, tn=tn, fp=fp, fn=fn, accuracy=(tp+tn)/len(pairs),
                    precision=div(tp,tp+fp), recall=div(tp,tp+fn), f1=div(2*tp,2*tp+fp+fn))
    if route == "stats.spearman":
        def rank(v):
            w = sorted(v)
            reverse = w[::-1]
            return [(w.index(z)-reverse.index(z))/2 for z in v]
        u, w = rank(x), rank(y)
        sd = math.hypot(*u)*math.hypot(*w)
        check(sd > 0)
        return dict(rho=max(-1, min(1, sum(i*j for i,j in zip(u,w))/sd)))
    if route == "stats.outliers":
        check(len(v) >= 4)
        t = sorted(v)
        def q(h):
            b = h*(len(t)-1)
            i = int(b)
            return t[i]+(b-i)*(t[i+1]-t[i])
        q1, q3 = q(.25), q(.75)
        d = 1.5*(q3-q1)
        return dict(q1=q1, q3=q3, lower=q1-d, upper=q3+d,
                    indices=[i for i,u in enumerate(v) if not q1-d <= u <= q3+d])
    if route == "forecast.holt":
        alpha, beta = a["alpha"], a["beta"]
        check(len(v) >= 2 and 0 < alpha <= 1 and 0 <= beta <= 1)
        level, trend = v[0], v[1]-v[0]
        for t in v[1:]:
            prev = level
            level = alpha*t+(1-alpha)*(level+trend)
            trend = beta*(level-prev)+(1-beta)*trend
        return dict(level=level, trend=trend, forecast=[level+(i+1)*trend for i in range(a["horizon"])])
    if route == "forecast.seasonal_naive":
        d = a["period"]
        check(1 <= d <= len(v))
        return dict(forecast=[v[-d+i%d] for i in range(a["horizon"])])
    if route == "forecast.errors":
        e = [p-t for p,t in zip(a["predicted"],a["actual"])]
        return dict(mae=mean(list(map(abs,e))), rmse=math.sqrt(mean([t*t for t in e])), bias=mean(e))
    if route == "forecast.autocorrelation":
        check(1 <= a["lags"] < len(v) and min(v) != max(v))
        c = mean(v)
        u = [t-c for t in v]
        s = sum(t*t for t in u)
        lags = list(range(1,a["lags"]+1))
        return dict(lags=lags, acf=[sum(t*w for t,w in zip(u,u[h:]))/s for h in lags])
    if route == "forecast.split_mean":
        n, k = len(v), a["min_segment"]
        check(1 <= k <= n//2)
        best = None
        for i in range(k,n-k+1):
            l, r = mean(v[:i]), mean(v[i:])
            gain = i*(n-i)/n * (l-r)**2
            if not best or gain > best["gain"]:
                best = dict(split=i, left_mean=l, right_mean=r, gain=gain)
        return best
    if route in ("numerics.integrate", "numerics.interpolate"):
        check(all(u < w for u,w in zip(x,x[1:])), "x must be strictly increasing")
        if route == "numerics.integrate":
            return dict(area=sum((x[i+1]-x[i])*(y[i]+y[i+1])/2 for i in range(len(x)-1)))
        def sample(t):
            check(x[0] <= t <= x[-1])
            i = next(i for i,u in enumerate(x) if u >= t)
            return y[i] if x[i] == t else y[i-1]+(t-x[i-1])/(x[i]-x[i-1])*(y[i]-y[i-1])
        return dict(values=[sample(t) for t in pts])
    if route == "numerics.gradient":
        h = a["spacing"]
        check(h > 0 and len(v) >= 3)
        d = [-3*v[0]+4*v[1]-v[2]]+[r-l for l,r in zip(v,v[2:])]+[3*v[-1]-4*v[-2]+v[-3]]
        return dict(derivative=[t/(2*h) for t in d])
    if route == "numerics.solve":
        m, rhs = a["matrix"], a["rhs"]
        n = len(m)
        scale = max(abs(u) for row in m for u in row)
        check(len(rhs) == n and scale > 0)
        b = [row+[t] for row,t in zip(m,rhs)]
        for i in range(n):
            pivot = max(range(i,n),key=lambda j:abs(b[j][i]))
            b[i], b[pivot] = b[pivot], b[i]
            d = b[i][i]
            check(abs(d) > 1e-12*scale,"Singular or poorly scaled system")
            for k in range(i,n+1):
                b[i][k] /= d
            for j in range(n):
                if i != j:
                    w = b[j][i]
                    for k in range(i,n+1):
                        b[j][k] -= w*b[i][k]
        solution = [row[-1] for row in b]
        residual = max(abs(sum(z*t for z,t in zip(row,solution))-r) for row,r in zip(m,rhs))
        return dict(solution=solution,max_abs_residual=residual)
    if route == "numerics.principal_axis":
        cx, cy = mean(x), mean(y)
        u, w = mean([(t-cx)**2 for t in x]), mean([(t-cy)**2 for t in y])
        s = mean([(i-cx)*(j-cy) for i,j in zip(x,y)])
        gap = math.hypot(u-w,2*s)
        check(gap > 1e-12*(u+w),"No unique principal axis")
        return dict(major=(u+w+gap)/2,minor=max(0,(u+w-gap)/2),angle_deg=math.degrees(math.atan2(2*s,u-w))/2)
    if route.startswith("graph."):
        return graph(route, a)
    if route == "geo.great_circle":
        for pair in [a["from"],a["to"]]:
            check(len(pair)==2 and abs(pair[0])<=90 and abs(pair[1])<=180)
        m, n, t = map(math.radians, (a["from"][0], a["to"][0], a["to"][1]-a["from"][1]))
        u = math.sin(t)*math.cos(n)
        w = math.cos(m)*math.sin(n)-math.sin(m)*math.cos(n)*math.cos(t)
        d = math.sin(m)*math.sin(n)+math.cos(m)*math.cos(n)*math.cos(t)
        cross = math.hypot(u,w)
        bearing = None if cross<1e-14 or abs(a["from"][0])==90 else (math.degrees(math.atan2(u,w))+360)%360
        return dict(km=6371.0088*math.atan2(cross,d),bearing_deg=bearing)
    if route == "geo.map_tile":
        check(abs(a["lat"])<=85.05112878 and abs(a["lon"])<=180 and a["zoom"]<=24)
        n = 2**a["zoom"]
        def clamp(x):
            return max(0,min(n-1,math.floor(n*x)))
        return dict(x=clamp((180+a["lon"])/360),y=clamp((1-math.asinh(math.tan(math.radians(a["lat"])))/math.pi)/2),z=a["zoom"])
    if route == "geometry.polygon":
        check(len(pts)>=3)
        s = cx = cy = perimeter = 0
        for (x,y),(u,w) in zip(pts,pts[1:]+pts[:1]):
            d = x*w-y*u
            s += d
            cx += (x+u)*d
            cy += (y+w)*d
            perimeter += math.hypot(x-u,y-w)
        check(s != 0)
        return dict(area=abs(s)/2,perimeter=perimeter,centroid=[cx/(3*s),cy/(3*s)])
    if route == "geometry.convex_hull":
        ordered = [list(p) for p in sorted(set(map(tuple,pts)))]
        def cross(a,b,c):
            return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        def half(points):
            rows = []
            for p in points:
                while len(rows)>=2 and cross(rows[-2],rows[-1],p)<=0:
                    rows.pop()
                rows.append(p)
            return rows[:-1]
        return dict(hull=ordered if len(ordered)==1 else half(ordered)+half(ordered[::-1]))
    if route == "geometry.nearest_path":
        check(len(pts)>=2 and len(a["point"])==2)
        u,w = a["point"]
        best, along = None, 0
        for i,((x,y),(p,q)) in enumerate(zip(pts,pts[1:])):
            dx,dy = p-x,q-y
            n = dx*dx+dy*dy
            t = max(0,min(1,((u-x)*dx+(w-y)*dy)/n)) if n else 0
            point = [x+dx*t,y+dy*t]
            distance = math.hypot(u-point[0],w-point[1])
            if not best or distance<best["distance"]:
                best = dict(point=point,distance=distance,segment=i,along=along+math.sqrt(n)*t)
            along += math.sqrt(n)
        return best
    if route == "signal.spectrum":
        n = len(v)
        check(2 <= n <= 128 and a["sample_hz"]>0)
        bins = range(n//2+1)
        amp = []
        for k in bins:
            re = im = 0
            for i,z in enumerate(v):
                t = 2*math.pi*k*i/n
                re += z*math.cos(t)
                im -= z*math.sin(t)
            amp.append(math.hypot(re,im)/n*(2 if k and 2*k!=n else 1))
        return dict(hz=[i*a["sample_hz"]/n for i in bins],amplitudes=amp)
    if route == "signal.convolve":
        kernel = a["kernel"]
        out = [0]*(len(v)+len(kernel)-1)
        for i,u in enumerate(v):
            for j,z in enumerate(kernel):
                out[i+j] += u*z
        return dict(values=out)
    if route == "signal.peaks":
        check(len(v)>=3)
        i, indices = 1, []
        while i<len(v)-1:
            j=i
            while j+1<len(v) and v[j+1]==v[i]:
                j+=1
            if j+1<len(v) and v[i]>=a["threshold"] and v[i]>v[i-1] and v[i]>v[j+1]:
                indices.append((i+j)//2)
            i=j+1
        return dict(indices=indices,heights=[v[i] for i in indices])
    if route == "physics.rc_step":
        tau = a["ohm"]*a["farad"]
        check(a["ohm"]>0 and a["farad"]>0 and tau>0 and min(a["seconds"])>=0)
        return dict(tau_seconds=tau,volts=[a["initial_v"]-(a["supply_v"]-a["initial_v"])*math.expm1(-t/tau) for t in a["seconds"]])
    if route == "physics.wall_heat":
        check(all(d>0 and k>0 for d,k in a["layers"]) and a["area_m2"]>0 and min(a["inside_c"],a["outside_c"])>=-273.15)
        layers = [d/k/a["area_m2"] for d,k in a["layers"]]
        resistance = sum(layers)
        heat = (a["inside_c"]-a["outside_c"])/resistance
        boundary = [a["inside_c"]]
        for r in layers:
            boundary.append(boundary[-1]-heat*r)
        return dict(resistance_k_per_w=resistance,heat_w=heat,boundary_c=boundary)
    if route == "optimize.knapsack":
        n,c,w = len(v), a["capacity"],a["weights"]
        check(n<=64 and len(w)==n and c<=1024 and all(integer(t,1e9,1) for t in w))
        w = list(map(int,w))
        table = [[0]*(c+1)]
        for i in range(n):
            last = table[-1]
            table.append([z if j<w[i] else max(z,last[j-w[i]]+v[i]) for j,z in enumerate(last)])
        value, indices = table[n][c], []
        for i in reversed(range(n)):
            if table[i+1][c]>table[i][c]:
                indices.append(i)
                c -= w[i]
        return dict(value=value,indices=indices[::-1])
    if route == "optimize.schedule":
        jobs = sorted(enumerate(a["jobs"]),key=lambda pair:pair[1][1])
        scores, prev = [0], []
        for i,(_,(x,y,v)) in enumerate(jobs):
            check(x<y)
            j=i
            while j and jobs[j-1][1][1]>x:
                j-=1
            prev.append(j)
            scores.append(max(scores[i],scores[j]+v))
        n, indices = len(jobs), []
        while n:
            if scores[n]>scores[n-1]:
                indices.append(jobs[n-1][0])
                n=prev[n-1]
            else:
                n-=1
        return dict(value=scores[-1],indices=indices[::-1])
    if route == "interval.union":
        intervals=[]
        for x,y in sorted(a["intervals"]):
            check(x<=y)
            if not intervals or intervals[-1][1]<x:
                intervals.append([x,y])
            else:
                intervals[-1][1]=max(intervals[-1][1],y)
        return dict(intervals=intervals,length=sum(y-x for x,y in intervals))
    if route in ("text.edit_distance","text.common_substring"):
        l,r,edit = a["left"], a["right"], route=="text.edit_distance"
        if edit:
            # Exact cancellation of common boundary symbols for unit-cost
            # Levenshtein distance. Do not trim common-substring witnesses.
            start=0;left_end=len(l);right_end=len(r)
            while start<min(left_end,right_end) and l[start]==r[start]:start+=1
            while left_end>start and right_end>start and l[left_end-1]==r[right_end-1]:left_end-=1;right_end-=1
            l=l[start:left_end];r=r[start:right_end]
        prev = list(range(len(r)+1)) if edit else [0]*(len(r)+1)
        size = li = ri = 0
        for i,u in enumerate(l):
            row = [i+1 if edit else 0]
            for j,w in enumerate(r):
                if edit:
                    row.append(prev[j] if u==w else 1+min(prev[j],prev[j+1],row[j]))
                else:
                    k=prev[j]+1 if u==w else 0
                    row.append(k)
                    if k>size:
                        size,li,ri=k,i+1-k,j+1-k
            prev=row
        if edit:
            return dict(distance=prev[-1])
        return dict(text=l[li:li+size],length=size,left_start=li,right_start=ri)
    raise Refused("Unknown computation")


def graph(route, a):
    n = a["left"] if route=="graph.matching" else len(a["durations"]) if route=="graph.critical_path" else a["nodes"]
    m = a.get("right", n)
    check(integer(n,128,1) and integer(m,128,1))
    n,m=int(n),int(m)
    check(all(integer(e[0],n-1) and integer(e[1],m-1) for e in a["edges"]))
    edges = [[int(i),int(j),*rest] for i,j,*rest in a["edges"]]
    if route=="graph.shortest_path":
        start,end=a["start"],a["end"]
        check(start<n and end<n and all(e[2]>=0 for e in edges))
        d,prev,visited = [math.inf]*n, [-1]*n,set()
        d[start]=0
        for _ in range(n):
            i=min((i for i in range(n) if i not in visited),key=lambda i:d[i])
            if i==end or d[i]==math.inf:
                break
            visited.add(i)
            for u,j,cost in edges:
                if u==i and d[i]+cost<d[j]:
                    d[j],prev[j]=d[i]+cost,i
        if d[end]==math.inf:
            return dict(distance=None,path=[])
        return dict(distance=d[end],path=backtrack(prev,end))
    if route in ("graph.components","graph.spanning_tree"):
        tree=route=="graph.spanning_tree"
        ids,forest,cost=list(range(n)),[],0
        for e in sorted(edges,key=lambda e:e[2]) if tree else edges:
            i,j=ids[e[0]],ids[e[1]]
            if i==j:
                continue
            ids=[i if z==j else z for z in ids]
            if tree:
                forest.append(e)
                cost+=e[2]
        if tree:
            check(len(forest)==n-1,"Graph is disconnected")
            return dict(cost=cost,edges=forest)
        return dict(components=[[i for i,x in enumerate(ids) if x==k] for k in dict.fromkeys(ids)])
    if route=="graph.matching":
        adj=[[] for _ in range(n)]
        for i,j in edges:
            adj[i].append(j)
        bound=[-1]*m
        def visit(i,seen):
            for j in adj[i]:
                if j in seen:
                    continue
                seen.add(j)
                if bound[j]<0 or visit(bound[j],seen):
                    bound[j]=i
                    return True
            return False
        for u in range(n):
            visit(u,set())
        pairs=[[i,j] for j,i in enumerate(bound) if i>=0]
        return dict(size=len(pairs),pairs=pairs)
    if route=="graph.critical_path":
        d=a["durations"]
        check(min(d)>=0)
        start,finish,prev,degree=[0]*n,[0]*n,[-1]*n,[0]*n
        for i,j in edges:
            degree[j]+=1
        queue=[i for i,r in enumerate(degree) if r==0]
        for i in queue:
            finish[i]=start[i]+d[i]
            for u,j in edges:
                if i==u:
                    if finish[i]>start[j] or prev[j]<0:
                        start[j],prev[j]=finish[i],i
                    degree[j]-=1
                    if not degree[j]:
                        queue.append(j)
        check(len(queue)==n,"Cyclic dependencies")
        return dict(start=start,finish=finish,duration=max(finish),path=backtrack(prev,finish.index(max(finish))))
    raise Refused("Unknown graph routine")


def backtrack(prev,i):
    path=[]
    while i>=0:
        path.append(i)
        i=prev[i]
    return path[::-1]


def routes():
    from p03_site_artifacts import NAMES as SITE_NAMES, input_schema as site_schema
    from p12c_statistics import NAMES as NAMES_C, input_schema as p12c_schema
    from p12p_statistics import NAMES as NAMES_P, input_schema as p12p_schema
    from p12o_statistics import NAMES as NAMES_O, input_schema as p12o_schema
    from p12n_statistics import NAMES as NAMES_N, input_schema as p12n_schema
    from p12m_statistics import NAMES as NAMES_M, input_schema as p12m_schema
    from p12l_statistics import NAMES as NAMES_L, input_schema as p12l_schema
    from p12k_statistics import NAMES as NAMES_K, input_schema as p12k_schema
    from p12j_statistics import NAMES as NAMES_J, input_schema as p12j_schema
    from p12i_statistics import NAMES as NAMES_I, input_schema as p12i_schema
    from p12h_statistics import NAMES as NAMES_H, input_schema as p12h_schema
    from p12g_statistics import NAMES as NAMES_G, input_schema as p12g_schema
    from p12f_statistics import NAMES as NAMES_F, input_schema as p12f_schema
    from p12e_statistics import NAMES as NAMES_E, input_schema as p12e_schema
    from p12d_statistics import NAMES as NAMES_D, input_schema as p12d_schema
    from p12b_statistics import NAMES as NAMES_B, input_schema as p12b_schema
    from p12_statistics import NAMES, input_schema as p12_schema
    def validate(name, args):
        compute(name, args)
        return args
    return {name: Route(spec["description"], "Pocket Galaxy local algorithms v1", "local_compute",
                        lambda a,http,n=name:compute(n,a), lambda a,n=name:validate(n,a),
                        input_schema=p12_schema(name,spec["args"]) if name in NAMES else p12b_schema(name,spec["args"]) if name in NAMES_B else p12c_schema(name,spec["args"]) if name in NAMES_C else p12d_schema(name,spec["args"]) if name in NAMES_D else p12e_schema(name,spec["args"]) if name in NAMES_E else p12f_schema(name,spec["args"]) if name in NAMES_F else p12g_schema(name,spec["args"]) if name in NAMES_G else p12h_schema(name,spec["args"]) if name in NAMES_H else p12i_schema(name,spec["args"]) if name in NAMES_I else p12j_schema(name,spec["args"]) if name in NAMES_J else p12k_schema(name,spec["args"]) if name in NAMES_K else p12l_schema(name,spec["args"]) if name in NAMES_L else p12m_schema(name,spec["args"]) if name in NAMES_M else p12n_schema(name,spec["args"]) if name in NAMES_N else p12o_schema(name,spec["args"]) if name in NAMES_O else p12p_schema(name,spec["args"]) if name in NAMES_P else site_schema(name,spec["args"]) if name in SITE_NAMES else schema(spec["args"])) for name,spec in SPECS.items()}
