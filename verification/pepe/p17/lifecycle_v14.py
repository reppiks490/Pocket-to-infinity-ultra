"""Verify fixed v14 stdio lifecycle with harmless known calculations."""
import json,pathlib,subprocess,sys,hashlib
BASE=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py")),"mcp"]
versions=["2024-11-05","2025-03-26","2025-06-18","2025-11-25","2026-07-28"]
arg={"json_text":json.dumps({"trim_each_tail":"1/4","observations":[{"value":"0","weight":"1"},{"value":"10","weight":"2"},{"value":"100","weight":"1"}]},separators=(",",":"))}
def req(i,m,p=None):
    d={"jsonrpc":"2.0","id":i,"method":m}
    if p is not None:d["params"]=p
    return d
def run():
    out=[]
    for v in versions:
        q=[req(1,"initialize",{"protocolVersion":v,"capabilities":{},"clientInfo":{"name":"fixed-local-test","version":"1.0"}}),{"jsonrpc":"2.0","method":"notifications/initialized"},req(2,"ping"),req(3,"tools/list"),req(4,"tools/call",{"name":"math.exact_weighted_trim","arguments":arg}),req(5,"tools/call",{"name":"data.weighted_trim_csv_roundtrip","arguments":arg}),req(6,"tools/call",{"name":"math.exact_weighted_trim","arguments":{"json_text":"{}"}}),req(7,"ping")]
        p=subprocess.run(BASE,input="".join(json.dumps(x)+"\n" for x in q),text=True,capture_output=True,timeout=15,check=True)
        assert not p.stderr
        rows=list(map(json.loads,p.stdout.splitlines()));assert [x["id"] for x in rows]==list(range(1,8))
        i,first,listing,calc,cf,refuse,after=rows
        expect=v if v!="2026-07-28" else "2025-11-25"
        assert i["result"]["protocolVersion"]==expect and i["result"]["serverInfo"]["version"]=="14.0.0"
        assert first["result"]=={} and after["result"]=={}
        desc=listing["result"]["tools"];assert len(desc)==62 and len({x["name"] for x in desc})==62
        result=json.loads(calc["result"]["content"][0]["text"]);assert result["mean"]=="30" and result["trimmed_mean"]=="10"
        csv=json.loads(cf["result"]["content"][0]["text"]);assert hashlib.sha256(csv["csv"].encode()).hexdigest()==csv["sha256"]
        assert refuse["error"]["code"]==-32602
        out.append({"requested":v,"negotiated":expect,"fixed_tools":62,"two_result_digests":[hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":")).encode()).hexdigest(),csv["sha256"]],"refusal_and_recovery":True,"clean_eof":p.returncode==0,"notification_no_reply":True})
    print(json.dumps({"source_commit":"34d67eeaaba99c89ee174082793cb55ec413f62e","scope":"Direct isolated local protocol test only. 2026-07-28 request falls back; actual newer stateless client compatibility is unverified.","doc":"https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle","newer_changelog":"https://modelcontextprotocol.io/specification/2026-07-28/changelog","sessions":out},indent=2))
if __name__=="__main__":run()
