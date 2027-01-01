import json,pathlib
from pocket_executor import Executor
from language import LANGUAGE
e=Executor();assert len(e.routes)==805
cases=[]
def check(route,args,want=None,status="EXECUTED"):
 r=e.run(route,args,"execute"); assert r["status"]==status,r
 if want is not None: assert r["result"]==want,(r,want)
 if status=="REFUSED": assert not r["attempted"]
 cases.append({"route":route,"arguments":args,"status":status,"result":r.get("result")})
for route,(_,args) in LANGUAGE.items():
 check(route,args)
 check(route,{**args,"extra":True},status="REFUSED")
check("search.snippet",{"text":"🙂 radar maps ice; ice reflects radar","query":"radar ice"},{"match":{"start":0,"end":3,"text":"radar maps ice"}})
check("text.chunks",{"text":"🙂 alpha beta gamma","width":2,"overlap":0},{"chunks":[{"start":0,"end":2,"text":"alpha beta"},{"start":2,"end":3,"text":"gamma"}]})
check("text.word_error_rate",{"reference":"the ocean is blue","hypothesis":"ocean is very blue"},{"edits":2,"rate":.5})
check("search.near_duplicates",{"documents":["two words","two words"],"threshold":.5},{"pairs":[]})
check("search.bm25",{"documents":["text"],"query":"!!!"},status="REFUSED")
check("text.chunks",{"text":"alpha beta","width":2,"overlap":2},status="REFUSED")
check("text.vocabulary",{"text":"a"*40000},status="REFUSED")
check("search.near_duplicates",{"documents":["a"]*257,"threshold":.5},status="REFUSED")
check("text.rouge_l",{"reference":"a "*2001,"hypothesis":"b "*2001},status="REFUSED")
check("text.term_audit",{"text":"a","required":["a"]*257,"discouraged":["b"]},status="REFUSED")
pathlib.Path("V31_LANGUAGE_PY.json").write_text(json.dumps(cases,indent=2,ensure_ascii=False));print(len(cases),sum(x["status"]=="EXECUTED" for x in cases),"executed")
