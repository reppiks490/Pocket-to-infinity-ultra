import json,hashlib,sys
from pathlib import Path
from transform_ops import quality
headers=['region','id','required','optional']
rows=[['A',True,'',None],['A',1,0,'x'],['A',1,None,'y'],['B',1,False,None],['A','1','v',None],['B',None,'v',None],[None,1,None,None],['A',True,'v','z'],['A',False,'v',None],['A',0,'v',None]]
base=dict(rows=10,distinct_complete_keys=6,missing_key_indices=[5,6],duplicate_groups=[{'key':['A',True],'indices':[0,7]},{'key':['A',1],'indices':[1,2]}],missing_required=[{'index':2,'columns':['required']},{'index':6,'columns':['required']}],missing_counts={'required':2},valid=False)
cases=[]
def test(id,h,r,k,req,want):
 a=dict(table=dict(headers=h,rows=r),key_columns=k,required_columns=req)
 try:out=quality(a)
 except ValueError:out='refused'
 cases.append(dict(id=id,args=a,expected=want,actual=out,pass_=json.dumps(out,sort_keys=True)==json.dumps(want,sort_keys=True)))
test('typed-compound',headers,rows,['region','id'],['required'],base)
perm=[3,1,0,2]
test('columns-reordered',[headers[i] for i in perm],[[r[i] for i in perm] for r in rows],['region','id'],['required'],base)
rev={**base,'duplicate_groups':[{'key':[True,'A'],'indices':[0,7]},{'key':[1,'A'],'indices':[1,2]}]}
test('key-order-reversed',headers,rows,['id','region'],['required'],rev)
test('duplicate-key-field',headers,rows,['id','id'],['required'],'refused')
test('unknown-composite-key',headers,rows,['id','missing'],['required'],'refused')
test('optional-became-required',headers,rows,['region','id'],['required','optional'],{**base,'missing_required':[{'index':i,'columns':v} for i,v in [(0,['optional']),(2,['required']),(3,['optional']),(4,['optional']),(5,['optional']),(6,['required','optional']),(8,['optional']),(9,['optional'])]],'missing_counts':{'required':2,'optional':7}})
# Untyped Python key conflates bool/number; JSON exact type comparison also catches wrong bool/number output.
naive=len(set((r[0],r[1]) for r in rows if r[0] is not None and r[1] is not None))
assert naive!=base['distinct_complete_keys']
print(json.dumps(dict(target_commit='daefae5d82e2f06337748607a132e0c2f0482b16',target_sha256=hashlib.sha256(Path('transform_ops.py').read_bytes()).hexdigest(),python=sys.version,naiveDistinct=naive,cases=cases,passed=sum(c['pass_'] for c in cases)),indent=2));sys.exit(not all(c['pass_'] for c in cases))
