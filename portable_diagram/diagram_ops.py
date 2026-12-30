"""Bounded simple undirected diagrams of abstract educational/component labels."""
from collections import deque
import re
MAX_NODES=128
MAX_EDGES=512
LABEL=re.compile(r'[A-Za-z][A-Za-z0-9_-]{0,47}\Z')
def need(x):
    if not x:raise ValueError('invalid bounded diagram')
def fields(a,keys):
    need(type(a) is dict and set(a)==set(keys))
def node_ids(v):
    need(type(v) is list and len(v)<=MAX_NODES and all(type(x) is str and LABEL.fullmatch(x) and x not in ('constructor','prototype') for x in v) and len(set(v))==len(v))
    return v
def graph(g):
    fields(g,('nodes','edges'));nodes=node_ids(g['nodes']);edges=g['edges']
    need(type(edges) is list and len(edges)<=MAX_EDGES)
    where={x:i for i,x in enumerate(nodes)};seen=set()
    for e in edges:
        need(type(e) is list and len(e)==2 and all(type(x) is str and x in where for x in e) and e[0]!=e[1])
        k=tuple(sorted((where[e[0]],where[e[1]])));need(k not in seen);seen.add(k)
    ordered=sorted(seen);adj=[[] for _ in nodes]
    for i,j in ordered:adj[i].append(j);adj[j].append(i)
    return nodes,ordered,[sorted(v) for v in adj]
def make(nodes,edges):return {'nodes':nodes,'edges':[[nodes[i],nodes[j]] for i,j in edges]}
def get(a):
    fields(a,('diagram',));return graph(a['diagram'])
def partitions(adj):
    groups=[];seen=set()
    for i in range(len(adj)):
        if i in seen:continue
        q=deque([i]);seen.add(i);group=[]
        while q:
            x=q.popleft();group.append(x)
            for j in adj[x]:
                if j not in seen:seen.add(j);q.append(j)
        groups.append(sorted(group))
    return groups
def degrees(a):
    n,e,adj=get(a)
    return {'node_count':len(n),'edge_count':len(e),'degrees':[{'node':x,'degree':len(adj[i])} for i,x in enumerate(n)],'isolates':[x for i,x in enumerate(n) if not adj[i]],'degree_sum':sum(map(len,adj))}
def components(a):
    n,e,adj=get(a);groups=partitions(adj)
    return {'component_count':len(groups),'components':[[n[i] for i in g] for g in groups],'connected':bool(n) and len(groups)==1}
def forest(a):
    n,e,adj=get(a);groups=partitions(adj)
    rows=[]
    for g in groups:
        m=sum(len(adj[i]) for i in g)//2
        rows.append({'nodes':[n[i] for i in g],'edges':m,'cycle_rank':m-len(g)+1,'tree':m==len(g)-1})
    return {'node_count':len(n),'edge_count':len(e),'component_count':len(groups),'components':rows,'cycle_rank':len(e)-len(n)+len(groups),'is_forest':all(x['tree'] for x in rows),'is_tree':bool(n) and len(groups)==1 and rows[0]['tree']}
def adjacency(a):
    n,e,adj=get(a);rows=[[0]*len(n) for _ in n]
    for i,j in e:rows[i][j]=rows[j][i]=1
    return {'nodes':n,'matrix':rows,'edge_count':len(e)}
def decode(a):
    fields(a,('nodes','matrix'));n=node_ids(a['nodes']);m=a['matrix'];size=len(n)
    need(type(m) is list and len(m)==size and all(type(x) is list and len(x)==size and all(type(v) is int and v in (0,1) for v in x) for x in m))
    e=[]
    for i in range(size):
        need(m[i][i]==0)
        for j in range(i+1,size):
            need(m[i][j]==m[j][i])
            if m[i][j]:e.append((i,j))
    need(len(e)<=MAX_EDGES)
    return {'diagram':make(n,e),'edge_count':len(e)}
def compare(a):
    fields(a,('before','after'));n,e,_=graph(a['before']);n2,e2,_=graph(a['after'])
    ns,ns2=set(n),set(n2)
    s={tuple(sorted((n[i],n[j]))) for i,j in e};s2={tuple(sorted((n2[i],n2[j]))) for i,j in e2}
    out={'added_nodes':sorted(ns2-ns),'removed_nodes':sorted(ns-ns2),'added_edges':[list(x) for x in sorted(s2-s)],'removed_edges':[list(x) for x in sorted(s-s2)],'unchanged_nodes':len(ns&ns2),'unchanged_edges':len(s&s2)}
    out['unchanged']=not any(out[k] for k in ('added_nodes','removed_nodes','added_edges','removed_edges'))
    return out
OPERATIONS={'diagram.degree_summary':degrees,'diagram.components':components,'diagram.forest_summary':forest,'diagram.adjacency_matrix':adjacency,'diagram.from_adjacency':decode,'diagram.compare_structure':compare}
