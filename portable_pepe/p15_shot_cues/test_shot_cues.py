import json,pathlib,subprocess,sys
p=pathlib.Path(__file__).with_name("shot_cues.py")
def call(x):
    return subprocess.run([sys.executable,"-I","-B",str(p)],input=json.dumps(x),encoding="utf-8",capture_output=True,timeout=5)
def shot(i,a,b):return {"id":i,"start_ms":a,"end_ms":b}
def cue(i,a,b):return {**shot(i,a,b),"text":"Original silent sign <star> é"}
n=0
for boundary in range(1,25):
    shots=[shot("a",0,boundary),shot("b",boundary,25)]
    for start,end in [(0,25),(boundary-1,boundary),(boundary,boundary+1)]:
        x={"shots":shots,"cues":[cue("c",start,end)]}
        r=call(x);assert r.returncode==0
        res=json.loads(r.stdout);assert res["captioned_ms"]==end-start
        reconstructed=[]
        for s in res["shots"]:
            for c in s["cues"]:
                reconstructed.extend(range(s["start_ms"]+c["start_ms"],s["start_ms"]+c["end_ms"]))
                assert c["text"]==x["cues"][0]["text"]
                assert c["continues_from_previous"]==(s["start_ms"]+c["start_ms"]>start)
                assert c["continues_into_next"]==(s["start_ms"]+c["end_ms"]<end)
        assert reconstructed==list(range(start,end));n+=1
base={"shots":[shot("a",0,10)],"cues":[cue("x",1,8)]}
bad=[{**base,"shots":[shot("a",0,5),shot("b",6,10)]},{**base,"shots":[shot("a",0,5),shot("b",4,10)]},{**base,"cues":[cue("x",1,11)]},{**base,"cues":[cue("x",1,5),cue("y",4,6)]},{**base,"shots":[shot("a",False,10)]},{**base,"cues":[cue("x",2,2)]},{**base,"cues":[cue("x",1,2),cue("x",3,4)]},{**base,"shots":[shot("a",0,5),shot("a",5,10)]}]
for x in bad:assert call(x).returncode==2
print(json.dumps({"positive":n,"refused":len(bad)}))
