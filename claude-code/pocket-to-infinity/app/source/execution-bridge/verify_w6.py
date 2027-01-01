import json,pathlib
from pocket_executor import Executor
e=Executor();assert len(e.routes)==800
root=pathlib.Path(__file__).resolve().parents[1]
p=root.parent/"reviewed-candidates"
cases=[]
for k in ('positive','negative'):
 for x in json.load(open(p/'superpowers-w5/cases.json'))[k]:cases.append((x['route'],x['arguments'],k=='positive'))
for route,args,expected in json.load(open(p/'superpowers-w6/cases.json')):cases.append((route,args,expected is not None))
for n in [199,200,201]:cases.append(('doc.markdown_fence_inventory',{'text':'~~~\n~~~\n'*n},n<=200))
for i,args in enumerate(json.load(open(p/'design-w6/cases.json'))):cases.append(('design.stacked_progress',args,i==0))
hm=json.load(open(p/'design-w5/proof.json'));cases.append(('design.heatmap',hm['args'],True));cases.append(('design.heatmap',{**hm['args'],'values':[[101]]},False))
out=[]
for route,args,ok in cases:
 r=e.run(route,args,'execute')
 assert r['status']==('EXECUTED' if ok else 'REFUSED'),(route,r)
 out.append({'route':route,'arguments':args,'status':r['status'],'result':r.get('result')})
(root/'W6_COMPUTE_PROOF.json').write_text(json.dumps(out,ensure_ascii=False))
print('800 registered,',len(out),'actual Python route checks',sum(x['status']=='EXECUTED' for x in out),'executed')
