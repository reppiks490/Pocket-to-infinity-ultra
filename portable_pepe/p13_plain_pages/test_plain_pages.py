import json,pathlib,subprocess,sys,tempfile
p=pathlib.Path(__file__).with_name("plain_pages.py")
def call(a):
    return subprocess.run([sys.executable,"-I","-B",str(p)],input=json.dumps(a),text=True,encoding="utf-8",capture_output=True,timeout=5)
n=0
for cap in range(2,15):
    sections=[{"heading":"α","lines":["line "+str(i) for i in range(cap-1)]},{"heading":"é","lines":["e\u0301",""]},{"heading":"Z","lines":["end"]}]
    r=call({"lines_per_page":cap,"sections":sections});assert r.returncode==0
    v=json.loads(r.stdout)
    assert all(1<=len(x)<=cap for x in v["pages"])
    assert [x for page in v["pages"] for x in page]==[x for s in sections for x in [s["heading"]]+s["lines"]]
    for s,loc in zip(sections,v["heading_locations"]):
        page=v["pages"][loc["page"]-1];i=loc["line"]-1
        assert page[i:i+2]==[s["heading"],s["lines"][0]]
    with tempfile.TemporaryDirectory() as tmp:
        f=pathlib.Path(tmp)/"proof.txt";f.write_bytes(v["text"].encode("utf-8"))
        assert [s.split("\n") for s in f.read_bytes().decode().split("\f")]==v["pages"]
    n+=1
base={"lines_per_page":3,"sections":[{"heading":"a","lines":["b"]}]}
bad=[{**base,"lines_per_page":1},{**base,"lines_per_page":True},{**base,"sections":[{"heading":"a","lines":[]}]},{**base,"sections":[{"heading":"a\n","lines":["b"]}]},{**base,"sections":[{"heading":"a","lines":["b\f"]}]},{**base,"sections":[{"heading":"","lines":["b"]}]},{**base,"sections":[{"heading":"a","lines":["\ud800"]}]}]
for a in bad:assert call(a).returncode==2
print(json.dumps({"positive":n,"refused":len(bad)}))
