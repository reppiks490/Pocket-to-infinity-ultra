import json,hashlib,sys
from pathlib import Path
from bitemporal import retrieve
T='2024-02-29T00:00:00Z';BEFORE='2024-02-28T23:59:59Z';AFTER='2024-02-29T00:00:01Z'
def row(e,r,eff,rec,v):return dict(entity_id=e,revision_id=r,effective_at=eff,recorded_at=rec,payload=dict(value=v))
a=row('a','a1',BEFORE,BEFORE,3);b=row('b','b1',T,T,4)
f=[row('a','a2',BEFORE,AFTER,7),row('c','c1',AFTER,T,8),row('d','d1',AFTER,AFTER,9)]
cases=[]
def test(id,rows,known,eff,selected,counts):
 args=dict(revisions=rows,effective_at=eff,known_at=known)
 try:r=retrieve(**args);actual=dict(selected=r['selected'],counts=r['counts'])
 except ValueError:actual='refused'
 expected=dict(selected=selected,counts=dict(zip(['input','selected','rejected','excluded','excluded_effective','excluded_recorded','excluded_both','superseded'],counts))) if counts else 'refused'
 cases.append(dict(id=id,args=args,expected=expected,actual=actual,pass_=actual==expected))
test('cutoff-exact-inclusive',[a,b],T,T,[a,b],[2,2,0,0,0,0,0,0])
test('one-second-later-excluded',[a,b]+f,T,T,[a,b],[5,2,0,3,1,1,1,0])
test('knowledge-advances-effective-stays-fixed',[a,b]+f,AFTER,T,[f[0],b],[5,2,0,2,2,0,0,1])
test('both-cutoffs-advance',[a,b]+f,AFTER,AFTER,[f[0],b,f[1],f[2]],[5,4,0,0,0,0,0,1])
# Historical selected records are invariant, but entire audit counts differ when future batch grows.
canon=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
x,y=cases[0]['actual'],cases[1]['actual']
assert canon(x['selected'])==canon(y['selected']) and canon(x)!=canon(y)
# Documented global uniqueness policy refuses malformed additions even outside cutoffs.
bad={**f[2],'revision_id':'a1'}
test('future-duplicate-id-fails-closed',[a,b,bad],T,T,None,None)
print(json.dumps(dict(target_commit='c0b8109a26f46ca8b4b22e664341c61ee11f67a5',target_sha256=hashlib.sha256(Path('bitemporal.py').read_bytes()).hexdigest(),python=sys.version,scope='supplied synthetic timestamps only, no provider authenticity or complete historical data claim',selected_invariant_checksum=hashlib.sha256(canon(x['selected'])).hexdigest(),countercontrol='whole report differs because out-of-cutoff audit counts include supplied future volume; do not substitute report metadata for historical selected records',cases=cases,passed=sum(c['pass_'] for c in cases)),indent=2));sys.exit(not all(c['pass_'] for c in cases))
