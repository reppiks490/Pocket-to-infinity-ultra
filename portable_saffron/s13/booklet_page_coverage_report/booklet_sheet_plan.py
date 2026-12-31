"""Original left-bound booklet page placement plan, not printer configuration."""
import csv,html,io,hashlib
def plan(a):
    if type(a) is not dict or set(a)!={"title","pages"}:raise ValueError("expected title and original page count")
    title,n=a["title"],a["pages"]
    if type(n) is not int or not 1<=n<=256 or type(title) is not str or not 1<=len(title)<=120 or any(ord(c)<32 or 0xd800<=ord(c)<=0xdfff for c in title):raise ValueError("bounded title/page count required")
    padded=((n+3)//4)*4
    sheets=[]
    def page(i):return i if i<=n else None
    for i in range(padded//4):
        sheets.append({"sheet":i+1,"front_left":page(padded-2*i),"front_right":page(2*i+1),"back_left":page(2*i+2),"back_right":page(padded-2*i-1)})
    fields=list(sheets[0]);buf=io.StringIO(newline="");w=csv.DictWriter(buf,fieldnames=fields,lineterminator="\n");w.writeheader();w.writerows(sheets)
    h=html.escape(title)
    parts=['<!doctype html><html lang="en"><meta charset="utf-8"><title>'+h+'</title><body><h1>'+h+'</h1><p>Left-bound, outer-to-inner sheet order. Blank means padded page; printer settings and physical fit not verified.</p><table><caption>Logical booklet placement plan</caption><thead><tr>']
    parts.extend('<th scope="col">'+html.escape(f.replace("_"," ").title())+'</th>' for f in fields)
    parts.append("</tr></thead><tbody>")
    for row in sheets:
        parts.append("<tr>")
        parts.extend("<td>"+str(row[f] if row[f] is not None else "Blank")+"</td>" for f in fields)
        parts.append("</tr>")
    parts.append("</tbody></table></body></html>")
    doc="".join(parts)
    return {"pages":n,"padded_pages":padded,"blank_pages":padded-n,"sheets":sheets,"csv":buf.getvalue(),"html":doc,"html_sha256":hashlib.sha256(doc.encode()).hexdigest(),"scope":"Logical placement only; no physical printing, PDF reorder, duplex settings or fit claims."}
