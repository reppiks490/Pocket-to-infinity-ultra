"""Bounded, dependency-free analysis engine; supplied values only."""
import math,re,statistics
from collections import Counter
from pocket_executor import Route,Refused,fields,canonical,strval,limit,nums
def arr(v,maxlen=1000):
    if not isinstance(v,list) or len(v)>maxlen:raise Refused("invalid array")
    return v
def numbers(v):return nums({"values":v})["values"]
def pointer(value,path):
    if not isinstance(path,str) or len(path)>512 or (path and not path.startswith("/")):raise Refused("invalid JSON pointer")
    if not path:return value
    for key in path[1:].split("/"):
        if re.search(r"~(?![01])",key):raise Refused("invalid pointer escape")
        key=key.replace("~1","/").replace("~0","~")
        if isinstance(value,dict) and key in value:value=value[key]
        elif isinstance(value,list) and re.fullmatch(r"0|[1-9][0-9]*",key) and len(key)<8 and int(key)<len(value):value=value[int(key)]
        else:raise Refused("missing pointer target")
    return value
def escape(k):return str(k).replace("~","~0").replace("/","~1")
def compute(route,a):
    if route=="math.quantile":
        a=fields(a,("values","q"));v=sorted(numbers(a["values"]));q=a["q"]
        if type(q) not in (int,float) or not 0<=q<=1:raise Refused("invalid quantile")
        i=(len(v)-1)*q;lo=math.floor(i);hi=math.ceil(i)
        return {"quantile":v[lo]*(hi-i)+v[hi]*(i-lo) if hi!=lo else v[lo]}
    if route in ("math.correlation","math.linear_fit"):
        a=fields(a,("x","y"));x=numbers(a["x"]);y=numbers(a["y"])
        if len(x)!=len(y) or len(x)<2:raise Refused("paired samples required")
        mx=statistics.fmean(x);my=statistics.fmean(y)
        xx=sum((v-mx)**2 for v in x);yy=sum((v-my)**2 for v in y);xy=sum((v-mx)*(w-my) for v,w in zip(x,y))
        if not xx or (route=="math.correlation" and not yy):raise Refused("zero sample variance")
        if route=="math.correlation":return {"correlation":max(-1,min(1,xy/math.sqrt(xx)/math.sqrt(yy)))}
        return {"slope":xy/xx,"intercept":my-xy/xx*mx,"r_squared":max(0,min(1,(xy/math.sqrt(xx)/math.sqrt(yy))**2)) if yy else 1}
    if route=="math.returns":
        a=fields(a,("values","kind"));v=numbers(a["values"]);k=a["kind"]
        if len(v)<2 or k not in ("simple","log") or any(x<=0 for x in v):raise Refused("positive price series and return type required")
        r=[(y-x)/x if k=="simple" else math.log(y)-math.log(x) for x,y in zip(v,v[1:])]
        if not all(math.isfinite(x) for x in r):raise Refused("return overflow")
        return {"returns":r}
    if route=="math.histogram":
        from bisect import bisect_right
        a=fields(a,("values","edges"));v=numbers(a["values"]);e=numbers(a["edges"])
        if not 2<=len(e)<=101 or any(x>=y for x,y in zip(e,e[1:])):raise Refused("ordered unique edges required")
        counts=[0]*(len(e)-1);under=over=0
        for x in v:
            if x<e[0]:under+=1
            elif x>e[-1]:over+=1
            else:counts[min(bisect_right(e,x)-1,len(counts)-1)]+=1
        return {"counts":counts,"underflow":under,"overflow":over}
    if route=="data.json_pointer":
        a=fields(a,("value","pointer"));return {"value":pointer(a["value"],a["pointer"])}
    if route=="data.json_diff":
        a=fields(a,("left","right"));out={"added":[],"removed":[],"changed":[]}
        def walk(l,r,p,depth):
            if depth>24:raise Refused("diff nesting bound")
            if isinstance(l,dict) and isinstance(r,dict):
                for k in sorted(l.keys()-r.keys()):out["removed"].append(p+"/"+escape(k))
                for k in sorted(r.keys()-l.keys()):out["added"].append(p+"/"+escape(k))
                for k in sorted(l.keys()&r.keys()):walk(l[k],r[k],p+"/"+escape(k),depth+1)
            elif canonical(l)!=canonical(r):out["changed"].append(p)
        walk(a["left"],a["right"],"",0)
        return {k:sorted(v) for k,v in out.items()}
    if route=="data.deduplicate":
        a=fields(a,("items",));v=arr(a["items"]);seen=set();out=[]
        for x in v:
            key=canonical(x)
            if key not in seen:seen.add(key);out.append(x)
        return {"items":out,"removed":len(v)-len(out)}
    if route in ("data.group_count","data.join"):
        def rows(v,k):
            v=arr(v)
            if any(not isinstance(x,dict) or k not in x for x in v):raise Refused("row missing join/group key")
            return v
        if route=="data.group_count":
            a=fields(a,("rows","key"));k=strval(a["key"]);v=rows(a["rows"],k);g={}
            for x in v:
                key=canonical(x[k]);g.setdefault(key,{"value":x[k],"count":0});g[key]["count"]+=1
            return {"groups":[g[x] for x in sorted(g)]}
        a=fields(a,("left","right","key","kind"));k=strval(a["key"]);l=rows(a["left"],k);r=rows(a["right"],k)
        if a["kind"] not in ("left","inner"):raise Refused("invalid join type")
        lookup={};out=[]
        for x in r:lookup.setdefault(canonical(x[k]),[]).append(x)
        for x in l:
            matches=lookup.get(canonical(x[k]),[None] if a["kind"]=="left" else [])
            if len(out)+len(matches)>1000:raise Refused("join output exceeds bound")
            out.extend({"left":x,"right":y} for y in matches)
        if len(canonical(out))>1_000_000:raise Refused("join output too large")
        return {"rows":out}
    if route in ("text.metrics","text.lines"):
        a=fields(a,("text",) if route=="text.metrics" else ("text","start","limit"));s=a["text"]
        if not isinstance(s,str) or len(s)>16000:raise Refused("invalid text")
        # Normalized newline semantics, Unicode code points and whitespace words.
        lines=s.replace("\r\n","\n").replace("\r","\n").split("\n")
        if route=="text.metrics":return {"bytes":len(s.encode()),"characters":len(s),"words":len(s.split()),"lines":len(lines)}
        start=limit(a["start"],16001);count=limit(a["limit"],100)
        return {"lines":lines[start-1:start-1+count],"total":len(lines)}
    raise Refused("unknown analytics route")
DESCRIPTIONS={
"math.quantile":"Interpolated sample quantile","math.correlation":"Pearson correlation","math.linear_fit":"Ordinary least squares fit","math.returns":"Simple or log returns for supplied positive series","math.histogram":"Count values in explicit bins","data.json_pointer":"Read a supplied JSON pointer","data.json_diff":"Compare JSON object paths","data.deduplicate":"Stable JSON deduplication","data.group_count":"Count rows by a field","data.join":"Bounded inner or left equality join","text.metrics":"Unicode text metrics","text.lines":"Read a bounded page of text lines"}
def routes():
    def validate(a,r):
        result=compute(r,a)
        try:canonical(result)
        except (ValueError,OverflowError):raise Refused("nonfinite output") from None
        return a
    return {r:Route(d,"local Python standard library","local_compute",lambda a,http,r=r:compute(r,a),lambda a,r=r:validate(a,r)) for r,d in DESCRIPTIONS.items()}
