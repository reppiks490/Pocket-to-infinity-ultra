"""Replay every reviewed fixture through the single local MCP and check boundaries."""
import json,pathlib,subprocess,sys,tempfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
HERE=ROOT/'portable_unified'
CMD=[sys.executable,'-I','-B',str(HERE/'unified.py')]
GROUPS=json.loads((HERE/'manifest.json').read_text())

def request(p,msg):
    p.stdin.write(json.dumps(msg)+'\n');p.stdin.flush()
    r=json.loads(p.stdout.readline());assert r['id']==msg['id'],r;return r

def direct(method,params,i=1):return {'jsonrpc':'2.0','id':i,'method':method,'params':params}
def transform(src,folder,old,new):
    actual=src.read_text()
    def replace(a,b):
        nonlocal actual
        assert actual.count(a)==1,(src.name,a)
        actual=actual.replace(a,b)
    replace('ROOT=pathlib.Path(__file__).resolve().parent',f'ROOT=pathlib.Path({str(folder)!r})')
    replace(old,repr(CMD+['mcp']))
    # Only transport-specific assertions are adapted. All real result/negative fixtures remain intact.
    for a,b in new:replace(a,b)
    return actual
with tempfile.TemporaryDirectory(prefix='pocket-unified-qa-') as work:
    fixtures=[
      ('exchange','portable_native','verify_native_exchange.py',"[sys.executable,'-I','-B',str(ROOT/'native_exchange.py'),'mcp']",[
        ("=='pocket-ultra-native-exchange'","=='pocket-ultra-unified'"),
        ("schemas=ask('tools/list',{})['result']['tools'];","schemas=[x for x in ask('tools/list',{})['result']['tools'] if x['name'] in TOOLS];"),
        ("assert call(n,a)['result']['isError'],(n,a)","assert 'error' in call(n,a),(n,a)")]),
      ('charts','portable_charts','verify_charts.py',"['node',str(ROOT/'native_charts.mjs'),'mcp']",[
        ("names={x['name']:x['inputSchema'] for x in ask('tools/list',{})['result']['tools']}","names={x['name']:x['inputSchema'] for x in ask('tools/list',{})['result']['tools'] if x['name'].startswith('pocket_native_plot_')}"),
        # The original 35K raw whitespace line check is verified on the original
        # chart backend. Unified transport uses a larger outer envelope.
        ("p.stdin.write(' ' * 35000+'\\n');p.stdin.flush();assert json.loads(p.stdout.readline())['error']['code']==-32600;bad+=1","reject('pocket_native_plot_calendar',{'title':'x'*35000,'year':2024,'days':[]})")]),
      ('design','portable_design','verify_design.py',"[sys.executable,'-I','-B',str(ROOT/'native_design.py'),'mcp']",[
        ("assert request('tools/list',{})['result']['tools']==json.loads((ROOT/'manifest.json').read_text())","expected=json.loads((ROOT/'manifest.json').read_text());assert [x for x in request('tools/list',{})['result']['tools'] if x['name'] in {r['name'] for r in expected}]==expected")]),
      ('raster','portable_raster','verify_raster.py',"[sys.executable,'-I','-B',str(ROOT/'native_raster.py'),'mcp']",[
        ("tools=ask('tools/list',{})['result']['tools'];","tools=[x for x in ask('tools/list',{})['result']['tools'] if x['name'] in {'pocket_native_'+n for n in ('chart','drawing','heatmap','png_audit','png_compare')}];")]),
    ]
    result={}
    with subprocess.Popen(CMD+['mcp'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding='utf8') as p:
        try:
            got=request(p,direct('tools/list',{}))['result']['tools'];expected=[x for group in GROUPS.values() for x in group]
            assert len({x["name"] for x in got})==382
            assert got==expected
            for i,(name,args) in enumerate([('unknown',{}),('../native_design.py',{}),('pocket_native_chart',[]),('pocket_native_chart',{'command':'echo invalid'})],2):
                assert 'error' in request(p,direct('tools/call',{'name':name,'arguments':args},i))
            assert 'error' in request(p,direct('tools/call',{'name':'pocket_native_chart','arguments':{},'program':'node'},10))
            p.stdin.write('{"jsonrpc":"2.0","id":11,"method":"tools/call","params":{"name":"doc.odt_create","name":"other"}}\n');p.stdin.flush()
            assert json.loads(p.stdout.readline())['error']['code']==-32700
            p.stdin.write('{"jsonrpc":"2.0","id":12,"method":"tools/call","params":{"name":"doc.odt_create","arguments":{"x":NaN}}}\n');p.stdin.flush()
            assert json.loads(p.stdout.readline())['error']['code']==-32700
            assert request(p,direct('ping',{},13))['result']=={}
        finally:p.stdin.close();p.wait(timeout=20)
    for key,folder,file,old,changes in fixtures:
        original=ROOT/folder/file
        original_out=subprocess.check_output([sys.executable,'-I','-B',str(original)],cwd=work,text=True,timeout=150)
        adapted=pathlib.Path(work)/file;adapted.write_text(transform(original,original.parent,old,changes))
        unified_out=subprocess.check_output([sys.executable,'-I','-B',str(adapted)],cwd=work,text=True,timeout=300)
        a=json.loads(original_out);b=json.loads(unified_out)
        assert a==b,(key,a,b)
        result[key]=b
    pcm=ROOT/'portable_pcm/verify_pcm.py'
    a=json.loads(subprocess.check_output([sys.executable,'-I','-B',str(pcm)],cwd=work,text=True,timeout=90))
    b=json.loads(subprocess.check_output([sys.executable,'-I','-B',str(pcm),'--unified'],cwd=work,text=True,timeout=90))
    assert a==b
    result['pcm']=b
    mathqa=ROOT/'portable_math/verify_math.py'
    a=json.loads(subprocess.check_output([sys.executable,'-I','-B',str(mathqa)],cwd=work,text=True,timeout=120))
    b=json.loads(subprocess.check_output([sys.executable,'-I','-B',str(mathqa),'--unified'],cwd=work,text=True,timeout=120))
    assert a==b
    result['math']=b
    research=ROOT/'portable_research_art/verify_research_art.py'
    a=json.loads(subprocess.check_output([sys.executable,'-I','-B',str(research)],cwd=work,text=True,timeout=120))
    b=json.loads(subprocess.check_output([sys.executable,'-I','-B',str(research),'--unified'],cwd=work,text=True,timeout=120))
    assert a==b
    result['research_art']=b
    operations=ROOT/'portable_operations/verify_operations.py'
    a=json.loads(subprocess.check_output([sys.executable,'-I','-B',str(operations)],cwd=work,text=True,timeout=120))
    b=json.loads(subprocess.check_output([sys.executable,'-I','-B',str(operations),'--unified'],cwd=work,text=True,timeout=120))
    assert a==b
    result['operations']=b
    tableqa=ROOT/'portable_tables/verify_table_ops.mjs'
    a=json.loads(subprocess.check_output(['node','--disable-proto=throw','--max-old-space-size=256',str(tableqa),'--cli'],cwd=work,text=True,timeout=120))
    b=json.loads(subprocess.check_output(['node','--disable-proto=throw','--max-old-space-size=256',str(tableqa),'--unified'],cwd=work,text=True,timeout=120))
    assert a==b
    result['tables']=b
    t=json.loads(subprocess.check_output([sys.executable,'-I','-B',str(ROOT/'portable_tables/verify_table_transport.py')],cwd=work,text=True,timeout=120))
    result['table_transport']=t
    textqa=ROOT/'portable_text/verify_text.py'
    a=json.loads(subprocess.check_output([sys.executable,'-I','-B',str(textqa)],cwd=work,text=True,timeout=120))
    b=json.loads(subprocess.check_output([sys.executable,'-I','-B',str(textqa),'--unified'],cwd=work,text=True,timeout=120))
    assert a==b
    result['text']=b
    result['text_transport']=json.loads(subprocess.check_output([sys.executable,'-I','-B',str(ROOT/'portable_text/verify_text_transport.py')],cwd=work,text=True,timeout=120))
    configqa=ROOT/'portable_config/verify_config.py'
    a=json.loads(subprocess.check_output([sys.executable,'-I','-B',str(configqa)],cwd=work,text=True,timeout=120))
    b=json.loads(subprocess.check_output([sys.executable,'-I','-B',str(configqa),'--unified'],cwd=work,text=True,timeout=120))
    assert a==b
    result['config']=b
    result['config_transport']=json.loads(subprocess.check_output([sys.executable,'-I','-B',str(ROOT/'portable_config/verify_config_transport.py')],cwd=work,text=True,timeout=120))
    planqa=ROOT/'portable_planning/verify_planning.py'
    a=json.loads(subprocess.check_output([sys.executable,'-I','-B',str(planqa)],cwd=work,text=True,timeout=120))
    b=json.loads(subprocess.check_output([sys.executable,'-I','-B',str(planqa),'--unified'],cwd=work,text=True,timeout=120))
    assert a==b
    result['planning']=b
    result['planning_transport']=json.loads(subprocess.check_output([sys.executable,'-I','-B',str(ROOT/'portable_planning/verify_planning_transport.py')],cwd=work,text=True,timeout=120))
    htmlqa=ROOT/'portable_html/verify_html.py'
    a=json.loads(subprocess.check_output([sys.executable,'-I','-B',str(htmlqa)],cwd=work,text=True,timeout=120))
    b=json.loads(subprocess.check_output([sys.executable,'-I','-B',str(htmlqa),'--unified'],cwd=work,text=True,timeout=120))
    assert a==b
    result['html']=b
    result['html_transport']=json.loads(subprocess.check_output([sys.executable,'-I','-B',str(ROOT/'portable_html/verify_html_transport.py')],cwd=work,text=True,timeout=120))
    measureqa=ROOT/'portable_measure/verify_measure.py'
    a=json.loads(subprocess.check_output([sys.executable,'-I','-B',str(measureqa)],cwd=work,text=True,timeout=120))
    b=json.loads(subprocess.check_output([sys.executable,'-I','-B',str(measureqa),'--unified'],cwd=work,text=True,timeout=120))
    assert a==b
    result['measure']=b
    result['measure_transport']=json.loads(subprocess.check_output([sys.executable,'-I','-B',str(ROOT/'portable_measure/verify_measure_transport.py')],cwd=work,text=True,timeout=120))
    result['signal']=json.loads(subprocess.check_output([sys.executable,'-I','-B',str(HERE/'verify_signal.py')],cwd=ROOT,text=True,timeout=180))
    result['maker']=json.loads(subprocess.check_output([sys.executable,'-I','-B',str(HERE/'verify_maker.py')],cwd=ROOT,text=True,timeout=240))
    imageqa=ROOT/'portable_image/verify_image.py'
    a=json.loads(subprocess.check_output([sys.executable,'-I','-B',str(imageqa)],cwd=work,text=True,timeout=120))
    b=json.loads(subprocess.check_output([sys.executable,'-I','-B',str(imageqa),'--unified'],cwd=work,text=True,timeout=120))
    assert a==b
    result['image']=b
    result['image_transport']=json.loads(subprocess.check_output([sys.executable,'-I','-B',str(ROOT/'portable_image/verify_image_transport.py')],cwd=work,text=True,timeout=120))
    transformqa=ROOT/'portable_transforms/verify_transform.py'
    a=json.loads(subprocess.check_output([sys.executable,'-I','-B',str(transformqa)],cwd=work,text=True,timeout=120))
    b=json.loads(subprocess.check_output([sys.executable,'-I','-B',str(transformqa),'--unified'],cwd=work,text=True,timeout=120))
    assert a==b
    result['transforms']=b
    result['transforms_transport']=json.loads(subprocess.check_output([sys.executable,'-I','-B',str(ROOT/'portable_transforms/verify_transform_transport.py')],cwd=work,text=True,timeout=120))
    diagramqa=ROOT/'portable_diagram/verify_diagram.py'
    a=json.loads(subprocess.check_output([sys.executable,'-I','-B',str(diagramqa)],cwd=work,text=True,timeout=120))
    b=json.loads(subprocess.check_output([sys.executable,'-I','-B',str(diagramqa),'--unified'],cwd=work,text=True,timeout=120))
    assert a==b
    result['diagram']=b
    result['diagram_transport']=json.loads(subprocess.check_output([sys.executable,'-I','-B',str(ROOT/'portable_diagram/verify_diagram_transport.py')],cwd=work,text=True,timeout=120))
    utilityqa=ROOT/'portable_utilities/verify_utility.py'
    a=json.loads(subprocess.check_output([sys.executable,'-I','-B',str(utilityqa)],cwd=work,text=True,timeout=120))
    b=json.loads(subprocess.check_output([sys.executable,'-I','-B',str(utilityqa),'--unified'],cwd=work,text=True,timeout=120))
    assert a==b
    result['utilities']=b
    result['utilities_transport']=json.loads(subprocess.check_output([sys.executable,'-I','-B',str(ROOT/'portable_utilities/verify_utility_transport.py')],cwd=work,text=True,timeout=120))
    r=subprocess.run(CMD+['mcp'],input=b' '*516097+b'\n',stdout=subprocess.PIPE,check=True,timeout=10)
    assert json.loads(r.stdout)['error']['code']==-32600
    print(json.dumps({'entrypoints':382,'suites':result,'gateway_boundary_controls':8,'scope':'Fresh local repository source, no remote host activation, no installs'},indent=2))
