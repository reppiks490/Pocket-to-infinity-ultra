"""Offline decisions, learning, queueing and resource planning."""
from collections import Counter, defaultdict
from itertools import combinations, accumulate
from bisect import bisect_left
from statistics import mean, median, pstdev, NormalDist
import math
import re
import unicodedata
from lab_core import tool, require

_PAIR = dict(labels=[0,0,1,1], groups=[0,1,0,1])


def _paired(a, b, n=1):
    require(len(a) == len(b) >= n, f"Supply paired arrays with at least {n} observations")


def _counts(labels, groups):
    _paired(labels, groups, 2)
    return Counter(labels), Counter(groups), Counter(zip(labels, groups))


def _pairs(counts):
    return sum(math.comb(v,2) for v in counts.values())


@tool("ml.adjusted_rand", "Chance adjusted Rand index of two clusterings, invariant to label permutations",
      _PAIR, {"ari":-0.5})
def ari(labels:list[int], groups:list[int]):
    a,b,c=_counts(labels,groups)
    overlap=_pairs(c)
    expected=_pairs(a)*_pairs(b)/math.comb(len(labels),2)
    ceiling=(_pairs(a)+_pairs(b))/2
    return {"ari":(overlap-expected)/(ceiling-expected) if ceiling>expected else 1.0,
            "shared_pairs":overlap, "expected_pairs":expected}


@tool("ml.v_measure", "Entropy based cluster homogeneity, completeness and V measure",
      _PAIR, {"v_measure":0,"completeness":0})
def cluster_v(labels:list[int],groups:list[int]):
    a,b,c=_counts(labels,groups)
    n=len(labels)
    def entropy(counts):
        return sum(x*math.log2(n/x) for x in counts.values())/n
    u,v=entropy(a),entropy(b)
    info=max(0,u+v-entropy(c))
    return {"v_measure":min(1,2*info/(u+v)) if u+v else 1,
            "homogeneity":min(1,info/u) if u else 1,
            "completeness":min(1,info/v) if v else 1, "mutual_information_bits":info}


@tool("ml.fowlkes_mallows", "Fowlkes Mallows geometric mean of pair precision and recall for clustering",
      dict(labels=[0,0,0,1],groups=[1,1,2,2]), {"score":1/math.sqrt(6)})
def fmi(labels:list[int],groups:list[int]):
    a,b,c=_counts(labels,groups)
    denom=math.sqrt(_pairs(a)*_pairs(b))
    return {"score":_pairs(c)/denom if denom else 0., "predicted_pairs":_pairs(b)}


def _quantile(a, fraction):
    position=fraction*(len(a)-1)
    lo=int(position)
    return a[lo]+(a[math.ceil(position)]-a[lo])*(position-lo)


@tool("distribution.bin_widths","Estimate histogram bin widths using Scott and Freedman Diaconis rules",
      {"values":[1,2,3,4,5,6,7,8]}, {"freedman_diaconis":3.5})
def widths(values:list[float]):
    require(len(values)>=2, "At least two samples")
    x=sorted(values)
    scale=len(x)**(-1/3)
    return {"freedman_diaconis":2*scale*(_quantile(x,.75)-_quantile(x,.25)),
            "scott":(24*math.sqrt(math.pi))**(1/3)*scale*pstdev(x)}


def _prob(v):
    require(v and min(v)>=0 and sum(v)>0,"Weights must be nonnegative with positive sum")
    total=sum(v)
    return [x/total for x in v]


@tool("distribution.relative_entropy","Directed Kullback Leibler divergence in bits between two discrete frequency vectors",
      dict(observed=[1,0],reference=[1,1]),{"bits":1})
def kl(observed:list[float],reference:list[float]):
    _paired(observed,reference)
    terms=[(p,q) for p,q in zip(_prob(observed),_prob(reference)) if p>0]
    require(all(q for p,q in terms),"Infinite divergence at zero reference mass")
    return {"bits":sum(p*(math.log2(p)-math.log2(q)) for p,q in terms)}


@tool("distribution.quantile_cut","Assign observations to equal frequency quantile bands with right closed edges",
      dict(values=[1,4,2,3],bins=2),{"codes":[0,1,0,1],"edges":[1,2.5,4]})
def qcut(values:list[float],bins:int):
    require(2<=bins<=len(values),"Choose 2 to sample count bands")
    s=sorted(values)
    def edge(k):
        lo,rem=divmod(k*(len(s)-1),bins)
        return s[lo]+rem/bins*(s[lo+1]-s[lo]) if rem else s[lo]
    edges=[edge(k) for k in range(bins+1)]
    require(len(set(edges))==len(edges),"Duplicate quantiles. Use fewer bands.")
    return {"edges":edges,"codes":[max(0,bisect_left(edges,x)-1) for x in values]}


@tool("ml.log_cosh","Stable log cosh loss for regression with extreme residuals",
      dict(actual=[0,1,0,0],predicted=[1,1,0,0]),{"loss":0.1084452076207568})
def logcosh(actual:list[float],predicted:list[float]):
    _paired(actual,predicted)
    errors=[abs(a-b) for a,b in zip(actual,predicted)]
    return {"loss":mean(d+math.log1p(math.exp(-2*d))-math.log(2) for d in errors)}


@tool("ml.msle","Mean squared logarithmic error for nonnegative regression targets",
      dict(actual=[0,1],predicted=[0,3]),{"msle":0.2402265069591})
def msle(actual:list[float],predicted:list[float]):
    _paired(actual,predicted)
    require(min(actual+predicted)>=0,"Use nonnegative values")
    return {"msle":mean((math.log1p(x)-math.log1p(y))**2 for x,y in zip(actual,predicted))}


@tool("ml.adjusted_r2","Degrees of freedom adjusted R squared for supplied regression predictions",
      dict(actual=[0,1,2,3],predicted=[0,2,2,3],features=1),{"r2":.8,"adjusted_r2":.7})
def r2(actual:list[float],predicted:list[float],features:int):
    _paired(actual,predicted)
    n=len(actual)
    require(0<=features<n-1 and max(actual)>min(actual),"Need varying data and residual degrees of freedom")
    ratio=sum((x-y)**2 for x,y in zip(actual,predicted))/(n*pstdev(actual)**2)
    return {"r2":1-ratio,"adjusted_r2":1-ratio*(n-1)/(n-1-features)}


@tool("publishing.slug","Normalize a title into a URL slug with optional Unicode letters",
      {"title":"  Café – Field Report! "},{"slug":"cafe-field-report"})
def slug(title:str,unicode_letters:bool=False):
    text=unicodedata.normalize("NFKC" if unicode_letters else "NFKD",title).lower()
    out=[]
    for ch in text:
        if not unicode_letters and not ch.isascii():
            continue
        if ch.isalnum() or ch=="_":
            out.append(ch)
        elif (ch=="-" or ch.isspace()) and out and out[-1]!="-":
            out.append("-")
    result="".join(out).strip("_-")
    require(result,"No usable title characters")
    return {"slug":result}


def _positive(*v):
    require(all(x>0 for x in v),"Rates, sizes and costs must be positive")


def _unit(*v):
    require(all(0<=x<=1 for x in v),"Use probabilities between zero and one")


def _matrix(m):
    require(m and m[0] and all(len(row)==len(m[0]) for row in m),"Use a nonempty rectangular matrix")


@tool("stock.eoq","Economic order quantity and annual ordering and holding cost",
      dict(demand=1000,order_cost=10,holding_cost=2),{"quantity":100,"annual_cost":200})
def eoq(demand:float,order_cost:float,holding_cost:float):
    _positive(demand,order_cost,holding_cost)
    q=math.sqrt(2*demand*order_cost/holding_cost)
    return dict(quantity=q,orders_per_year=demand/q,annual_cost=q*holding_cost)


@tool("stock.reorder_point","Safety stock and reorder point with independent daily demand and variable lead time",
      dict(daily_mean=10,daily_sd=2,days=4,service=.5),{"trigger":40})
def reorder(daily_mean:float,daily_sd:float,days:float,service:float,lead_sd:float=0):
    _positive(days,daily_mean)
    require(0<service<1 and min(daily_sd,lead_sd)>=0,"Invalid service probability or deviation")
    buffer=NormalDist().inv_cdf(service)*math.hypot(daily_sd*math.sqrt(days),daily_mean*lead_sd)
    return dict(safety_stock=buffer,trigger=max(0,math.ceil(days*daily_mean+buffer)))


@tool("stock.newsvendor","Single period order quantity from empirical demand and overage and shortage costs",
      dict(demand=[5,12,10,20],waste=1,shortage=3),{"quantity":12})
def newsvendor(demand:list[int],waste:float,shortage:float):
    _positive(waste,shortage)
    require(demand and min(demand)>=0)
    q=shortage/(waste+shortage)
    x=sorted(demand)[max(0,math.ceil(q*len(demand))-1)]
    return dict(quantity=x,critical_ratio=q,mean_loss=mean(max((x-d)*waste,(d-x)*shortage) for d in demand))


@tool("stock.abc","Segment products by cumulative annual consumption value with 80 and 95 percent cutoffs",
      dict(units=[10,5,1],costs=[8,3,5]),{"classes":["A","B","C"]})
def abc(units:list[float],costs:list[float]):
    _paired(units,costs)
    require(min(units+costs)>=0)
    v=[x*y for x,y in zip(units,costs)]
    total=sum(v)
    _positive(total)
    labels=[""]*len(v)
    acc=0
    for i in sorted(range(len(v)),key=v.__getitem__,reverse=True):
        labels[i]="A" if acc<total*.8 else "B" if acc<total*.95 else "C"
        acc+=v[i]
    return dict(classes=labels,annual_values=v,total=total)


@tool("stock.fifo","Allocate oldest purchase lots to a sale and calculate remaining inventory cost",
      dict(lots=[3,4],unit_costs=[5,8],sold=5),{"cost_of_sales":31,"remaining":[0,2]})
def fifo(lots:list[int],unit_costs:list[float],sold:int):
    _paired(lots,unit_costs)
    require(min(lots+unit_costs)>=0 and 0<=sold<=sum(lots),"Insufficient lots or negative quantity")
    left=[]
    cost=0
    for n,c in zip(lots,unit_costs):
        qty=min(n,sold)
        left.append(n-qty)
        sold-=qty
        cost+=c*qty
    return dict(cost_of_sales=cost,remaining=left,book_value=sum(x*y for x,y in zip(left,unit_costs)))


@tool("stock.lost_sales","Replay replenishments and customer orders with lost demand and no backorders",
      dict(initial=4,receipts=[0,3],demand=[6,1]),{"ending":[0,2],"lost":2})
def stock_flow(initial:int,receipts:list[int],demand:list[int]):
    _paired(receipts,demand)
    require(min(receipts+demand+[initial])>=0 and sum(demand)>0)
    lost=0
    levels=[]
    for supply,requested in zip(receipts,demand):
        initial+=supply-requested
        lost+=max(0,-initial)
        initial=max(initial,0)
        levels.append(initial)
    return dict(ending=levels,lost=lost,fill_rate=1-lost/sum(demand))


@tool("stock.production_lot","Economic production run size with finite production speed and simultaneous consumption",
      dict(demand=100,capacity=200,setup=4,holding=1),{"batch":40,"peak":20})
def epq(demand:float,capacity:float,setup:float,holding:float):
    _positive(demand,capacity-demand,setup,holding)
    factor=1-demand/capacity
    batch=math.sqrt(2*demand*setup/(holding*factor))
    return dict(batch=batch,peak=batch*factor,runs=demand/batch)


@tool("factory.kanban","Size a replenishment card pool from throughput, lead time, safety factor and bin size",
      dict(hourly=12,hours=2,extra_fraction=.25,bin_size=8),{"cards":4})
def kanban(hourly:float,hours:float,extra_fraction:float,bin_size:int):
    _positive(hourly,hours,bin_size)
    require(extra_fraction>=0)
    n=math.ceil(hourly*hours*(1+extra_fraction)/bin_size)
    return dict(cards=n,inventory_limit=n*bin_size)


@tool("factory.oee","Calculate overall equipment effectiveness with downtime, rate and rejected units",
      dict(shift=100,down=20,ideal_cycle=1,total=60,good=54),{"oee":.54,"performance":.75})
def oee(shift:float,down:float,ideal_cycle:float,total:int,good:int):
    _positive(shift,ideal_cycle,total)
    require(0<=good<=total and 0<=down<shift and total*ideal_cycle<=shift-down)
    return dict(availability=(shift-down)/shift,performance=total*ideal_cycle/(shift-down),
                quality=good/total,oee=good*ideal_cycle/shift)


@tool("factory.line_balance","Identify line bottleneck, takt time, capacity and required additional parallel workstations",
      dict(cycles=[4,8,2],available=60,demand=10),{"capacity":7,"stations_needed":[1,2,1]})
def balance(cycles:list[float],available:float,demand:int):
    _positive(available,demand,min(cycles))
    takt=available/demand
    return dict(takt=takt,bottleneck_index=cycles.index(max(cycles)),capacity=math.floor(available/max(cycles)),
                stations_needed=[math.ceil(c/takt) for c in cycles])


@tool("factory.rolled_yield","Estimate cumulative first pass yield and expected rejects by stage",
      dict(start=100,yields=[.9,.8]),{"finished":72,"rejects":[10,18]})
def yield_path(start:int,yields:list[float]):
    _positive(start,len(yields))
    _unit(*yields)
    levels=[start*ratio for ratio in accumulate(yields,lambda a,b:a*b,initial=1)]
    return dict(finished=levels[-1],rejects=[a-b for a,b in zip(levels,levels[1:])],rolled=levels[-1]/start)


@tool("factory.bill_of_materials","Explode nested assembly quantities into total raw component demand",
      dict(parts={"kit":{"frame":2,"screw":4},"frame":{"screw":3}},item="kit",quantity=5),
      {"materials":{"screw":50}})
def bom(parts:dict,item:str,quantity:int):
    _positive(quantity)
    require(len(parts)<=80 and item in parts)
    cache={}
    def visit(k,seen):
        require(k not in seen,"Cyclic component reference")
        if k in cache:
            return cache[k]
        if k not in parts:
            return {k:1}
        row=parts[k]
        require(type(row) is dict and row and len(row)<=24)
        total=Counter()
        for child,n in row.items():
            require(type(n) is int and 0<n<=10000)
            for name,v in visit(child,seen|{k}).items():
                total[name]+=n*v
        cache[k]=dict(total)
        return cache[k]
    return {"materials":{k:v*quantity for k,v in visit(item,set()).items()}}


@tool("queue.erlang_b","Probability of blocked calls with finite circuits and no queue",
      dict(traffic=2,lines=2),{"blocked":.4})
def erlang_b(traffic:float,lines:int):
    require(0<=traffic and 1<=lines<=10000)
    b=1.
    for k in range(1,lines+1):
        b=traffic*b/(k+traffic*b)
    return dict(blocked=b,carried=traffic*(1-b))


@tool("queue.erlang_c","Probability and expected duration of waiting for identical exponential servers, Poisson arrivals per hour",
      dict(arrivals=3,rate=6,servers=1),{"wait_probability":.5,"wait_minutes":10})
def erlang_c(arrivals:float,rate:float,servers:int):
    _positive(rate,arrivals,servers*rate-arrivals)
    a=arrivals/rate
    b=erlang_b(a,servers)["blocked"]
    p=b/(1-(1-b)*a/servers)
    return dict(wait_probability=p,wait_minutes=60*p/(servers*rate-arrivals),utilization=a/servers)


@tool("queue.staff_for_target","Smallest M/M/c team serving a target share within a waiting time, hourly arrival and handling rates",
      dict(arrivals=3,rate=6,minutes=0,target=.8),{"agents":2,"service_level":.9})
def staffing(arrivals:float,rate:float,minutes:float,target:float):
    _positive(rate,arrivals)
    require(0<target<1 and minutes>=0 and arrivals<1000*rate)
    for k in range(int(arrivals/rate)+1,1001):
        p=erlang_c(arrivals,rate,k)["wait_probability"]
        level=1-p*math.exp(-(rate*k-arrivals)*minutes/60)
        if level>=target:
            return dict(agents=k,service_level=level)
    require(False,"More than 1000 servers needed")


@tool("queue.general_service","Pollaczek Khinchine mean queue delay with Poisson arrivals and general service duration",
      dict(arrivals=2,mean_hours=.25,sd_hours=0),{"queue_hours":.125})
def mg1(arrivals:float,mean_hours:float,sd_hours:float):
    u=arrivals*mean_hours
    require(0<u<1 and arrivals>0 and sd_hours>=0)
    w=arrivals*(sd_hours**2+mean_hours**2)/(2*(1-u))
    return dict(queue_hours=w,system_hours=w+mean_hours,mean_waiting=arrivals*w)


@tool("queue.finite_buffer","Steady state occupancy and rejection for an M/M/1/K system with capacity including service",
      dict(arrivals=4,rate=4,capacity=3),{"blocked":.25,"mean_in_system":1.5})
def buffer_model(arrivals:float,rate:float,capacity:int):
    _positive(arrivals,rate)
    require(1<=capacity<=511)
    slope=math.log(arrivals)-math.log(rate)
    p=_prob([math.exp(slope*(i-(capacity if slope>0 else 0))) for i in range(capacity+1)])
    return dict(occupancy=p,blocked=p[-1],mean_in_system=sum(i*q for i,q in enumerate(p)))


@tool("queue.dispatch","Simulate arrival times and service durations on first available identical servers",
      dict(arrivals=[0,1,2],durations=[4,2,1],servers=2),{"waits":[0,0,1],"finish":[4,3,4]})
def dispatch(arrivals:list[float],durations:list[float],servers:int):
    _paired(arrivals,durations)
    require(1<=servers<=512 and arrivals==sorted(arrivals) and min(arrivals+durations)>=0)
    pool=[0]*servers
    rows=[]
    for arrival,d in zip(arrivals,durations):
        k=pool.index(min(pool))
        t=max(arrival,pool[k])
        pool[k]=t+d
        rows.append((k,t-arrival,t+d))
    return dict(zip(("server","waits","finish"),map(list,zip(*rows))))


@tool("queue.littles_law","Estimate time through a stable system from work in progress and completed units per hour",
      dict(wip=50,throughput=10),{"hours":5})
def little(wip:float,throughput:float):
    require(wip>=0 and throughput>0)
    return {"hours":wip/throughput}


@tool("decision.perfect_information","Expected value of perfect information and best action given a payoff matrix by scenario",
      dict(payoffs=[[1,5],[4,0]],weights=[.5,.5]),{"evpi":1.5,"action":0})
def evpi(payoffs:list[list[float]],weights:list[float]):
    _matrix(payoffs)
    _paired(payoffs[0],weights)
    p=_prob(weights)
    expected=[sum(x*w for x,w in zip(row,p)) for row in payoffs]
    perfect=sum(max(col)*w for col,w in zip(zip(*payoffs),p))
    return dict(expected=expected,action=expected.index(max(expected)),evpi=perfect-max(expected))


@tool("decision.minimax_regret","Select action minimizing worst missed payoff across uncertain scenarios",
      dict(payoffs=[[10,0],[6,6],[0,10]]),{"action":1,"worst":[10,4,10]})
def regret(payoffs:list[list[float]]):
    _matrix(payoffs)
    best=list(map(max,zip(*payoffs)))
    losses=[max(v-x for v,x in zip(best,row)) for row in payoffs]
    return dict(action=losses.index(min(losses)),worst=losses)


@tool("decision.topsis","Rank alternatives by distance from weighted ideal benefits and costs using TOPSIS",
      dict(matrix=[[1,5],[2,1]],weights=[1,1],costs=[1]),{"order":[1,0],"scores":[0,1]})
def topsis(matrix:list[list[float]],weights:list[float],costs:list[int]):
    _matrix(matrix)
    _paired(matrix[0],weights)
    require(all(0<=i<len(weights) for i in costs))
    cols=[]
    for j,(col,w) in enumerate(zip(zip(*matrix),_prob(weights))):
        scale=((-1 if j in costs else 1)*w)/(math.hypot(*col) or 1)
        cols.append([v*scale for v in col])
    high,low=list(map(max,cols)),list(map(min,cols))
    scores=[]
    for row in zip(*cols):
        d=math.dist(row,low)
        scores.append(d/(d+math.dist(row,high)) if high!=low else .5)
    return dict(scores=scores,order=sorted(range(len(scores)),key=scores.__getitem__,reverse=True))


@tool("decision.ahp","Analytic hierarchy pairwise priorities and consistency ratio with geometric mean weights",
      dict(matrix=[[1,2,.5],[.5,1,.25],[2,4,1]]),{"weights":[2/7,1/7,4/7],"cr":0})
def ahp(matrix:list[list[float]]):
    n=len(matrix)
    _matrix(matrix)
    require(3<=n<=10 and n==len(matrix[0]))
    for i,row in enumerate(matrix):
        require(all(x>0 and math.isclose(x*matrix[j][i],1,rel_tol=.001) for j,x in enumerate(row)),
                "Supply a positive reciprocal comparison matrix")
    w=_prob([math.exp(mean(map(math.log,row))) for row in matrix])
    lam=mean(sum(a*b for a,b in zip(row,w))/wi for row,wi in zip(matrix,w))
    return dict(weights=w,cr=max(0,lam-n)/(n-1)/[.58,.90,1.12,1.24,1.32,1.41,1.45,1.49][n-3])


@tool("decision.runoff","Instant runoff voting on complete preference orders with original order tie breaks",
      dict(ballots=[["A","B","C"],["B","A","C"],["C","B","A"]]),{"winner":"B"})
def runoff(ballots:list[list[str]]):
    _matrix(ballots)
    names=ballots[0]
    require(len(names)<=60 and len(set(names))==len(names) and all(set(x)==set(names) for x in ballots))
    remaining=set(names)
    removed=[]
    while True:
        counts=Counter(next(v for v in row if v in remaining) for row in ballots)
        first=counts.most_common(1)[0]
        if first[1]>len(ballots)/2:
            return dict(winner=first[0],eliminated=removed)
        loser=min(remaining,key=lambda n:(counts[n],-names.index(n)))
        remaining.remove(loser)
        removed.append(loser)


@tool("decision.apportion","Allocate a fixed number of seats by Hamilton largest remainders",
      dict(weights=[5,3,2],seats=7),{"allocation":[4,2,1]})
def seats(weights:list[int],seats:int):
    require(weights and min(weights)>=0 and sum(weights)>0 and seats>0)
    div=sum(weights)
    allocation=[v*seats//div for v in weights]
    for i in sorted(range(len(weights)),key=lambda i:(weights[i]*seats)%div,reverse=True)[:seats-sum(allocation)]:
        allocation[i]+=1
    return {"allocation":allocation}


@tool("decision.shapley","Distribute value using marginal contributions over a coalition bitmask payoff table",
      dict(values=[0,2,4,10]),{"credits":[4,6]})
def shapley(values:list[float]):
    n=len(values).bit_length()-1
    require(n>=1 and len(values)==2**n,"Use one entry per subset, including empty")
    out=[]
    for i in range(n):
        bit=2**i
        out.append(sum((values[j+bit]-x)/(n*math.comb(n-1,j.bit_count()))
                       for j,x in enumerate(values) if not j&bit))
    return {"credits":out}


@tool("project.earned_value","Cost and schedule performance indexes and projected final cost at current efficiency",
      dict(planned=50,earned=40,spent=60,budget=100),{"estimate":150,"spi":.8})
def earned(planned:float,earned:float,spent:float,budget:float):
    _positive(planned,earned,spent,budget)
    require(max(earned,planned)<=budget)
    return dict(cpi=earned/spent,spi=earned/planned,cost_variance=earned-spent,
                schedule_variance=earned-planned,estimate=budget*spent/earned)


@tool("project.pert","Estimate serial project duration, variability and normal approximation deadline chance from three point estimates",
      dict(estimates=[[1,2,3],[3,4,5]],deadline=6),{"days":6,"chance":.5})
def pert(estimates:list[list[float]],deadline:float):
    require(estimates and all(len(r)==3 and 0<=r[0]<=r[1]<=r[2] for r in estimates))
    days=sum((a+4*b+c)/6 for a,b,c in estimates)
    sd=math.hypot(*((c-a)/6 for a,b,c in estimates))
    return dict(days=days,sd=sd,chance=NormalDist(days,sd).cdf(deadline) if sd else int(days<=deadline))


@tool("project.burnup","Forecast iterations until a changing backlog clears given completed and newly added work",
      dict(remaining=35,added=[2,3],done=[10,15]),{"iterations":4,"net":10})
def burn(remaining:float,added:list[float],done:list[float]):
    _paired(added,done)
    require(min(added+done+[remaining])>=0)
    net=mean(done)-mean(added)
    return dict(net=net,iterations=0 if not remaining else math.ceil(remaining/net) if net>0 else None)


@tool("project.raci","Audit a responsibility matrix for missing workers or ambiguous accountability",
      dict(rows=[["R","A"],["A","A"],["R","C"]]),{"issues":[1,2]})
def raci(rows:list[list[str]]):
    _matrix(rows)
    require(all(x in ("R","A","C","I","AR","") for row in rows for x in row))
    a=[i for i,r in enumerate(rows) if sum("A" in x for x in r)!=1]
    b=[i for i,r in enumerate(rows) if not any("R" in x for x in r)]
    return dict(issues=sorted(set(a+b)),accountability=a,responsibility=b)


@tool("quality.process_capability","Potential and centered process capability Cp and Cpk against two specification limits",
      dict(values=[9,10,11],lower=7,upper=13),{"cp":1,"cpk":1})
def process(values:list[float],lower:float,upper:float):
    from statistics import stdev
    require(len(values)>1 and upper>lower)
    s=stdev(values)
    _positive(s)
    x=mean(values)
    return dict(cp=(upper-lower)/(6*s),cpk=min(x-lower,upper-x)/(3*s),sample_sd=s)


@tool("quality.individual_chart","Individuals and moving range control limits estimated from successive measurements",
      dict(values=[1,2,3,2]),{"mean":2,"moving_range":1,"alarms":[]})
def imr(values:list[float]):
    require(len(values)>=2)
    m=mean(values)
    mr=mean(abs(a-b) for a,b in zip(values,values[1:]))
    band=3*mr/1.128
    return dict(mean=m,moving_range=mr,lower=m-band,upper=m+band,
                alarms=[i for i,x in enumerate(values) if abs(x-m)>band])


@tool("quality.fraction_chart","Binomial p chart using pooled fractions and variable sample sizes",
      dict(rejected=[0,0,15],tested=[100,100,100]),{"pooled":.05,"alarms":[2]})
def p_chart(rejected:list[int],tested:list[int]):
    _paired(rejected,tested)
    require(min(tested)>0 and all(0<=r<=n for r,n in zip(rejected,tested)))
    p=sum(rejected)/sum(tested)
    bands=[3*math.sqrt(p*(1-p)/n) for n in tested]
    return dict(pooled=p,limits=[[max(0,p-b),min(1,p+b)] for b in bands],
                alarms=[i for i,(r,n) in enumerate(zip(rejected,tested)) if abs(r/n-p)>bands[i]])


@tool("quality.cusum","One sided cumulative sum detector for persistent upward shifts with resets",
      dict(values=[0,2,2,2],target=0,allowance=1,threshold=3),{"alarms":[3]})
def cusum(values:list[float],target:float,allowance:float,threshold:float):
    require(values and threshold>0 and allowance>=0)
    alarms=[]
    path=[]
    x=0
    for i,y in enumerate(values):
        x=max(0,x+y-target-allowance)
        path.append(x)
        if x>=threshold:
            alarms.append(i)
            x=0
    return dict(alarms=alarms,path=path)


@tool("quality.acceptance_sampling","Choose minimum binomial lot inspection plan meeting both producer and consumer error targets",
      dict(good_rate=.01,bad_rate=.5,producer_risk=.1,consumer_risk=.13),
      {"sample":3,"accept_at_most":0})
def lot(good_rate:float,bad_rate:float,producer_risk:float,consumer_risk:float):
    require(0<=good_rate<bad_rate<=1 and 0<producer_risk<1 and 0<consumer_risk<1)
    def advance(row,p):
        return [a*(1-p)+b*p for a,b in zip(row+[0],[0]+row)]
    a=b=[1.]
    for n in range(1,513):
        a,b=advance(a,good_rate),advance(b,bad_rate)
        for k,(pa,pb) in enumerate(zip(accumulate(a),accumulate(b))):
            if pa>=1-producer_risk:
                if pb<=consumer_risk:
                    return dict(sample=n,accept_at_most=k,producer_risk=1-pa,consumer_risk=pb)
                break
    require(False,"No feasible sample size up to 512")


@tool("quality.failure_priority","Rank process failure modes by severity occurrence and detection difficulty ratings from one to ten",
      dict(ratings=[[3,2,1],[6,4,5]]),{"priority":[1,0],"rpn":[6,120]})
def fmea(ratings:list[list[int]]):
    require(ratings and all(len(r)==3 and min(r)>=1 and max(r)<=10 for r in ratings))
    scores=[math.prod(r) for r in ratings]
    return dict(rpn=scores,priority=sorted(range(len(scores)),key=scores.__getitem__,reverse=True))


@tool("quality.downtime_pareto","Aggregate downtime by cause and isolate the shortest ranked list reaching a cumulative share",
      dict(causes=["Jam","Jam","Heat"],minutes=[5,4,1]),{"drivers":["Jam"]})
def downtime(causes:list[str],minutes:list[float],share:float=.8):
    _paired(causes,minutes)
    require(0<share<=1 and min(minutes)>=0 and sum(minutes)>0)
    c=Counter()
    for x,t in zip(causes,minutes):
        c[x]+=t
    rank=c.most_common()
    k=bisect_left(list(accumulate(x[1] for x in rank)),sum(minutes)*share)
    return dict(drivers=[r[0] for r in rank[:k+1]],totals=dict(rank))


@tool("quality.gauge_rr","Crossed balanced gauge repeatability and reproducibility variance estimates by two way ANOVA",
      dict(readings=[[[1,1],[1,1]],[[2,2],[2,2]]]),{"part_variance":.5,"gauge_variance":0})
def gauge(readings:list[list[list[float]]]):
    _matrix(readings)
    n,m,r=len(readings),len(readings[0]),len(readings[0][0])
    require(min(n,m,r)>1 and all(len(c)==r for row in readings for c in row))
    cells=[[mean(c) for c in row] for row in readings]
    a,b=list(map(mean,cells)),list(map(mean,zip(*cells)))
    grand=mean(a)
    mse=sum((x-cells[i][j])**2 for i,row in enumerate(readings) for j,c in enumerate(row) for x in c)/(n*m*(r-1))
    interaction=r*sum((cells[i][j]-a[i]-b[j]+grand)**2 for i in range(n) for j in range(m))/((n-1)*(m-1))
    def component(v,k):
        return max(0,sum((x-grand)**2 for x in v)/(len(v)-1)-interaction/(k*r))
    op=component(b,n)
    return dict(part_variance=component(a,m),operator_variance=op,repeatability_variance=mse,
                gauge_variance=op+mse+max(0,(interaction-mse)/r))


@tool("reliability.k_of_n","System reliability with independent unequal component survival probabilities and quorum requirement",
      dict(survival=[.5,.8,.6],needed=2),{"reliability":.7})
def quorum(survival:list[float],needed:int):
    _unit(*survival)
    require(1<=needed<=len(survival))
    p=[1]+[0]*needed
    for x in survival:
        p[-1]+=p[-2]*x
        for i in reversed(range(1,needed)):
            p[i]=p[i]*(1-x)+p[i-1]*x
        p[0]*=1-x
    return dict(reliability=p[-1],shortfall=p[:-1])


@tool("reliability.exponential_test","One sided lower mean time between failures bound after a zero failure test",
      dict(hours=1000,confidence=.9),{"mtbf_lower":434.294481903})
def zero_failures(hours:float,confidence:float):
    require(hours>0 and 0<confidence<1)
    return {"mtbf_lower":-hours/math.log1p(-confidence)}


@tool("reliability.repairable","Steady state availability and expected yearly downtime for alternating failure and repair",
      dict(mean_up=99,mean_repair=1),{"availability":.99,"down_hours":87.6})
def uptime(mean_up:float,mean_repair:float):
    _positive(mean_up,mean_repair)
    return dict(availability=mean_up/(mean_up+mean_repair),down_hours=8760*mean_repair/(mean_up+mean_repair))


@tool("reliability.budget","Remaining error budget and fraction consumed for a request success objective",
      dict(requests=10000,failures=9,target=.999),{"allowed":10,"remaining":1})
def budget(requests:int,failures:int,target:float):
    from decimal import Decimal
    require(0<=failures<=requests and requests>0 and 0<target<=1)
    allowed=int((1-Decimal(str(target)))*requests)
    return dict(allowed=allowed,remaining=allowed-failures,consumed=failures/allowed if allowed else None)


@tool("reliability.incident_timeline","Merge overlapping outages, compute union downtime and longest uninterrupted run in a window",
      dict(spans=[[2,5],[4,6]],duration=10),{"downtime":4,"longest_up":4})
def incidents(spans:list[list[float]],duration:float):
    _positive(duration)
    end=total=longest=0
    for a,b in sorted(spans):
        require(0<=a<b<=duration)
        total+=max(0,b-max(end,a))
        longest=max(longest,a-end)
        end=max(end,b)
    return dict(downtime=total,longest_up=max(longest,duration-end),availability=1-total/duration)


@tool("reliability.warranty","Estimate reserve by shipment cohort using remaining conditional lifetime risk from cumulative failure data",
      dict(in_service=[90,70],ages=[1,2],cdf=[0,.1,.3,.4],cost=10),{"reserve":300})
def warranty(in_service:list[int],ages:list[int],cdf:list[float],cost:float):
    _paired(in_service,ages)
    _unit(*cdf)
    require(min(in_service+ages+[cost])>=0 and max(ages)<len(cdf)-1 and sorted(cdf)==cdf and cdf[max(ages)]<1)
    claims=[n*(cdf[a+1]-cdf[a])/(1-cdf[a]) for n,a in zip(in_service,ages)]
    return dict(by_cohort=claims,reserve=cost*sum(claims))
