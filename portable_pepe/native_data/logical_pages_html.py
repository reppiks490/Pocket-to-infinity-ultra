"""Render validated logical page receipts as static editable HTML; not physical pagination."""
import html,hashlib,json,re
def line(v,heading=False):
    if type(v) is not str or len(v)>240 or re.search(r"[\x00-\x1f\x7f-\x9f\u2028\u2029]",v) or heading and not v.strip():raise ValueError("invalid line")
    v.encode("utf-8","strict")
    return v
def render(a):
    if type(a) is not dict or set(a)!={"title","receipt"}:raise ValueError("invalid envelope")
    title=line(a["title"],True);r=a["receipt"]
    if type(r) is not dict or set(r)!={"pages","heading_locations","text","scope"} or r["scope"]!="prewrapped logical lines; not physical print measurement":raise ValueError("invalid receipt")
    pages,headings=r["pages"],r["heading_locations"]
    if type(pages) is not list or not 1<=len(pages)<=4096 or type(headings) is not list or not 1<=len(headings)<=128:raise ValueError("receipt limits")
    count=0
    for page in pages:
        if type(page) is not list or not 1<=len(page)<=120:raise ValueError("invalid page")
        count+=len(page)
        for t in page:line(t)
    if count>4096 or r["text"]!="\f".join("\n".join(p) for p in pages):raise ValueError("text mismatch")
    markers={};last=(0,0)
    for h in headings:
        if type(h) is not dict or set(h)!={"heading","page","line"}:raise ValueError("invalid heading")
        p,n=h["page"],h["line"];t=line(h["heading"],True)
        if type(p) is not int or type(n) is not int or not 1<=p<=len(pages) or not 1<=n<len(pages[p-1]):raise ValueError("heading boundary")
        if (p,n)<=last or pages[p-1][n-1]!=t or (p,n-1) in markers:raise ValueError("heading mismatch")
        markers[p,n]=t;last=p,n
    if (1,1) not in markers:raise ValueError("missing opening heading")
    esc=html.escape
    parts=['<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>'+esc(title)+'</title><style>section{break-after:page}section:last-child{break-after:auto}.line{white-space:pre-wrap;overflow-wrap:anywhere;margin:0}h2{white-space:pre-wrap;overflow-wrap:anywhere;break-after:avoid}h1{overflow-wrap:anywhere;white-space:pre-wrap}main,section{max-width:100%;min-width:0} </style></head><body><main><h1>'+esc(title)+'</h1><p>Logical pages only; printer reflow may differ.</p>']
    for p,page in enumerate(pages,1):
        parts.append(f'<section aria-label="Logical page {p}">')
        for n,t in enumerate(page,1):
            tag='h2' if (p,n) in markers else 'p'
            parts.append(f'<{tag} class="line" data-page="{p}" data-line="{n}">'+esc(t)+f'</{tag}>')
        parts.append('</section>')
    parts.append('</main></body></html>')
    out=''.join(parts)
    if len(out.encode("utf-8"))>1048576:raise ValueError("output limit")
    return {"html":out,"html_sha256":hashlib.sha256(out.encode()).hexdigest(),"page_count":len(pages),"line_count":count,"scope":"static logical pages; physical print fit unverified"}
