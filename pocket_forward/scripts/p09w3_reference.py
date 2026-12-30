"""Independent installed PyPA version parser/difflib, finite constraint and OS-path reference fixtures."""
from pathlib import Path
import json,itertools,difflib,random,re
from packaging.version import Version
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
P=Path(__file__).resolve().parent.parent
positive=[];negative=[];roundtrip=[]
def yes(r,a,v):positive.append(dict(route=r,args=a,expected=v))
def bad(r,a):negative.append(dict(route=r,args=a))
vs=['0','0.0.0','1','1.0','1.0.0','1.0.dev0','1.0.dev2','1.0a0','1.0a1.dev2','1.0a1','1.0b1','1.0rc1','1.0rc2','1.0.post0.dev0','1.0.post0','1.0.post1','1.0+abc','1.0+abc.1','1.0+abc.2','1.0+1','1.0+01','1.0+2','1.0+2.a','1.0.1','1!0','2!0.0','123456789012345678901.0','123456789012345678900.1']
for a,b in itertools.product(vs,repeat=2):
    x,y=Version(a),Version(b);yes('dev.pep440_compare',{'left':a,'right':b},{'order':int(x>y)-int(x<y)})
for v in ['1.0-rc1','1.0alpha1','1.00','1.0+','v1.0','1.0.dev','1.0.post','1.0+ABC','1.0;rm','1.0/../../etc','1.'+'0.'*12+'1']:
    bad('dev.pep440_compare',{'left':v,'right':'1.0'})
for group in [['# hello','','Some_Pkg[test,dev]==1.2.0','other==2!3.0rc1'],['Pillow==10.0','ABC.DEF==0.1+abc.01'],['Only==1'],['  one==0.0.1  ','# done']]:
    pins=[];ignored=0
    for raw in group:
        v=raw.strip()
        if not v or v.startswith('#'):ignored+=1;continue
        q=Requirement(v);pins.append({'project':canonicalize_name(q.name),'extras':sorted(canonicalize_name(k) for k in q.extras),'version':v.split('==')[1]})
    yes('dev.pinned_requirements_parse',{'lines':group},{'pins':pins,'ignored_lines':ignored})
for group in [['pkg>=1'],['pkg==1.*'],['pkg @ https://example.org/f'],['-r file.txt'],['n==1; python_version>="3"'],['Foo-Bar==1','foo_bar==2'],['n[a-b,a_b]==1'],['pkg==1 --hash=sha256:xx']]:
    bad('dev.pinned_requirements_parse',{'lines':group})
# Numeric release fixtures are all plain three-component SemVer; independently enumerate finite candidates and find stable deletion core.
r=random.Random(20261228); candidates=['0.0.0','1.0.0','1.1.0','2.0.0','3.0.0']
ops=['<','<=','=','>=','>']
def parse(v):return tuple(map(int,v.split('.')))
def ok(v,c):
    m=re.fullmatch(r'(<=|>=|=|<|>)(.+)',c);x,y=parse(v),parse(m[2]);return {'<':x<y,'<=':x<=y,'=':x==y,'>=':x>=y,'>':x>y}[m[1]]
for i in range(24):
    vv=r.sample(candidates,r.randint(0,len(candidates)));req=[[f'a{j}',r.choice(ops)+r.choice(candidates)] for j in range(r.randint(0,6))]
    a={'versions':vv,'requirements':req,'include_prerelease':False}
    feasible=lambda cc:[v for v in vv if all(ok(v,c[1]) for c in cc)]
    match=sorted(feasible(req),key=parse,reverse=True)
    core=req[:]
    if not vv:status='NO_CANDIDATES';core=[]
    elif match:status='MATCHED';core=[]
    else:
        status='NO_MATCH_IN_SUPPLIED_SET'
        for c in req:
            tmp=[p for p in core if p!=c]
            if not feasible(tmp):core=tmp
        assert all(feasible([q for q in core if q!=c]) for c in core)
    yes('dev.semver_conflict_core',a,{'status':status,'selected':match[0] if match else None,'matching':match,'conflict_core':core})
yes('dev.semver_conflict_core',{'versions':['1.0.0-rc.1'],'requirements':[['x','<2.0.0']],'include_prerelease':False},{'status':'NO_CANDIDATES','selected':None,'matching':[],'conflict_core':[]})
for a in [{'versions':['1.0.0','1.0.0'],'requirements':[],'include_prerelease':False},{'versions':['1.0.0'],'requirements':[['x','^1']],'include_prerelease':False},{'versions':['1.0.0'],'requirements':[['x','<2.0.0'],['x','<2.0.0']],'include_prerelease':False}]:bad('dev.semver_conflict_core',a)
# difflib grouped opcodes independently generate full exact before/after hunks and count edit operations.
for base,modified in [([],['a']),(['a'],[]),(['a','b','c'],['a','B','c']),([str(x) for x in range(20)],['START']+[str(x) for x in range(5)]+['CHANGED']+[str(x) for x in range(6,18)]+['END']),(['x','a','b','y'],['x','a','b','C','y'])]:
    for context in [0,2]:
        groups=list(difflib.SequenceMatcher(None,base,modified,autojunk=False).get_grouped_opcodes(context));hunks=[];rm=ad=0
        for g in groups:
            i1,i2=g[0][1],g[-1][2];j1,j2=g[0][3],g[-1][4];hunks.append({'start':i1,'remove':base[i1:i2],'insert':modified[j1:j2]})
            for t,a,b,c,d in g:
                if t in ('replace','delete'):rm+=b-a
                if t in ('replace','insert'):ad+=d-c
        # Previous exact patch route refuses same-start consecutive hunks; difflib generated groups are disjoint.
        raw=list(difflib.unified_diff(base,modified,n=context,lineterm=''))[2:]
        yes('dev.unified_hunk_parse',{'lines':raw},{'hunks':hunks,'changed_removed':rm,'changed_added':ad,'line_delta':len(modified)-len(base)})
        roundtrip.append({'source':base,'modified':modified,'lines':raw})
for l in [['@@ -1,2 +1,1 @@','-x','+y'],['@@ -1 +2 @@','-x','+y'],['--- a','+++ b','@@ -1 +1 @@','-a','+b'],['@@ -1 +1 @@',' x'],['@@ -0 +1 @@','-a','+b'],['@@ -1 +1 @@','-a','+b','\\ No newline at end of file']]:bad('dev.unified_hunk_parse',{'lines':l})
# Hand-checked file/directory fixtures, exact index and group order.
def path(p,inv=None,c=None,f=None,d=None):
    inv=inv or [];c=c or [];f=f or [];d=d or [];yes('dev.path_portability_audit',{'paths':p},{'portable':not(inv or c or f or d),'invalid_indices':inv,'case_or_duplicate_groups':c,'file_directory_conflicts':f,'directory_case_conflicts':d})
path(['src/a.py','README.md'])
path(['A/x','a/y'],d=[[[0],[1]]])
path(['Dir/file.txt','dir/FILE.txt','AUX.txt'],inv=[2],c=[[0,1]],d=[[[0],[1]]])
path(['foo','Foo/bar','foo/bar/baz'],f=[[0,1],[0,2],[1,2]],d=[[[1],[2]]])
path(['../x','NUL.tar','A.','/abc','foo\\bar','LPT9.txt','x/COM1.bin','ok'],inv=list(range(7)))
path(['src/file','src/file'],c=[[0,1]])
path([])
for p in [['x'*257],[None],['line\nfeed']]:bad('dev.path_portability_audit',{'paths':p})
(P/'execution-bridge/p09w3-cases.json').write_text(json.dumps({'positive':positive,'negative':negative,'roundtrip':roundtrip,'oracle_packaging_version':__import__('packaging').__version__},indent=2)+'\n')
print(len(positive),len(negative),len(roundtrip))
