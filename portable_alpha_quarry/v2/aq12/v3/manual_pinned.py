"""AQ12-V2: compile bounded structured technical manuals into HTML/text and audit references."""
import argparse
import html
import json
import re
import sys

MAX_BYTES=262144
MAX_SECTIONS=120
MAX_BLOCKS=20
ID=r"[a-z][a-z0-9-]{0,59}"

def require(ok):
    if not ok:raise ValueError("invalid_request")

def fields(obj,keys):
    require(isinstance(obj,dict) and set(obj)==set(keys))

def literal(value,limit):
    require(isinstance(value,str) and 1<=len(value)<=limit and value==value.strip()
            and all(c.isprintable() for c in value))
    return value

def identifier(value):
    require(isinstance(value,str) and re.fullmatch(ID,value) is not None)
    return value

def unique(pairs):
    obj={}
    for k,v in pairs:
        require(k not in obj);obj[k]=v
    return obj

def constant(_):
    raise ValueError("invalid_request")

def compile_manual(req):
    fields(req,("title","sections"))
    title=literal(req["title"],160)
    sections=req["sections"]
    require(isinstance(sections,list) and 1<=len(sections)<=MAX_SECTIONS)
    ids=set()
    roots=[];stack=[];outline=[];checked=[]
    for index,s in enumerate(sections):
        fields(s,("id","title","level","blocks"))
        sid=identifier(s["id"]);st=literal(s["title"],160);lev=s["level"]
        require(sid not in ids and type(lev) is int and 1<=lev<=4)
        require(lev<=len(stack)+1)
        ids.add(sid)
        while len(stack)>=lev:stack.pop()
        entry={"id":sid,"title":st,"level":lev,"children":[]}
        parent=stack[-1] if stack else None
        (parent["children"] if parent else roots).append(entry)
        outline.append({"id":sid,"title":st,"level":lev,"parent":parent["id"] if parent else None,
                        "anchor":"s-"+sid})
        stack.append(entry)
        blocks=s["blocks"];require(isinstance(blocks,list) and len(blocks)<=MAX_BLOCKS)
        clean=[]
        for b in blocks:
            require(isinstance(b,dict) and isinstance(b.get("type"),str))
            k=b["type"]
            if k=="paragraph":
                fields(b,("type","text"));clean.append({"type":k,"text":literal(b["text"],2000)})
            elif k=="bullets":
                fields(b,("type","items"));a=b["items"]
                require(isinstance(a,list) and 1<=len(a)<=10)
                clean.append({"type":k,"items":[literal(v,500) for v in a]})
            elif k=="reference":
                fields(b,("type","label","target"))
                clean.append({"type":k,"label":literal(b["label"],160),"target":identifier(b["target"])})
            else:raise ValueError("invalid_request")
        checked.append((sid,st,lev,clean))
    esc=html.escape
    def toc_html(nodes):
        return "<ol>"+''.join('<li><a href="#s-'+n["id"]+'">'+esc(n["title"])+'</a>'+
                    (toc_html(n["children"]) if n["children"] else "")+'</li>' for n in nodes)+"</ol>"
    style="""body{font-family:system-ui,sans-serif;line-height:1.5;max-width:76ch;margin:2rem auto;padding:0 1rem;color:#181818;background:#fff}a{color:#17478b;text-decoration:underline}h2,h3,h4,h5{break-after:avoid}nav{border:1px solid #777;padding:1rem}.broken{font-weight:bold}p,li{overflow-wrap:anywhere}@media print{body{max-width:none;margin:0;color:#000}a{color:#000}nav{break-inside:avoid}}"""
    parts=['<!doctype html>','<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+esc(title)+'</title><style>'+style+'</style></head><body>',
           '<header><h1>'+esc(title)+'</h1></header><nav aria-label="Table of contents">'+toc_html(roots)+'</nav><main>']
    lines=[title,"","Table of contents"]
    for n in outline:
        lines.append("  "*(n["level"]-1)+"- "+n["title"]+" ["+n["id"]+"]")
    audit=[]
    for sid,st,lev,blocks in checked:
        h=lev+1
        parts.append(f'<h{h} id="s-{sid}">'+esc(st)+f'</h{h}>')
        lines.extend(["", "#"*h+" "+st+" ["+sid+"]"])
        for i,b in enumerate(blocks):
            k=b["type"]
            if k=="paragraph":
                parts.append("<p>"+esc(b["text"])+"</p>");lines.append(b["text"])
            elif k=="bullets":
                parts.append("<ul>"+''.join("<li>"+esc(v)+"</li>" for v in b["items"])+"</ul>")
                lines.extend("- "+v for v in b["items"])
            else:
                target=b["target"];ok=target in ids
                audit.append({"source":sid,"block_index":i,"target":target,"status":"resolved" if ok else "broken"})
                if ok:parts.append('<p><a href="#s-'+target+'">'+esc(b["label"])+'</a></p>')
                else:parts.append('<p class="broken">'+esc(b["label"])+' [missing target: '+target+']</p>')
                lines.append(b["label"]+" ["+("see: " if ok else "missing target: ")+target+"]")
    parts.append("</main></body></html>")
    broken=[r for r in audit if r["status"]=="broken"]
    return {"outline":outline,"toc":roots,"reference_audit":audit,
            "counts":{"sections":len(outline),"resolved":len(audit)-len(broken),"broken":len(broken)},
            "html":"\n".join(parts)+"\n","text":"\n".join(lines)+"\n"}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--format",choices=("json","html","text"),default="json")
    args=p.parse_args()
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1);require(len(raw)<=MAX_BYTES)
        result=compile_manual(json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=constant))
        if args.format=="json":print(json.dumps(result,ensure_ascii=True,allow_nan=False))
        else:sys.stdout.buffer.write(result[args.format].encode("utf-8"))
        return 0
    except (ValueError,TypeError,OverflowError,RecursionError):
        print('{"error":"invalid_request"}',file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
