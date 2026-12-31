import itertools,json,pathlib,subprocess,sys
p=pathlib.Path(__file__).with_name("definition_variants.py")
def call(a):return subprocess.run([sys.executable,"-I","-B",str(p)],input=json.dumps(a),encoding="utf-8",capture_output=True,timeout=5)
def row(t,d,s):return {"term":t,"definition":d,"source_label":s}
n=0
for a,b in itertools.product(["é","e\u0301","word","word "],repeat=2):
    rows=[row("term",a,"A"),row("term",b,"B"),row("term",a,"C"),row("Term",b,"A")]
    v=json.loads(call({"records":rows}).stdout);same=a==b
    assert v["terms"]==[{"term":"term","literal_variant_count":1 if same else 2,"review_needed":not same,"variants":[{"definition":a,"source_labels":["A","B","C"]}] if same else [{"definition":a,"source_labels":["A","C"]},{"definition":b,"source_labels":["B"]}]},{"term":"Term","literal_variant_count":1,"review_needed":False,"variants":[{"definition":b,"source_labels":["A"]}]}]
    assert v["source_records"]==4 and v["terms_with_literal_variants"]==(0 if same else 1);n+=1
bad=[[],[row("x","a","s"),row("x","b","s")],[row("","a","s")],[row("x","","s")],[row("x","a",0)],[row("x","\ud800","s")],[row("x","a"*2049,"s")]]
for rows in bad:assert call({"records":rows}).returncode==2
print(json.dumps({"positive":n,"refusals":len(bad)}))
