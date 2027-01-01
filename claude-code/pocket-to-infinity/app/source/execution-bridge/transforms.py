"""Composable local data transforms and numerical operations; no file or network access."""
import math,statistics,csv,io,base64,re
from collections import Counter,deque
from pocket_executor import Route,Refused,fields,canonical,strval,limit
from analytics import numbers,arr
DESCRIPTIONS={
"math.cumulative":"Cumulative sums","math.moving_average":"Simple moving averages","math.ema":"Exponential moving average","math.normalize":"Min/max normalization","math.zscore":"Population standard scores","math.covariance":"Population covariance","math.dot":"Vector dot product","math.matrix_multiply":"Matrix multiplication","math.drawdown":"Peak-relative drawdown for positive series","math.lag":"Lagged series","math.difference":"Lagged difference","math.rolling_minmax":"Moving window min/max","math.weighted_mean":"Weighted average","math.rank":"Average-tie ascending ranks","data.select":"Project selected columns","data.filter":"Exact-value row filter","data.sort":"Stable numeric or text sort","data.aggregate":"Group numeric sum, count, mean","data.csv_parse":"Parse bounded CSV with header","data.csv_render":"Render bounded CSV","data.pivot":"Pivot unique row/column cells","data.unpivot":"Unpivot selected columns","text.find":"Find non-overlapping text matches","text.replace":"Bounded literal substitution","text.ngrams":"Count character n-grams","graph.toposort":"Stable topological sort"}
# Adapted from the user-supplied Offline Studio v25 docs.mjs CSV matrix
# implementations; no vendor dependency, file writes or browser access.
DESCRIPTIONS.update({
 "doc.csv_parse":"Parse headerless or ragged CSV into an ordered text-cell matrix with per-row widths",
 "doc.csv_write":"Serialize a text-cell matrix into a UTF-8 CSV file artifact; no automatic file write",
})
DOC_SCHEMAS={
 "doc.csv_parse":{"type":"object","properties":{"csv":{"type":"string","maxLength":1000000}},"required":["csv"],"additionalProperties":False},
 "doc.csv_write":{"type":"object","properties":{"rows":{"type":"array","minItems":1,"maxItems":10000,"items":{"type":"array","minItems":1,"maxItems":256,"items":{"type":"string","maxLength":16000}}}},"required":["rows"],"additionalProperties":False},
}
def doc_csv_parse(text):
    if not isinstance(text,str) or len(text)>1_000_000:raise Refused("CSV input exceeds text limit")
    if text.startswith("\ufeff"):text=text[1:]
    if not text:return []
    table=[];row=[];cell=[];quoted=False;closed=False;touched=False;i=0
    def add():
        if len(cell)>16000 or len(row)>=256:raise Refused("CSV cell or column bound")
        row.append("".join(cell));cell.clear()
    def finish():
        nonlocal row,closed,touched
        add()
        if len(table)>=10000:raise Refused("CSV row bound")
        table.append(row);row=[];closed=False;touched=False
    while i<len(text):
        ch=text[i];i+=1
        if quoted:
            if ch=='"':
                if i<len(text) and text[i]=='"':cell.append('"');i+=1
                else:quoted=False;closed=True
            else:cell.append(ch)
        else:
            if closed and ch not in ",\r\n":raise Refused("Unexpected character after quoted CSV cell")
            if ch=='"':
                if cell or closed:raise Refused("Unexpected CSV quote")
                quoted=True;touched=True
            elif ch==",":add();closed=False;touched=True
            elif ch in "\r\n":
                finish()
                if ch=="\r" and i<len(text) and text[i]=="\n":i+=1
            else:cell.append(ch);touched=True
        if len(cell)>16000:raise Refused("CSV cell bound")
    if quoted:raise Refused("CSV ends inside quoted cell")
    if touched or row or cell or closed:finish()
    return table
# Match the original v25 JS whitespace treatment for quote preservation,
# and quote a sole empty field so common CSV readers preserve the row.
DOC_CSV_EDGE_WS=re.compile(r"^[\u0009-\u000d\u0020\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000\ufeff]|[\u0009-\u000d\u0020\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000\ufeff]$")
def doc_csv_write(matrix):
    if not isinstance(matrix,list) or not 1<=len(matrix)<=10000:raise Refused("CSV row bound")
    out=[]
    for row in matrix:
        if not isinstance(row,list) or not 1<=len(row)<=256:raise Refused("CSV column bound")
        cells=[]
        for value in row:
            if not isinstance(value,str) or len(value)>16000:raise Refused("CSV cells must be bounded strings")
            quoted=any(ch in value for ch in ',"\r\n') or DOC_CSV_EDGE_WS.search(value) or len(row)==1 and value==""
            cells.append('"'+value.replace('"','""')+'"' if quoted else value)
        out.append(",".join(cells))
    raw=("\r\n".join(out)+"\r\n").encode("utf-8")
    if len(raw)>65536:raise Refused("CSV artifact exceeds byte bound")
    return {"rowCount":len(matrix),"file":{"name":"table.csv","mime":"text/csv;charset=utf-8","base64":base64.b64encode(raw).decode("ascii")}}
def valnum(x):
    if type(x) not in (int,float) or not math.isfinite(x) or abs(x)>1e100:raise Refused("invalid number")
    return x
def rows(v,keys):
    v=arr(v)
    if any(not isinstance(x,dict) or set(keys)-set(x) for x in v):raise Refused("missing row field")
    return v
def keys(v):
    v=arr(v,100)
    if not v or any(not isinstance(x,str) or not x.strip() or len(x)>100 for x in v) or len(set(v))!=len(v):raise Refused("invalid column list")
    return v
def string(v,n=16000):
    if not isinstance(v,str) or len(v)>n:raise Refused("invalid text")
    return v
def scalar(v):
    if v is None:return ""
    if type(v) is bool:return "true" if v else "false"
    if isinstance(v,str):return v
    if type(v) in (int,float):valnum(v);return str(v)
    raise Refused("CSV cells must be scalar")
def compute(r,a):
    if r in ("math.cumulative","math.normalize","math.zscore","math.drawdown","math.rank"):
        v=numbers(fields(a,("values",))["values"])
        if r=="math.cumulative":
            s=0;out=[]
            for x in v:s+=x;out.append(s)
            return {"values":out}
        if r=="math.normalize":
            lo,hi=min(v),max(v)
            if lo==hi:raise Refused("constant sample")
            return {"values":[(x-lo)/(hi-lo) for x in v]}
        if r=="math.zscore":
            mean=statistics.fmean(v);sd=statistics.pstdev(v)
            if not sd:raise Refused("constant sample")
            return {"values":[(x-mean)/sd for x in v]}
        if r=="math.drawdown":
            if any(x<=0 for x in v):raise Refused("positive series required")
            peak=v[0];out=[]
            for x in v:peak=max(peak,x);out.append((x-peak)/peak)
            return {"values":out,"maximum_drawdown":-min(out)}
        ix={};sv=sorted(v);i=0
        while i<len(sv):
            j=i+1
            while j<len(sv) and sv[j]==sv[i]:j+=1
            ix[sv[i]]=(i+1+j)/2;i=j
        return {"ranks":[ix[x] for x in v]}
    if r in ("math.moving_average","math.rolling_minmax","math.lag","math.difference","math.ema"):
        k="window" if r in ("math.moving_average","math.rolling_minmax") else "alpha" if r=="math.ema" else "period"
        a=fields(a,("values",k));v=numbers(a["values"])
        if r=="math.ema":
            alpha=valnum(a[k])
            if not 0<alpha<=1:raise Refused("invalid alpha")
            out=[v[0]]
            for x in v[1:]:out.append(alpha*x+(1-alpha)*out[-1])
            return {"values":out}
        n=limit(a[k],len(v) if k=="window" else len(v)-1)
        if r=="math.lag":return {"values":[None]*n+v[:-n]}
        if r=="math.difference":return {"values":[v[i]-v[i-n] for i in range(n,len(v))]}
        chunks=[v[i:i+n] for i in range(len(v)-n+1)]
        if r=="math.moving_average":return {"values":[statistics.fmean(c) for c in chunks]}
        return {"minimum":[min(c) for c in chunks],"maximum":[max(c) for c in chunks]}
    if r in ("math.covariance","math.dot","math.weighted_mean"):
        k=("values","weights") if r=="math.weighted_mean" else ("x","y")
        a=fields(a,k);x=numbers(a[k[0]]);y=numbers(a[k[1]])
        if len(x)!=len(y):raise Refused("paired samples required")
        if r=="math.dot":return {"value":sum(v*w for v,w in zip(x,y))}
        if r=="math.weighted_mean":
            if any(w<0 for w in y) or not sum(y):raise Refused("positive total weights required")
            return {"mean":sum(v*w for v,w in zip(x,y))/sum(y)}
        mx,my=statistics.fmean(x),statistics.fmean(y)
        return {"covariance":sum((v-mx)*(w-my) for v,w in zip(x,y))/len(x)}
    if r=="math.matrix_multiply":
        a=fields(a,("left","right"))
        def matrix(m):
            m=arr(m,32)
            if not m:raise Refused("empty matrix")
            m=[numbers(x) for x in m]
            if len(m[0])>32 or any(len(x)!=len(m[0]) for x in m):raise Refused("invalid matrix shape")
            return m
        x,y=matrix(a["left"]),matrix(a["right"])
        if len(x[0])!=len(y):raise Refused("matrix dimension mismatch")
        return {"matrix":[[sum(v*w for v,w in zip(row,col)) for col in zip(*y)] for row in x]}
    if r in ("data.select","data.filter","data.sort"):
        if r=="data.select":
            a=fields(a,("rows","keys"));k=keys(a["keys"]);return {"rows":[{x:v[x] for x in k} for v in rows(a["rows"],k)]}
        a=fields(a,("rows","key","equals") if r=="data.filter" else ("rows","key","descending"));k=strval(a["key"],100);v=rows(a["rows"],[k])
        if r=="data.filter":return {"rows":[x for x in v if canonical(x[k])==canonical(a["equals"])]}
        if type(a["descending"]) is not bool or (v and not (all(type(x[k]) in (int,float) for x in v) or all(isinstance(x[k],str) for x in v))):raise Refused("incompatible sortable values")
        return {"rows":sorted(v,key=lambda x:x[k],reverse=a["descending"])}
    if r=="data.aggregate":
        a=fields(a,("rows","group","value"));g=strval(a["group"],100);k=strval(a["value"],100);out={}
        for x in rows(a["rows"],[g,k]):
            t=canonical(x[g]);v=valnum(x[k]);b=out.setdefault(t,{"key":x[g],"count":0,"sum":0});b["count"]+=1;b["sum"]+=v
        return {"groups":[{**out[t],"mean":out[t]["sum"]/out[t]["count"]} for t in sorted(out)]}
    if r=="doc.csv_parse":
        a=fields(a,("csv",));table=doc_csv_parse(a["csv"])
        return {"rows":table,"rowCount":len(table),"columnCounts":[len(row) for row in table]}
    if r=="doc.csv_write":
        a=fields(a,("rows",));return doc_csv_write(a["rows"])
    if r=="data.csv_parse":
        a=fields(a,("text",));s=string(a["text"])
        try:data=list(csv.reader(io.StringIO(s,newline=""),strict=True))
        except csv.Error:raise Refused("malformed CSV") from None
        if not data or len(data)>1001:raise Refused("invalid CSV row count")
        col=keys(data[0])
        if any(len(x)!=len(col) for x in data[1:]):raise Refused("CSV row width mismatch")
        return {"columns":col,"rows":[dict(zip(col,x)) for x in data[1:]]}
    if r=="data.csv_render":
        a=fields(a,("rows","columns"));col=keys(a["columns"]);buf=io.StringIO(newline="");w=csv.writer(buf,lineterminator="\n")
        w.writerow(col)
        for row in rows(a["rows"],col):w.writerow([scalar(row[k]) for k in col])
        return {"text":buf.getvalue()}
    if r=="data.pivot":
        a=fields(a,("rows","row","column","value"));rk,ck,vk=[strval(a[k],100) for k in ("row","column","value")];out={}
        for x in rows(a["rows"],[rk,ck,vk]):
            c=strval(x[ck],100);t=canonical(x[rk]);item=out.setdefault(t,{"key":x[rk],"values":{}})
            if c in item["values"]:raise Refused("duplicate pivot cell")
            item["values"][c]=x[vk]
        return {"rows":[out[t] for t in sorted(out)]}
    if r=="data.unpivot":
        a=fields(a,("rows","id_key","columns"));k=strval(a["id_key"],100);cols=keys(a["columns"]);v=rows(a["rows"],[k,*cols])
        if len(v)*len(cols)>1000:raise Refused("unpivot output limit")
        return {"rows":[{"key":row[k],"column":c,"value":row[c]} for row in v for c in cols]}
    if r=="text.find":
        a=fields(a,("text","query"));s=string(a["text"]);q=strval(a["query"],512);positions=[];i=0
        while (i:=s.find(q,i))>=0:
            positions.append(i);i+=len(q)
            if len(positions)>1000:raise Refused("match count bound")
        return {"positions":positions}
    if r=="text.replace":
        a=fields(a,("text","old","new","limit"));s=string(a["text"]);old=strval(a["old"],512);new=string(a["new"],512);n=limit(a["limit"],1000)
        out=s.replace(old,new,n)
        if len(out)>16000:raise Refused("replacement output limit")
        return {"text":out,"replaced":min(n,s.count(old))}
    if r=="text.ngrams":
        a=fields(a,("text","n"));s=string(a["text"],4000);n=limit(a["n"],16);g=Counter(s[i:i+n] for i in range(len(s)-n+1))
        if len(g)>1000:raise Refused("n-gram count bound")
        return {"grams":[{"gram":k,"count":g[k]} for k in sorted(g)]}
    if r=="graph.toposort":
        a=fields(a,("nodes","edges"));nodes=keys(a["nodes"]);edges=arr(a["edges"]);d={k:set() for k in nodes}
        for e in edges:
            if not isinstance(e,list) or len(e)!=2 or any(x not in d for x in e) or e[0] in d[e[1]]:raise Refused("invalid/duplicate edge")
            d[e[1]].add(e[0])
        remaining=set(nodes);order=[]
        while remaining:
            ready=[x for x in nodes if x in remaining and not d[x]&remaining]
            if not ready:raise Refused("cyclic graph")
            order+=ready;remaining.difference_update(ready)
        return {"order":order}
    raise Refused("unknown transform")
def routes():
    def validate(a,r):
        result=compute(r,a)
        try:
            if len(canonical(result))>1_000_000:raise Refused("result exceeds bound")
        except (ValueError,OverflowError):raise Refused("nonfinite output") from None
        return a
    return {r:Route(d,"local Python standard library","local_compute",lambda a,http,r=r:compute(r,a),lambda a,r=r:validate(a,r),**({"input_schema":DOC_SCHEMAS[r]} if r in DOC_SCHEMAS else {})) for r,d in DESCRIPTIONS.items()}
