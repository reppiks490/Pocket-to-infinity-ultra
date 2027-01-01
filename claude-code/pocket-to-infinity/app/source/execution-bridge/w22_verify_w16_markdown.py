import json,pathlib
from pocket_executor import Executor
e=Executor();assert len(e.routes)==805
cases=[]
def ck(route,a,want=None,status='EXECUTED'):
 r=e.run(route,a,'execute');assert r['status']==status,r
 if want is not None:
  for k,v in want.items():assert r['result'][k]==v,(k,r)
 if status=='REFUSED':assert not r['attempted']
 cases.append({'route':route,'arguments':a,'status':status,'result':r.get('result')})
R='doc.markdown_reference_audit';F='doc.markdown_footnote_audit';I='doc.markdown_image_inventory'
ck(R,{'text':'[guide][Docs] [missing][X]\n[docs]: guide.md\n[DOCS]: other.md\n[unused]: u.md\n```\n[inside][Y]\n```','limit':10},{'definitions':2,'references':2,'missing':[{'id':'x','line':1}],'duplicates':[{'id':'docs','line':3,'first_line':2}],'unused':[{'id':'unused','line':4}],'valid':False})
ck(R,{'text':'`[a][b]`\n[😀][OK]\n[ok]: note.md\n    [ignored][u]\n![image][img]','limit':1},{'references':1,'missing_count':0,'valid':True})
ck(R,{'text':'[a][x] [b][y]\n[unused]: x','limit':1},{'missing_count':2,'truncated':True})
ck(F,{'text':'Words[^N] [^lost]\r\n[^n]: first\n[^N]: duplicate\n[^unused]: note\n~~~\n[^ignored]\n~~~','limit':5},{'references':2,'missing':[{'id':'lost','line':1}],'duplicates':[{'id':'n','line':3,'first_line':2}],'unused':[{'id':'unused','line':4}],'valid':False})
ck(F,{'text':'`[^ignored]`\n[^good]\n[^GOOD]: here','limit':1},{'references':1,'valid':True,'unused_count':0})
ck(F,{'text':'[^n]\n[^n]: here\n[^n]: again','limit':1},{'duplicate_count':1,'valid':False})
ck(I,{'text':'![diagram](chart.png) ![](other.png)\n![alt](https://example.com/plot.png "caption")\n`![x](no.png)`\n```\n![x](no2.png)\n```','limit':2},{'count':3,'missing_alt_count':1,'items':[{'line':1,'alt':'diagram','target':'chart.png','kind':'relative','missing_alt':False},{'line':1,'alt':'','target':'other.png','kind':'relative','missing_alt':True}],'truncated':True})
ck(I,{'text':'![😀](./plot.png)\n![  ](<plot.png>)\n    ![ignored](no.png)','limit':3},{'count':2,'missing_alt_count':1})
ck(I,{'text':'![x](a(b).png)\n![bad](with space.png)\n[not image](foo.png)','limit':1},{'count':0})
for r in (R,F,I):
 for a in [{'text':'x','limit':0},{'text':'x','limit':True},{'text':'x','limit':101},{'text':'x','limit':1,'extra':1},{'text':'x\0','limit':1},{'text':'😀'*8001,'limit':1}]:ck(r,a,status='REFUSED')
pathlib.Path('COMPUTE_W16_PY.json').write_text(json.dumps(cases,indent=2,ensure_ascii=False));print(len(cases),'actual Python calls;',sum(c['status']=='EXECUTED' for c in cases),'executed')
