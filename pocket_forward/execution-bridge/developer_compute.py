"""P09 bounded developer analysis. No filesystem, package installs, or execution of supplied code."""
import re,base64,binascii,hashlib,math
from functools import cmp_to_key
from pocket_executor import Refused, Route, fields, canonical
SEMVER=re.compile(r'(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?(?:\+([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?')
NAME=re.compile(r'[A-Za-z0-9@][A-Za-z0-9@/_.-]{0,127}')
IDENT=re.compile(r'[A-Za-z0-9][A-Za-z0-9.+:-]{0,127}(?: WITH [A-Za-z0-9][A-Za-z0-9.+:-]{0,127})?')
HEX=re.compile(r'[0-9a-f]{64}')
def check(ok,msg="Invalid developer input"):
    if not ok: raise Refused(msg)
def string(v,maxlen=256):
    check(type(v)is str and 0<len(v)<=maxlen and all(32<=ord(x)<127 for x in v))
    return v
def seq(v,limit=256):
    check(type(v)is list and len(v)<=limit);return v
def version(v):
    v=string(v,256); m=SEMVER.fullmatch(v);check(m is not None,"Strict SemVer required")
    parts=m.group(4).split(".") if m.group(4) else []
    check(all(not (x.isdigit() and len(x)>1 and x[0]=="0") for x in parts),"Invalid leading zero")
    # Compare numeric strings by length then lexical, avoiding cross-runtime integer precision.
    return m.group(1,2,3),parts
def sign(a,b):return (a>b)-(a<b)
def numcmp(a,b):return sign(len(a),len(b)) or sign(a,b)
def cmp(a,b):
    x,p=version(a);y,q=version(b)
    for u,v in zip(x,y):
        n=numcmp(u,v)
        if n:return n
    if not p or not q:return sign(not p,not q)
    for u,v in zip(p,q):
        if u==v:continue
        if u.isdigit() and v.isdigit():return numcmp(u,v)
        if u.isdigit()!=v.isdigit():return -1 if u.isdigit() else 1
        return sign(u,v)
    return sign(len(p),len(q))
def constraint(v):
    m=re.fullmatch(r'(<=|>=|=|<|>)(.+)',string(v));check(m is not None,"Explicit comparator required")
    version(m[2]);return m[1],m[2]
def passes(v,c):
    op,target=constraint(c); n=cmp(v,target)
    return {"<":n<0,"<=":n<=0,">":n>0,">=":n>=0,"=":n==0}[op]
def name(v):
    v=string(v,128);check(NAME.fullmatch(v) is not None);return v
def rows(v,width,first=name):
    out={}
    for r in seq(v):
        check(type(r)is list and len(r)==width)
        k=first(r[0]);check(k not in out,"Duplicate identity");out[k]=r[1:]
    return out
def license_eval(a):
    exp=string(a["expression"],512);allowed=set();denied=set()
    for values,dest in [(a["allowed"],allowed),(a["denied"],denied)]:
        for x in seq(values):
            check(IDENT.fullmatch(string(x)) and x not in {"AND","OR","WITH"} and x not in dest);dest.add(x)
    check(not (allowed&denied),"Conflicting policy")
    toks=re.findall(r'\(|\)|[A-Za-z0-9][A-Za-z0-9.+:-]*',exp)
    check("".join(toks)==re.sub(r" ","",exp) and 0<len(toks)<=128,"Malformed expression")
    # Lexical comparison must retain whitespace boundaries; operators are separate tokens.
    i=0;ids=set()
    def atom(depth):
        nonlocal i
        check(i<len(toks) and depth<=24,"Malformed or too deeply nested expression")
        if toks[i]=="(":
            i+=1;res=parse_or(depth+1);check(i<len(toks) and toks[i]==")");i+=1;return res
        k=toks[i];i+=1;check(k not in {"AND","OR","WITH",")"} and IDENT.fullmatch(k))
        if i<len(toks) and toks[i]=="WITH":
            i+=1;check(i<len(toks) and toks[i] not in {"AND","OR","WITH","(",")"})
            k+=" WITH "+toks[i];i+=1;check(IDENT.fullmatch(k))
        ids.add(k);return 2 if k in allowed else 0 if k in denied else 1
    def parse_and(d):
        nonlocal i
        res=atom(d)
        while i<len(toks) and toks[i]=="AND":i+=1;res=min(res,atom(d))
        return res
    def parse_or(d):
        nonlocal i
        res=parse_and(d)
        while i<len(toks) and toks[i]=="OR":i+=1;res=max(res,parse_and(d))
        return res
    val=parse_or(0);check(i==len(toks),"Trailing expression token")
    return {"decision":["DENY","REVIEW","ALLOW"][val],"identifiers":sorted(ids),"unknown":sorted(ids-allowed-denied)}
def filepath(v):
    v=string(v,256)
    check(all(re.fullmatch(r"[A-Za-z0-9_.-]{1,100}",p) and p not in {".",".."} for p in v.split("/")),"Expected normalized relative ASCII path")
    return v
SPECS={
"dev.semver_compare":("Strict SemVer 2.0.0 precedence compare; build metadata ignored",{"left":"1.0.0-rc.1","right":"1.0.0"}),
"dev.semver_select":("Select best supplied SemVer using explicit comparator conjunction; no package-manager range aliases",{"versions":["1.1.0","1.2.0"],"constraints":[">=1.0.0","<2.0.0"],"include_prerelease":False}),
"dev.dependency_audit":("Check supplied flat installed SemVer inventory against explicit dependency constraints",{"installed":[["app","1.0.0"],["dep","2.0.0"]],"requirements":[["app","dep","<2.0.0"]]}),
"dev.license_policy":("Evaluate bounded SPDX-style boolean expression against caller-provided allow/deny identifiers; unknown is review, not legal advice",{"expression":"MIT OR Apache-2.0","allowed":["MIT"],"denied":[]}),
"dev.lock_diff":("Compare supplied normalized flat lock entries (name, SemVer, opaque integrity) and flag same-version changes",{"before":[["a","1.0.0","sha512-old"]],"after":[["a","1.0.0","sha512-new"]]}),
"dev.manifest_verify":("Verify claimed SHA-256 manifests; compares supplied digests and does not read files",{"expected":[["a.txt","0"*64]],"observed":[["a.txt","0"*64]]})
}
SPECS.update({
 "dev.patch_lines":("Apply exact non-overlapping zero-based line hunks to supplied lines; no file writes, fuzzy matching or code execution",{"source":["a"],"hunks":[{"start":0,"remove":["a"],"insert":["b"]}]}),
 "dev.declaration_diff":("Compare supplied scoped dependency declarations, treating constraints as opaque strings; no dependency resolution",{"before":[["runtime","a","^1"]],"after":[["runtime","a","^2"]]}),
 "dev.api_contract_diff":("Compare supplied public symbol kinds and opaque signatures; flags removals or changes for review, not semantic compatibility proof",{"before":[["a","function","()"]],"after":[["a","function","(x)"]]})
})
def line(v):
    check(type(v)is str and len(v)<=512 and all(c=='\t' or 32<=ord(c)<127 for c in v),"Expected bounded ASCII line")
    return v
def lines(v):return [line(x) for x in seq(v)]
def declarations(v):
    out={}
    for r in seq(v):
        check(type(r)is list and len(r)==3)
        scope,n,c=r;check(scope in ('runtime','dev','peer','optional'))
        k=(scope,name(n));check(k not in out,"Duplicate scoped dependency")
        out[k]=string(c,256)
    return out
def patch_lines(a):
    src=lines(a['source']);out=[];cursor=0;last=-1;removed=inserted=0
    for h in seq(a['hunks'],64):
        check(type(h)is dict and set(h)=={'start','remove','insert'})
        start=h['start'];old=lines(h['remove']);new=lines(h['insert'])
        check(type(start)is int and cursor<=start<=len(src) and start>last and start+len(old)<=len(src) and (old or new),"Invalid/overlapping hunk")
        check(src[start:start+len(old)]==old,"Exact source mismatch")
        out.extend(src[cursor:start]);out.extend(new);cursor=start+len(old);last=start;removed+=len(old);inserted+=len(new)
        check(len(out)<=512,"Output line cap")
    out.extend(src[cursor:]);check(len(out)<=512 and sum(len(x)+1 for x in out)<=32768,"Output cap")
    return {'lines':out,'removed':removed,'inserted':inserted}
# Canonical lowercase numeric PEP 440 subset: no aliases or arbitrary specifiers.
PEP440=re.compile(r'(?:(0|[1-9][0-9]*)!)?((?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){0,11})(?:(a|b|rc)(0|[1-9][0-9]*))?(?:\.post(0|[1-9][0-9]*))?(?:\.dev(0|[1-9][0-9]*))?(?:\+([a-z0-9]+(?:\.[a-z0-9]+)*))?')
def pep440(v):
    m=PEP440.fullmatch(string(v,256));check(m is not None,"Canonical lowercase PEP 440 subset required")
    epoch,rel,pre,pn,post,dev,local=m.groups()
    # Numeric local components normalize leading zeros just as Python packaging.
    loc=[] if local is None else [(1,len(x.lstrip('0') or '0'),x.lstrip('0') or '0') if x.isdigit() else (0,0,x) for x in local.split('.')]
    n=lambda x:(len(x),x)
    rel=rel.split('.');rel+=['0']*(12-len(rel))
    prekey=(-1,) if pre is None and post is None and dev is not None else (3,) if pre is None else (('a','b','rc').index(pre),n(pn))
    return (n(epoch or '0'),tuple(n(x) for x in rel),prekey,(-1,) if post is None else (0,n(post)),(1,) if dev is None else (0,n(dev)),tuple(loc))
PNAME=re.compile(r'[A-Za-z0-9](?:[A-Za-z0-9._-]{0,126}[A-Za-z0-9])?')
def normalize_project(x):
    check(PNAME.fullmatch(x) is not None,"Invalid project or extra name")
    return re.sub(r'[-_.]+','-',x).lower()
def pinned_requirements(a):
    out=[];seen=set();ignored=0
    for raw in lines(a['lines']):
        raw=raw.strip(' \t')
        if not raw or raw.startswith('#'):ignored+=1;continue
        m=re.fullmatch(r'([A-Za-z0-9._-]+)(?:\[([A-Za-z0-9._-]+(?:,[A-Za-z0-9._-]+)*)\])?==([^ \t]+)',raw)
        check(m is not None,"Only exact pinned requirements, no URLs, options or markers")
        n=normalize_project(m[1]);v=m[3];pep440(v)
        extras=[] if m[2] is None else [normalize_project(x) for x in m[2].split(',')]
        check(len(set(extras))==len(extras) and n not in seen,"Duplicate normalized project or extra")
        seen.add(n);out.append({'project':n,'extras':sorted(extras),'version':v})
    return {'pins':out,'ignored_lines':ignored}
def conflict_core(a):
    vs=seq(a['versions']);req=seq(a['requirements'],32);check(type(a['include_prerelease']) is bool)
    for v in vs:version(v)
    check(len(set(vs))==len(vs),"Duplicate candidate version")
    seen=set();clauses=[]
    for r in req:
        check(type(r)is list and len(r)==2);n,c=name(r[0]),r[1];constraint(c)
        check((n,c) not in seen,"Duplicate constraint");seen.add((n,c));clauses.append((n,c))
    cand=[v for v in vs if a['include_prerelease'] or not version(v)[1]]
    # Cache each explicit predicate, only finite supplied candidate witnesses.
    valid=[{v for v in cand if passes(v,c)} for _,c in clauses]
    def feasible(ids):
        result=set(cand)
        for i in ids:result.intersection_update(valid[i])
        return result
    ids=list(range(len(clauses)));match=feasible(ids)
    if not cand:return {'status':'NO_CANDIDATES','selected':None,'matching':[],'conflict_core':[]}
    if match:
        mm=sorted(match,key=cmp_to_key(lambda x,y:cmp(y,x) or sign(x,y)))
        return {'status':'MATCHED','selected':mm[0],'matching':mm,'conflict_core':[]}
    for i in ids[:]:
        test=[j for j in ids if i!=j]
        if not feasible(test):ids=test
    return {'status':'NO_MATCH_IN_SUPPLIED_SET','selected':None,'matching':[],'conflict_core':[list(clauses[i]) for i in ids]}
def parse_hunks(a):
    src=lines(a['lines']);hunks=[];cursor=0;delta=0;removed=added=0;i=0;last=-1
    rule=re.compile(r'@@ -(0|[1-9][0-9]{0,5})(?:,(0|[1-9][0-9]{0,5}))? \+(0|[1-9][0-9]{0,5})(?:,(0|[1-9][0-9]{0,5}))? @@(?: [ -~]{0,200})?')
    while i<len(src):
        m=rule.fullmatch(src[i]);check(m is not None,"Expected single-file hunk header");i+=1
        old,oc,new,nc=int(m[1]),int(m[2] or '1'),int(m[3]),int(m[4] or '1')
        oldstart=old if oc==0 else old-1;newstart=new if nc==0 else new-1
        check(0<=oldstart<=256 and 0<=newstart<=512 and 0<=oc<=256 and 0<=nc<=256 and oldstart>=cursor and oldstart>last and newstart==oldstart+delta and len(hunks)<64,"Invalid or overlapping hunk coordinates")
        before=[];after=[];r=ad=0
        while len(before)<oc or len(after)<nc:
            check(i<len(src) and len(src[i])>0 and src[i][0] in ' +-',"Bad hunk line");lead=src[i][0];line_=src[i][1:];i+=1
            if lead in ' -':before.append(line_)
            if lead in ' +':after.append(line_)
            if lead=='-':r+=1
            if lead=='+':ad+=1
            check(len(before)<=oc and len(after)<=nc,"Hunk header counts do not match")
        check(r+ad>0,"Empty change");cursor=oldstart+oc;last=oldstart;delta+=nc-oc;removed+=r;added+=ad
        hunks.append({'start':oldstart,'remove':before,'insert':after})
    check(len(hunks)>0,"No hunks")
    return {'hunks':hunks,'changed_removed':removed,'changed_added':added,'line_delta':delta}
def portable_paths(a):
    seen={}; dirs={};invalid=[]
    for i,v in enumerate(seq(a['paths'])):
        check(type(v)is str and 0<len(v)<=256 and all(32<=ord(c)<127 for c in v),"Bounded ASCII path required")
        parts=v.split('/')
        if any(not re.fullmatch(r'[A-Za-z0-9_. -]{1,100}',p) or p in ('.','..') or p.endswith((' ','.')) or p.split('.')[0].upper() in {'CON','PRN','AUX','NUL',*(f'COM{i}' for i in range(1,10)),*(f'LPT{i}' for i in range(1,10))} for p in parts):
            invalid.append(i);continue
        key=v.lower();seen.setdefault(key,[]).append(i)
        for n in range(1,len(parts)):
            orig='/'.join(parts[:n]);dirs.setdefault(orig.lower(),{}).setdefault(orig,[]).append(i)
    collisions=[g for _,g in sorted(seen.items()) if len(g)>1]
    prefix=[]
    for k in sorted(seen):
        parts=k.split('/')
        for i in range(1,len(parts)):
            parent='/'.join(parts[:i])
            if parent in seen:prefix.append([seen[parent][0],seen[k][0]])
    directory_aliases=[list(g.values()) for _,g in sorted(dirs.items()) if len(g)>1]
    return {'portable':not(invalid or collisions or prefix or directory_aliases),'invalid_indices':invalid,'case_or_duplicate_groups':collisions,'file_directory_conflicts':prefix,'directory_case_conflicts':directory_aliases}

SPECS.update({'dev.pep440_compare': ('Compare canonical lowercase PEP 440 versions including epochs/pre/post/dev/local labels; no package install.', {'left': '1.0.dev1', 'right': '1.0a1'}), 'dev.pinned_requirements_parse': ('Parse exact pinned Python package requirements with normalized names and extras; refuse URLs, executable options and markers.', {'lines': ['# lock', 'Some_Pkg[test]==1.2.0']}), 'dev.semver_conflict_core': ('Return a candidate-relative irreducible constraint conflict or highest observed matching SemVer; never infer unsatisfiable beyond supplied versions.', {'versions': ['1.0.0', '2.0.0'], 'requirements': [['app', '<2.0.0'], ['worker', '>=2.0.0']], 'include_prerelease': False}), 'dev.unified_hunk_parse': ('Parse exact bounded single-file unified diff hunks into in-memory patch_lines input; validate header counts and offsets, no paths or writes.', {'lines': ['@@ -1,2 +1,2 @@', ' a', '-old', '+new']}), 'dev.path_portability_audit': ('Audit supplied ASCII relative bundle file names for Windows reserved names, case aliases, traversal and file/directory conflicts; does not read paths.', {'paths': ['Dir/file.txt', 'dir/FILE.txt', 'AUX.txt']})})
SPECS.update({
 "dev.pep440_select":("Select supplied canonical PEP 440 versions by explicit total-order comparators; not pip specifier or dependency resolution",{"versions":["1.0","1.1"],"constraints":[">=1.0"],"include_prerelease":False}),
 "dev.dependency_impact":("Trace reverse impact in supplied exact package dependency graph with selected scopes and deterministic shortest witness; no package retrieval",{"packages":["app","lib"],"dependencies":[["app","lib","runtime"]],"changed":["lib"],"scopes":["runtime"]}),
 "dev.patch_verify":("Verify an exact in-memory line patch against independently supplied expected output; returns mismatch index, no raw source or writes",{"source":["a"],"hunks":[{"start":0,"remove":["a"],"insert":["b"]}],"expected":["b"]})
})
def pep_select(a):
    vs=seq(a['versions']);cs=seq(a['constraints'],32);check(type(a['include_prerelease']) is bool)
    parsed={}
    for v in vs:
        key=pep440(v);check(v not in parsed,"Duplicate candidate version");parsed[v]=key
    clauses=[]
    for c in cs:
        m=re.fullmatch(r'(<=|>=|=|<|>)(.+)',string(c));check(m is not None,"Explicit total-order comparator required")
        clauses.append((m[1],pep440(m[2])))
    def accepts(v):
        m=PEP440.fullmatch(v)
        if not a['include_prerelease'] and (m[3] is not None or m[6] is not None):return False
        return all({'<':n<0,'<=':n<=0,'=':n==0,'>=':n>=0,'>':n>0}[op] for op,k in clauses for n in [sign(parsed[v],k)])
    matching=sorted((v for v in vs if accepts(v)),key=cmp_to_key(lambda x,y:sign(parsed[y],parsed[x]) or sign(x,y)))
    return {'selected':matching[0] if matching else None,'matching':matching}
def dependency_impact(a):
    pk=[name(x) for x in seq(a['packages'])];changed=[name(x) for x in seq(a['changed'])];scopes=seq(a['scopes'],4)
    check(pk and len(set(pk))==len(pk) and changed and len(set(changed))==len(changed) and set(changed)<=set(pk),"Invalid package or changed identities")
    check(scopes and all(type(x)is str and x in ('runtime','dev','peer','optional') for x in scopes) and len(set(scopes))==len(scopes),"Invalid scope set")
    rev={k:set() for k in pk};seen=set()
    for r in seq(a['dependencies']):
        check(type(r)is list and len(r)==3);consumer,dependency,scope=name(r[0]),name(r[1]),r[2]
        check(consumer in rev and dependency in rev and type(scope)is str and scope in ('runtime','dev','peer','optional'),"Invalid dependency endpoint or scope")
        edge=(consumer,dependency,scope);check(edge not in seen,"Duplicate scoped edge");seen.add(edge)
        if scope in scopes:rev[dependency].add(consumer)
    queue=sorted(changed);w={x:(0,None,x) for x in queue}
    for dep in queue:
        distance,_,root=w[dep]
        for consumer in sorted(rev[dep]):
            if consumer not in w:w[consumer]=(distance+1,dep,root);queue.append(consumer)
    return {'affected':[{'package':k,'distance':w[k][0],'via':w[k][1],'root':w[k][2]} for k in sorted(w)],'unaffected':sorted(set(pk)-w.keys())}
def patch_verify(a):
    expected=lines(a['expected']);actual=patch_lines({'source':a['source'],'hunks':a['hunks']});got=actual['lines']
    mismatch=next((i for i,(x,y) in enumerate(zip(got,expected)) if x!=y),None)
    if mismatch is None and len(got)!=len(expected):mismatch=min(len(got),len(expected))
    return {'matches':mismatch is None,'first_mismatch':mismatch,'actual_lines':len(got),'expected_lines':len(expected),'removed':actual['removed'],'inserted':actual['inserted']}
SPECS.update({'dev.npm_range_select':('Select supplied strict SemVer versions by bounded npm range subset (OR, caret, tilde, wildcard/partial, full hyphen/comparators); default prerelease admission, no package resolution.',{'versions':['1.2.3','1.9.0','2.0.0'],'range':'^1.2.3'})})
def npm_range_select(a):
    """Bounded strict subset of npm ranges; default prerelease rules."""
    versions=seq(a['versions']);check(len(set(versions))==len(versions),"Duplicate candidate")
    for v in versions:version(v)
    expr=string(a['range'],512);groups=[]
    def expand(t):
        if t=="*":return []
        m=re.fullmatch(r'(0|[1-9][0-9]*)(?:\.(0|[1-9][0-9]*)(?:\.[xX*])?|\.[xX*](?:\.[xX*])?)?',t)
        if m:
            x,y=m[1],m[2]
            lo=f"{x}.{y or '0'}.0"
            hi=f"{x}.{int(y)+1}.0-0" if y is not None else f"{int(x)+1}.0.0-0"
            return [('>=',lo),('<',hi)]
        m=re.fullmatch(r'(<=|>=|=|<|>|\^|~)?(.+)',t);check(m is not None)
        op,v=m[1] or '=',m[2];(x,y,z),_=version(v)
        if op=="~":return [('>=',v),('<',f"{x}.{int(y)+1}.0-0")]
        if op=="^":
            hi=f"{int(x)+1}.0.0-0" if x!='0' else f"0.{int(y)+1}.0-0" if y!='0' else f"0.0.{int(z)+1}-0"
            return [('>=',v),('<',hi)]
        return [(op,v)]
    for group in expr.split('||'):
        group=group.strip();check(group,"Empty range branch")
        tokens=group.split();check(len(tokens)<=16)
        if len(tokens)==3 and tokens[1]=='-':
            version(tokens[0]);version(tokens[2]);clauses=[('>=',tokens[0]),('<=',tokens[2])]
        else:
            clauses=[c for t in tokens for c in expand(t)]
        for op,t in clauses:version(t)
        groups.append(clauses)
    check(len(groups)<=8)
    def matches(v):
        core,pre=version(v)
        for group,clauses in zip(expr.split('||'),groups):
            explicit=[]
            for token in group.split():
                raw=re.sub(r'^(?:<=|>=|=|<|>|\^|~)','',token)
                if SEMVER.fullmatch(raw):explicit.append(version(raw))
            if pre and not any(c==core and p for c,p in explicit):continue
            if all(passes(v,op+t) for op,t in clauses):return True
        return False
    matching=sorted((v for v in versions if matches(v)),key=cmp_to_key(lambda x,y:cmp(y,x) or sign(x,y)))
    return {'selected':matching[0] if matching else None,'matching':matching}


# Bounded canonical SRI metadata subset. No URLs, files, or code execution.
SRI_LENGTHS={"sha256":32,"sha384":48,"sha512":64}
def sri_decode(v,limit):
    check(type(v)is str and len(v)<=limit and re.fullmatch(r"[A-Za-z0-9+/]*={0,2}",v) is not None,"Invalid canonical base64")
    try:raw=base64.b64decode(v,validate=True)
    except (ValueError,binascii.Error):raise Refused("Invalid canonical base64") from None
    check(base64.b64encode(raw).decode("ascii")==v,"Invalid canonical base64")
    return raw
def sri_tokens(v):
    v=string(v,2048);tokens=v.split(" ");check(1<=len(tokens)<=16 and all(tokens),"Invalid SRI token count or separators")
    groups={}
    for token in tokens:
        m=re.fullmatch(r"(sha256|sha384|sha512)-(.+)",token);check(m is not None,"Only SHA-256/384/512 SRI tokens supported")
        algorithm,encoded=m.groups();check(len(sri_decode(encoded,88))==SRI_LENGTHS[algorithm],"Incorrect digest length")
        group=groups.setdefault(algorithm,set());check(encoded not in group,"Duplicate SRI token");group.add(encoded)
    strongest=max(groups,key=lambda k:SRI_LENGTHS[k])
    return groups,strongest
def sri_verify(a):
    raw=sri_decode(a["bytes_base64"],16000);groups,strongest=sri_tokens(a["integrity"])
    actual=base64.b64encode(hashlib.new(strongest,raw).digest()).decode("ascii")
    return {"algorithm":strongest,"computed_integrity":strongest+"-"+actual,"matched":actual in groups[strongest],"strongest_candidates":len(groups[strongest]),"bytes":len(raw),"authenticity_proven":False}
def sri_compare(a):
    x,l=sri_tokens(a["before"]);y,r=sri_tokens(a["after"])
    shared={k:len(x[k]&y[k]) for k in sorted(x.keys()&y.keys())}
    outcome="STRENGTH_CHANGED" if l!=r else "STRONGEST_DIGEST_INTERSECTION" if shared.get(l,0) else "STRONGEST_DIGEST_DISJOINT"
    return {"comparison":outcome,"before_strongest":l,"after_strongest":r,"strength_downgrade":SRI_LENGTHS[r]<SRI_LENGTHS[l],"shared_digest_counts":shared,"metadata_only":True,"authenticity_proven":False}
SPECS.update({
 "dev.sri_verify":("Verify supplied canonical base64 bytes against strongest SHA-256/384/512 SRI digest tokens; no file retrieval or authenticity claim.",{"bytes_base64":"aGk=","integrity":"sha256-j0NDRmSPa5bfid2pAcUXaxCm2Dlh3TwayItZstwyeqQ="}),
 "dev.sri_compare":("Compare supplied canonical SRI metadata for strongest digest overlap or algorithm downgrade; no content verification.",{"before":"sha256-j0NDRmSPa5bfid2pAcUXaxCm2Dlh3TwayItZstwyeqQ=","after":"sha256-j0NDRmSPa5bfid2pAcUXaxCm2Dlh3TwayItZstwyeqQ="})
})


SPECS.update({
 "dev.lock_closure":("Audit supplied exact package lock graph from explicit roots and dependency scopes: reachable, orphans, missing targets and deterministic shortest witnesses. No install or resolution.",{"packages":["app@1","lib@2"],"roots":["app@1"],"dependencies":[["app@1","lib@2","runtime"],["lib@2","missing@1","optional"]],"scopes":["runtime","optional"]}),
 "dev.semver_change":("Classify supplied strict SemVer transition by precedence direction, first changed core component, prerelease and build metadata; no compatibility guarantee.",{"before":"1.2.3-rc.1","after":"1.2.3"})
})
def lock_closure(a):
    pk=[name(x) for x in seq(a["packages"])];roots=[name(x) for x in seq(a["roots"])];scopes=seq(a["scopes"],4)
    check(pk and len(set(pk))==len(pk) and roots and len(set(roots))==len(roots) and set(roots)<=set(pk),"Invalid package or root identities")
    check(scopes and all(type(x)is str and x in ("runtime","dev","peer","optional") for x in scopes) and len(set(scopes))==len(scopes),"Invalid scope set")
    adjacency={x:[] for x in pk};seen=set();missing=[]
    for row in seq(a["dependencies"]):
        check(type(row)is list and len(row)==3);src,dst,scope=name(row[0]),name(row[1]),row[2]
        check(src in adjacency and type(scope)is str and scope in ("runtime","dev","peer","optional"),"Invalid dependency source or scope")
        edge=(src,dst,scope);check(edge not in seen,"Duplicate dependency edge");seen.add(edge)
        if scope in scopes:adjacency[src].append((dst,scope))
    q=sorted(roots);w={x:(0,None,x) for x in q}
    for src in q:
        distance,_,root=w[src]
        for dst,scope in sorted(adjacency[src]):
            if dst not in adjacency:missing.append({"consumer":src,"dependency":dst,"scope":scope,"root":root,"distance":distance+1})
            elif dst not in w:w[dst]=(distance+1,src,root);q.append(dst)
    missing.sort(key=lambda x:(x["consumer"],x["dependency"],x["scope"]))
    return {"reachable":[{"package":k,"distance":w[k][0],"via":w[k][1],"root":w[k][2]} for k in sorted(w)],"unreachable":sorted(set(pk)-w.keys()),"missing":missing,"all_reachable_selected_targets_present":not missing}
def semver_change(a):
    b,c=a["before"],a["after"];x,p=version(b);y,q=version(c)
    order=cmp(b,c);field=next((label for label,u,v in zip(("major","minor","patch"),x,y) if u!=v),None)
    before_build=b.split("+",1)[1] if "+" in b else None;after_build=c.split("+",1)[1] if "+" in c else None
    return {"direction":"UPGRADE" if order<0 else "DOWNGRADE" if order>0 else "SAME_PRECEDENCE",
            "core_change":field or "none","prerelease_changed":p!=q,"before_prerelease":bool(p),"after_prerelease":bool(q),
            "build_changed":before_build!=after_build,"exact_identity":b==c,"compatibility_proven":False}

SPECS.update({
 "dev.checksum_list_parse":("Parse a supplied bounded GNU SHA-256 or SHA-512 checksum listing with strict normalized relative ASCII paths. No file access or digest verification.",{"algorithm":"sha256","lines":["0"*64+"  artifact.txt"]}),
 "dev.lock_version_inventory":("Group supplied package occurrences by exact name and SemVer across normalized relative locations, including multiple versions and same-version integrity disagreements. Metadata only.",{"entries":[["node_modules/a","a","1.0.0","sha512-one"],["node_modules/b/node_modules/a","a","2.0.0","sha512-two"]]})
})
def checksum_list(a):
    alg=a["algorithm"];check(type(alg)is str and alg in ("sha256","sha512"),"Unsupported checksum algorithm")
    width=64 if alg=="sha256" else 128
    records={}
    for raw in seq(a["lines"]):
        raw=line(raw);m=re.fullmatch(r"([A-Fa-f0-9]{"+str(width)+r"}) ([ *])(.+)",raw)
        check(m is not None,"Malformed GNU checksum record")
        path=filepath(m[3]);check(path not in records,"Duplicate path")
        records[path]={"path":path,"digest":m[1].lower(),"mode":"binary" if m[2]=="*" else "text"}
    return {"algorithm":alg,"entries":[records[k] for k in sorted(records)],"count":len(records),"bytes_verified":False}

def lock_inventory(a):
    locations=set();groups={}
    for row in seq(a["entries"]):
        check(type(row)is list and len(row)==4,"Expected location/name/version/integrity tuple")
        location=filepath(row[0]);pkg=name(row[1]);v=string(row[2]);version(v);integrity=string(row[3],512)
        check(location not in locations,"Duplicate package location");locations.add(location)
        groups.setdefault(pkg,{}).setdefault(v,[]).append((location,integrity))
    packages=[];disagreements=[]
    for pkg,vs in sorted(groups.items()):
        versions=[]
        for v,occ in sorted(vs.items(),key=cmp_to_key(lambda x,y:cmp(x[0],y[0]) or sign(x[0],y[0]))):
            digests=sorted({h for _,h in occ})
            versions.append({"version":v,"locations":sorted(p for p,_ in occ),"integrities":digests})
            if len(digests)>1:disagreements.append({"name":pkg,"version":v,"integrities":digests})
        packages.append({"name":pkg,"versions":versions})
    return {"occurrences":len(locations),"packages":packages,"multiple_exact_versions":[p["name"] for p in packages if len(p["versions"])>1],"same_version_integrity_disagreements":disagreements,"bytes_verified":False}

SPECS.update({"dev.openapi_skeleton":('Generate a bounded OpenAPI 3.1 JSON skeleton from supplied HTTP endpoint contracts, parameter and object field declarations; no server, network, auth implementation or code execution.',{'title': 'Inventory API', 'version': '1.0.0', 'endpoints': [{'method': 'GET', 'path': '/items/{id}', 'operation_id': 'getItem', 'summary': 'Read one item', 'parameters': [{'name': 'id', 'in': 'path', 'type': 'string', 'required': True}], 'request_fields': [], 'response_status': 200, 'response_fields': [{'name': 'id', 'type': 'string', 'required': True}, {'name': 'quantity', 'type': 'integer', 'required': True}]}]})})
OPENAPI_SKELETON_SCHEMA={'type': 'object', 'properties': {'title': {'type': 'string', 'minLength': 1, 'maxLength': 120}, 'version': {'type': 'string', 'minLength': 1, 'maxLength': 64}, 'endpoints': {'type': 'array', 'items': {'type': 'object', 'properties': {'method': {'type': 'string', 'enum': ['GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'HEAD', 'OPTIONS']}, 'path': {'type': 'string', 'minLength': 1, 'maxLength': 256}, 'operation_id': {'type': 'string', 'minLength': 1, 'maxLength': 64}, 'summary': {'type': 'string', 'minLength': 1, 'maxLength': 160}, 'parameters': {'type': 'array', 'items': {'type': 'object', 'properties': {'name': {'type': 'string', 'minLength': 1, 'maxLength': 64}, 'type': {'type': 'string', 'enum': ['string', 'integer', 'number', 'boolean']}, 'required': {'type': 'boolean'}, 'in': {'type': 'string', 'enum': ['path', 'query']}}, 'required': ['name', 'type', 'required', 'in'], 'additionalProperties': False}, 'maxItems': 16}, 'request_fields': {'type': 'array', 'items': {'type': 'object', 'properties': {'name': {'type': 'string', 'minLength': 1, 'maxLength': 64}, 'type': {'type': 'string', 'enum': ['string', 'integer', 'number', 'boolean']}, 'required': {'type': 'boolean'}}, 'required': ['name', 'type', 'required'], 'additionalProperties': False}, 'maxItems': 24}, 'response_status': {'type': 'integer', 'enum': [200, 201, 202, 204]}, 'response_fields': {'type': 'array', 'items': {'type': 'object', 'properties': {'name': {'type': 'string', 'minLength': 1, 'maxLength': 64}, 'type': {'type': 'string', 'enum': ['string', 'integer', 'number', 'boolean']}, 'required': {'type': 'boolean'}}, 'required': ['name', 'type', 'required'], 'additionalProperties': False}, 'maxItems': 24}}, 'required': ['method', 'path', 'operation_id', 'summary', 'parameters', 'request_fields', 'response_status', 'response_fields'], 'additionalProperties': False}, 'minItems': 1, 'maxItems': 32}}, 'required': ['title', 'version', 'endpoints'], 'additionalProperties': False}
API_ID=re.compile(r"[A-Za-z][A-Za-z0-9_]{0,63}")
API_METHODS={"GET","POST","PUT","PATCH","DELETE","HEAD","OPTIONS"}
API_TYPES={"string","integer","number","boolean"}
API_BODY_METHODS={"POST","PUT","PATCH"}
def api_id(v):
    v=string(v,64);check(API_ID.fullmatch(v) is not None and v.lower() not in {"__proto__","constructor","prototype"},"Invalid API identifier")
    return v
def api_text(v,n):
    v=string(v,n);check(bool(v.strip()),"Empty documentation text");return v
def api_path(v):
    v=string(v,256);check(v.startswith("/") and (v=="/" or not v.endswith("/")),"Expected normalized absolute URL path")
    if v=="/":return v,[],v
    variables=[];shape=[]
    for seg in v[1:].split("/"):
        m=re.fullmatch(r"\{([A-Za-z][A-Za-z0-9_]{0,63})\}",seg)
        if m:
            n=api_id(m[1]);check(n not in variables,"Repeated path variable");variables.append(n);shape.append("{}")
        else:
            check(re.fullmatch(r"[A-Za-z0-9._~-]{1,100}",seg) is not None and seg not in (".",".."),"Invalid literal path segment")
            shape.append(seg)
    return v,variables,"/"+"/".join(shape)
def api_fields(rows):
    props={};required=[]
    for f in seq(rows,24):
        fields(f,("name","type","required"));n=api_id(f["name"]);t=f["type"]
        check(type(t)is str and t in API_TYPES and type(f["required"])is bool and n not in props,"Invalid field declaration")
        props[n]={"type":t}
        if f["required"]:required.append(n)
    return {"type":"object","properties":{n:props[n] for n in sorted(props)},"required":sorted(required),"additionalProperties":False}
def openapi_skeleton(a):
    title=api_text(a["title"],120);v=api_text(a["version"],64);version(v);paths={};shapes={};opids=set();count=0
    for row in seq(a["endpoints"],32):
        fields(row,("method","path","operation_id","summary","parameters","request_fields","response_status","response_fields"))
        method=row["method"];check(type(method)is str and method in API_METHODS,"Invalid HTTP method")
        path,variables,shape=api_path(row["path"]);oid=api_id(row["operation_id"]);summary=api_text(row["summary"],160)
        check(oid not in opids,"Duplicate operation identity");opids.add(oid)
        check(shape not in shapes or shapes[shape]==path,"Ambiguous templated path names");shapes[shape]=path
        bucket=paths.setdefault(path,{});check(method.lower() not in bucket,"Duplicate method/path")
        params=[];seen=set();actual=[]
        for f in seq(row["parameters"],16):
            fields(f,("name","in","type","required"));n=api_id(f["name"]);where=f["in"];t=f["type"];req=f["required"]
            check(type(where)is str and where in ("path","query") and type(t)is str and t in API_TYPES and type(req)is bool and (where,n) not in seen,"Invalid parameter declaration")
            seen.add((where,n))
            if where=="path":check(req is True,"Path parameters required");actual.append(n)
            params.append({"name":n,"in":where,"required":req,"schema":{"type":t}})
        check(set(actual)==set(variables),"Path variables and parameter declarations differ")
        request=api_fields(row["request_fields"]);response=api_fields(row["response_fields"])
        check(not request["properties"] or method in API_BODY_METHODS,"Request body unsupported for this skeleton method")
        code=row["response_status"];check(type(code) in (int,float) and code in (200,201,202,204),"Unsupported response status");code=int(code)
        check(not response["properties"] or code!=204 and method!="HEAD","No-content response cannot have fields")
        operation={"operationId":oid,"summary":summary,"parameters":sorted(params,key=lambda x:(x["in"],x["name"])),"responses":{str(code):{"description":{200:"OK",201:"Created",202:"Accepted",204:"No Content"}[code]}}}
        if request["properties"]:operation["requestBody"]={"required":bool(request["required"]),"content":{"application/json":{"schema":request}}}
        if response["properties"]:operation["responses"][str(code)]["content"]={"application/json":{"schema":response}}
        bucket[method.lower()]=operation;count+=1
    check(count>0,"At least one endpoint required")
    doc={"openapi":"3.1.0","info":{"title":title,"version":v},"paths":{p:{m:paths[p][m] for m in sorted(paths[p])} for p in sorted(paths)}}
    return {"document":doc,"operation_count":count,"path_count":len(paths),"scope":"STATIC_CONTRACT_SKELETON","server_started":False,"authentication_implemented":False}

SPECS.update({'dev.openapi_contract_diff': ('Compare two Pocket OpenAPI skeleton documents by operations, parameters, typed request/response fields and status; conservative review flags, no compatibility guarantee.', {'before': {'openapi': '3.1.0', 'info': {'title': 'Inventory API', 'version': '1.0.0'}, 'paths': {'/items/{id}': {'get': {'operationId': 'getItem', 'summary': 'Read one item', 'parameters': [{'name': 'id', 'in': 'path', 'required': True, 'schema': {'type': 'string'}}], 'responses': {'200': {'description': 'OK', 'content': {'application/json': {'schema': {'type': 'object', 'properties': {'id': {'type': 'string'}, 'quantity': {'type': 'integer'}}, 'required': ['id', 'quantity'], 'additionalProperties': False}}}}}}}}}, 'after': {'openapi': '3.1.0', 'info': {'title': 'Inventory API', 'version': '1.0.0'}, 'paths': {'/items/{id}': {'get': {'operationId': 'getItem', 'summary': 'Read one item', 'parameters': [{'name': 'id', 'in': 'path', 'required': True, 'schema': {'type': 'string'}}], 'responses': {'200': {'description': 'OK', 'content': {'application/json': {'schema': {'type': 'object', 'properties': {'id': {'type': 'string'}, 'quantity': {'type': 'integer'}}, 'required': ['id', 'quantity'], 'additionalProperties': False}}}}}}}}}}), 'dev.openapi_request_validate': ('Validate supplied in-memory path/query/body values against an exact Pocket OpenAPI skeleton operation; no HTTP request or server execution.', {'document': {'openapi': '3.1.0', 'info': {'title': 'Inventory API', 'version': '1.0.0'}, 'paths': {'/items/{id}': {'get': {'operationId': 'getItem', 'summary': 'Read one item', 'parameters': [{'name': 'id', 'in': 'path', 'required': True, 'schema': {'type': 'string'}}], 'responses': {'200': {'description': 'OK', 'content': {'application/json': {'schema': {'type': 'object', 'properties': {'id': {'type': 'string'}, 'quantity': {'type': 'integer'}}, 'required': ['id', 'quantity'], 'additionalProperties': False}}}}}}}}}, 'method': 'GET', 'path': '/items/{id}', 'path_parameters': {'id': '123'}, 'query_parameters': {}, 'body': None})})
API_REVIEW_SCHEMAS={'dev.openapi_contract_diff': {'type': 'object', 'properties': {'before': {'type': 'object'}, 'after': {'type': 'object'}}, 'required': ['before', 'after'], 'additionalProperties': False}, 'dev.openapi_request_validate': {'type': 'object', 'properties': {'document': {'type': 'object'}, 'method': {'type': 'string', 'enum': ['GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'HEAD', 'OPTIONS']}, 'path': {'type': 'string', 'maxLength': 256}, 'path_parameters': {'type': 'object'}, 'query_parameters': {'type': 'object'}, 'body': {'type': ['object', 'null']}}, 'required': ['document', 'method', 'path', 'path_parameters', 'query_parameters', 'body'], 'additionalProperties': False}}
def api_schema_fields(v):
    fields(v,("type","properties","required","additionalProperties"))
    check(v["type"]=="object" and v["additionalProperties"] is False and type(v["properties"])is dict,"Expected exact skeleton object schema")
    req=seq(v["required"],24);check(all(type(x)is str for x in req) and len(set(req))==len(req) and set(req)<=v["properties"].keys(),"Invalid required fields")
    out=[]
    for n,p in sorted(v["properties"].items()):
        fields(p,("type",));out.append({"name":n,"type":p["type"],"required":n in req})
    check(len(out)<=24,"Too many fields");return out
def api_content(v):
    fields(v,("application/json",));fields(v["application/json"],("schema",));return api_schema_fields(v["application/json"]["schema"])
def api_document(v):
    # Round-trip through the original generator, rejecting all unsupported OpenAPI features.
    fields(v,("openapi","info","paths"));check(v["openapi"]=="3.1.0");fields(v["info"],("title","version"))
    paths=v["paths"];check(type(paths)is dict and 1<=len(paths)<=32)
    rows=[]
    for path,methods in sorted(paths.items()):
        check(type(methods)is dict and 1<=len(methods)<=7)
        for method,op in sorted(methods.items()):
            check(method in {x.lower() for x in API_METHODS})
            fields(op,("operationId","summary","parameters","responses"),("requestBody",))
            params=[]
            for x in seq(op["parameters"],16):
                fields(x,("name","in","required","schema"));fields(x["schema"],("type",))
                params.append({"name":x["name"],"in":x["in"],"required":x["required"],"type":x["schema"]["type"]})
            req=[]
            if "requestBody" in op:
                b=op["requestBody"];fields(b,("required","content"));req=api_content(b["content"])
            res=op["responses"];check(type(res)is dict and len(res)==1)
            code,body=next(iter(res.items()));check(code in ("200","201","202","204"))
            fields(body,("description",),("content",));resp=api_content(body["content"]) if "content" in body else []
            rows.append({"method":method.upper(),"path":path,"operation_id":op["operationId"],"summary":op["summary"],"parameters":params,"request_fields":req,"response_status":int(code),"response_fields":resp})
    reconstructed=openapi_skeleton({"title":v["info"]["title"],"version":v["info"]["version"],"endpoints":rows})["document"]
    check(canonical(reconstructed)==canonical(v),"Document outside exact supported skeleton")
    return {(r["path"],r["method"]):r for r in rows}
def api_key(k):return {"path":k[0],"method":k[1]}
def api_field_map(row,kind):
    return {((f["in"]+":"+f["name"]) if kind=="parameters" else f["name"]):{"type":f["type"],"required":f["required"]} for f in row[kind]}
def api_contract_diff(a):
    l,r=api_document(a["before"]),api_document(a["after"]);changes=[];docs=[]
    for k in sorted(l.keys()&r.keys()):
        x,y=l[k],r[k];delta=[]
        for n in ("operation_id","response_status"):
            if x[n]!=y[n]:delta.append({"field":n,"before":x[n],"after":y[n]})
        for kind in ("parameters","request_fields","response_fields"):
            u,v=api_field_map(x,kind),api_field_map(y,kind)
            for key in sorted(u.keys()|v.keys()):
                if u.get(key)!=v.get(key):
                    delta.append({"field":kind,"name":key,"before":u.get(key),"after":v.get(key)})
        if delta:changes.append({**api_key(k),"changes":delta})
        if x["summary"]!=y["summary"]:docs.append(api_key(k))
    removed=[api_key(k) for k in sorted(l.keys()-r.keys())];added=[api_key(k) for k in sorted(r.keys()-l.keys())]
    return {"added_operations":added,"removed_operations":removed,"changed_operations":changes,"documentation_changed":docs,"review_required":bool(removed or changes),"compatibility_proven":False,"scope":"EXACT_SKELETON_CONTRACT_ONLY"}
def api_value_matches(v,t):
    if t=="string":return type(v)is str
    if t=="boolean":return type(v)is bool
    if t=="integer":return type(v) in (int,float) and abs(v)<=2**53-1 and v==int(v)
    return type(v) in (int,float) and abs(v)<=1e100 and math.isfinite(v)
def api_request_validate(a):
    rows=api_document(a["document"]);method=a["method"];path,_,_=api_path(a["path"])
    check(type(method)is str and method in API_METHODS)
    for name in ("path_parameters","query_parameters"):
        check(type(a[name])is dict and len(a[name])<=32);[api_id(k) for k in a[name]]
    body=a["body"];check(body is None or type(body)is dict and len(body)<=48)
    if body is not None:[api_id(k) for k in body]
    row=rows.get((path,method));issues=[]
    if row is None:issues.append({"location":"operation","name":None,"code":"UNKNOWN_OPERATION"})
    else:
        for location,actual,defs in [("path",a["path_parameters"],[p for p in row["parameters"] if p["in"]=="path"]),("query",a["query_parameters"],[p for p in row["parameters"] if p["in"]=="query"]),("body",body,row["request_fields"])]:
            if location=="body" and not defs:
                if actual is not None:issues.append({"location":location,"name":None,"code":"UNEXPECTED_BODY"})
                continue
            actual={} if actual is None else actual;mapping={f["name"]:f for f in defs}
            for k in sorted(mapping.keys()|actual.keys()):
                if k not in mapping:code="EXTRA"
                elif k not in actual:code="MISSING" if mapping[k]["required"] else None
                else:code=None if api_value_matches(actual[k],mapping[k]["type"]) else "TYPE"
                if code:issues.append({"location":location,"name":k,"code":code})
    return {"valid":not issues,"operation_found":row is not None,"operation_id":row["operation_id"] if row else None,"issues":issues,"request_dispatched":False,"scope":"IN_MEMORY_SKELETON_REQUEST_VALIDATION"}

SPECS.update({
 "dev.openapi_request_fixtures":("Generate deterministic synthetic positive and one-fault negative request fixtures for an exact Pocket OpenAPI skeleton operation, not HTTP calls.",{k:v for k,v in SPECS["dev.openapi_request_validate"][1].items() if k in ("document","method","path")}),
 "dev.openapi_fixture_regression":("Replay bounded synthetic request fixtures against a supplied exact Pocket OpenAPI skeleton and report changed validity expectations without HTTP calls.",{"document":SPECS["dev.openapi_request_validate"][1]["document"],"fixtures":[{"name":"baseline","expected_valid":True,"request":{k:v for k,v in SPECS["dev.openapi_request_validate"][1].items() if k!="document"}}]})
})
_FIXTURE_REQUEST_SCHEMA={"type":"object","required":["method","path","path_parameters","query_parameters","body"],"additionalProperties":False,"properties":{k:v for k,v in API_REVIEW_SCHEMAS["dev.openapi_request_validate"]["properties"].items() if k!="document"}}
API_REVIEW_SCHEMAS.update({
 "dev.openapi_request_fixtures":{"type":"object","properties":{k:v for k,v in API_REVIEW_SCHEMAS["dev.openapi_request_validate"]["properties"].items() if k in ("document","method","path")},"required":["document","method","path"],"additionalProperties":False},
 "dev.openapi_fixture_regression":{"type":"object","properties":{"document":{"type":"object"},"fixtures":{"type":"array","minItems":1,"maxItems":96,"items":{"type":"object","properties":{"name":{"type":"string","maxLength":100},"expected_valid":{"type":"boolean"},"request":_FIXTURE_REQUEST_SCHEMA},"required":["name","expected_valid","request"],"additionalProperties":False}}},"required":["document","fixtures"],"additionalProperties":False}
})
def request_fixtures(a):
    from copy import deepcopy
    rows=api_document(a["document"]);method=a["method"];path,_,_=api_path(a["path"])
    check(type(method)is str and method in API_METHODS and (path,method) in rows,"Unknown operation")
    row=rows[(path,method)]
    groups={"path_parameters":[p for p in row["parameters"] if p["in"]=="path"],"query_parameters":[p for p in row["parameters"] if p["in"]=="query"],"body":row["request_fields"]}
    values={"string":"example","integer":7,"number":1.5,"boolean":True}
    wrong={"string":7,"integer":"bad","number":"bad","boolean":"bad"}
    base={"method":method,"path":path}
    for g,defs in groups.items():base[g]={f["name"]:values[f["type"]] for f in defs} if g!="body" or defs else None
    fixtures=[]
    def add(name,valid,req):fixtures.append(dict(name=name,expected_valid=valid,request=req))
    add("baseline",True,deepcopy(base));minimal=deepcopy(base)
    for g,defs in groups.items():
        for f in sorted(defs,key=lambda f:f["name"]):
            n=f["name"];bad=deepcopy(base);bad[g][n]=wrong[f["type"]];add(g+"_wrong_type_"+n,False,bad)
            if f["required"]:
                bad=deepcopy(base);del bad[g][n];add(g+"_missing_"+n,False,bad)
            else:del minimal[g][n]
        bad=deepcopy(base)
        if bad[g] is None:bad[g]={}
        else:
            n="pocketUnexpected"
            while n in bad[g]:n+="X"
            bad[g][n]="unexpected"
        add(g+"_unexpected",False,bad)
    if minimal!=base:add("minimal",True,minimal)
    check(len(fixtures)<=96)
    return {"fixtures":fixtures,"count":len(fixtures),"operation_id":row["operation_id"],"request_dispatched":False,"scope":"SYNTHETIC_SINGLE_FAULT_REQUEST_FIXTURES"}
def fixture_regression(a):
    api_document(a["document"]);fixtures=seq(a["fixtures"],96);check(len(fixtures)>0)
    seen=set();results=[]
    for f in fixtures:
        fields(f,["name","expected_valid","request"]);n=string(f["name"],100);check(n not in seen and type(f["expected_valid"])is bool);seen.add(n)
        req=f["request"];fields(req,["method","path","path_parameters","query_parameters","body"])
        valid=api_request_validate({"document":a["document"],**req})
        results.append({"name":n,"expected_valid":f["expected_valid"],"observed_valid":valid["valid"],"matched":valid["valid"]==f["expected_valid"],"issues":valid["issues"]})
    failures=[r["name"] for r in results if not r["matched"]]
    return {"checked":len(results),"matched":len(results)-len(failures),"changed_expectations":failures,"results":results,"all_matched":not failures,"request_dispatched":False,"scope":"IN_MEMORY_SYNTHETIC_FIXTURE_REGRESSION"}

SPECS.update({
 "dev.config_profile_merge":("Merge supplied nonsecret flat scalar configuration layers in explicit order, preserving provenance and overwrite history; no filesystem or deployment.",{"layers":[{"name":"defaults","values":{"workers":2,"cache":False}},{"name":"production","values":{"workers":4}}]}),
 "dev.config_contract_validate":("Validate supplied nonsecret flat scalar config against strict type/range/enum and conditional allowed-value requirements; no execution.",{"config":{"workers":4,"cache":True,"mode":"production"},"fields":[{"name":"workers","type":"integer","required":True,"min":1,"max":16,"allowed":[]},{"name":"cache","type":"boolean","required":True,"min":None,"max":None,"allowed":[]},{"name":"mode","type":"string","required":True,"min":None,"max":None,"allowed":["development","production"]}],"rules":[{"when_key":"mode","when_value":"production","require_key":"cache","allowed_values":[True]}]})
})
_CONFIG_SCALAR={"type":["string","number","boolean"]}
_CONFIG_MAP={"type":"object","maxProperties":64,"additionalProperties":_CONFIG_SCALAR}
_CONFIG_FIELD={"type":"object","properties":{"name":{"type":"string"},"type":{"enum":["string","number","integer","boolean"]},"required":{"type":"boolean"},"min":{"type":["number","null"]},"max":{"type":["number","null"]},"allowed":{"type":"array","maxItems":32,"items":_CONFIG_SCALAR}},"required":["name","type","required","min","max","allowed"],"additionalProperties":False}
_CONFIG_RULE={"type":"object","properties":{"when_key":{"type":"string"},"when_value":_CONFIG_SCALAR,"require_key":{"type":"string"},"allowed_values":{"type":"array","minItems":1,"maxItems":32,"items":_CONFIG_SCALAR}},"required":["when_key","when_value","require_key","allowed_values"],"additionalProperties":False}
API_REVIEW_SCHEMAS.update({
 "dev.config_profile_merge":{"type":"object","properties":{"layers":{"type":"array","minItems":1,"maxItems":16,"items":{"type":"object","properties":{"name":{"type":"string"},"values":_CONFIG_MAP},"required":["name","values"],"additionalProperties":False}}},"required":["layers"],"additionalProperties":False},
 "dev.config_contract_validate":{"type":"object","properties":{"config":_CONFIG_MAP,"fields":{"type":"array","minItems":1,"maxItems":64,"items":_CONFIG_FIELD},"rules":{"type":"array","maxItems":64,"items":_CONFIG_RULE}},"required":["config","fields","rules"],"additionalProperties":False}
})
def config_key(v):
    v=api_id(v)
    collapsed=v.lower().replace("_","")
    check(not any(x in collapsed for x in ("password","secret","credential","apikey","accesstoken","refreshtoken","privatekey","authorization")) and collapsed!="token","Nonsecret configuration only")
    return v
def config_scalar(v):
    check(type(v)is bool or type(v)is str and len(v)<=128 and all(32<=ord(c)<127 for c in v) or type(v) in (int,float) and math.isfinite(v) and abs(v)<=1e12,"Expected bounded nonsecret scalar")
    return v
def config_map(v):
    check(type(v)is dict and len(v)<=64);return {config_key(k):config_scalar(x) for k,x in v.items()}
def config_equal(a,b):
    return type(a)is bool and type(b)is bool and a==b or type(a)is str and type(b)is str and a==b or type(a) in (int,float) and type(b) in (int,float) and a==b
def config_merge(a):
    layers=seq(a["layers"],16);check(bool(layers));merged={};origins={};overrides=[];seen=set()
    for layer in layers:
        fields(layer,["name","values"]);n=api_id(layer["name"]);check(n not in seen,"Duplicate layer name");seen.add(n)
        vals=config_map(layer["values"])
        for k in sorted(vals):
            if k in merged:overrides.append({"key":k,"from":origins[k],"to":n,"changed":not config_equal(merged[k],vals[k])})
            merged[k]=vals[k];origins[k]=n
        check(len(merged)<=64)
    return {"merged":merged,"origins":origins,"overrides":overrides,"layers":[x["name"] for x in layers],"applied":False,"scope":"IN_MEMORY_NONSECRET_CONFIG"}
def config_contract(a):
    vals=config_map(a["config"]);defs={};issues=[]
    def typed(v,t):return api_value_matches(v,t)
    def list_values(v,t,nonempty=False):
        v=seq(v,32);check(not nonempty or bool(v))
        for i,x in enumerate(v):config_scalar(x);check(typed(x,t) and not any(config_equal(x,y) for y in v[:i]))
        return v
    for f in seq(a["fields"],64):
        fields(f,["name","type","required","min","max","allowed"]);n=config_key(f["name"]);t=f["type"];lo,hi=f["min"],f["max"]
        check(n not in defs and t in ("string","integer","number","boolean") and type(f["required"])is bool)
        check((lo is None or t in ("integer","number") and type(lo) in (int,float) and math.isfinite(lo) and abs(lo)<=1e12) and (hi is None or t in ("integer","number") and type(hi) in (int,float) and math.isfinite(hi) and abs(hi)<=1e12) and (lo is None or hi is None or lo<=hi))
        list_values(f["allowed"],t);defs[n]=f
    check(bool(defs))
    def issue(n,c,i=None):issues.append({"key":n,"code":c,"rule_index":i})
    for k in sorted(vals.keys()|defs.keys()):
        if k not in defs:issue(k,"UNKNOWN")
        else:
            f=defs[k];t=f["type"]
            if k not in vals:
                if f["required"]:issue(k,"MISSING")
            elif not typed(vals[k],t):issue(k,"TYPE")
            else:
                v=vals[k];lo,hi=f["min"],f["max"]
                if lo is not None and v<lo or hi is not None and v>hi:issue(k,"RANGE")
                if f["allowed"] and not any(config_equal(v,x) for x in f["allowed"]):issue(k,"ENUM")
    for i,r in enumerate(seq(a["rules"],64)):
        fields(r,["when_key","when_value","require_key","allowed_values"]);k=config_key(r["when_key"]);q=config_key(r["require_key"])
        check(k in defs and q in defs and k!=q);config_scalar(r["when_value"]);check(typed(r["when_value"],defs[k]["type"]));allowed=list_values(r["allowed_values"],defs[q]["type"],True)
        if k in vals and config_equal(vals[k],r["when_value"]) and (q not in vals or not any(config_equal(vals[q],x) for x in allowed)):issue(q,"CONDITIONAL",i)
    return {"valid":not issues,"issues":issues,"checked_fields":len(defs),"checked_rules":len(a["rules"]),"applied":False,"scope":"IN_MEMORY_CONFIG_CONTRACT"}

_SQL_COLUMN={"type":"object","properties":{"name":{"type":"string"},"type":{"enum":["INTEGER","REAL","TEXT"]},"nullable":{"type":"boolean"}},"required":["name","type","nullable"],"additionalProperties":False}
_SQL_TABLE={"type":"object","properties":{"table":{"type":"string"},"columns":{"type":"array","minItems":1,"maxItems":32,"items":_SQL_COLUMN},"primary_key":{"type":["string","null"]}},"required":["table","columns","primary_key"],"additionalProperties":False}
_SQL_EX={"table":"inventory","columns":[{"name":"id","type":"INTEGER","nullable":False},{"name":"label","type":"TEXT","nullable":False}],"primary_key":"id"}
_SQL_AFTER={**_SQL_EX,"columns":_SQL_EX["columns"]+[{"name":"note","type":"TEXT","nullable":True}]}
SPECS.update({
 "dev.sqlite_table_ddl":("Generate quoted strict SQLite CREATE TABLE text from bounded supplied scalar columns; no SQL execution or connection.",{"schema":_SQL_EX}),
 "dev.sqlite_additive_migration":("Review supplied strict SQLite schemas and produce only additive nullable-column ALTER text when otherwise unchanged, no execution.",{"before":_SQL_EX,"after":_SQL_AFTER}),
 "dev.sqlite_insert_template":("Generate a parameterized strict SQLite INSERT template and bounded synthetic row parameter arrays; no execution or database connection.",{"schema":_SQL_AFTER,"rows":[{"id":1,"label":"Sample","note":"Optional"}]})
})
API_REVIEW_SCHEMAS.update({
 "dev.sqlite_table_ddl":{"type":"object","properties":{"schema":_SQL_TABLE},"required":["schema"],"additionalProperties":False},
 "dev.sqlite_additive_migration":{"type":"object","properties":{"before":_SQL_TABLE,"after":_SQL_TABLE},"required":["before","after"],"additionalProperties":False},
 "dev.sqlite_insert_template":{"type":"object","properties":{"schema":_SQL_TABLE,"rows":{"type":"array","minItems":1,"maxItems":64,"items":{"type":"object","maxProperties":32,"additionalProperties":{"type":["integer","number","string","null"]}}}},"required":["schema","rows"],"additionalProperties":False}
})
def sql_schema(s):
    fields(s,["table","columns","primary_key"]);table=api_id(s["table"]);check(not table.lower().startswith("sqlite_"))
    cols=seq(s["columns"],32);check(len(cols)>0);seen=set();byname={}
    for c in cols:
        fields(c,["name","type","nullable"]);n=api_id(c["name"]);check(n.lower() not in seen and c["type"] in ("INTEGER","REAL","TEXT") and type(c["nullable"])is bool)
        seen.add(n.lower());byname[n]=c
    pk=s["primary_key"];check(pk is None or type(pk)is str and pk in byname and not byname[pk]["nullable"])
    return table,cols,pk
def sql_quote(n):return '"'+n+'"'
def sql_column(c):return sql_quote(c["name"])+" "+c["type"]+("" if c["nullable"] else " NOT NULL")
def sql_ddl(a):
    t,cols,pk=sql_schema(a["schema"]);parts=[sql_column(c) for c in cols]
    if pk is not None:parts.append("PRIMARY KEY ("+sql_quote(pk)+")")
    return {"statements":["CREATE TABLE "+sql_quote(t)+" ("+", ".join(parts)+") STRICT;"],"schema":a["schema"],"executed":False,"scope":"SQLITE_STRICT_DDL_TEXT"}
def sql_migrate(a):
    t,x,pk=sql_schema(a["before"]);u,y,q=sql_schema(a["after"]);block=[]
    if t!=u:block.append("TABLE_CHANGED")
    if pk!=q:block.append("PRIMARY_KEY_CHANGED")
    if len(y)<len(x) or [c["name"] for c in x]!=[c["name"] for c in y[:len(x)]]:block.append("COLUMN_REMOVED_OR_REORDERED")
    if any(c!=d for c,d in zip(x,y)):block.append("COLUMN_CONTRACT_CHANGED")
    added=y[len(x):]
    if any(not c["nullable"] for c in added):block.append("NON_NULL_COLUMN_ADDED")
    return {"additive_only":not block,"blocking_reasons":block,"added_columns":[c["name"] for c in added] if not block else [],"statements":["ALTER TABLE "+sql_quote(t)+" ADD COLUMN "+sql_column(c)+";" for c in added] if not block else [],"executed":False,"scope":"SQLITE_STRICT_ADDITIVE_MIGRATION_TEXT"}
def sql_insert(a):
    t,cols,pk=sql_schema(a["schema"]);rr=seq(a["rows"],64);check(len(rr)>0)
    names=[c["name"] for c in cols];params=[];seen=set()
    for row in rr:
        check(type(row)is dict and set(row)<=set(names))
        values=[]
        for c in cols:
            n,typ=c["name"],c["type"];v=row.get(n)
            if v is None:check(c["nullable"])
            elif typ=="TEXT":check(type(v)is str and len(v)<=512 and all(32<=ord(ch)<127 for ch in v))
            elif typ=="INTEGER":check(type(v) in (int,float) and abs(v)<=2**53-1 and math.isfinite(v) and v==int(v));v=int(v)
            else:check(type(v) in (int,float) and abs(v)<=1e12 and math.isfinite(v))
            if pk==n:check(v not in seen,"Duplicate supplied primary key");seen.add(v)
            values.append(v)
        params.append(values)
    return {"statement":"INSERT INTO "+sql_quote(t)+" ("+", ".join(map(sql_quote,names))+") VALUES ("+", ".join("?" for _ in names)+");","parameters":params,"row_count":len(params),"executed":False,"scope":"SQLITE_PARAMETERIZED_INSERT_TEXT"}

_SQL_QUERY_VALUE={"type":["integer","number","string","null","array"],"minItems":1,"maxItems":16,"items":{"type":["integer","number","string"]}}
_SQL_ORDER={"type":"object","properties":{"column":{"type":"string"},"direction":{"enum":["ASC","DESC"]}},"required":["column","direction"],"additionalProperties":False}
_SQL_FILTER={"type":"object","properties":{"column":{"type":"string"},"operator":{"enum":["EQ","NE","LT","LE","GT","GE","IN","IS_NULL","NOT_NULL"]},"value":_SQL_QUERY_VALUE},"required":["column","operator","value"],"additionalProperties":False}
_SQL_JOIN_PAIR={"type":"object","properties":{"left":{"type":"string"},"right":{"type":"string"}},"required":["left","right"],"additionalProperties":False}
_SQL_JOIN_PROJ={"type":"object","properties":{"side":{"enum":["left","right"]},"column":{"type":"string"},"alias":{"type":"string"}},"required":["side","column","alias"],"additionalProperties":False}
_SQL_NAME_LIST={"type":"array","minItems":1,"maxItems":32,"items":{"type":"string"}}
_SQL_LIMIT={"type":"integer","minimum":1,"maximum":256}
_SQL_OFFSET={"type":"integer","minimum":0,"maximum":1000000}
_SQL_ORDER_LIST={"type":"array","maxItems":16,"items":_SQL_ORDER}
_SQL_JOIN_EX={"table":"labels","columns":[{"name":"id","type":"INTEGER","nullable":False},{"name":"category","type":"TEXT","nullable":False}],"primary_key":"id"}
SPECS.update({
 "dev.sqlite_select_template":("Generate bounded parameterized read-only SELECT text with typed scalar/null/IN predicates, ordering and pagination; no database access.",{"schema":_SQL_EX,"columns":["id","label"],"filters":[{"column":"id","operator":"GE","value":1}],"order_by":[{"column":"id","direction":"ASC"}],"limit":20,"offset":0}),
 "dev.sqlite_join_template":("Generate bounded read-only two-table INNER/LEFT equijoin projection text with validated typed join columns, explicit output aliases and limit; no database access.",{"left_schema":_SQL_EX,"right_schema":_SQL_JOIN_EX,"join_type":"LEFT","join_on":[{"left":"id","right":"id"}],"projection":[{"side":"left","column":"id","alias":"id"},{"side":"right","column":"category","alias":"category"}],"order_by":[{"column":"id","direction":"ASC"}],"limit":20}),
 "dev.sqlite_index_ddl":("Generate quoted SQLite non-unique index DDL text for supplied schema and ordered columns; no database access, performance or index-use guarantee.",{"schema":_SQL_EX,"index_name":"ix_inventory_label","columns":[{"column":"label","direction":"ASC"},{"column":"id","direction":"DESC"}]})
})
def _sql_schema(props):return {"type":"object","properties":props,"required":list(props),"additionalProperties":False}
API_REVIEW_SCHEMAS.update({
 "dev.sqlite_select_template":_sql_schema({"schema":_SQL_TABLE,"columns":_SQL_NAME_LIST,"filters":{"type":"array","maxItems":32,"items":_SQL_FILTER},"order_by":_SQL_ORDER_LIST,"limit":_SQL_LIMIT,"offset":_SQL_OFFSET}),
 "dev.sqlite_join_template":_sql_schema({"left_schema":_SQL_TABLE,"right_schema":_SQL_TABLE,"join_type":{"enum":["INNER","LEFT"]},"join_on":{"type":"array","minItems":1,"maxItems":8,"items":_SQL_JOIN_PAIR},"projection":{"type":"array","minItems":1,"maxItems":32,"items":_SQL_JOIN_PROJ},"order_by":_SQL_ORDER_LIST,"limit":_SQL_LIMIT}),
 "dev.sqlite_index_ddl":_sql_schema({"schema":_SQL_TABLE,"index_name":{"type":"string"},"columns":{"type":"array","minItems":1,"maxItems":16,"items":_SQL_ORDER}})
})
def sql_scalar(v,t):
    if t=="TEXT":check(type(v)is str and len(v)<=512 and all(32<=ord(ch)<127 for ch in v));return v
    if t=="INTEGER":check(type(v) in (int,float) and abs(v)<=2**53-1 and math.isfinite(v) and v==int(v));return int(v)
    check(type(v) in (int,float) and abs(v)<=1e12 and math.isfinite(v));return v
def sql_order(rows,available,nonempty=False):
    rows=seq(rows,16);check(not nonempty or bool(rows));seen=set();parts=[]
    for r in rows:
        fields(r,["column","direction"]);n=api_id(r["column"]);check(n in available and n not in seen and r["direction"] in ("ASC","DESC"));seen.add(n);parts.append(sql_quote(n)+" "+r["direction"])
    return parts,seen
def sql_limit(v,lo,hi):
    check(type(v) in (int,float) and lo<=v<=hi and v==int(v));return int(v)
def sql_select(a):
    t,cols,pk=sql_schema(a["schema"]);types={c["name"]:c["type"] for c in cols};columns=seq(a["columns"],32);check(bool(columns));nms=[api_id(n) for n in columns];check(len(set(nms))==len(nms) and all(n in types for n in nms))
    predicates=[];params=[];ops={"EQ":"=","NE":"<>","LT":"<","LE":"<=","GT":">","GE":">="}
    for r in seq(a["filters"],32):
        fields(r,["column","operator","value"]);n=api_id(r["column"]);op=r["operator"];v=r["value"];check(n in types and type(op)is str and op in (*ops,"IN","IS_NULL","NOT_NULL"));q=sql_quote(n)
        if op in ("IS_NULL","NOT_NULL"):check(v is None);predicates.append(q+(" IS NULL" if op=="IS_NULL" else " IS NOT NULL"))
        elif op=="IN":
            items=seq(v,16);check(bool(items));params.extend(sql_scalar(x,types[n]) for x in items);predicates.append(q+" IN ("+", ".join("?" for _ in items)+")")
        else:params.append(sql_scalar(v,types[n]));predicates.append(q+" "+ops[op]+" ?")
    order,seen=sql_order(a["order_by"],types);limit=sql_limit(a["limit"],1,256);offset=sql_limit(a["offset"],0,1000000);stable=pk is not None and pk in seen;check(offset==0 or stable,"Offset requires explicit ordering including declared primary key")
    statement="SELECT "+", ".join(map(sql_quote,nms))+" FROM "+sql_quote(t)+(" WHERE "+" AND ".join(predicates) if predicates else "")+(" ORDER BY "+", ".join(order) if order else "")+" LIMIT ? OFFSET ?;"
    return {"statement":statement,"parameters":params+[limit,offset],"stable_order_by_declared_key":stable,"executed":False,"scope":"SQLITE_PARAMETERIZED_SELECT_TEXT"}
def sql_join(a):
    l,lc,lp=sql_schema(a["left_schema"]);r,rc,rp=sql_schema(a["right_schema"]);kind=a["join_type"];check(kind in ("INNER","LEFT"));maps={"left":{c["name"]:c["type"] for c in lc},"right":{c["name"]:c["type"] for c in rc}};aliases={"left":"l","right":"r"};parts=[];seen=set()
    for pair in seq(a["join_on"],8):
        fields(pair,["left","right"]);x,y=api_id(pair["left"]),api_id(pair["right"]);check(x in maps["left"] and y in maps["right"] and maps["left"][x]==maps["right"][y] and (x,y) not in seen);seen.add((x,y));parts.append("l."+sql_quote(x)+" = r."+sql_quote(y))
    check(bool(parts));projection=[];names=set();output=[]
    for row in seq(a["projection"],32):
        fields(row,["side","column","alias"]);side=row["side"];n,al=api_id(row["column"]),api_id(row["alias"]);check(side in aliases and n in maps[side] and al.lower() not in names);names.add(al.lower());output.append(al);projection.append(aliases[side]+"."+sql_quote(n)+" AS "+sql_quote(al))
    check(bool(projection));order,_=sql_order(a["order_by"],output);limit=sql_limit(a["limit"],1,256)
    statement="SELECT "+", ".join(projection)+" FROM "+sql_quote(l)+" AS l "+kind+" JOIN "+sql_quote(r)+" AS r ON "+" AND ".join(parts)+(" ORDER BY "+", ".join(order) if order else "")+" LIMIT ?;"
    return {"statement":statement,"parameters":[limit],"output_columns":output,"executed":False,"scope":"SQLITE_PARAMETERIZED_EQUIJOIN_TEXT"}
def sql_index(a):
    t,cols,pk=sql_schema(a["schema"]);name=api_id(a["index_name"]);check(not name.lower().startswith("sqlite_") and name.lower()!=t.lower());order,_=sql_order(a["columns"],{c["name"] for c in cols},True)
    return {"statements":["CREATE INDEX "+sql_quote(name)+" ON "+sql_quote(t)+" ("+", ".join(order)+");"],"executed":False,"index_use_proven":False,"scope":"SQLITE_NONUNIQUE_INDEX_TEXT"}

_SQL_GROUP_EX={"table":"inventory","columns":[{"name":"id","type":"INTEGER","nullable":False},{"name":"category","type":"TEXT","nullable":True},{"name":"units","type":"INTEGER","nullable":True}],"primary_key":"id"}
SPECS.update({
 "dev.sqlite_group_report":("Generate parameterized grouped SQLite report with bounded typed aggregates and minimum group size; no database access.",{"schema":_SQL_GROUP_EX,"group_by":["category"],"aggregates":[{"function":"COUNT","column":None,"alias":"row_count"},{"function":"SUM","column":"units","alias":"total_units"}],"minimum_count":1,"limit":20}),
 "dev.sqlite_top_per_group":("Generate deterministic read-only SQLite top-N-per-group template using declared primary-key tie-breaker; no database access.",{"schema":_SQL_GROUP_EX,"partition_by":["category"],"order_by":[{"column":"units","direction":"DESC"}],"rank_alias":"row_number","top_n":2,"limit":20})
})
_SQL_AGG=_sql_schema({"function":{"enum":["COUNT","SUM","AVG","MIN","MAX"]},"column":{"type":["string","null"]},"alias":{"type":"string"}})
API_REVIEW_SCHEMAS.update({
 "dev.sqlite_group_report":_sql_schema({"schema":_SQL_TABLE,"group_by":{"type":"array","minItems":1,"maxItems":8,"items":{"type":"string"}},"aggregates":{"type":"array","minItems":1,"maxItems":16,"items":_SQL_AGG},"minimum_count":{"type":"integer","minimum":1,"maximum":1000000},"limit":_SQL_LIMIT}),
 "dev.sqlite_top_per_group":_sql_schema({"schema":_SQL_TABLE,"partition_by":{"type":"array","minItems":1,"maxItems":8,"items":{"type":"string"}},"order_by":{"type":"array","minItems":1,"maxItems":16,"items":_SQL_ORDER},"rank_alias":{"type":"string"},"top_n":_SQL_LIMIT,"limit":_SQL_LIMIT})
})
def sql_group_keys(v,types):
    names=[api_id(n) for n in seq(v,8)]
    check(bool(names) and len(set(names))==len(names) and all(n in types for n in names))
    return names
def sql_group_report(a):
    t,cols,pk=sql_schema(a["schema"]);types={c["name"]:c["type"] for c in cols}
    group=sql_group_keys(a["group_by"],types);names={n.lower() for n in group};parts=[];out=list(group)
    for r in seq(a["aggregates"],16):
        fields(r,["function","column","alias"]);f,c,al=r["function"],r["column"],api_id(r["alias"])
        check(type(f)is str and f in ("COUNT","SUM","AVG","MIN","MAX") and al.lower() not in names)
        if c is None:check(f=="COUNT");arg="*"
        else:
            c=api_id(c);check(c in types and (f not in ("SUM","AVG") or types[c] in ("INTEGER","REAL")));arg=sql_quote(c)
        names.add(al.lower());out.append(al);parts.append(f+"("+arg+") AS "+sql_quote(al))
    check(bool(parts));keys=", ".join(map(sql_quote,group));minimum=sql_limit(a["minimum_count"],1,1000000);limit=sql_limit(a["limit"],1,256)
    statement="SELECT "+keys+", "+", ".join(parts)+" FROM "+sql_quote(t)+" GROUP BY "+keys+" HAVING COUNT(*) >= ? ORDER BY "+keys+" LIMIT ?;"
    return {"statement":statement,"parameters":[minimum,limit],"output_columns":out,"null_policy":"SQLITE_AGGREGATE_NULL_SEMANTICS","limit_may_truncate":True,"executed":False,"scope":"SQLITE_GROUP_REPORT_TEXT"}
def sql_top_per_group(a):
    t,cols,pk=sql_schema(a["schema"]);names=[c["name"] for c in cols];check(pk is not None,"Declared primary key required for deterministic row ordering")
    group=sql_group_keys(a["partition_by"],names);order,seen=sql_order(a["order_by"],names,True);alias=api_id(a["rank_alias"])
    check(alias.lower() not in {n.lower() for n in names})
    if pk not in seen:order.append(sql_quote(pk)+" ASC")
    selected=", ".join(map(sql_quote,names));keys=", ".join(map(sql_quote,group));top=sql_limit(a["top_n"],1,256);limit=sql_limit(a["limit"],1,256);q=sql_quote(alias)
    # CTE name cannot shadow the declared input table.
    cte='"pocket_ranked"' if t.lower()!="pocket_ranked" else '"pocket_ranked_rows"'
    statement="WITH "+cte+" AS (SELECT "+selected+", ROW_NUMBER() OVER (PARTITION BY "+keys+" ORDER BY "+", ".join(order)+") AS "+q+" FROM "+sql_quote(t)+") SELECT "+selected+", "+q+" FROM "+cte+" WHERE "+q+" <= ? ORDER BY "+keys+", "+q+" LIMIT ?;"
    return {"statement":statement,"parameters":[top,limit],"output_columns":names+[alias],"ties":"DECLARED_PRIMARY_KEY_ORDER","limit_may_truncate":True,"executed":False,"scope":"SQLITE_TOP_PER_GROUP_TEXT"}

_RESP_EX={k:SPECS["dev.openapi_request_validate"][1][k] for k in ("document","method","path")}
_RESP_ARGS={**_RESP_EX,"status":200,"content_type":"application/json","body":{"id":"123","quantity":7}}
SPECS.update({
 "dev.openapi_response_validate":("Validate supplied synthetic response status, normalized media type and object body against an exact Pocket OpenAPI skeleton operation; no HTTP response retrieval.",_RESP_ARGS),
 "dev.openapi_response_fixtures":("Generate deterministic positive and single-fault synthetic response fixtures for a supported exact OpenAPI skeleton operation; no HTTP.",_RESP_EX),
 "dev.openapi_response_regression":("Replay supplied synthetic response fixtures against a changed exact Pocket OpenAPI skeleton; report changed validity, no HTTP.",{"document":_RESP_EX["document"],"fixtures":[{"name":"baseline","expected_valid":True,"response":{k:v for k,v in _RESP_ARGS.items() if k!="document"}}]})
})
_RESP_PROPS={"method":API_REVIEW_SCHEMAS["dev.openapi_request_validate"]["properties"]["method"],"path":{"type":"string","maxLength":256},"status":{"type":"integer","minimum":100,"maximum":599},"content_type":{"type":["string","null"],"maxLength":128},"body":{"type":["object","null"],"maxProperties":48}}
_RESP_ROW={"type":"object","properties":_RESP_PROPS,"required":list(_RESP_PROPS),"additionalProperties":False}
API_REVIEW_SCHEMAS.update({
 "dev.openapi_response_validate":{"type":"object","properties":{"document":{"type":"object"},**_RESP_PROPS},"required":["document",*_RESP_PROPS],"additionalProperties":False},
 "dev.openapi_response_fixtures":{"type":"object","properties":{k:API_REVIEW_SCHEMAS["dev.openapi_request_validate"]["properties"][k] for k in ("document","method","path")},"required":["document","method","path"],"additionalProperties":False},
 "dev.openapi_response_regression":{"type":"object","properties":{"document":{"type":"object"},"fixtures":{"type":"array","minItems":1,"maxItems":64,"items":{"type":"object","properties":{"name":{"type":"string","maxLength":100},"expected_valid":{"type":"boolean"},"response":_RESP_ROW},"required":["name","expected_valid","response"],"additionalProperties":False}}},"required":["document","fixtures"],"additionalProperties":False}
})
def response_validate(a):
 rows=api_document(a["document"]);method=a["method"];path,_,_=api_path(a["path"]);check(type(method)is str and method in API_METHODS)
 status=a["status"];check(type(status) in (int,float) and 100<=status<=599 and int(status)==status)
 media=a["content_type"];check(media is None or type(media)is str and len(media)<=128 and all(32<=ord(c)<127 for c in media))
 body=a["body"];check(body is None or type(body)is dict and len(body)<=48)
 if body is not None:[api_id(k) for k in body]
 row=rows.get((path,method));issues=[]
 def issue(location,code,n=None):issues.append(dict(location=location,name=n,code=code))
 if row is None:issue("operation","UNKNOWN_OPERATION")
 else:
  if status!=row["response_status"]:issue("status","STATUS_MISMATCH")
  defs=row["response_fields"]
  if not defs:
   if media is not None:issue("content_type","UNEXPECTED_CONTENT_TYPE")
   if body is not None:issue("body","UNEXPECTED_BODY")
  else:
   if media!="application/json":issue("content_type","CONTENT_TYPE_MISMATCH")
   if body is None:issue("body","MISSING_BODY")
   else:
    mapping={f["name"]:f for f in defs}
    for k in sorted(mapping.keys()|body.keys()):
     code="EXTRA" if k not in mapping else ("MISSING" if mapping[k]["required"] else None) if k not in body else None if api_value_matches(body[k],mapping[k]["type"]) else "TYPE"
     if code:issue("body",code,k)
 return {"valid":not issues,"operation_found":row is not None,"operation_id":row["operation_id"] if row else None,"issues":issues,"response_received":False,"scope":"IN_MEMORY_SKELETON_RESPONSE_VALIDATION"}
def response_fixtures(a):
 from copy import deepcopy
 rows=api_document(a["document"]);method=a["method"];path,_,_=api_path(a["path"]);check(type(method)is str and method in API_METHODS and (path,method) in rows)
 row=rows[(path,method)];defs=row["response_fields"];values={"string":"example","integer":7,"number":1.5,"boolean":True};wrong={"string":7,"integer":"bad","number":"bad","boolean":"bad"}
 baseline=dict(method=method,path=path,status=row["response_status"],content_type="application/json" if defs else None,body={f["name"]:values[f["type"]] for f in defs} if defs else None)
 fixtures=[]
 def add(n,valid,r):fixtures.append(dict(name=n,expected_valid=valid,response=r))
 add("baseline",True,deepcopy(baseline));add("wrong_status",False,{**deepcopy(baseline),"status":404})
 if not defs:
  add("unexpected_content_type",False,{**baseline,"content_type":"application/json"});add("unexpected_body",False,{**baseline,"body":{}})
 else:
  add("wrong_content_type",False,{**deepcopy(baseline),"content_type":"text/plain"});add("missing_body",False,{**baseline,"body":None})
  minimal=deepcopy(baseline)
  for f in sorted(defs,key=lambda f:f["name"]):
   n=f["name"];bad=deepcopy(baseline);bad["body"][n]=wrong[f["type"]];add("wrong_type_"+n,False,bad)
   if f["required"]:
    bad=deepcopy(baseline);del bad["body"][n];add("missing_"+n,False,bad)
   else:del minimal["body"][n]
  bad=deepcopy(baseline);n="pocketUnexpected"
  while n in bad["body"]:n+="X"
  bad["body"][n]="unexpected";add("extra_field",False,bad)
  if minimal!=baseline:add("minimal",True,minimal)
 check(len(fixtures)<=64)
 return {"fixtures":fixtures,"count":len(fixtures),"operation_id":row["operation_id"],"response_received":False,"scope":"SYNTHETIC_SINGLE_FAULT_RESPONSE_FIXTURES"}
def response_regression(a):
 api_document(a["document"]);fixtures=seq(a["fixtures"],64);check(bool(fixtures));seen=set();results=[]
 for f in fixtures:
  fields(f,["name","expected_valid","response"]);n=string(f["name"],100);check(n not in seen and type(f["expected_valid"])is bool);seen.add(n)
  response=f["response"];fields(response,list(_RESP_PROPS));out=response_validate({"document":a["document"],**response})
  results.append(dict(name=n,expected_valid=f["expected_valid"],observed_valid=out["valid"],matched=out["valid"]==f["expected_valid"],issues=out["issues"]))
 failures=[x["name"] for x in results if not x["matched"]]
 return dict(checked=len(results),matched=len(results)-len(failures),changed_expectations=failures,results=results,all_matched=not failures,response_received=False,scope="IN_MEMORY_SYNTHETIC_RESPONSE_REGRESSION")

def compute(route,a):
    fields(a,SPECS[route][1])
    if route=="dev.openapi_response_validate":return response_validate(a)
    if route=="dev.openapi_response_fixtures":return response_fixtures(a)
    if route=="dev.openapi_response_regression":return response_regression(a)
    if route=="dev.openapi_request_fixtures":return request_fixtures(a)
    if route=="dev.openapi_fixture_regression":return fixture_regression(a)
    if route=="dev.config_profile_merge":return config_merge(a)
    if route=="dev.config_contract_validate":return config_contract(a)
    if route=="dev.sqlite_group_report":return sql_group_report(a)
    if route=="dev.sqlite_top_per_group":return sql_top_per_group(a)
    if route=="dev.sqlite_select_template":return sql_select(a)
    if route=="dev.sqlite_join_template":return sql_join(a)
    if route=="dev.sqlite_index_ddl":return sql_index(a)
    if route=="dev.sqlite_table_ddl":return sql_ddl(a)
    if route=="dev.sqlite_additive_migration":return sql_migrate(a)
    if route=="dev.sqlite_insert_template":return sql_insert(a)
    if route=="dev.openapi_contract_diff":return api_contract_diff(a)
    if route=="dev.openapi_request_validate":return api_request_validate(a)
    if route=="dev.openapi_skeleton":return openapi_skeleton(a)
    if route=="dev.checksum_list_parse":return checksum_list(a)
    if route=="dev.lock_version_inventory":return lock_inventory(a)
    if route=="dev.lock_closure":return lock_closure(a)
    if route=="dev.semver_change":return semver_change(a)
    if route=="dev.sri_verify":return sri_verify(a)
    if route=="dev.sri_compare":return sri_compare(a)
    if route=="dev.npm_range_select":return npm_range_select(a)
    if route=="dev.pep440_select":return pep_select(a)
    if route=="dev.dependency_impact":return dependency_impact(a)
    if route=="dev.patch_verify":return patch_verify(a)
    if route=="dev.pep440_compare":return {"order":sign(pep440(a["left"]),pep440(a["right"]))}
    if route=="dev.pinned_requirements_parse":return pinned_requirements(a)
    if route=="dev.semver_conflict_core":return conflict_core(a)
    if route=="dev.unified_hunk_parse":return parse_hunks(a)
    if route=="dev.path_portability_audit":return portable_paths(a)
    if route=="dev.patch_lines":return patch_lines(a)
    if route=="dev.declaration_diff":
        b=declarations(a['before']);c=declarations(a['after']);both=b.keys()&c.keys()
        return {'added':[[*k,c[k]] for k in sorted(c.keys()-b.keys())], 'removed':[[*k,b[k]] for k in sorted(b.keys()-c.keys())], 'changed':[[*k,b[k],c[k]] for k in sorted(both) if b[k]!=c[k]], 'unchanged':[[*k,b[k]] for k in sorted(both) if b[k]==c[k]]}
    if route=="dev.api_contract_diff":
        b=rows(a['before'],3);c=rows(a['after'],3)
        for kind,sig in list(b.values())+list(c.values()):
            check(kind in ('function','type','class','constant','method'));string(sig,512)
        both=b.keys()&c.keys();removed=sorted(b.keys()-c.keys());changed=sorted(k for k in both if b[k]!=c[k])
        return {'added':sorted(c.keys()-b.keys()),'removed':removed,'changed':changed,'unchanged':sorted(both-set(changed)),'compatibility':'REVIEW_REQUIRED' if removed or changed else 'NO_REMOVAL_OR_CHANGE_OBSERVED'}
    if route=="dev.semver_compare":return {"order":cmp(a["left"],a["right"])}
    if route=="dev.semver_select":
        vs=seq(a["versions"]);cs=seq(a["constraints"],32);check(type(a["include_prerelease"])is bool)
        for c in cs:constraint(c)
        for v in vs:version(v)
        check(len(set(vs))==len(vs),"Duplicate version")
        matching=[v for v in vs if (a["include_prerelease"] or not version(v)[1]) and all(passes(v,c) for c in cs)]
        matching.sort(key=cmp_to_key(lambda x,y:cmp(y,x) or sign(x,y)))
        return {"selected":matching[0] if matching else None,"matching":matching}
    if route=="dev.dependency_audit":
        ins=rows(a["installed"],2)
        for v in ins.values():version(v[0])
        req=seq(a["requirements"]);findings=[];n=0;seen=set()
        for r in req:
            check(type(r)is list and len(r)==3)
            f,d,c=name(r[0]),name(r[1]),r[2];constraint(c)
            check(f in ins,"Requirement source missing")
            check((f,d,c) not in seen,"Duplicate requirement");seen.add((f,d,c))
            v=ins[d][0] if d in ins else None
            if v is not None and passes(v,c):n+=1
            else:findings.append({"from":f,"dependency":d,"constraint":c,"status":"MISSING" if v is None else "VERSION_CONFLICT","installed":v})
        return {"checked":len(req),"satisfied":n,"findings":findings}
    if route=="dev.license_policy":return license_eval(a)
    if route=="dev.lock_diff":
        b=rows(a["before"],3);c=rows(a["after"],3)
        for row in list(b.values())+list(c.values()):version(row[0]);string(row[1],512)
        both=b.keys()&c.keys()
        vc=sorted(k for k in both if b[k][0]!=c[k][0]);ic=sorted(k for k in both if b[k][1]!=c[k][1])
        return {"added":sorted(c.keys()-b.keys()),"removed":sorted(b.keys()-c.keys()),"version_changed":vc,"integrity_changed":ic,"same_version_integrity_changed":sorted(set(ic)-set(vc)),"unchanged":sorted(k for k in both if b[k]==c[k])}
    if route=="dev.manifest_verify":
        b=rows(a["expected"],2,filepath);c=rows(a["observed"],2,filepath)
        for row in list(b.values())+list(c.values()):check(type(row[0])is str and HEX.fullmatch(row[0]))
        both=b.keys()&c.keys();m=sorted(k for k in both if b[k]!=c[k]);missing=sorted(b.keys()-c.keys());extra=sorted(c.keys()-b.keys())
        return {"valid":not(m or missing or extra),"matched":sorted(both-set(m)),"missing":missing,"unexpected":extra,"mismatched":m}
    raise Refused("Unknown developer route")
def schema(example):
    # All arrays bounded; developer validators enforce tuple widths, grammar and identity.
    def shape(v):
        if type(v)is str:return {"type":"string","maxLength":512}
        if type(v)is bool:return {"type":"boolean"}
        if type(v)is int:return {"type":"integer","minimum":0,"maximum":256}
        if type(v)is dict:return {"type":"object","properties":{k:shape(x) for k,x in v.items()},"required":list(v),"additionalProperties":False}
        if isinstance(v,list):return {"type":"array","maxItems":256,"items":shape(v[0]) if v else {"type":"string","maxLength":512}}
    return {"type":"object","properties":{k:shape(v) for k,v in example.items()},"required":list(example),"additionalProperties":False}
def routes():
    def validate(n,a):compute(n,a);return a
    return {n:Route(desc,"Pocket P09 bounded developer analysis","local_compute",lambda a,http,n=n:compute(n,a),lambda a,n=n:validate(n,a),input_schema=({"type":"object","properties":{k:{"type":"string","maxLength":16000 if k=="bytes_base64" else 2048} for k in ex},"required":list(ex),"additionalProperties":False} if n in ("dev.sri_verify","dev.sri_compare") else OPENAPI_SKELETON_SCHEMA if n=="dev.openapi_skeleton" else API_REVIEW_SCHEMAS[n] if n in API_REVIEW_SCHEMAS else schema(ex))) for n,(desc,ex) in SPECS.items()}
