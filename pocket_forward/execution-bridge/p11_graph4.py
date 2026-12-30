"""Bounded exact local graph and discrete optimization algorithms."""
from collections import deque
from pocket_executor import Route, Refused, fields
from p11_graph import integer, rows, require
DESCRIPTIONS={
 "graph.bipartite_cover":"Minimum vertex cover of a bipartite graph with maximum matching certificate.",
 "graph.widest_path":"Maximum bottleneck directed path with nonnegative integer edge capacities.",
 "optimize.set_cover":"Exact minimum-cardinality set cover over a bounded universe, retaining stable ties.",
 "optimize.tardiness_order":"Exact single-machine order minimizing total weighted tardiness for bounded jobs."
}
def compute(route,a):
    if route=="graph.bipartite_cover":
        fields(a,("left","right","edges"));n=integer(a["left"],1,128);m=integer(a["right"],1,128)
        adj=[set() for _ in range(n)]
        for i,j in rows(a["edges"],2,1024):adj[integer(i,0,n-1)].add(integer(j,0,m-1))
        adj=[sorted(v) for v in adj];matched=[-1]*m
        def augment(i,seen):
            for j in adj[i]:
                if j in seen:continue
                seen.add(j)
                if matched[j]<0 or augment(matched[j],seen):matched[j]=i;return True
            return False
        for i in range(n):augment(i,set())
        pairs=sorted([[i,j] for j,i in enumerate(matched) if i>=0]);lm={i:j for i,j in pairs}
        zl=set(i for i in range(n) if i not in lm);zr=set();q=deque(sorted(zl))
        while q:
            i=q.popleft()
            for j in adj[i]:
                if lm.get(i)==j or j in zr:continue
                zr.add(j)
                if matched[j]>=0 and matched[j] not in zl:zl.add(matched[j]);q.append(matched[j])
        return {"matching":pairs,"minimum_cover":{"left":[i for i in range(n) if i not in zl],"right":sorted(zr)},"size":len(pairs)}
    if route=="graph.widest_path":
        fields(a,("nodes","edges","source","sink"));n=integer(a["nodes"],2,128);s=integer(a["source"],0,n-1);t=integer(a["sink"],0,n-1);require(s!=t)
        adj=[{} for _ in range(n)]
        for i,j,c in rows(a["edges"],3,1024):
            i=integer(i,0,n-1);j=integer(j,0,n-1);c=integer(c,0,1000000)
            adj[i][j]=max(adj[i].get(j,-1),c)
        best=[-1]*n;parent=[-1]*n;done=set();best[s]=1000000
        for _ in range(n):
            i=min((v for v in range(n) if v not in done),key=lambda v:(-best[v],v))
            if best[i]<0:break
            done.add(i)
            if i==t:break
            for j,c in sorted(adj[i].items()):
                v=min(best[i],c)
                if j not in done and v>best[j]:best[j]=v;parent[j]=i
        if best[t]<0:return {"exists":False,"capacity":None,"path":[]}
        path=[];i=t
        while i!=-1:path.append(i);i=parent[i]
        return {"exists":True,"capacity":best[t],"path":path[::-1]}
    if route=="optimize.set_cover":
        fields(a,("universe","sets"));n=integer(a["universe"],1,64);groups=a["sets"]
        require(isinstance(groups,list) and len(groups)<=18 and all(isinstance(g,list) and len(g)<=64 for g in groups))
        masks=[]
        for g in groups:
            mask=0
            for v in g:mask|=1<<integer(v,0,n-1)
            masks.append(mask)
        target=(1<<n)-1;best=None
        def search(i,mask,chosen):
            nonlocal best
            if mask==target:
                if best is None or (len(chosen),chosen)<(len(best),best):best=chosen[:]
                return
            if i==len(masks) or best is not None and len(chosen)>=len(best):return
            if masks[i]&~mask:search(i+1,mask|masks[i],chosen+[i])
            search(i+1,mask,chosen)
        search(0,0,[])
        return {"possible":best is not None,"count":None if best is None else len(best),"selected":best or []}
    if route=="optimize.tardiness_order":
        fields(a,("jobs",));jobs=rows(a["jobs"],3,15);require(len(jobs)>=1)
        jobs=[(integer(p,1,100000),integer(d,0,1000000),integer(w,0,1000)) for p,d,w in jobs]
        n=len(jobs);N=1<<n;times=[0]*N;cost=[0]*N;last=[-1]*N
        for mask in range(1,N):
            bit=mask&-mask;j=bit.bit_length()-1;times[mask]=times[mask^bit]+jobs[j][0];best=None
            for i,(p,d,w) in enumerate(jobs):
                if mask&(1<<i):
                    v=cost[mask^(1<<i)]+w*max(0,times[mask]-d)
                    if best is None or v<best:best=v;last[mask]=i
            cost[mask]=best
        order=[];mask=N-1
        while mask:i=last[mask];order.append(i);mask^=1<<i
        order.reverse();finish=0;tardiness=[0]*n
        for i in order:
            p,d,w=jobs[i];finish+=p;tardiness[i]=max(0,finish-d)
        return {"order":order,"weighted_tardiness":cost[-1],"tardiness":tardiness}
    raise Refused("Unknown P11 graph computation")
def input_schema(route):
    I=lambda lo,hi:{"type":"integer","minimum":lo,"maximum":hi}
    A=lambda item,cap:{"type":"array","maxItems":cap,"items":item}
    E=lambda width,cap,hi:A(dict(A(I(0,hi),width),minItems=width),cap)
    if route=="graph.bipartite_cover":p={"left":I(1,128),"right":I(1,128),"edges":E(2,1024,127)}
    elif route=="graph.widest_path":p={"nodes":I(2,128),"edges":E(3,1024,1000000),"source":I(0,127),"sink":I(0,127)}
    elif route=="optimize.set_cover":p={"universe":I(1,64),"sets":A(A(I(0,63),64),18)}
    else:p={"jobs":dict(E(3,15,1000000),minItems=1)}
    return {"type":"object","properties":p,"required":list(p),"additionalProperties":False}
def routes():
    def validate(n,a):compute(n,a);return a
    return {n:Route(d,"Pocket P11 bounded graph algorithms IV","local_compute",lambda a,http,n=n:compute(n,a),lambda a,n=n:validate(n,a),input_schema=input_schema(n)) for n,d in DESCRIPTIONS.items()}
