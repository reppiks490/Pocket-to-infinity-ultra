"""AQ01 V3 edition comparison of explicitly supplied synthetic evidence.
Fixed, reviewed source pins only; no network, external code or inference.
"""
import hashlib,json,sys
MAX_BYTES=1048576
DOSSIER_SOURCE="\"\"\"Offline synthetic scholarly dossier intake; no factual/rights verification.\"\"\"\nimport datetime as dt, json, re, sys\nMAX_BYTES=1048576\nDOI=re.compile(r\"10\\.[0-9]{4,9}/[A-Za-z0-9._()/\\-]{1,200}\")\nLOCAL=re.compile(r\"[A-Za-z0-9][A-Za-z0-9._\\-]{0,63}\")\nSTAMP=re.compile(r\"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z\")\nRIGHTS={\"public_domain\",\"open_license\",\"restricted\",\"unknown\"}\ndef fail():raise ValueError(\"invalid_request\")\ndef uniq(pairs):\n    d={}\n    for k,v in pairs:\n        if k in d:fail()\n        d[k]=v\n    return d\ndef shape(x,fields):\n    if type(x) is not dict or set(x)!=set(fields):fail()\ndef label(x,limit,nullable=False):\n    if x is None and nullable:return None\n    if type(x) is not str or not 1<=len(x)<=limit or not x.strip() or any(ord(c)<32 or ord(c)==127 or 0xd800<=ord(c)<=0xdfff for c in x):fail()\n    return x\ndef time(x):\n    if x is None:return None\n    if type(x) is not str or not STAMP.fullmatch(x):fail()\n    try:dt.datetime.fromisoformat(x[:-1]+\"+00:00\")\n    except ValueError:fail()\n    return x\ndef identity(x,nullable=False):\n    if x is None and nullable:return None\n    shape(x,(\"scheme\",\"value\"))\n    v=x[\"value\"];s=x[\"scheme\"]\n    if type(v) is not str:fail()\n    if s==\"doi\":\n        if v.startswith(\"https://doi.org/\"):v=v[len(\"https://doi.org/\"):]\n        if not DOI.fullmatch(v):fail()\n        return (\"doi\",v.lower())\n    if s==\"local\" and LOCAL.fullmatch(v):return (\"local\",v)\n    fail()\ndef idobj(key):\n    return None if key is None else {\"scheme\":key[0],\"value\":key[1]}\ndef quote(s):return json.dumps(s,ensure_ascii=True,separators=(\",\",\":\"))\ndef build(req):\n    shape(req,(\"records\",\"claims\"))\n    records,claims=req[\"records\"],req[\"claims\"]\n    if type(records) is not list or len(records)>256 or type(claims) is not list or not 1<=len(claims)<=128:fail()\n    inventory=[];lookup={}\n    for i,r in enumerate(records):\n        shape(r,(\"identity\",\"title\",\"source\",\"rights\"))\n        k=identity(r[\"identity\"],True)\n        title=label(r[\"title\"],1024,True)\n        src=r[\"source\"];shape(src,(\"locator\",\"observed_at\"))\n        loc=label(src[\"locator\"],512,True);observed=time(src[\"observed_at\"])\n        rights=r[\"rights\"];shape(rights,(\"status\",\"statement\"))\n        rs=rights[\"status\"];statement=label(rights[\"statement\"],512,True)\n        if type(rs) is not str or rs not in RIGHTS:fail()\n        flags=[]\n        if k is None:flags.append(\"missing_identity\")\n        else:lookup.setdefault(k,[]).append(i)\n        if title is None:flags.append(\"missing_title\")\n        if loc is None:flags.append(\"missing_source_locator\")\n        if observed is None:flags.append(\"unknown_observed_at\")\n        if rs==\"unknown\":flags.append(\"unknown_rights\")\n        if rs==\"restricted\":flags.append(\"declared_restricted\")\n        if statement is None:flags.append(\"missing_rights_statement\")\n        inventory.append({\"index\":i,\"identity\":idobj(k),\"title\":title,\"source\":{\"locator\":loc,\"observed_at\":observed},\"rights\":{\"declared_status\":rs,\"statement\":statement},\"flags\":flags})\n    for indices in lookup.values():\n        if len(indices)>1:\n            for i in indices:inventory[i][\"flags\"].append(\"ambiguous_identity\")\n    output=[];claim_ids=set();used=set();total_refs=0\n    for c in claims:\n        shape(c,(\"id\",\"statement\",\"references\"))\n        cid=label(c[\"id\"],64);ct=label(c[\"statement\"],2048)\n        if not LOCAL.fullmatch(cid) or cid in claim_ids:fail()\n        claim_ids.add(cid)\n        refs=c[\"references\"]\n        if type(refs) is not list or len(refs)>64:fail()\n        total_refs+=len(refs)\n        if total_refs>4096:fail()\n        resolved=[];first={};linked=set();flags=[]\n        if not refs:flags.append(\"no_references\")\n        for idx,ref in enumerate(refs):\n            k=identity(ref)\n            matches=lookup.get(k,[])\n            state=\"missing\" if not matches else (\"ambiguous\" if len(matches)>1 else \"linked\")\n            used.update(matches)\n            duplicate=first.get(k)\n            if duplicate is None:first[k]=idx\n            else:flags.append(\"repeated_reference\")\n            if state!=\"linked\":flags.append(state+\"_reference\")\n            else:\n                linked.add(k)\n                if inventory[matches[0]][\"flags\"]:flags.append(\"linked_record_requires_review\")\n            resolved.append({\"index\":idx,\"identity\":idobj(k),\"status\":state,\"candidate_record_indices\":matches,\"duplicate_of\":duplicate})\n        output.append({\"id\":cid,\"statement\":ct,\"references\":resolved,\"distinct_linked_count\":len(linked),\"flags\":list(dict.fromkeys(flags)),\"status\":\"review_required\" if flags else \"structurally_linked\"})\n    needs=any(x[\"flags\"] for x in inventory) or any(x[\"flags\"] for x in output)\n    report={\"status\":\"review_required\" if needs else \"structurally_linked\",\"disclaimer\":\"Caller citation links and source/rights declarations only; no factual support, source authenticity, availability or permission verified.\",\"records\":inventory,\"claims\":output,\"unused_record_indices\":[i for i in range(len(records)) if i not in used],\"counts\":{\"records\":len(records),\"claims\":len(claims),\"reference_occurrences\":total_refs}}\n    # Quote each data field so it cannot inject a report row, even if Unicode.\n    lines=[\"RESEARCH EVIDENCE DOSSIER — \"+report[\"status\"],report[\"disclaimer\"]]\n    for r in inventory:\n        lines.append(\"RECORD \"+str(r[\"index\"])+\" \"+quote(r[\"identity\"])+\" TITLE \"+quote(r[\"title\"]))\n        lines.append(\"  SOURCE \"+quote(r[\"source\"])+\" RIGHTS DECLARATION \"+quote(r[\"rights\"])+\" FLAGS \"+quote(r[\"flags\"]))\n    for c in output:\n        lines.append(\"CLAIM \"+quote(c[\"id\"])+\" \"+quote(c[\"statement\"])+\" \"+c[\"status\"])\n        for r in c[\"references\"]:\n            lines.append(\"  REF \"+str(r[\"index\"])+\" \"+quote(r[\"identity\"])+\" \"+r[\"status\"]+\" CANDIDATES \"+quote(r[\"candidate_record_indices\"])+\" DUPLICATE_OF \"+quote(r[\"duplicate_of\"]))\n        lines.append(\"  DISTINCT LINKS \"+str(c[\"distinct_linked_count\"])+\" FLAGS \"+quote(c[\"flags\"]))\n    lines.append(\"UNUSED RECORDS \"+quote(report[\"unused_record_indices\"]))\n    return {\"report\":report,\"plain_text\":\"\\n\".join(lines)+\"\\n\"}\ndef main():\n    try:\n        raw=sys.stdin.buffer.read(MAX_BYTES+1)\n        if len(raw)>MAX_BYTES:fail()\n        req=json.loads(raw.decode(\"utf-8\"),object_pairs_hook=uniq,parse_constant=lambda _:fail())\n        print(json.dumps(build(req),ensure_ascii=True,separators=(\",\",\":\")));return 0\n    except (ValueError,TypeError,RecursionError,UnicodeError):\n        print('{\"error\":\"invalid_request\"}');return 2\nif __name__==\"__main__\":sys.exit(main())\n"
MANUAL_SOURCE="\"\"\"AQ12-V2: compile bounded structured technical manuals into HTML/text and audit references.\"\"\"\nimport argparse\nimport html\nimport json\nimport re\nimport sys\n\nMAX_BYTES=262144\nMAX_SECTIONS=120\nMAX_BLOCKS=20\nID=r\"[a-z][a-z0-9-]{0,59}\"\n\ndef require(ok):\n    if not ok:raise ValueError(\"invalid_request\")\n\ndef fields(obj,keys):\n    require(isinstance(obj,dict) and set(obj)==set(keys))\n\ndef literal(value,limit):\n    require(isinstance(value,str) and 1<=len(value)<=limit and value==value.strip()\n            and all(c.isprintable() for c in value))\n    return value\n\ndef identifier(value):\n    require(isinstance(value,str) and re.fullmatch(ID,value) is not None)\n    return value\n\ndef unique(pairs):\n    obj={}\n    for k,v in pairs:\n        require(k not in obj);obj[k]=v\n    return obj\n\ndef constant(_):\n    raise ValueError(\"invalid_request\")\n\ndef compile_manual(req):\n    fields(req,(\"title\",\"sections\"))\n    title=literal(req[\"title\"],160)\n    sections=req[\"sections\"]\n    require(isinstance(sections,list) and 1<=len(sections)<=MAX_SECTIONS)\n    ids=set()\n    roots=[];stack=[];outline=[];checked=[]\n    for index,s in enumerate(sections):\n        fields(s,(\"id\",\"title\",\"level\",\"blocks\"))\n        sid=identifier(s[\"id\"]);st=literal(s[\"title\"],160);lev=s[\"level\"]\n        require(sid not in ids and type(lev) is int and 1<=lev<=4)\n        require(lev<=len(stack)+1)\n        ids.add(sid)\n        while len(stack)>=lev:stack.pop()\n        entry={\"id\":sid,\"title\":st,\"level\":lev,\"children\":[]}\n        parent=stack[-1] if stack else None\n        (parent[\"children\"] if parent else roots).append(entry)\n        outline.append({\"id\":sid,\"title\":st,\"level\":lev,\"parent\":parent[\"id\"] if parent else None,\n                        \"anchor\":\"s-\"+sid})\n        stack.append(entry)\n        blocks=s[\"blocks\"];require(isinstance(blocks,list) and len(blocks)<=MAX_BLOCKS)\n        clean=[]\n        for b in blocks:\n            require(isinstance(b,dict) and isinstance(b.get(\"type\"),str))\n            k=b[\"type\"]\n            if k==\"paragraph\":\n                fields(b,(\"type\",\"text\"));clean.append({\"type\":k,\"text\":literal(b[\"text\"],2000)})\n            elif k==\"bullets\":\n                fields(b,(\"type\",\"items\"));a=b[\"items\"]\n                require(isinstance(a,list) and 1<=len(a)<=10)\n                clean.append({\"type\":k,\"items\":[literal(v,500) for v in a]})\n            elif k==\"reference\":\n                fields(b,(\"type\",\"label\",\"target\"))\n                clean.append({\"type\":k,\"label\":literal(b[\"label\"],160),\"target\":identifier(b[\"target\"])})\n            else:raise ValueError(\"invalid_request\")\n        checked.append((sid,st,lev,clean))\n    esc=html.escape\n    def toc_html(nodes):\n        return \"<ol>\"+''.join('<li><a href=\"#s-'+n[\"id\"]+'\">'+esc(n[\"title\"])+'</a>'+\n                    (toc_html(n[\"children\"]) if n[\"children\"] else \"\")+'</li>' for n in nodes)+\"</ol>\"\n    style=\"\"\"body{font-family:system-ui,sans-serif;line-height:1.5;max-width:76ch;margin:2rem auto;padding:0 1rem;color:#181818;background:#fff}a{color:#17478b;text-decoration:underline}h2,h3,h4,h5{break-after:avoid}nav{border:1px solid #777;padding:1rem}.broken{font-weight:bold}p,li{overflow-wrap:anywhere}@media print{body{max-width:none;margin:0;color:#000}a{color:#000}nav{break-inside:avoid}}\"\"\"\n    parts=['<!doctype html>','<html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><title>'+esc(title)+'</title><style>'+style+'</style></head><body>',\n           '<header><h1>'+esc(title)+'</h1></header><nav aria-label=\"Table of contents\">'+toc_html(roots)+'</nav><main>']\n    lines=[title,\"\",\"Table of contents\"]\n    for n in outline:\n        lines.append(\"  \"*(n[\"level\"]-1)+\"- \"+n[\"title\"]+\" [\"+n[\"id\"]+\"]\")\n    audit=[]\n    for sid,st,lev,blocks in checked:\n        h=lev+1\n        parts.append(f'<h{h} id=\"s-{sid}\">'+esc(st)+f'</h{h}>')\n        lines.extend([\"\", \"#\"*h+\" \"+st+\" [\"+sid+\"]\"])\n        for i,b in enumerate(blocks):\n            k=b[\"type\"]\n            if k==\"paragraph\":\n                parts.append(\"<p>\"+esc(b[\"text\"])+\"</p>\");lines.append(b[\"text\"])\n            elif k==\"bullets\":\n                parts.append(\"<ul>\"+''.join(\"<li>\"+esc(v)+\"</li>\" for v in b[\"items\"])+\"</ul>\")\n                lines.extend(\"- \"+v for v in b[\"items\"])\n            else:\n                target=b[\"target\"];ok=target in ids\n                audit.append({\"source\":sid,\"block_index\":i,\"target\":target,\"status\":\"resolved\" if ok else \"broken\"})\n                if ok:parts.append('<p><a href=\"#s-'+target+'\">'+esc(b[\"label\"])+'</a></p>')\n                else:parts.append('<p class=\"broken\">'+esc(b[\"label\"])+' [missing target: '+target+']</p>')\n                lines.append(b[\"label\"]+\" [\"+(\"see: \" if ok else \"missing target: \")+target+\"]\")\n    parts.append(\"</main></body></html>\")\n    broken=[r for r in audit if r[\"status\"]==\"broken\"]\n    return {\"outline\":outline,\"toc\":roots,\"reference_audit\":audit,\n            \"counts\":{\"sections\":len(outline),\"resolved\":len(audit)-len(broken),\"broken\":len(broken)},\n            \"html\":\"\\n\".join(parts)+\"\\n\",\"text\":\"\\n\".join(lines)+\"\\n\"}\n\ndef main():\n    p=argparse.ArgumentParser(description=__doc__)\n    p.add_argument(\"--format\",choices=(\"json\",\"html\",\"text\"),default=\"json\")\n    args=p.parse_args()\n    try:\n        raw=sys.stdin.buffer.read(MAX_BYTES+1);require(len(raw)<=MAX_BYTES)\n        result=compile_manual(json.loads(raw.decode(\"utf-8\"),object_pairs_hook=unique,parse_constant=constant))\n        if args.format==\"json\":print(json.dumps(result,ensure_ascii=True,allow_nan=False))\n        else:sys.stdout.buffer.write(result[args.format].encode(\"utf-8\"))\n        return 0\n    except (ValueError,TypeError,OverflowError,RecursionError):\n        print('{\"error\":\"invalid_request\"}',file=sys.stderr);return 2\nif __name__==\"__main__\":sys.exit(main())\n"
DOSSIER_SHA="16a6d2f0aa74c4709038beed36dcef71a5d397b986db3f1a2005415db251c948"
MANUAL_SHA="043f03924c02fa280b9fcdc6560924974e931afba703f305cb19ebb8570b7b53"
DISCLAIMER="Caller-supplied citation links and source/rights declarations only; no factual support, source authenticity, availability or permission verified. Missing records may be withheld or absent, reason unknown."
def fail():raise ValueError("invalid_request")
def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)
def digest(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def uniq(pairs):
    result={}
    for k,v in pairs:
        if k in result:fail()
        result[k]=v
    return result
# The two source literals are exact public Alpha-Quarry originals; fixed compile, not a dispatch API.
if hashlib.sha256(DOSSIER_SOURCE.encode()).hexdigest()!=DOSSIER_SHA:fail()
if hashlib.sha256(MANUAL_SOURCE.encode()).hexdigest()!=MANUAL_SHA:fail()
_dossier={"__name__":"aq01_pinned"}
_manual={"__name__":"aq12_pinned"}
exec(compile(DOSSIER_SOURCE,"aq01_pinned.py","exec"),_dossier)
exec(compile(MANUAL_SOURCE,"aq12_pinned.py","exec"),_manual)
def key(identity):return (identity["scheme"],identity["value"])
def idobj(k):return {"scheme":k[0],"value":k[1]}
def edition(raw):
    built=_dossier["build"](raw)["report"]
    recs=[]
    for r in built["records"]:
        # Record hash is normalized caller declaration, excluding index and contextual flags.
        declaration={"identity":r["identity"],"title":r["title"],"source":r["source"],"rights":{"status":r["rights"]["declared_status"],"statement":r["rights"]["statement"]}}
        recs.append({**r,"record_sha256":digest(declaration)})
    return {"input_sha256":digest(raw),"records":recs,"claims":built["claims"],
            "status":built["status"],"unidentified_record_indices":[r["index"] for r in recs if r["identity"] is None]}
def refs(e,c):
    if c is None:return {}
    result={}
    for r in c["references"]:
        k=key(r["identity"])
        if k not in result:
            ids=r["candidate_record_indices"]
            result[k]={"status":r["status"],"occurrences":0,"reference_indices":[],"candidate_indices":ids,
                       "candidate_hashes":sorted(e["records"][i]["record_sha256"] for i in ids)}
        result[k]["occurrences"]+=1
        result[k]["reference_indices"].append(r["index"])
    return result
def paragraph(s):return {"type":"paragraph","text":s}
def make_manual(change,ed):
    sections=[{"id":"overview","title":"Evidence revision overview","level":1,"blocks":[paragraph(DISCLAIMER),
      paragraph("Before input SHA-256: "+ed["before"]["input_sha256"]),paragraph("After input SHA-256: "+ed["after"]["input_sha256"]),
      paragraph("Record hashes use canonical normalized declarations; duplicate candidate hashes retain multiplicity. No inferred replacement or source truth. Exact statements, candidates, indices and hashes remain in the accompanying structured output.")]}]
    for n,c in enumerate(change):
        def statement(side):
            v=c[side]
            if v is None:return "not in edition"
            # Exact statement available in structured output; preview escaped for print.
            q=canonical(v)
            return q if len(q)<=900 else q[:900]+" [preview truncated; exact JSON accompanies report]"
        blocks=[paragraph("Claim "+canonical(c["claim_id"])+" statement "+c["statement_status"]+
                          "; before "+statement("before_statement")+"; after "+statement("after_statement"))]
        chunks=[];current=""
        for r in c["references"]:
            def summary(side):
                p=r[side]
                return "absent reference" if p is None else p["status"]+" occurrences="+str(p["occurrences"])+" candidates="+str(len(p["candidate_indices"]))
            line=canonical(r["identity"])+": "+summary("before")+" to "+summary("after")+" ("+r["change"]+")"
            if len(current)+len(line)+3>1900:
                chunks.append(current);current=""
            current=(current+" | " if current else "")+line
        if current:chunks.append(current)
        if len(chunks)>19:fail()
        blocks.extend(paragraph(q) for q in chunks)
        sections.append({"id":"claim-"+str(n+1),"title":"Claim "+c["claim_id"],"level":2,"blocks":blocks})
    req={"title":"Research evidence edition comparison","sections":sections}
    if len(canonical(req).encode())>_manual["MAX_BYTES"]:fail()
    return req,_manual["compile_manual"](req)
def build(req):
    if type(req) is not dict or set(req)!={"before","after"}:fail()
    ed={side:edition(req[side]) for side in ("before","after")}
    claims={side:{c["id"]:c for c in ed[side]["claims"]} for side in ed}
    changes=[]
    for cid in sorted(set(claims["before"])|set(claims["after"])):
        a,b=(claims[side].get(cid) for side in ("before","after"))
        ra,rb=(refs(ed[side],claims[side].get(cid)) for side in ("before","after"))
        sa=a["statement"] if a else None;sb=b["statement"] if b else None
        status="introduced" if a is None else "withdrawn" if b is None else "unchanged" if sa==sb else "changed"
        rows=[]
        for k in sorted(set(ra)|set(rb)):
            x,y=ra.get(k),rb.get(k)
            if x is None:state="introduced"
            elif y is None:state="withdrawn"
            elif (x["status"],x["occurrences"],x["candidate_hashes"])!=(y["status"],y["occurrences"],y["candidate_hashes"]):state="changed"
            else:state="unchanged"
            rows.append({"identity":idobj(k),"before":x,"after":y,"change":state})
        changes.append({"claim_id":cid,"statement_status":status,"before_statement":sa,"after_statement":sb,"references":rows})
    if len(changes)>119:fail()
    manual_input,manual=make_manual(changes,ed)
    return {"disclaimer":DISCLAIMER,"editions":ed,"changes":changes,"manual_input":manual_input,"manual":manual,
            "pins":{"dossier_commit":"8a019e10e1eb9e6c593bd8628a65d4c329b644e7","dossier_sha256":DOSSIER_SHA,
                    "manual_commit":"d8f2a7efdb018fd22e939f48a075817a200681e3","manual_sha256":MANUAL_SHA}}
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:fail()
        req=json.loads(raw.decode(),object_pairs_hook=uniq,parse_constant=lambda _:fail())
        print(canonical(build(req)));return 0
    except (ValueError,TypeError,UnicodeError,RecursionError,OverflowError,KeyError):
        print('{"error":"invalid_request"}');return 2
if __name__=="__main__":sys.exit(main())
