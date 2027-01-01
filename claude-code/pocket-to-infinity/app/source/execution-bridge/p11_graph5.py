"""Exact general discrete optimization, bounded in both runtimes."""
from pocket_executor import Route, Refused, fields
from p11_graph import integer, rows, require
DESCRIPTIONS={
 "graph.dag_path_cover":"Minimum vertex-disjoint path cover of a DAG, with matching-size certificate.",
 "graph.maximum_independent_set":"Exact largest independent vertex subset of a small undirected graph, deterministic ties.",
 "optimize.matrix_chain":"Minimum scalar multiplication count and parenthesization for a compatible matrix chain.",
 "optimize.johnson_flowshop":"Optimal two-machine flow-shop makespan with Johnson's rule.",
}
def compute(route,a):
    if route=="graph.dag_path_cover":
        fields(a,("nodes","edges"));n=integer(a["nodes"],1,128);adj=[set() for _ in range(n)];deg=[0]*n
        for i,j in rows(a["edges"],2,1024):
            i=integer(i,0,n-1);j=integer(j,0,n-1)
            if j not in adj[i]:adj[i].add(j);deg[j]+=1
        adj=[sorted(v) for v in adj];q=[i for i,d in enumerate(deg) if d==0]
        for i in q:
            for j in adj[i]:
                deg[j]-=1
                if deg[j]==0:q.append(j)
        require(len(q)==n,"Acyclic directed graph required")
        mate=[-1]*n
        def aug(i,seen):
            for j in adj[i]:
                if j in seen:continue
                seen.add(j)
                if mate[j]<0 or aug(mate[j],seen):mate[j]=i;return True
            return False
        for i in range(n):aug(i,set())
        successor={i:j for j,i in enumerate(mate) if i>=0}
        paths=[]
        for i in range(n):
            if mate[i]>=0:continue
            path=[i]
            while i in successor:i=successor[i];path.append(i)
            paths.append(path)
        return {"paths":paths,"count":len(paths),"matching_size":len(successor)}
    if route=="graph.maximum_independent_set":
        fields(a,("nodes","edges"));n=integer(a["nodes"],1,22);adj=[0]*n
        for i,j in rows(a["edges"],2,231):
            i=integer(i,0,n-1);j=integer(j,0,n-1);require(i!=j)
            adj[i]|=1<<j;adj[j]|=1<<i
        best=[]
        def visit(mask,chosen):
            nonlocal best
            if len(chosen)+mask.bit_count()<len(best):return
            if not mask:
                if len(chosen)>len(best) or len(chosen)==len(best) and chosen<best:best=chosen
                return
            bit=mask&-mask;i=bit.bit_length()-1
            visit(mask&~bit&~adj[i],chosen+[i]);visit(mask&~bit,chosen)
        visit((1<<n)-1,[])
        return {"vertices":best,"size":len(best)}
    if route=="optimize.matrix_chain":
        fields(a,("dimensions",));d=a["dimensions"];require(isinstance(d,list) and 2<=len(d)<=129)
        d=[integer(v,1,10000) for v in d];n=len(d)-1
        cost=[[0]*n for _ in range(n)];cut=[[0]*n for _ in range(n)]
        for span in range(2,n+1):
            for i in range(n-span+1):
                j=i+span-1
                cost[i][j],cut[i][j]=min((cost[i][k]+cost[k+1][j]+d[i]*d[k+1]*d[j+1],k) for k in range(i,j))
        def fmt(i,j):
            if i==j:return str(i)
            k=cut[i][j];return "("+fmt(i,k)+" × "+fmt(k+1,j)+")"
        return {"scalar_multiplications":cost[0][-1],"parenthesization":fmt(0,n-1)}
    if route=="optimize.johnson_flowshop":
        fields(a,("jobs",));jobs=rows(a["jobs"],2,256);require(len(jobs)>=1)
        jobs=[(integer(x,0,1000000),integer(y,0,1000000)) for x,y in jobs]
        front=sorted((i for i,(x,y) in enumerate(jobs) if x<=y),key=lambda i:(jobs[i][0],i))
        back=sorted((i for i,(x,y) in enumerate(jobs) if x>y),key=lambda i:(-jobs[i][1],i))
        order=front+back;finish1=finish2=0;schedule=[]
        for i in order:
            x,y=jobs[i];start1=finish1;finish1+=x;start2=max(finish1,finish2);finish2=start2+y
            schedule.append([i,start1,finish1,start2,finish2])
        return {"order":order,"makespan":finish2,"schedule":schedule}
    raise Refused("Unknown graph computation")
def input_schema(route):
    I=lambda lo,hi:{"type":"integer","minimum":lo,"maximum":hi}
    A=lambda i,cap:{"type":"array","maxItems":cap,"items":i}
    E=lambda cap,hi:A(dict(A(I(0,hi),2),minItems=2),cap)
    if route=="graph.dag_path_cover":p={"nodes":I(1,128),"edges":E(1024,127)}
    elif route=="graph.maximum_independent_set":p={"nodes":I(1,22),"edges":E(231,21)}
    elif route=="optimize.matrix_chain":p={"dimensions":dict(A(I(1,10000),129),minItems=2)}
    else:p={"jobs":dict(E(256,1000000),minItems=1)}
    return {"type":"object","properties":p,"required":list(p),"additionalProperties":False}
def routes():
    def validate(n,a):compute(n,a);return a
    return {n:Route(d,"Pocket P11 bounded graph algorithms V","local_compute",lambda a,http,n=n:compute(n,a),lambda a,n=n:validate(n,a),input_schema=input_schema(n)) for n,d in DESCRIPTIONS.items()}
