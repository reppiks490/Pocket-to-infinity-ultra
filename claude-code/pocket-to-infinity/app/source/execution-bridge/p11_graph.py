"""Pocket P11: bounded, deterministic general-purpose graph/optimization algorithms."""
from collections import deque
from pocket_executor import Route, Refused, fields

DESCRIPTIONS = {
    "graph.scc":"Find strongly connected components of a directed graph and its condensation DAG.",
    "graph.transitive_reduction":"Remove redundant edges of a directed acyclic graph while preserving reachability.",
    "graph.minimum_cut":"Compute maximum integral flow and minimum directed source/sink cut, including a cut certificate.",
    "graph.articulation":"Find articulation vertices and bridges of a simple undirected graph.",
    "graph.euler_trail":"Find an Euler trail in a directed multigraph, or report no trail.",
    "graph.greedy_coloring":"Deterministic DSATUR greedy coloring of a simple undirected graph (not an optimality claim).",
    "optimize.assignment":"Solve the minimum-cost square assignment problem exactly with the Hungarian algorithm.",
    "optimize.interval_partition":"Allocate half-open time intervals to the minimum number of concurrent resources.",
}

def require(ok, why="Invalid graph or optimization input"):
    if not ok: raise Refused(why)
def integer(x, low, high):
    require(type(x) in (int,float) and low<=x<=high and int(x)==x)
    return int(x)
def rows(x, width, cap=256):
    require(isinstance(x,list) and len(x)<=cap and all(isinstance(r,list) and len(r)==width for r in x))
    return x
def reach(adj,s,skip=None):
    seen={s}; queue=deque([s])
    while queue:
        u=queue.popleft()
        for v in adj[u]:
            if (u,v)!=skip and v not in seen: seen.add(v); queue.append(v)
    return seen

def compute(route,a):
    if route=="optimize.assignment":
        fields(a,("costs",)); c=a["costs"]
        require(isinstance(c,list) and 1<=len(c)<=40)
        n=len(c); c=[[integer(x,-10**6,10**6) for x in row] for row in rows(c,n,40)]
        # Hungarian potentials over rows and columns; strict improvements retain first tie.
        u=[0]*(n+1); v=[0]*(n+1); p=[0]*(n+1); way=[0]*(n+1)
        for i in range(1,n+1):
            p[0]=i; j0=0; best=[float("inf")]*(n+1); used=[False]*(n+1)
            while True:
                used[j0]=True; i0=p[j0]; delta=float("inf"); j1=0
                for j in range(1,n+1):
                    if used[j]: continue
                    cur=c[i0-1][j-1]-u[i0]-v[j]
                    if cur<best[j]: best[j]=cur; way[j]=j0
                    if best[j]<delta: delta=best[j]; j1=j
                for j in range(n+1):
                    if used[j]: u[p[j]]+=delta; v[j]-=delta
                    else: best[j]-=delta
                j0=j1
                if p[j0]==0: break
            while j0:
                j1=way[j0]; p[j0]=p[j1]; j0=j1
        assignment=[0]*n
        for j in range(1,n+1): assignment[p[j]-1]=j-1
        return dict(cost=sum(c[i][j] for i,j in enumerate(assignment)),assignment=assignment)
    if route=="optimize.interval_partition":
        fields(a,("intervals",)); t=rows(a["intervals"],2)
        intervals=[(integer(x,-10**9,10**9),integer(y,-10**9,10**9),i) for i,(x,y) in enumerate(t)]
        require(all(x<y for x,y,i in intervals),"Intervals must have positive duration")
        end=[]; allocations=[0]*len(t)
        for x,y,i in sorted(intervals):
            j=next((j for j,z in enumerate(end) if z<=x),len(end))
            if j==len(end): end.append(y)
            else: end[j]=y
            allocations[i]=j
        return dict(resource_count=len(end),allocations=allocations)
    cut=route=="graph.minimum_cut"; fields(a,("nodes","edges","source","sink") if cut else ("nodes","edges"))
    n=integer(a["nodes"],1,128); width=3 if cut else 2
    edges=[[integer(e[0],0,n-1),integer(e[1],0,n-1),*([integer(e[2],0,10**6)] if cut else [])] for e in rows(a["edges"],width)]
    undirected=route in ("graph.articulation","graph.greedy_coloring")
    if undirected: require(all(i!=j for i,j in edges),"Self-loops refused")
    adj=[set() for _ in range(n)]
    for i,j,*_ in edges:
        adj[i].add(j)
        if undirected: adj[j].add(i)
    adj=[sorted(s) for s in adj]
    if cut:
        s=integer(a["source"],0,n-1); t=integer(a["sink"],0,n-1); require(s!=t)
        cap=[[0]*n for _ in range(n)]
        for i,j,k in edges:
            if i!=j: cap[i][j]+=k
        res=[row[:] for row in cap]; value=0
        while True:
            parent=[-1]*n; parent[s]=s; q=deque([s])
            while q and parent[t]<0:
                u=q.popleft()
                for w,c in enumerate(res[u]):
                    if c>0 and parent[w]<0: parent[w]=u; q.append(w)
            if parent[t]<0: break
            d=10**12; i=t
            while i!=s: u=parent[i]; d=min(d,res[u][i]); i=u
            i=t
            while i!=s: u=parent[i]; res[u][i]-=d; res[i][u]+=d; i=u
            value+=d
        side=sorted(reach([[j for j,z in enumerate(row) if z>0] for row in res],s))
        side_set=set(side); certificate=[[i,j,cap[i][j]] for i in side for j in range(n) if j not in side_set and cap[i][j]]
        return dict(flow=value,source_side=side,sink_side=[j for j in range(n) if j not in side_set],cut_edges=certificate)
    if route=="graph.scc":
        # Bounded reachability pairs avoids recursion depth and guarantees canonical components.
        closure=[reach(adj,i) for i in range(n)]; groups=[]; labels=[-1]*n
        for i in range(n):
            if labels[i]>=0: continue
            group=[j for j in range(i,n) if j in closure[i] and i in closure[j]]
            for j in group: labels[j]=len(groups)
            groups.append(group)
        condensed=sorted({(labels[i],labels[j]) for i,j in edges if labels[i]!=labels[j]})
        return dict(components=groups,component_of=labels,condensation_edges=[list(e) for e in condensed])
    if route=="graph.transitive_reduction":
        require(all(i not in reach(adj,j) for i,j in edges),"Graph must be acyclic")
        return dict(edges=[[i,j] for i in range(n) for j in adj[i] if j not in reach(adj,i,(i,j))])
    if route=="graph.articulation":
        disc=[-1]*n; low=[-1]*n; time=0; points=set(); bridges=[]
        def visit(i,parent):
            nonlocal time
            disc[i]=low[i]=time; time+=1; children=0
            for j in adj[i]:
                if disc[j]<0:
                    children+=1; visit(j,i); low[i]=min(low[i],low[j])
                    if parent!=-1 and low[j]>=disc[i]: points.add(i)
                    if low[j]>disc[i]: bridges.append(sorted([i,j]))
                elif j!=parent: low[i]=min(low[i],disc[j])
            if parent==-1 and children>1: points.add(i)
        for i in range(n):
            if disc[i]<0: visit(i,-1)
        return dict(articulation_points=sorted(points),bridges=sorted(bridges))
    if route=="graph.euler_trail":
        incoming=[0]*n; outgoing=[[] for _ in range(n)]
        for i,j in edges: outgoing[i].append(j); incoming[j]+=1
        delta=[len(outgoing[i])-incoming[i] for i in range(n)]
        a1=[i for i,d in enumerate(delta) if d==1]; a2=[i for i,d in enumerate(delta) if d==-1]
        if not all(abs(d)<=1 for d in delta) or not (len(a1)==len(a2)<=1): return dict(exists=False,trail=[])
        start=a1[0] if a1 else next((i for i,e in enumerate(outgoing) if e),0)
        for e in outgoing: e.sort(reverse=True)
        path=[]; stack=[start]
        while stack:
            i=stack[-1]
            if outgoing[i]: stack.append(outgoing[i].pop())
            else: path.append(stack.pop())
        if len(path)!=len(edges)+1: return dict(exists=False,trail=[])
        return dict(exists=True,trail=path[::-1])
    if route=="graph.greedy_coloring":
        color=[-1]*n
        for _ in range(n):
            def saturation(i): return {color[j] for j in adj[i] if color[j]>=0}
            i=max((i for i in range(n) if color[i]<0),key=lambda i:(len(saturation(i)),len(adj[i]),-i))
            used=saturation(i); c=0
            while c in used: c+=1
            color[i]=c
        return dict(colors=color,colors_used=max(color)+1,optimality_proven=False)
    raise Refused("Unknown P11 computation")

def input_schema(name):
    integer_type=lambda lo,hi:{"type":"integer","minimum":lo,"maximum":hi}
    def matrix(item,lim,width=None):
        row={"type":"array","maxItems":width or 40,"items":item}
        if width:row["minItems"]=width
        return {"type":"array","maxItems":lim,"items":row}
    if name=="optimize.assignment": props={"costs":matrix(integer_type(-1000000,1000000),40)}
    elif name=="optimize.interval_partition": props={"intervals":matrix(integer_type(-1000000000,1000000000),256,2)}
    else:
        props={"nodes":integer_type(1,128),"edges":matrix(integer_type(0,1000000 if name=="graph.minimum_cut" else 127),256,3 if name=="graph.minimum_cut" else 2)}
        if name=="graph.minimum_cut":props.update(source=integer_type(0,127),sink=integer_type(0,127))
    return {"type":"object","properties":props,"required":list(props),"additionalProperties":False}

def routes():
    def validate(n,a): compute(n,a); return a
    return {n:Route(d,"Pocket P11 bounded graph algorithms","local_compute",lambda a,http,n=n:compute(n,a),lambda a,n=n:validate(n,a),input_schema=input_schema(n)) for n,d in DESCRIPTIONS.items()}
