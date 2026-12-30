"""Check all Signal Lab routes and its HTML workflow through unified MCP."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
HERE=ROOT/'portable_unified'
sys.path.insert(0,str(HERE))
import unified

def request(process,method,params,identifier):
    process.stdin.write(json.dumps({'jsonrpc':'2.0','id':identifier,'method':method,'params':params})+'\n')
    process.stdin.flush()
    reply=json.loads(process.stdout.readline())
    assert reply.get('id')==identifier,reply
    return reply

signal=json.loads((ROOT/'signal_lab/manifest.json').read_text())
groups=json.loads((HERE/'manifest.json').read_text())
specs=signal['tools']
names,descriptors=unified.load()
assert len(specs)==40 and len(descriptors)==385 and len(names)==385
assert len(set(names))==385
assert {d['id'] for d in specs}|{'lab.document'}=={d['name'] for d in groups['signal']}
for original,descriptor in zip(specs,groups['signal']):
    assert descriptor=={'name':original['id'],
        'description':original['title']+' — '+original['description'],
        'inputSchema':original['input'],'outputSchema':original['output']}
    assert names[original['id']]=='signal'
report_spec=next(d for d in specs if d['id']=='lab.report')
doc_descriptor=next(d for d in groups['signal'] if d['name']=='lab.document')
assert doc_descriptor['inputSchema']==report_spec['input']
assert doc_descriptor['outputSchema']['additionalProperties'] is False

node=shutil.which('node')
assert node
node_env={'PATH':str(Path(node).parent),'LANG':'C.UTF-8'}
checked=0
refusals=0
with subprocess.Popen([sys.executable,'-I','-B',str(HERE/'unified.py'),'mcp'],
        stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
        text=True,encoding='utf8',bufsize=1) as process:
    listing=request(process,'tools/list',{},1)['result']['tools']
    assert len(listing)==385 and [x['name'] for x in listing]==[x['name'] for x in descriptors]
    for i,spec in enumerate(specs,2):
        identifier=spec['id']
        argument=spec['example']
        response=request(process,'tools/call',{'name':identifier,'arguments':argument},i)
        assert 'error' not in response,response
        envelope=response['result']
        assert envelope['isError'] is False
        got=json.loads(envelope['content'][0]['text'])
        direct=subprocess.run([node,str(ROOT/'signal_lab/portable.mjs'),'call',identifier],
            cwd=ROOT,input=json.dumps(argument,allow_nan=False),text=True,
            capture_output=True,timeout=20,env=node_env)
        assert direct.returncode==0,(identifier,direct.stderr)
        assert got==json.loads(direct.stdout),(identifier,'unified changed result')
        checked+=1
        try: unified.invoke(names,identifier,{**argument,'unexpected_signal_field':True})
        except (ValueError,TypeError): refusals+=1
        else: raise AssertionError((identifier,'extra field accepted'))
    report_arg=report_spec['example']
    composite=request(process,'tools/call',{'name':'lab.document','arguments':report_arg},98)
    assert 'error' not in composite,composite
    artifact=json.loads(composite['result']['content'][0]['text'])
    assert artifact['sha256'] and '<script' not in artifact['html']
    assert 'Root mean square' in artifact['html']
    bad=request(process,'tools/call',{'name':'signal.__unknown','arguments':{}},99)
    assert 'error' in bad
    duplicate='{"jsonrpc":"2.0","id":100,"method":"tools/call","params":{"name":"sensor.levels","name":"sensor.read","arguments":{}}}\n'
    process.stdin.write(duplicate)
    process.stdin.flush()
    assert json.loads(process.stdout.readline())['error']['code']==-32700
    process.stdin.close()
    assert process.wait(timeout=10)==0,process.stderr.read()

artifact=unified.invoke(names,'lab.document',report_spec['example'])
assert artifact['bytes']==len(artifact['html'].encode()) and len(artifact['sha256'])==64
metadata=unified.invoke(names,'html.document_metadata',{'html':artifact['html']})
tables=unified.invoke(names,'html.extract_tables',{'html':artifact['html']})
assert metadata['h1_count']==1
assert metadata['title_values']==['Pocket to Infinity · Signal report']
assert any(t['caption']=='Analyzed channel' for t in tables['tables'])
paired={'source':{'csv':'\n'.join(f'{i/32},{i/16}' for i in range(64)),
 'separator':'comma','header':False,'channel':0,'sampleRate':32},'referenceColumn':1}
pairartifact=unified.invoke(names,'lab.document',paired)
assert 'Comparison with column 2' in pairartifact['html']
assert all(tag not in pairartifact['html'].lower() for tag in ('<script','<iframe','<img'))
print(json.dumps({'originalTools':40,'composedDocuments':1,'unifiedTotal':385,
 'mcpCalls':checked+1,'directParityChecks':checked,'extraFieldRefusals':refusals,
 'unknownToolRefused':True,'duplicateJSONRefused':True,'htmlReadbackChecks':3,
 'sourcePinCount':len(json.loads((HERE/'source_pins.json').read_bytes())),'scope':'Local first-party calculations and bounded HTML, no providers or installs'}))
