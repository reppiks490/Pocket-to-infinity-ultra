"""Original bounded pure-document computations. No external reads or actions."""
import re
def fields(a,keys):
 if type(a)is not dict or set(a)!=set(keys):raise ValueError("fields")
def text(v):
 if type(v)is not str or len(v)>8000 or any(0xD800<=ord(c)<=0xDFFF for c in v):raise ValueError("text")
 return v
def lines(v):return text(v).replace("\r\n","\n").replace("\r","\n").split("\n")
def line_diff(a):
 fields(a,("before","after"));x,y=lines(a["before"]),lines(a["after"])
 if len(x)>300 or len(y)>300:raise ValueError("line limit")
 n,m=len(x),len(y);dp=[[0]*(m+1) for _ in range(n+1)]
 for i in range(n-1,-1,-1):
  for j in range(m-1,-1,-1):dp[i][j]=dp[i+1][j+1]+1 if x[i]==y[j] else max(dp[i+1][j],dp[i][j+1])
 result=[];i=j=0
 while i<n or j<m:
  if i<n and j<m and x[i]==y[j]:result.append({"op":"equal","before_line":i+1,"after_line":j+1,"text":x[i]});i+=1;j+=1
  elif i<n and (j==m or dp[i+1][j]>=dp[i][j+1]):result.append({"op":"remove","before_line":i+1,"text":x[i]});i+=1
  else:result.append({"op":"add","after_line":j+1,"text":y[j]});j+=1
 return {"lines":result,"added":sum(r["op"]=="add" for r in result),"removed":sum(r["op"]=="remove" for r in result),"scope":"EXACT_LINES_TIES_REMOVE_FIRST"}
def word_frequency(a):
 fields(a,("text","limit"));v=text(a["text"]);lim=a["limit"]
 if type(lim)is not int or not 1<=lim<=100:raise ValueError("limit")
 words=re.findall(r"[A-Za-z0-9]+(?:'[A-Za-z0-9]+)*",v);counts={}
 for w in words:counts[w.lower()]=counts.get(w.lower(),0)+1
 return {"total":len(words),"distinct":len(counts),"top":[{"word":w,"count":c} for w,c in sorted(counts.items(),key=lambda t:(-t[1],t[0]))[:lim]],"scope":"ASCII_WORD_TOKENS"}
def checklist(a):
 fields(a,("text",));xs=lines(a["text"]);out=[];fence=None
 if len(xs)>500:raise ValueError("line limit")
 for i,line in enumerate(xs,1):
  fm=re.match(r"^ {0,3}(`{3,}|~{3,})([\s\S]*)$",line)
  if fm:
   mark,rest=fm.groups()
   if fence is None:
    if mark[0]=="`" and "`" in rest:continue
    fence=(mark[0],len(mark))
   elif mark[0]==fence[0] and len(mark)>=fence[1] and not rest.strip(" \t"):fence=None
   continue
  if fence:continue
  m=re.match(r"^ {0,3}(?:[-+*]|[0-9]{1,9}[.)]) +\[([ xX])\] +([^ \t][\s\S]*)$",line)
  if m:out.append({"line":i,"checked":m.group(1).lower()=="x","label":m.group(2).strip(" \t")})
 done=sum(x["checked"] for x in out)
 return {"items":out,"completed":done,"open":len(out)-done,"total":len(out),"scope":"TOP_LEVEL_MARKDOWN_CHECKBOXES_OUTSIDE_FENCES"}
OPS={"text.line_diff":line_diff,"text.word_frequency":word_frequency,"doc.markdown_checklist":checklist}
