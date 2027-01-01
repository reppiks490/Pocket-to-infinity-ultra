"""Fresh single connection tests using real bundled native runtime; no user or network calls."""
import base64,io,json,pathlib,subprocess,sys,wave
p=subprocess.Popen([sys.executable,str(pathlib.Path(__file__).parent/"native_local_mcp.py")],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
def request(i,m,params={}):
 p.stdin.write(json.dumps({"jsonrpc":"2.0","id":i,"method":m,"params":params})+"\n");p.stdin.flush()
 r=json.loads(p.stdout.readline());assert r["id"]==i;return r
def call(i,name,a):
 r=request(i,"tools/call",{"name":name,"arguments":a})
 if "error" in r or r["result"].get("isError"):return r,None
 return r,json.loads(r["result"]["content"][0]["text"])
try:
 assert request(1,"initialize",{"protocolVersion":"2025-11-25"})["result"]["protocolVersion"]=="2025-11-25"
 tools=request(2,"tools/list")["result"]["tools"];names={x["name"] for x in tools}
 assert names=={"pocket_execution_routes","pocket_execute","pocket_task","pocket_native_omx","pocket_native_skill","pocket_native_media","pocket_native_omc","pocket_native_palette","pocket_native_lossless_audio"}
 r,base=call(3,"pocket_execution_routes",{"limit":1});assert base is not None and base["total"]==727;print("727 routes listed")
 r,math=call(4,"pocket_execute",{"route":"math.summary","arguments":{"values":[1,2,3]},"mode":"execute"});assert math is not None;print("baseline math",math["status"])
 r,inv=call(5,"pocket_native_omx",{"operation":"list_native_skills"});assert inv["requested_status"]["team"]=="active"
 r,goal=call(6,"pocket_native_omx",{"operation":"ultragoal_plan","title":"Prepare research report","goals":["Collect notes","Review headings"]});assert goal["result"]["summary"]["total"]==2 and not goal["agent_dispatch"]
 r,doc=call(7,"pocket_native_omx",{"operation":"deepinit","directories":["src","docs"]});assert len(doc["documents"])==3
 r,skill=call(8,"pocket_native_skill",{"host":"omc","name":"deep-dive"});assert skill["resolved_skill"]=="research" and not skill["native_execution"]
 r,sp=call(9,"pocket_native_skill",{"host":"superpowers","name":"verification-before-completion"});assert sp["version"]=="7.1.0"
 b=io.BytesIO()
 with wave.open(b,"wb") as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000);w.writeframes(b"\0\0"*100)
 r,media=call(10,"pocket_native_media",{"kind":"wav","data_base64":base64.b64encode(b.getvalue()).decode()});assert media["metadata"]["streams"][0]["sample_rate"]=="8000"
 r,omc=call(20,"pocket_native_omc",{"operation":"ultragoal_plan","title":"Report","goals":["Outline","Review"]});assert omc["summary"]["pending"]==2 and not omc["agent_dispatch"]
 r,append=call(21,"pocket_native_omx",{"operation":"ultragoal_append","title":"Report","goals":["Outline","Review"],"append_title":"Check citations","append_objective":"Confirm references"});assert append["result"]["summary"]["pending"]==3
 r,newskill=call(22,"pocket_native_skill",{"host":"omc","name":"ultragoal"});assert newskill["retrieval_only"]
 r,design=call(23,"pocket_native_palette",{"title":"Pocket","colors":["#102030","#e7b65a"]});assert design["png_sha256"]
 r,audio=call(24,"pocket_native_lossless_audio",{"wav_base64":base64.b64encode(b.getvalue()).decode()});assert audio["pcm_sha256"]==audio["decoded_pcm_sha256"]
 for j,route in enumerate(["doc.markdown_outline","doc.markdown_link_inventory","doc.markdown_anchor_audit"]):
  r,x=call(25+j,"pocket_execute",{"route":route,"arguments":{"text":"# Start\n[Jump](#start)"},"mode":"execute"});assert x and x["status"]=="EXECUTED"
 for j,(route,args) in enumerate([("census.acs1_group_metadata",{"year":2023,"group":"B01001"}),("census.acs1_variable_metadata",{"year":2023,"variable":"B01001_001E"}),("census.acs1_geography_metadata",{"year":2023}),("census.acs1_group_index",{"year":2023,"prefix":"B010"})]):
  r,x=call(28+j,"pocket_execute",{"route":route,"arguments":args,"mode":"execute"});assert x and x["status"]=="EXECUTED"
 for i,n,a in [(32,"pocket_native_omc",{"operation":"unknown"}),(33,"pocket_native_palette",{"title":"x","colors":["#123456","#345678"],"extra":True}),(34,"pocket_native_lossless_audio",{"wav_base64":"bad"}),(11,"pocket_native_omx",{"operation":"unknown"}),(12,"pocket_native_skill",{"host":"omc","name":"../x"}),(13,"pocket_native_media",{"kind":"wav","data_base64":"bad"})]:
  r,x=call(i,n,a);assert x is None
 proof={"tool_names":sorted(names),"baseline_list":base,"baseline_math":math,"native_goal":goal,"native_docs_count":len(doc["documents"]),"native_inventory_status":inv["requested_status"],"deep_dive_resolution":skill["resolved_skill"],"superpowers_version":sp["version"],"media":media,"refusals":6,"omc":omc,"omx_append":append,"palette":{k:v for k,v in design.items() if k not in ("svg","png")},"audio":{k:v for k,v in audio.items() if k!="flac_base64"}}
 pathlib.Path("NATIVE_W2_PROOF.json").write_text(json.dumps(proof,indent=2))
 print("One fresh MCP connection: baseline compute, native vendor inventory, real goal and AGENTS artifacts, skill retrieval, media probe, six refusals and seven added route executions passed")
finally:
 p.stdin.close();p.wait(timeout=15);p.stdout.close()
