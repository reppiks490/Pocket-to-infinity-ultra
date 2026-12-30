"""Opt-in small, paced public live checks. No automatic retry, no credentials."""
import json,pathlib,sys,subprocess
HERE=pathlib.Path(__file__).resolve().parent
CMD=[sys.executable,'-I','-B',str(HERE/'native_public_metadata.py')]
def cli(route,args):
    p=subprocess.run(CMD+['call',route],input=json.dumps(args),text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=20)
    assert p.returncode==0, 'CLI provider unavailable: stop'
    return json.loads(p.stdout)
# One CLI observation from known historical year; then four distinct MCP calls
# in a single paced process. All are fixed harmless public metadata requests.
a=cli('culture.prize_year_metadata',{'year':2020})
assert a['http_status']==200 and a['data']['returned']==6
import time
time.sleep(1.1)
p=subprocess.Popen(CMD+['mcp'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
seq=0
def rpc(method,params):
    global seq
    seq+=1
    p.stdin.write(json.dumps({'jsonrpc':'2.0','id':seq,'method':method,'params':params})+'\n');p.stdin.flush()
    r=json.loads(p.stdout.readline());assert r['id']==seq and 'error' not in r, ('provider unavailable: stop',method)
    return r['result']
receipts=[]
def call(route,args):
    v=json.loads(rpc('tools/call',{'name':route,'arguments':args})['content'][0]['text'])
    assert v['http_status']==200 and len(v['response_sha256'])==64
    receipts.append({'route':route,'arguments':args,'result':v});return v['data']
try:
    assert rpc('initialize',{'protocolVersion':'2025-11-25','clientInfo':{'name':'metadata-proof','version':'1'},'capabilities':{}})['serverInfo']['name']=='pocket-public-metadata'
    p.stdin.write('{"jsonrpc":"2.0","method":"notifications/initialized"}\n');p.stdin.flush()
    assert rpc('tools/list',{})['tools']==json.loads((HERE/'manifest.json').read_text())
    b=call('culture.prize_year_metadata',{'year':2020})
    assert b==a['data'] and {r['category_en'] for r in b['entries']}=={'Chemistry','Economic Sciences','Literature','Peace','Physics','Physiology or Medicine'}
    deps=call('culture.met_departments',{})
    assert any(x['departmentId']==11 and x['displayName']=='European Paintings' for x in deps['departments'])
    obj=call('culture.met_object_metadata',{'object_id':437133})
    assert obj['record']['objectID']==437133 and obj['record']['department']=='European Paintings'
    page=call('culture.met_title_ids',{'title_query':'sunflowers','limit':3})
    assert page['returned']==3 and page['provider_total']>3 and page['may_be_truncated']
    assert rpc('ping',{})=={}
finally:p.stdin.close();p.wait(timeout=15)
print(json.dumps({'live_cli_calls':1,'live_mcp_calls':4,'distinct_provider_operations':4,'cli_receipt':a,'mcp_receipts':receipts,'scope':'Actual public metadata GET responses via fixed CLI/MCP paths. No images, fulltext or credentials. Provider output may change; identity and matched filters tested, no inferred licensing.'},indent=2))
