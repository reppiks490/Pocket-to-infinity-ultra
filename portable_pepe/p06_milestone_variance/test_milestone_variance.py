import json,pathlib,subprocess,sys
p=pathlib.Path(__file__).with_name("milestone_variance.py")
def call(rows):
    return subprocess.run([sys.executable,"-I","-B",str(p)],input=json.dumps({"milestones":rows}),text=True,encoding="utf-8",capture_output=True,timeout=5)
def row(i,a,b):return {"id":i,"baseline":a,"revised":b}
known=[("2000-02-28","2000-03-01",2),("1900-02-28","1900-03-01",1),("2024-02-29","2024-03-01",1),("2023-12-31","2024-01-01",1),("2024-03-01","2024-02-28",-2),("0001-01-01","0001-01-01",0),("9999-12-31","0001-01-01",-3652058)]
n=0
for a,b,d in known:
    for old,new,delta in [(a,b,d),(b,a,-d)]:
        r=call([row("é",old,new),row("e\u0301",None,new),row("x",old,None)])
        assert r.returncode==0
        value=json.loads(r.stdout)
        status="later" if delta>0 else "earlier" if delta<0 else "unchanged"
        assert value["milestones"]==[{**row("é",old,new),"calendar_day_variance":delta,"status":status},{**row("e\u0301",None,new),"calendar_day_variance":None,"status":"unplanned"},{**row("x",old,None),"calendar_day_variance":None,"status":"unscheduled"}]
        assert value["comparable"]==1 and sum(value["counts"].values())==3 and value["counts"][status]==1
        n+=1
base=row("x","2024-01-01","2024-01-01")
bad=[[],[row("x","2023-02-29","2023-03-01")],[row("x","2024-1-01","2024-01-01")],[row("x",None,None)],[base,base],[row("x",False,"2024-01-01")],[row("","2024-01-01",None)],[row("x","20240101",None)]]
for rows in bad:assert call(rows).returncode==2
print(json.dumps({"positive":n,"refused":len(bad)}))
