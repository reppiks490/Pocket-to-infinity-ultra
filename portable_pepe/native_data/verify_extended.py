"""Actual fixed native CLI and stdio parity for five additional methods."""
import json,pathlib,subprocess,sys
p=pathlib.Path(__file__).with_name("native_data.py")
base=[sys.executable,"-I","-B",str(p)]
def cli(n,a):
    return subprocess.run(base+["call",n],input=json.dumps(a),text=True,encoding="utf-8",capture_output=True,timeout=5)
cases=[
 ("data.reorder_columns",{"rows":[[None,False,0,"é"]],"order":[3,2,0,1]},{"rows":[["é",0,None,False]],"inverse_order":[2,3,1,0]}),
 ("text.glossary_concordance",{"notes":[{"label":"a","text":"é e\u0301 é"}],"terms":["é","e\u0301"]},{"offset_unit":"Unicode code points","matching":"literal nonoverlapping case-sensitive","entries":[{"term":"é","count":2,"matches":[{"label":"a","start":0,"end":1},{"label":"a","start":5,"end":6}]},{"term":"e\u0301","count":1,"matches":[{"label":"a","start":2,"end":4}]}]}),
 ("media.silent_shot_cues",{"shots":[{"id":"a","start_ms":0,"end_ms":10},{"id":"b","start_ms":10,"end_ms":20}],"cues":[{"id":"c","start_ms":8,"end_ms":11,"text":"Original sign"}]},{"duration_ms":20,"captioned_ms":3,"shots":[{"shot_id":"a","start_ms":0,"duration_ms":10,"cues":[{"cue_id":"c","start_ms":8,"end_ms":10,"text":"Original sign","continues_from_previous":False,"continues_into_next":True}]},{"shot_id":"b","start_ms":10,"duration_ms":10,"cues":[{"cue_id":"c","start_ms":0,"end_ms":1,"text":"Original sign","continues_from_previous":True,"continues_into_next":False}]}],"unit":"milliseconds","interval":"half-open"}),
 ("text.split_line_endings",{"text":"é\r\ne\u0301\u2028"},{"rows":[{"text":"é","ending":"CRLF"},{"text":"e\u0301","ending":"LS"},{"text":"","ending":"NONE"}],"normalized_lf":"é\ne\u0301\n","changed":True}),
 ("text.restore_line_endings",{"rows":[{"text":"é","ending":"CRLF"},{"text":"e\u0301","ending":"LS"},{"text":"","ending":"NONE"}]},{"text":"é\r\ne\u0301\u2028"})
]
bad=[("data.reorder_columns",{"rows":[[1,2]],"order":[0,0]}),("text.glossary_concordance",{"notes":[{"label":"x","text":"abc"}],"terms":["a","a"]}),("media.silent_shot_cues",{"shots":[{"id":"x","start_ms":1,"end_ms":3}],"cues":[]}),("text.split_line_endings",{"text":None}),("text.restore_line_endings",{"rows":[{"text":"","ending":"LF"}]})]
req=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"Pocket-fixed-test","version":"2"}}},{"jsonrpc":"2.0","method":"notifications/initialized"},{"jsonrpc":"2.0","id":2,"method":"tools/list"}]
for i,(n,a,*_) in enumerate(cases+bad,3):req.append({"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":n,"arguments":a}})
res=subprocess.run(base+["mcp"],input="".join(json.dumps(q)+"\n" for q in req),text=True,encoding="utf-8",capture_output=True,timeout=10,check=True)
replies=list(map(json.loads,res.stdout.splitlines()))
assert len(replies)==12 and len(replies[1]["result"]["tools"])==143
for i,(n,a,expected) in enumerate(cases,2):
    c=cli(n,a);assert c.returncode==0
    assert json.dumps(json.loads(c.stdout),sort_keys=True)==json.dumps(expected,sort_keys=True)
    assert json.dumps(json.loads(replies[i]["result"]["content"][0]["text"]),sort_keys=True)==json.dumps(expected,sort_keys=True)
for i,(n,a) in enumerate(bad,7):
    assert cli(n,a).returncode!=0
    assert replies[i]["error"]["code"]==-32602
print(json.dumps({"new_methods":5,"positive_transport_calls":10,"refusals":10,"discovered":143}))
