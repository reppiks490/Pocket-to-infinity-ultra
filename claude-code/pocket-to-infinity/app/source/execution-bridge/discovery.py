"""Original, dependency-free discovery methods. Indices are zero-based."""
import bisect, json, math, statistics
from pathlib import Path
from pocket_executor import Refused, Route, fields

SPECS = json.loads(Path(__file__).with_suffix('.json').read_text(encoding='utf8'))
MAX_SERIES = 4096
MAX_COLUMNS = 32
MAX_WORK = 4_000_000

def input_schema(name):
    def numeric(*,integer=False,lo=-1e12,hi=1e12,positive=False):
        out={'type':'integer' if integer else 'number','minimum':lo,'maximum':hi}
        if positive:out['exclusiveMinimum']=0
        return out
    def vector(items=None,minimum=1,maximum=MAX_SERIES):
        return {'type':'array','minItems':minimum,'maxItems':maximum,'items':items or numeric()}
    fields={}
    for key,v in SPECS[name][1].items():
        if key=='costs':
            fields[key]=vector(vector(maximum=MAX_COLUMNS),maximum=1024)
        elif isinstance(v,list):
            minimum=2 if name=='signal.hampel' and key=='values' else 1
            maximum=1800 if name=='signal.change_points' else MAX_SERIES
            nonnegative=name in ('stats.gini','forecast.croston') and key=='values'
            items=numeric(integer=name=='data.gap_runs',lo=0 if nonnegative else -1e12)
            fields[key]=vector(items,minimum,maximum)
            if nonnegative:fields[key]['contains']=numeric(lo=0,positive=True)
        elif key in ('radius','period','window'):
            fields[key]=numeric(integer=True,lo=1,hi=100 if key=='radius' else MAX_SERIES)
        elif key=='process_variance':
            fields[key]=numeric(lo=0)
        elif key=='alpha':
            fields[key]=numeric(lo=0,hi=1,positive=True)
        else:fields[key]=numeric(lo=0,positive=True)
    return {'type':'object','additionalProperties':False,'required':list(fields),'properties':fields,
            'description':'Finite values; total input at most 32768 UTF-8 bytes. Runtime additionally checks cross-field dimensions, ordering and algorithm work budget.'}

def require(ok):
    if not ok:
        raise Refused('Check the example fields, numeric ranges and array dimensions')

def number(x):
    return type(x) in (int,float) and abs(x)<=1e12

def series(x):
    return isinstance(x,list) and 0<len(x)<=MAX_SERIES and all(map(number,x))

def compute(name,a):
    sample=SPECS[name][1]
    fields(a,tuple(sample))
    for k,v in sample.items():
        if k=='costs':
            rows=a[k]
            require(isinstance(rows,list) and 0<len(rows)<=1024 and all(series(r) and len(r)==len(rows[0]) and len(r)<=MAX_COLUMNS for r in rows))
            require(len(rows)*len(rows)*len(rows[0])<=MAX_WORK)
        else: require(series(a[k]) if isinstance(v,list) else number(a[k]))
    x=a.get('values',a.get('x',[]))
    n=len(x)
    if name=='signal.hampel':
        w=a['radius']; limit=a['threshold']
        require(w==int(w) and 1<=w<=min(n-1,100) and limit>0)
        w=int(w); indices=[]; y=x[:]
        for i,v in enumerate(x):
            part=x[max(0,i-w):i+w+1]
            m=statistics.median(part)
            mad=statistics.median(abs(z-m) for z in part)
            if abs(v-m)>limit*1.4826*mad:
                y[i]=m;indices.append(i)
        return dict(values=y,indices=indices)
    if name=='signal.kalman_scalar':
        q,r=a['process_variance'],a['measurement_variance']
        require(q>=0 and r>0)
        state=x[0];p=r;y=[state];variances=[p]
        for obs in x[1:]:
            p+=q
            gain=p/(p+r)
            state+=gain*(obs-state)
            p=r*gain
            y.append(state);variances.append(p)
        return dict(values=y,variance=variances)
    if name in ('signal.phase_fold','signal.envelope_rms'):
        w=a.get('period',a.get('window'));require(w==int(w) and 1<=w<=n)
        w=int(w)
        if name=='signal.envelope_rms':require((n-w+1)*w<=MAX_WORK)
        if name=='signal.phase_fold':return dict(values=[statistics.fmean(x[i::w]) for i in range(w)])
        return dict(values=[math.sqrt(math.fsum(z*z for z in x[i:i+w])/w) for i in range(n-w+1)])
    if name=='signal.dtw':
        y=a['y'];require(n*len(y)<=MAX_WORK)
        d=[0]+[math.inf]*len(y)
        for u in x:
            prev=d;d=[math.inf]
            for j,v in enumerate(y):d.append(abs(u-v)+min(prev[j],prev[j+1],d[-1]))
        return dict(distance=d[-1])
    if name=='signal.change_points':
        penalty=a['penalty'];require(0<penalty and n<=1800)
        dp=[0.0];before=[-1]
        for i in range(1,n+1):
            best=math.inf;m=s=0;anchor=x[i-1]
            for j in range(i-1,-1,-1):
                v=x[j]-anchor
                delta=v-m;m+=delta/(i-j);s+=delta*(v-m)
                score=dp[j]+(penalty if j else 0)+max(0.0,s)
                if score<best:best=score;start=j
            dp.append(best);before.append(start)
        ends=[];i=n
        while i:
            ends.append(i);i=before[i]
        ends.reverse();starts=[0]+ends[:-1]
        means=[];errors=[]
        for j,i in zip(starts,ends):
            anchor=x[i-1];shifted=[v-anchor for v in x[j:i]];mean=statistics.fmean(shifted)
            means.append(anchor+mean);errors.append(math.fsum((v-mean)**2 for v in shifted))
        return dict(indices=starts[1:],means=means,cost=math.fsum(errors)+penalty*(len(starts)-1))
    if name=='forecast.croston':
        alpha=a['alpha'];require(0<alpha<=1 and min(x)>=0 and max(x)>0)
        last=-1
        for i,v in enumerate(x):
            if not v:continue
            if last<0:size=v;interval=i+1
            else:size+=alpha*(v-size);interval+=alpha*(i-last-interval)
            last=i
        return dict(rate=size/interval,event_size=size,interval=interval)
    if name=='stats.isotonic':
        blocks=[]
        def combine(left,right):
            s=c=0.0
            for v in (*left[:2],*right[:2]):
                t=s+v;c+=((s-t)+v) if abs(s)>=abs(v) else ((v-t)+s);s=t
            return s,c,left[2]+right[2]
        def mean(b):return math.fsum(b[:2])/b[2]
        for v in x:
            blocks.append((v,0.0,1))
            while len(blocks)>1 and mean(blocks[-2])>mean(blocks[-1]):
                right=blocks.pop();left=blocks.pop();blocks.append(combine(left,right))
        return dict(values=[mean(b) for b in blocks for _ in range(b[2])])
    if name=='stats.gini':
        require(min(x)>=0 and max(x)>0)
        vals=sorted(x)
        return dict(gini=math.fsum(i*(n-i)*(vals[i]-vals[i-1]) for i in range(1,n))/(n*math.fsum(vals)))
    if name=='stats.empirical_cdf':
        vals=sorted(x)
        return dict(values=[bisect.bisect_right(vals,t)/n for t in a['queries']])
    if name=='optimize.pareto_front':
        def dominates(a,b): return all(u<=v for u,v in zip(a,b)) and a!=b
        return dict(indices=[i for i,r in enumerate(rows) if not any(dominates(p,r) for p in rows)])
    if name=='data.gap_runs':
        require(all(int(v)==v for v in x) and all(y>z for z,y in zip(x,x[1:])))
        gaps=[[l+1,r-1] for l,r in zip(x,x[1:]) if r>l+1]
        return dict(gaps=gaps,missing=sum(r-l+1 for l,r in gaps))
    raise Refused('Unknown route')

def routes():
    def binding(name,desc):
        def checked(a):
            compute(name,a)
            return a
        return Route(desc,'Pocket Discovery 1.0','local_compute',lambda a,http:compute(name,a),checked,
            input_schema=input_schema(name))
    return {k:binding(k,d) for k,(d,_) in SPECS.items()}
