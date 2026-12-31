"""Create an editable, original paired comparison chart from literal integers."""
import hashlib
import re
from xml.sax.saxutils import escape
def label(x,n):
    if type(x) is not str or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 ._&()/+-]{0,"+str(n-1)+"}",x):
        raise ValueError("bounded plain label required")
    return x
def render(a):
    if type(a) is not dict or set(a)!={"title","before_label","after_label","rows"}:raise ValueError("invalid chart")
    title=label(a["title"],60);before=label(a["before_label"],16);after=label(a["after_label"],16)
    if before==after:raise ValueError("distinct series labels required")
    r=a["rows"]
    if type(r) is not list or not 1<=len(r)<=20:raise ValueError("rows out of bounds")
    seen=set();rows=[]
    for row in r:
        if type(row) is not dict or set(row)!={"label","before","after"}:raise ValueError("invalid row")
        name=label(row["label"],20);u,v=row["before"],row["after"]
        if name in seen or any(type(x) is not int or abs(x)>10**6 for x in (u,v)):raise ValueError("invalid distinct row or bounded integer")
        seen.add(name);rows.append({"label":name,"before":u,"after":v,"difference":v-u})
    lo=min(x[k] for x in rows for k in ("before","after"));hi=max(x[k] for x in rows for k in ("before","after"))
    if hi==lo:lo-=1;hi+=1
    def pos(v):return 220+(2*(v-lo)*400+(hi-lo))//(2*(hi-lo))
    h=138+44*len(rows);W=1000
    parts=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" role="img" aria-labelledby="t d">',f'<title id="t">{escape(title)}</title>',f'<desc id="d">{escape(before)} circle; {escape(after)} square. Numerical values and signed differences follow for each row.</desc>',f'<rect width="{W}" height="{h}" fill="#ffffff"/>','<g font-family="monospace" font-size="13" fill="#111827">',f'<text x="20" y="30" font-size="20">{escape(title)}</text>',f'<circle cx="25" cy="58" r="5" fill="#174A7E"/><text x="38" y="62">{escape(before)}</text>',f'<rect x="225" y="53" width="10" height="10" fill="#9F311B"/><text x="243" y="62">{escape(after)}</text>',f'<text x="220" y="88">{lo}</text><text x="620" y="88" text-anchor="end">{hi}</text>','<text x="655" y="88">Before / after / difference</text>']
    for i,row in enumerate(rows):
        y=112+i*44;u,v=row["before"],row["after"];x1,x2=pos(u),pos(v)
        parts += [f'<g data-row="{i}"><title>{escape(row["label"])}: {u} to {v}; difference {v-u:+d}</title>',f'<text x="20" y="{y+4}">{escape(row["label"])}</text>',f'<line x1="220" x2="620" y1="{y}" y2="{y}" stroke="#d1d5db"/>',f'<line x1="{x1}" y1="{y-7}" x2="{x2}" y2="{y+7}" stroke="#475569" stroke-width="2"/>',f'<circle cx="{x1}" cy="{y-7}" r="5" fill="#174A7E"/>',f'<rect x="{x2-5}" y="{y+2}" width="10" height="10" fill="#9F311B"/>',f'<text x="655" y="{y+4}">{u} / {v} / {v-u:+d}</text></g>']
    parts.append("</g></svg>");svg="".join(parts)
    return {"title":title,"before_label":before,"after_label":after,"axis":[lo,hi],"rows":rows,"svg":svg,"sha256":hashlib.sha256(svg.encode()).hexdigest(),"layout_note":"Fixed viewbox; text labels and marker shape supplement color. No measured browser or accessibility certification."}
