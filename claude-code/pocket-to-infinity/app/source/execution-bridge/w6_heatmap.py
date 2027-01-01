"""Generate editable SVG with exact integer cells and fixed 0–100 scale."""
import html,re
def heatmap(a):
 if type(a)is not dict or set(a)!={"title","rows","columns","values"}:raise ValueError("fields")
 def label(s):
  if type(s)is not str or not re.fullmatch(r"[A-Za-z0-9 .,&()/-]{1,20}",s):raise ValueError("label")
  return html.escape(s,quote=False)
 title=label(a["title"]);rows=a["rows"];cols=a["columns"];v=a["values"]
 if type(rows)is not list or type(cols)is not list or not 1<=len(rows)<=12 or not 1<=len(cols)<=10:raise ValueError("dimensions")
 rr=[label(x) for x in rows];cc=[label(x) for x in cols]
 if len(set(rr))!=len(rr) or len(set(cc))!=len(cc):raise ValueError("duplicate labels")
 if type(v)is not list or len(v)!=len(rr) or any(type(r)is not list or len(r)!=len(cc) or any(type(x)is not int or not 0<=x<=100 for x in r) for r in v):raise ValueError("cell values")
 w=210+136*len(cc);h=105+44*len(rr)
 s=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img"><title>{title}</title><desc>Each cell shows its exact value on a fixed zero to one hundred scale.</desc><rect width="{w}" height="{h}" fill="#ffffff"/>',f'<text x="18" y="29" font-size="19" fill="#142333">{title}</text>']
 for j,c in enumerate(cc):
  x=180+136*j+66;s.append(f'<text x="{x}" y="59" font-size="10" text-anchor="middle" fill="#142333">{c}</text>')
 palette=["#edf8fb","#b3deeb","#6cb8d4","#226c92","#08589e"]
 for i,r in enumerate(rr):
  y=70+44*i;s.append(f'<text x="18" y="{y+25}" font-size="12" fill="#142333">{r}</text>')
  for j,n in enumerate(v[i]):
   x=180+136*j;band=min(n//20,4);fg="#ffffff" if band>=3 else "#142333"
   s.append(f'<rect x="{x}" y="{y}" width="132" height="40" rx="4" fill="{palette[band]}"><title>{r}, {cc[j]}: {n}</title></rect><text x="{x+66}" y="{y+25}" fill="{fg}" font-size="13" text-anchor="middle">{n}</text>')
 s.append(f'<text x="18" y="{h-13}" font-size="11" fill="#334155">Scale 0–100 · labels preserve exact values</text></svg>')
 return {"svg":"".join(s),"width":w,"height":h,"cells":len(rr)*len(cc),"scale":[0,100]}
