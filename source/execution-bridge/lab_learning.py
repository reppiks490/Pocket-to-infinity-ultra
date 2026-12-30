"""Small-data learning algorithms. Standard library only, explicit controls, stable ties."""
from collections import Counter, defaultdict
import math
from statistics import mean, median, pstdev
from itertools import combinations
from lab_core import require, tool

_POINTS=[[0,0],[0,2],[10,0],[10,2]]
_Y=[0,0,1,1]


def _shape(x):
    require(1<=len(x)<=256 and 1<=len(x[0])<=32 and all(len(r)==len(x[0]) for r in x),
            "Use rectangular samples by features up to 256 by 32")


def _fit(x,y,q):
    _shape(x)
    _shape(q)
    require(len(x)==len(y) and len(q[0])==len(x[0]),"Align training labels and query columns")


def _vote(y):
    counts=Counter(y)
    return min(counts,key=lambda v:(-counts[v],v))


def _centre(x):
    return [mean(col) for col in zip(*x)]


def _buckets(x,y):
    by=defaultdict(list)
    for line,label in zip(x,y):
        by[label].append(line)
    return by


@tool("learn.knn","Classify points by Euclidean nearest neighbors with vote shares and deterministic ties",
      dict(x=_POINTS,y=_Y,query=[[9,0]],k=2),{"labels":[1],"support":[1]})
def knn(x:list[list[float]],y:list[int],query:list[list[float]],k:int):
    _fit(x,y,query)
    require(1<=k<=len(x))
    labels=[]
    shares=[]
    for v in query:
        votes=[y[i] for d,i in sorted((math.dist(v,r),i) for i,r in enumerate(x))[:k]]
        labels.append(_vote(votes))
        shares.append(votes.count(labels[-1])/k)
    return dict(labels=labels,support=shares)


@tool("learn.naive_bayes","Fit Gaussian naive Bayes on labeled samples and infer normalized class probabilities",
      dict(x=_POINTS,y=_Y,query=[[9,1],[1,0]]),{"labels":[1,0]})
def gaussian(x:list[list[float]],y:list[int],query:list[list[float]],smoothing:float=1e-8):
    _fit(x,y,query)
    require(smoothing>=1e-12)
    groups=_buckets(x,y)
    order=sorted(groups)
    require(len(order)*len(query)<=4096)
    stats={k:[(mean(c),pstdev(c)**2+smoothing) for c in zip(*groups[k])] for k in order}
    probabilities=[]
    for row in query:
        scores=[math.log(len(groups[k]))-.5*sum(math.log(var)+(v-mu)**2/var
                for (mu,var),v in zip(stats[k],row)) for k in order]
        peak=max(scores)
        weights=[math.exp(v-peak) for v in scores]
        probabilities.append([w/sum(weights) for w in weights])
    return dict(labels=[order[p.index(max(p))] for p in probabilities],classes=order,probabilities=probabilities)


@tool("learn.stump","Fit a single-split classification tree by Gini impurity and return an interpretable rule",
      dict(x=_POINTS,y=_Y,query=[[7,3]]),{"feature":0,"threshold":5,"labels":[1],"impurity":0})
def stump(x:list[list[float]],y:list[int],query:list[list[float]]):
    _fit(x,y,query)
    best=None
    def impurity(a):
        return len(a)-sum(n*n for n in Counter(a).values())/len(a)
    for j,col in enumerate(zip(*x)):
        vals=sorted(set(col))
        for a,b in zip(vals,vals[1:]):
            t=a+(b-a)/2
            if t>=b:
                t=a
            left=[k for v,k in zip(col,y) if v<=t]
            right=[k for v,k in zip(col,y) if v>t]
            cand=((impurity(left)+impurity(right))/len(y),j,t,_vote(left),_vote(right))
            best=cand if best is None else min(cand,best)
    require(best,"No feature has a split")
    imp,j,t,l,r=best
    return dict(impurity=imp,feature=j,threshold=t,at_or_below=l,above=r,labels=[l if v[j]<=t else r for v in query])


@tool("learn.ridge","Fit multivariate ridge regression with an unpenalized intercept and predict new values",
      dict(x=[[1],[2],[3]],y=[2,4,6],query=[[4]],penalty=2),{"coefficients":[1],"intercept":2,"predictions":[6]})
def ridge(x:list[list[float]],y:list[float],query:list[list[float]],penalty:float=1):
    _fit(x,y,query)
    require(penalty>0)
    means=_centre(x)
    cy=[v-mean(y) for v in y]
    cols=[[v-m for v in col] for col,m in zip(zip(*x),means)]
    def dot(a,b):
        return math.fsum(u*v for u,v in zip(a,b))
    a=[[dot(c,d)+(penalty if i==j else 0) for j,d in enumerate(cols)]+[dot(c,cy)] for i,c in enumerate(cols)]
    for i in range(len(a)):
        scale=a[i][i]
        require(scale>0,"Rescale the features or increase the penalty")
        a[i]=[v/scale for v in a[i]]
        for j in range(len(a)):
            if i!=j:
                a[j]=[v-a[j][i]*w for v,w in zip(a[j],a[i])]
    beta=[r[-1] for r in a]
    intercept=mean(y)-dot(beta,means)
    return dict(coefficients=beta,intercept=intercept,predictions=[intercept+dot(r,beta) for r in query])


@tool("learn.logistic","Fit a standardized two-class logistic model with gradient descent and L2 regularization",
      dict(x=_POINTS,y=_Y,query=[[8,2],[2,2]]),{"labels":[1,0],"iterations":100})
def logistic(x:list[list[float]],y:list[int],query:list[list[float]],iterations:int=100,penalty:float=.01):
    _fit(x,y,query)
    require(set(y)=={0,1} and 1<=iterations<=500 and 0<=penalty<=100)
    centres=_centre(x)
    scales=[pstdev(c) or 1 for c in zip(*x)]
    def features(row):
        return [1]+[(v-m)/s for v,m,s in zip(row,centres,scales)]
    data=list(map(features,x))
    weights=[0]*len(data[0])
    rate=1/(.25*len(weights)+penalty)
    def score(row):
        z=sum(w*f for w,f in zip(weights,row))
        s=math.exp(-abs(z))
        return 1/(1+s) if z>=0 else s/(1+s)
    for _ in range(iterations):
        diffs=[score(r)-target for r,target in zip(data,y)]
        weights=[w-rate*(sum(a*b for a,b in zip(col,diffs))/len(x)+(penalty*w if j else 0))
                 for j,(w,col) in enumerate(zip(weights,zip(*data)))]
    prob=[score(features(r)) for r in query]
    return dict(probabilities=prob,labels=[int(v>=.5) for v in prob],iterations=iterations,
                weights_with_bias=weights,centres=centres,scales=scales)


@tool("learn.kmeans","Cluster points by Lloyd iterations with deterministic farthest first seeds",
      dict(x=_POINTS,k=2),{"labels":_Y,"inertia":4,"centres":[[0,1],[10,1]]})
def kmeans(x:list[list[float]],k:int,limit:int=50):
    _shape(x)
    require(1<=k<=min(32,len(set(map(tuple,x)))) and 1<=limit<=100)
    centres=[x[0]]
    while len(centres)<k:
        centres.append(max(x,key=lambda row:min(math.dist(row,c) for c in centres)))
    prev=None
    for i in range(1,limit+1):
        labels=[min(range(k),key=lambda j:math.dist(row,centres[j])) for row in x]
        if labels==prev:
            break
        grouped=_buckets(x,labels)
        require(len(grouped)==k,"Empty cluster. Reduce k or change input order.")
        centres=[_centre(grouped[j]) for j in range(k)]
        prev=labels
    inertia=sum(math.dist(v,centres[l])**2 for v,l in zip(x,labels))
    converged=all(math.dist(row,centres[j])==min(math.dist(row,c) for c in centres) for row,j in zip(x,labels))
    return dict(samples=x,labels=labels,centres=centres,inertia=inertia,iterations=i,converged=converged)


@tool("learn.dbscan","Density clustering with noise labels, self included in neighborhood count",
      dict(x=_POINTS+[[20,20]],radius=2,min_points=2),{"labels":_Y+[-1],"clusters":2,"noise":1})
def dbscan(x:list[list[float]],radius:float,min_points:int):
    _shape(x)
    require(radius>0 and 1<=min_points<=len(x))
    neighbors=[[j for j,b in enumerate(x) if math.dist(a,b)<=radius] for a in x]
    labels=[-1]*len(x)
    core={j for j,n in enumerate(neighbors) if len(n)>=min_points}
    count=0
    for i in sorted(core):
        if labels[i]!=-1:
            continue
        labels[i]=count
        queue=[i]
        for j in queue:
            for idx in neighbors[j]:
                if labels[idx]==-1:
                    labels[idx]=count
                    if idx in core:
                        queue.append(idx)
        count+=1
    return dict(labels=labels,core=sorted(core),clusters=count,noise=labels.count(-1))


@tool("learn.silhouette","Evaluate cluster separation with pointwise silhouette and singleton handling",
      dict(x=[[0],[0],[2],[2]],labels=_Y),{"mean":1})
def silhouette(x:list[list[float]],labels:list[int]):
    _shape(x)
    require(len(x)==len(labels) and 1<len(set(labels))<len(x))
    grouped=_buckets(x,labels)
    values=[]
    for row,k in zip(x,labels):
        if len(grouped[k])==1:
            values.append(0)
            continue
        a=sum(math.dist(row,r) for r in grouped[k])/(len(grouped[k])-1)
        b=min(sum(math.dist(row,r) for r in group)/len(group) for j,group in grouped.items() if k!=j)
        values.append((b-a)/max(a,b) if a or b else 0)
    return dict(mean=mean(values),scores=values)


@tool("learn.hierarchy","Agglomerative average linkage dendrogram with merge heights and cluster sizes",
      dict(x=[[0],[1],[5]]),{"merges":[[0,1,1,2],[2,3,4.5,3]]})
def hierarchy(x:list[list[float]]):
    _shape(x)
    require(2<=len(x)<=100)
    groups={j:1 for j in range(len(x))}
    d={(i,j):math.dist(x[i],x[j]) for i,j in combinations(groups,2)}
    merges=[]
    while d:
        a,b=min(d,key=lambda pair:(d[pair],pair))
        size=groups[a]+groups[b]
        merges.append([a,b,d[a,b],size])
        idx=len(x)+len(merges)-1
        for j in groups:
            if j not in (a,b):
                d[j,idx]=sum(d[tuple(sorted([v,j]))]*groups[v] for v in (a,b))/size
        d={k:v for k,v in d.items() if a not in k and b not in k}
        groups.pop(a)
        groups.pop(b)
        groups[idx]=size
    return dict(merges=merges)


@tool("learn.lof","Detect local density anomalies with distance tie aware local outlier factors",
      dict(x=[[0],[1],[2],[20]],k=2),{"top":3})
def lof(x:list[list[float]],k:int):
    _shape(x)
    require(1<=k<len(x))
    distances=[sorted((math.dist(r,q),j) for j,q in enumerate(x) if i!=j) for i,r in enumerate(x)]
    cut=[d[k-1][0] for d in distances]
    near=[[(d,j) for d,j in ds if d<=t] for ds,t in zip(distances,cut)]
    reach=[mean(max(d,cut[j]) for d,j in around) for around in near]
    require(min(reach)>0,"Remove repeated points or increase k")
    scores=[mean(r/reach[j] for _,j in around) for r,around in zip(reach,near)]
    return dict(scores=scores,top=scores.index(max(scores)))
