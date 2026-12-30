"""Independent SQL, brute-force, schema enumeration and column provenance oracle."""
import json,itertools,random,sqlite3
from pathlib import Path
P=Path(__file__).resolve().parent.parent
positive=[];negative=[];examples={}
def add(route,args,expected):
    positive.append(dict(route=route,args=args,expected=expected));examples.setdefault(route,args)
def bad(route,args):negative.append(dict(route=route,args=args))
def tagged(v):
    return json.dumps(['boolean' if type(v) is bool else 'number' if type(v) in (int,float) else 'string',v],separators=(',',':'))
def key(r,ks):
    if any(k not in r for k in ks):return (None,'MISSING')
    if any(r[k] is None for k in ks):return (None,'NULL')
    return (json.dumps([tagged(r[k]) for k in ks]),None)
r=random.Random(19104)
for seed in range(12):
    rows=[]
    for i in range(seed+4):
        row={'a':r.choice([1,True,'1',2]),'b':r.choice(['x','y',None]),'c':r.choice([7,'7',None])}
        if i%7==0:row.pop('b')
        rows.append(row)
    con=sqlite3.connect(':memory:');con.execute('CREATE TABLE t(i INT PRIMARY KEY,k TEXT,dep TEXT)')
    invalid=[];invalid_fd=[]
    for i,row in enumerate(rows):
        k,err=key(row,['a','b']);d,er2=key(row,['c'])
        if err:invalid.append({'row':i,'code':err})
        if err or er2:invalid_fd.append({'row':i,'code':err or er2})
        con.execute('INSERT INTO t VALUES(?,?,?)',(i,k,d))
    distinct=con.execute('SELECT COUNT(DISTINCT k) FROM t').fetchone()[0]
    dup=[json.loads(x[0]) for x in con.execute('SELECT json_group_array(i) FROM t WHERE k IS NOT NULL GROUP BY k HAVING COUNT(*)>1 ORDER BY MIN(i)')]
    add('data.composite_unique',{'rows':rows,'keys':['a','b']},{'valid':not(dup or invalid),'duplicate_groups':dup,'invalid_rows':invalid,'distinct_valid_keys':distinct})
    conflict=[]
    for (k,) in con.execute('SELECT k FROM t WHERE k IS NOT NULL AND dep IS NOT NULL GROUP BY k HAVING COUNT(DISTINCT dep)>1 ORDER BY MIN(i)'):
        conflict.append([json.loads(z[0]) for z in con.execute('SELECT json_group_array(i) FROM t WHERE k=? AND dep IS NOT NULL GROUP BY dep ORDER BY MIN(i)',(k,))])
    det=con.execute('SELECT COUNT(DISTINCT k) FROM t WHERE dep IS NOT NULL').fetchone()[0]
    add('data.functional_dependency',{'rows':rows,'determinants':['a','b'],'dependents':['c']},{'holds':not(conflict or invalid_fd),'conflicting_groups':conflict,'invalid_rows':invalid_fd,'distinct_determinants':det})
    con.execute('CREATE TABLE p(i INT,k TEXT)')
    parents=[{'id':1,'cat':'x'},{'id':True,'cat':'x'},{'id':1,'cat':'x'},{'id':'1','cat':'y'}, {'id':None,'cat':'x'},{}]
    ip=[]
    for i,row in enumerate(parents):
        k,err=key(row,['id','cat'])
        if err:ip.append({'row':i,'code':err})
        con.execute('INSERT INTO p VALUES(?,?)',(i,k))
    pd=[json.loads(z[0]) for z in con.execute('SELECT json_group_array(i) FROM p WHERE k IS NOT NULL GROUP BY k HAVING COUNT(*)>1 ORDER BY MIN(i)')]
    match=[];orphan=[];amb=[]
    for i,count,pid in con.execute('SELECT t.i,COUNT(p.i),MIN(p.i) FROM t LEFT JOIN p ON t.k=p.k WHERE t.k IS NOT NULL GROUP BY t.i ORDER BY t.i'):
        if count==0:orphan.append(i)
        elif count==1:match.append([i,pid])
        else:amb.append(i)
    add('data.foreign_key_check',{'child':rows,'parent':parents,'child_keys':['a','b'],'parent_keys':['id','cat']},{'valid':not(pd or ip or orphan or amb or invalid),'matches':match,'orphan_rows':orphan,'ambiguous_rows':amb,'invalid_child':invalid,'invalid_parent':ip,'duplicate_parent_groups':pd})
    columns=[{'name':k,'values':[v.get(k) for v in rows],'missing_indices':[i for i,v in enumerate(rows) if k not in v]} for k in ['a','b','c']]
    add('data.decolumnarize',{'row_count':len(rows),'columns':columns},{'rows':rows})
    interval=[]
    for i in range(seed+5):
        start=r.randrange(-5,6);interval.append({'g':r.choice([1,True,'1']),'s':start,'e':start+r.randrange(1,5)})
    pairs=[[i,j] for i,j in itertools.combinations(range(len(interval)),2) if tagged(interval[i]['g'])==tagged(interval[j]['g']) and max(interval[i]['s'],interval[j]['s'])<min(interval[i]['e'],interval[j]['e'])]
    add('data.interval_overlap_audit',{'rows':interval,'group_keys':['g'],'start':'s','end':'e'},{'valid':not pairs,'overlapping_pairs':pairs,'interval_count':len(interval),'boundary':'half_open'})
# Explicit independent schema counterexample catalog. A reader checks all writer-compatible scalar rows, including extra column.
def sch(t,req=True,nullable=False):return {'type':t,'required':req,'nullable':nullable}
def schema_case(w,r,wa,ra,reasons):
    add('data.schema_compatibility',{'writer':w,'reader':r,'writer_allow_extra':wa,'reader_allow_extra':ra},{'compatible':not reasons,'direction':'writer_to_reader','reasons':[{'field':f,'code':c} for f,c in reasons]})
schema_case({'x':sch('integer')},{'x':sch('number')},False,False,[])
schema_case({'x':sch('number',False,True)},{'x':sch('integer')},False,False,[('x','REQUIRED_NOT_GUARANTEED'),('x','NULL_NOT_ACCEPTED'),('x','TYPE_NOT_ACCEPTED')])
schema_case({'x':sch('integer')},{'y':sch('number')},False,False,[('y','REQUIRED_NOT_GUARANTEED'),('x','WRITER_FIELD_NOT_ACCEPTED')])
schema_case({'x':sch('integer')},{'x':sch('number'),'y':sch('string',False)},True,True,[('y','UNCONSTRAINED_WRITER_FIELD')])
schema_case({'x':sch('integer')},{'x':sch('number')},True,False,[(None,'UNCONSTRAINED_WRITER_EXTRAS')])
schema_case({'x':sch('integer'),'z':sch('boolean')},{'x':sch('number')},False,True,[])
schema_case({'x':sch('integer')},{'x':sch('number'),'y':sch('boolean',False)},False,False,[])
# Boundary and positive controls distinct from generated cases.
add('data.composite_unique',{'rows':[{'x':1},{'x':True},{'x':'1'}],'keys':['x']},{'valid':True,'duplicate_groups':[],'invalid_rows':[],'distinct_valid_keys':3})
add('data.foreign_key_check',{'child':[{'x':1}],'parent':[{'y':1}],'child_keys':['x'],'parent_keys':['y']},{'valid':True,'matches':[[0,0]],'orphan_rows':[],'ambiguous_rows':[],'invalid_child':[],'invalid_parent':[],'duplicate_parent_groups':[]})
add('data.functional_dependency',{'rows':[{'x':1,'y':2},{'x':1,'y':2}],'determinants':['x'],'dependents':['y']},{'holds':True,'conflicting_groups':[],'invalid_rows':[],'distinct_determinants':1})
add('data.interval_overlap_audit',{'rows':[{'g':'a','s':0,'e':1},{'g':'a','s':1,'e':2}],'group_keys':['g'],'start':'s','end':'e'},{'valid':True,'overlapping_pairs':[],'interval_count':2,'boundary':'half_open'})
add('data.decolumnarize',{'row_count':0,'columns':[{'name':'a','values':[],'missing_indices':[]}]},{'rows':[]})
bad('data.composite_unique',{'rows':[],'keys':['x','x']})
bad('data.composite_unique',{'rows':[{'constructor':1}],'keys':['x']})
bad('data.foreign_key_check',{'child':[],'parent':[],'child_keys':['x'],'parent_keys':['x','y']})
bad('data.functional_dependency',{'rows':[],'determinants':['x'],'dependents':['x']})
bad('data.schema_compatibility',{'writer':{'x':sch('array')},'reader':{'x':sch('number')},'writer_allow_extra':False,'reader_allow_extra':False})
bad('data.decolumnarize',{'row_count':1,'columns':[{'name':'x','values':[1],'missing_indices':[0]}]})
bad('data.decolumnarize',{'row_count':1,'columns':[{'name':'x','values':[None],'missing_indices':[0,0]}]})
bad('data.decolumnarize',{'row_count':1,'columns':[{'name':'__proto__','values':[None],'missing_indices':[]}]})
bad('data.decolumnarize',{'row_count':2,'columns':[{'name':'x','values':[None],'missing_indices':[]}]})
bad('data.interval_overlap_audit',{'rows':[{'g':'x','s':1,'e':1}],'group_keys':['g'],'start':'s','end':'e'})
bad('data.interval_overlap_audit',{'rows':[{'g':'x','s':0,'e':1}]*102,'group_keys':['g'],'start':'s','end':'e'})
bad('data.interval_overlap_audit',{'rows':[{'g':'x','s':True,'e':2}],'group_keys':['g'],'start':'s','end':'e'})
bad('data.interval_overlap_audit',{'rows':[{'g':None,'s':0,'e':1}],'group_keys':['g'],'start':'s','end':'e'})
(P/'execution-bridge/p10w2-cases.json').write_text(json.dumps({'positive':positive,'negative':negative},indent=2)+'\n')
p=P/'galaxy/examples.json';x=json.loads(p.read_text());assert not set(examples)&set(x) or all(x[k]==v for k,v in examples.items());x.update(examples);p.write_text(json.dumps(x,indent=2)+'\n')
print(len(positive),len(negative),len(examples))
