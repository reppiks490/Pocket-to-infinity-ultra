"""Exact fixed-route independent L05-E synthetic witness. Never dispatch a different operation."""
import argparse,ast,hashlib,json,os,pathlib,random,subprocess,sys
from collections import Counter
HERE=pathlib.Path(__file__).resolve().parent
CAP=1_048_576
HI=2**53-1
D=[hashlib.sha256(("synthetic revision "+str(i)).encode()).hexdigest() for i in range(5)]
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return (json.dumps(x,ensure_ascii=True,separators=(",",":"),sort_keys=True)+"\n").encode()
def require(x,msg):
    if not x:raise ValueError(msg)
def event(entity,seq,rid,digest):return dict(entity_id=entity,sequence=seq,revision_id=rid,payload_sha256=digest)
def window(entity,start,end):return dict(entity_id=entity,start=start,end=end)
def identity(e):return e["entity_id"],e["sequence"],e["revision_id"],e["payload_sha256"]
def unpack(t):return event(*t)
def oracle(q):
    """Independent coordinate set accounting, interval complement and backward contiguous scan."""
    counts=Counter(map(identity,q["events"]));distinct=set(counts)
    coords={(e,s) for e,s,r,d in distinct}
    rid_index={r:sorted(x for x in distinct if x[2]==r) for r in sorted({t[2] for t in distinct})}
    bad_rids={r for r,v in rid_index.items() if len(v)>1}
    bounds={w["entity_id"]:(w["start"],w["end"]) for w in q["windows"]} if "windows" in q else {e:(1,max(s for ee,s in coords if ee==e)) for e in {e for e,s in coords}}
    reports=[]
    for entity,(start,end) in sorted(bounds.items()):
        seqs=sorted(s for e,s in coords if e==entity)
        markers=[start-1]+seqs+[end+1]
        gaps=[[a+1,b-1] for a,b in zip(markers,markers[1:]) if b-a>1]
        if end-start<=250:
            brute=set(range(start,end+1))-set(seqs)
            require({n for a,b in gaps for n in range(a,b+1)}==brute,"brute gaps")
        groups={s:sorted(t for t in distinct if t[:2]==(entity,s)) for s in seqs}
        conflicts=[];evidence=[];repeats=[];reversions=[]
        for s,rows in groups.items():
            reasons=(["SEQUENCE_CONFLICT"] if len(rows)>1 else [])+(["REVISION_ID_CONFLICT"] if any(t[2] in bad_rids for t in rows) else [])
            if reasons:
                conflicts.append(s);evidence.append(dict(sequence=s,causes=reasons,events=list(map(unpack,rows))))
        for i,s in enumerate(seqs):
            if s in conflicts:continue
            dig=groups[s][0][3];previous=s-1
            if previous not in groups or previous in conflicts:continue
            if groups[previous][0][3]==dig:
                repeats.append(s);continue
            # Search backward only through contiguous nonconflicting observations.
            while previous in groups and previous not in conflicts:
                if groups[previous][0][3]==dig:
                    reversions.append(dict(sequence=s,prior_sequence=previous,payload_sha256=dig));break
                previous-=1
        reports.append(dict(entity_id=entity,start=start,end=end,missing_ranges=gaps,conflicted_sequences=conflicts,conflict_evidence=evidence,repeated_digest_sequences=repeats,reversions=reversions))
    return dict(window_mode="explicit" if "windows" in q else "observed_end",entities=reports,
      revision_id_conflicts=[dict(revision_id=r,events=list(map(unpack,rid_index[r]))) for r in sorted(bad_rids)],
      duplicate_events=[dict(event=unpack(t),extra_count=counts[t]-1) for t in sorted(distinct) if counts[t]>1],
      counts=dict(input=len(q["events"]),distinct_events=len(distinct),identical_duplicates=len(q["events"])-len(distinct),observed_coordinates=len(coords),conflicted_coordinates=sum(len(r["conflicted_sequences"]) for r in reports),repeated_digest=sum(len(r["repeated_digest_sequences"]) for r in reports),reversions=sum(len(r["reversions"]) for r in reports)))
def cases():
    valid=[];bad=[]
    def v(name,q): valid.append((name,canon(q),q))
    def b(name,q):bad.append((name,canon(q) if not isinstance(q,bytes) else q))
    v("empty-observed",{"events":[]})
    v("empty-explicit",{"events":[],"windows":[]})
    v("unobserved-full-maximum-window",{"events":[],"windows":[window("empty",1,HI)]})
    v("huge-gap-boundary",{"events":[event("Ω",HI,"last",D[0]),event("Ω",1,"first",D[1])]})
    v("id-exact-256-codepoints",{"events":[event("😀"*256,1,"é"*256,D[2])]})
    rows=[event("A",n,f"r{n}",D[d]) for n,d in [(1,0),(2,0),(3,1),(4,0),(6,0),(7,1),(8,0),(9,2),(10,1)]]
    rows += [rows[0],event("A",9,"fork",D[3]),event("B",2,"r7",D[4]),event("B",4,"other",D[0])]
    v("cross-entity-conflict-duplicate-reversion",{"events":list(reversed(rows)),"windows":[window("B",1,5),window("A",1,12),window("C",2,3)]})
    v("same-id-digest-conflict",{"events":[event("r",2,"reuse",D[0]),event("r",2,"reuse",D[1]),event("r",3,"next",D[1])]})
    v("same-rid-across-coordinates",{"events":[event("a",1,"q",D[0]),event("a",3,"q",D[0]),event("b",1,"q",D[0])]})
    v("window-nonunit-start",{"events":[event("z",HI-1,"a",D[1]),event("z",HI,"b",D[1])],"windows":[window("z",HI-2,HI)]})
    rng=random.Random(521941)
    for i in range(120):
        names=["é","é","🚀"][:1+rng.randrange(3)]
        rows=[];wins=[]
        explicit=i%2==0
        for name in names:
            start=rng.randint(1,5) if explicit else 1;end=start+rng.randint(0,14)
            wins.append(window(name,start,end))
            for seq in range(start,end+1):
                if rng.randrange(4)==0:continue
                rid=f"{name}-{seq}-{i}" if rng.randrange(6) else f"global-{rng.randrange(4)}"
                e=event(name,seq,rid,rng.choice(D));rows.append(e)
                if rng.randrange(5)==0:rows.append(dict(e))
                if rng.randrange(6)==0:rows.append(event(name,seq,rid+"-fork",rng.choice(D)))
        rng.shuffle(rows);rng.shuffle(wins);q={"events":rows}
        if not explicit and not rows: rows.append(event("empty-seed-"+str(i),1,"synthetic-"+str(i),D[3]))
        if explicit:q["windows"]=wins
        v(f"seeded-{i:03d}",q)
    # Maximum window count is within native byte cap; no events so oracle is cheap.
    v("ten-thousand-windows",{"events":[],"windows":[window(f"x{i}",1,1) for i in range(10000)]})
    base=event("x",1,"r",D[0])
    for field,values in {"entity_id":[" ","", "a"*257, "\ud800",5],"revision_id":["\n","", "a"*257,"\udfff",False],"sequence":[0,-1,True,1.0,HI+1,"1",None],"payload_sha256":["A"*64,"g"*64,"0"*63,"0"*65,False]}.items():
        for i,value in enumerate(values):b(f"bad-{field}-{i}",{"events":[{**base,field:value}]})
    for name,q in [("events-not-array",{"events":{}}),("extra-envelope",{"events":[],"extra":1}),("missing-events",{}),("missing-field",{"events":[{"entity_id":"x"}]}),("extra-field",{"events":[{**base,"extra":1}]}),("windows-null",{"events":[base],"windows":None}),("windows-not-array",{"events":[],"windows":{}}),("duplicate-window",{"events":[],"windows":[window("x",1,2),window("x",3,4)]}),("inverted-window",{"events":[],"windows":[window("x",2,1)]}),("undeclared-event",{"events":[base],"windows":[window("y",1,2)]}),("above-window",{"events":[{**base,"sequence":3}],"windows":[window("x",1,2)]}),("window-bound-bool",{"events":[],"windows":[window("x",True,2)]}),("too-many-windows",{"events":[],"windows":[window(str(i),1,1) for i in range(10001)]})]:b(name,q)
    b("duplicate-json-key",b'{"events":[],"events":[]}')
    b("malformed-json",b'{"events":[')
    b("invalid-utf8",b'{"events":["\xff"]}')
    b("float-exponent",canon({"events":[base]}).replace(b'"sequence":1',b'"sequence":1e0'))
    b("nonfinite",canon({"events":[base]}).replace(b'"sequence":1',b'"sequence":NaN'))
    return valid,bad
def check_source(path,entry):
    require(path.is_file() and not path.is_symlink(),"source path")
    data=path.read_bytes()
    require((len(data),sha(data),hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest())==(entry["bytes"],entry["sha256"],entry["git_blob"]),"source pin "+path.name)
def run(native,original):
    m=json.loads((HERE/"MANIFEST.json").read_text())
    require(m["main"]=="db0b6da960390bb640a1d09b0a73bb60f70e61ae" and m["native_files"]["native_data.py"]["git_blob"]=="cce25a34dc29b97a8abab03416de867aa5f4c27e" and m["original"]["git_blob"]=="4eac213dc3d6184688b74c96226310ffaf300994","fixed identities")
    for n,entry in m["native_files"].items():check_source(native/n,entry)
    check_source(original,m["original"])
    tree=ast.parse((native/"native_data.py").read_text());pins=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=="PINS" for x in n.targets))
    require(pins==m["literal_import_pins"] and len(pins)==38,"literal import pins")
    require(set((native/"SHA256SUMS").read_text().splitlines())>={v["sha256"]+"  "+n for n,v in m["native_files"].items() if n!="SHA256SUMS"},"checksum file coverage")
    require(original.read_bytes()==(native/"revision_audit.py").read_bytes(),"original binding")
    env={"PATH":os.environ["PATH"],"TZ":"UTC","LANG":"C.UTF-8"}
    def call(raw):
        a=subprocess.run([sys.executable,"-I","-B",str(original)],input=raw,capture_output=True,timeout=25,env=env)
        b=subprocess.run([sys.executable,"-I","-B",str(native/"native_data.py"),"call","data.revision_sequence_audit"],input=raw,capture_output=True,timeout=25,env=env)
        return a,b
    result=[]
    valid,bad=cases()
    for name,raw,q in valid:
        require(len(raw)<=CAP,name+" native limit")
        a,b=call(raw);require(a.returncode==b.returncode==0 and not a.stderr and not b.stderr,name+" positive execution")
        expected=canon(oracle(q));require(canon(json.loads(a.stdout))==canon(json.loads(b.stdout))==expected,name+" oracle parity")
        result.append(dict(case=name,request_sha256=sha(raw),semantic_receipt_sha256=sha(expected),verdict="both-pass+oracle"))
    for name,raw in bad:
        a,b=call(raw);require(a.returncode==2 and b.returncode==1 and not a.stdout and not b.stdout and b.stderr==b"Local data operation refused\n" and a.stderr==b'{"error":{"code":"INVALID_INPUT","message":"Expected a valid L05 sequence audit request."}}\n',name+" refusal")
        result.append(dict(case=name,request_sha256=sha(raw),verdict="both-refuse"))
    q={"events":[]}; raw=canon(q); exact=raw+b" "*(CAP-len(raw))
    for name,raw,native_status in [("exact-cap",exact,0),("cap-plus-one",exact+b" ",1)]:
        a,b=call(raw);require(a.returncode==0 and b.returncode==native_status and not a.stderr,name+" cap")
        expected=canon(oracle(q));require(canon(json.loads(a.stdout))==expected,name+" original")
        if native_status==0:require(canon(json.loads(b.stdout))==expected and not b.stderr,name+" native")
        else:require(not b.stdout and b.stderr==b"Local data operation refused\n",name+" native refusal")
        result.append(dict(case=name,request_sha256=sha(raw),verdict="both-pass+oracle" if native_status==0 else "producer-pass-native-cap-refusal"))
    return dict(mission="L05-G",operation=m["operation"],main=m["main"],status="PASS",paired_requests=len(result),valid_oracle_matches=len(valid)+1,paired_generic_refusals=len(bad),native_cap_only_refusal=1,cases=result)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("native",type=pathlib.Path);p.add_argument("original",type=pathlib.Path);a=p.parse_args()
    sys.stdout.buffer.write(canon(run(a.native.resolve(),a.original.resolve())))
