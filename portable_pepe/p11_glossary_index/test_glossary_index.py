import json,pathlib,subprocess,sys
p=pathlib.Path(__file__).with_name("glossary_index.py")
def call(x):
    return subprocess.run([sys.executable,"-I","-B",str(p)],input=json.dumps(x),encoding="utf-8",capture_output=True,timeout=5)
cases=0
for n in range(1,17):
    text="😀é e\u0301 "+"cat "*n
    terms=["cat","é","e\u0301","CAT","absent"]
    r=call({"notes":[{"label":"note","text":text},{"label":"empty","text":""}],"terms":terms})
    assert r.returncode==0
    out=json.loads(r.stdout)["entries"]
    assert [x["count"] for x in out]==[n,1,1,0,0]
    assert out[0]["matches"]==[{"label":"note","start":6+4*i,"end":9+4*i} for i in range(n)]
    for item in out:
        assert all(text[m["start"]:m["end"]]==item["term"] for m in item["matches"])
    cases+=1
base={"notes":[{"label":"one","text":"abc"}],"terms":["a"]}
bad=[{**base,"terms":["a","a"]},{**base,"terms":[""]},{**base,"notes":[{"label":"one","text":"abc"},{"label":"one","text":"def"}]},{**base,"terms":["a"*65]},{**base,"notes":[{"label":"x","text":"x"*8193}]},{**base,"notes":[{"label":"x","text":"\ud800"}]},{**base,"notes":[{"label":0,"text":"a"}]},{**base,"notes":[{"label":"x","text":"a"*8192},{"label":"y","text":"a"*8192}]}]
for x in bad:assert call(x).returncode==2
print(json.dumps({"positive":cases,"refused":len(bad)}))
