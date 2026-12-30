"""Bounded deterministic general graph and optimization computations."""
from collections import deque
from pocket_executor import Route, Refused, fields
from p11_graph import integer, rows, require
DESCRIPTIONS={
 "graph.all_pairs_distance":"All-pairs directed shortest distances with signed integer weights; rejects negative cycles.",
 "graph.dag_path_counts":"Count distinct directed DAG paths from one source exactly, as decimal strings.",
 "optimize.coin_change":"Find exact minimum number of unlimited coins for a bounded integer target."
}
def compute(route,a):
    if route=="graph.all_pairs_distance":
        fields(a,("nodes","edges"));n=integer(a["nodes"],1,80)
        d=[[None]*n for _ in range(n)]
        for i in range(n):d[i][i]=0
        for i,j,w in rows(a["edges"],3,512):
            i=integer(i,0,n-1);j=integer(j,0,n-1);w=integer(w,-1000000,1000000)
            if d[i][j] is None or w<d[i][j]:d[i][j]=w
        for k in range(n):
            require(d[k][k]>=0,"Negative cycle")
            for i in range(n):
                if d[i][k] is None:continue
                for j in range(n):
                    if d[k][j] is None:continue
                    v=d[i][k]+d[k][j]
                    if d[i][j] is None or v<d[i][j]:d[i][j]=v
            require(all(d[i][i]>=0 for i in range(n)),"Negative cycle")
        return {"distances":d}
    if route=="graph.dag_path_counts":
        fields(a,("nodes","edges","source"));n=integer(a["nodes"],1,128);s=integer(a["source"],0,n-1)
        adj=[set() for _ in range(n)];deg=[0]*n
        for i,j in rows(a["edges"],2,1024):
            i=integer(i,0,n-1);j=integer(j,0,n-1)
            if j not in adj[i]:adj[i].add(j);deg[j]+=1
        q=deque(i for i in range(n) if deg[i]==0);cnt=[0]*n;cnt[s]=1;visited=0
        while q:
            i=q.popleft();visited+=1
            for j in sorted(adj[i]):
                cnt[j]+=cnt[i];deg[j]-=1
                if deg[j]==0:q.append(j)
        require(visited==n,"Graph must be acyclic")
        return {"source":s,"path_counts":[str(v) for v in cnt]}
    if route=="optimize.coin_change":
        fields(a,("coins","target"));target=integer(a["target"],0,10000);c=a["coins"]
        require(isinstance(c,list) and 1<=len(c)<=64)
        coins=sorted(set(integer(x,1,10000) for x in c));dp=[target+1]*(target+1);pick=[0]*(target+1);dp[0]=0
        for t in range(1,target+1):
            for x in coins:
                if x>t:break
                if dp[t-x]+1<dp[t]:dp[t]=dp[t-x]+1;pick[t]=x
        if dp[target]>target:return {"possible":False,"count":None,"coins":[]}
        result=[];t=target
        while t:result.append(pick[t]);t-=pick[t]
        return {"possible":True,"count":dp[target],"coins":sorted(result)}
    raise Refused("Unknown P11 graph computation")
def input_schema(name):
    I=lambda lo,hi:{"type":"integer","minimum":lo,"maximum":hi}
    A=lambda item,cap:{"type":"array","maxItems":cap,"items":item}
    E=lambda width,cap:A(dict(A(I(-1000000,1000000),width),minItems=width),cap)
    if name=="graph.all_pairs_distance":props={"nodes":I(1,80),"edges":E(3,512)}
    elif name=="graph.dag_path_counts":props={"nodes":I(1,128),"edges":E(2,1024),"source":I(0,127)}
    else:props={"coins":dict(A(I(1,10000),64),minItems=1),"target":I(0,10000)}
    return {"type":"object","properties":props,"required":list(props),"additionalProperties":False}
def routes():
    def validate(n,a):compute(n,a);return a
    return {n:Route(d,"Pocket P11 bounded graph algorithms II","local_compute",lambda a,http,n=n:compute(n,a),lambda a,n=n:validate(n,a),input_schema=input_schema(n)) for n,d in DESCRIPTIONS.items()}
