"""Bounded structural Markdown inspection; deterministic, no I/O or link fetching."""
import re, unicodedata

def parse(text):
    if not isinstance(text,str) or len(text)>200000: raise ValueError("text must be <=200000 chars")
    lines=re.split(r"\r\n|\r|\n",text); fence=None; content=[]; headings=[]; used=set()
    for i,line in enumerate(lines,1):
        m=re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$",line)
        if m:
            marker=m.group(1)
            if fence is None: fence=marker[0],len(marker); continue
            if marker[0]==fence[0] and len(marker)>=fence[1] and not m.group(2).strip(): fence=None
            continue
        if fence: continue
        content.append((i,line))
        m=re.match(r"^ {0,3}(#{1,6})(?:\s+|$)(.*)$",line)
        if m:
            title=re.sub(r"\s+#+\s*$","",m.group(2)).strip(); level=len(m.group(1)); start=i
        elif re.fullmatch(r" {0,3}(?:=+|-+)\s*",line) and len(content)>1 and content[-2][0]==i-1 and content[-2][1].strip() and not re.match(r"^ {0,3}(?:#|>|[-*+] )",content[-2][1]):
            title=content[-2][1].strip();level=1 if "=" in line else 2;start=i-1
        else: continue
        title=unicodedata.normalize("NFC",title)
        slug=re.sub(r"[^\w\s-]","",title.lower());slug=re.sub(r"\s+","-",slug)
        candidate=slug;n=0
        while candidate in used: n+=1; candidate=f"{slug}-{n}"
        used.add(candidate)
        headings.append({"line":start,"level":level,"title":title,"anchor":candidate})
    return content,headings
def outline(text):
    _,hs=parse(text); stack=[]
    for h in hs:
        while stack and stack[-1]["level"]>=h["level"]: stack.pop()
        h["parent_anchor"]=stack[-1]["anchor"] if stack else None;stack.append(h)
    return {"headings":hs,"count":len(hs)}
_LINK=re.compile(r"(?<!!)\[([^\]\n]{0,500})\]\(\s*<?([^\s<>)\n]{1,2000})>?(?:\s+\"[^\"]*\")?\s*\)")
def links(text):
    rows,_=parse(text); out=[]
    for i,line in rows:
        line=re.sub(r"`[^`]*`","",line)
        for m in _LINK.finditer(line):
            target=m.group(2); kind="anchor" if target.startswith("#") else "external" if re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:",target) or target.startswith("//") else "relative"
            out.append({"line":i,"label":m.group(1),"target":target,"kind":kind})
            if len(out)>10000: raise ValueError("too many links")
    return {"links":out,"count":len(out)}
def audit_anchors(text):
    from urllib.parse import unquote
    headers=outline(text)["headings"]; valid={h["anchor"] for h in headers}
    local=[x for x in links(text)["links"] if x["kind"]=="anchor"]
    checked=[{**x,"exists":unicodedata.normalize("NFC",unquote(x["target"][1:])) in valid} for x in local]
    return {"checked":checked,"broken_count":sum(not x["exists"] for x in checked)}
