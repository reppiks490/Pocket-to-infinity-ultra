"""Reproducible fixed package, exact refusal cases and actual clean endpoint replay."""
import hashlib,json,pathlib,subprocess,sys,tempfile
HERE=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from build_release import ROOT,ARCHIVE,EXTRACTED,build_bytes,verify_bytes,write_archive,extract_verified,canonical_zip
def refuse(fn):
    try:fn()
    except (ValueError,OSError,TypeError,KeyError,RuntimeError):return
    raise AssertionError('expected refusal')
def run(full=True):
    a=build_bytes();b=build_bytes();assert a==b
    receipt,contents=verify_bytes(a)
    assert receipt['entrypoints']==207 and receipt['source_members']==201 and receipt['members']==203
    assert not any(x in contents for x in ('ACCESS.md','ROSTER.md','TASKS.md','offline/offline_cli.py'))
    refuse(lambda:verify_bytes(a+b'\x00')) # alternate noncanonical framing
    extra=dict(contents);extra['EXTRA.txt']=b'ordinary extra'
    refuse(lambda:verify_bytes(canonical_zip(extra)))
    missing=dict(contents);missing.pop('portable_text/README.md')
    refuse(lambda:verify_bytes(canonical_zip(missing)))
    modified=dict(contents);p='portable_text/README.md';modified[p]=b'X'+modified[p][1:]
    refuse(lambda:verify_bytes(canonical_zip(modified)))
    with tempfile.TemporaryDirectory(prefix='pocket-207-package-') as tmp:
        cwd=pathlib.Path(tmp)
        assert write_archive(cwd,a)==receipt
        assert (cwd/ARCHIVE).read_bytes()==a
        refuse(lambda:write_archive(cwd,a)) # no overwrite
        r=extract_verified(cwd,a);assert r['sha256']==receipt['sha256']
        refuse(lambda:extract_verified(cwd,a)) # no overwrite
        extracted=cwd/EXTRACTED
        assert sorted(p.relative_to(extracted).as_posix() for p in extracted.rglob('*') if p.is_file())==sorted(contents)
        for name,data in contents.items():assert (extracted/name).read_bytes()==data
        assert build_bytes(extracted)==a
        source=extracted/'portable_text/README.md';original=source.read_bytes()
        source.unlink();refuse(lambda:build_bytes(extracted));source.write_bytes(original)
        source.write_bytes(b'X'+original[1:]);refuse(lambda:build_bytes(extracted));source.write_bytes(original)
        unexpected=extracted/'portable_text/unexpected.txt';unexpected.write_text('ordinary extra')
        refuse(lambda:build_bytes(extracted));unexpected.unlink()
        assert build_bytes(extracted)==a
        assert (cwd/ARCHIVE).read_bytes()==a
        expected=json.loads((extracted/'portable_unified/manifest.json').read_text())
        expected=[x for group in expected.values() for x in group]
        cmd=[sys.executable,'-I','-B',str(extracted/'portable_unified/unified.py')]
        listed=json.loads(subprocess.check_output(cmd+['list'],cwd=extracted,text=True,timeout=20))
        assert listed==expected and len({x['name'] for x in listed})==207
        # Actual initialized stdio on archive-extracted code. Fixed benign calls, not an arbitrary runner.
        with subprocess.Popen(cmd+['mcp'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,cwd=extracted) as proc:
            seq=0
            def ask(method,params):
                nonlocal seq
                seq+=1;proc.stdin.write(json.dumps({'jsonrpc':'2.0','id':seq,'method':method,'params':params})+'\n');proc.stdin.flush()
                r=json.loads(proc.stdout.readline());assert r['id']==seq and 'result' in r;return r['result']
            def take(name,args):return json.loads(ask('tools/call',{'name':name,'arguments':args})['content'][0]['text'])
            try:
                assert ask('initialize',{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'release-check','version':'1'}})['serverInfo']['name']=='pocket-ultra-unified'
                assert ask('tools/list',{})['tools']==expected
                a0=take('measure.convert',{'value':'2','from_unit':'in','to_unit':'mm','places':2});assert a0['converted']['display']=='50.80'
                a1=take('calendar.business_days',{'start':'2026-01-01','end':'2026-01-05','weekend':[5,6],'holidays':['2026-01-02']});assert a1['business_days']==2
                r=take('html.report_create',{'title':'Synthetic handoff','sections':[{'heading':'Result','paragraphs':[], 'bullets':[], 'table':{'caption':'Measurements','headers':['Item','Value'],'rows':[['Length mm',a0['converted']['display']],['Workdays',str(a1['business_days'])]]}}]})
                table=take('html.extract_tables',{'html':r['html']});assert table['tables'][0]['rows']==[['Length mm','50.80'],['Workdays','2']]
                assert ask('ping',{})=={}
            finally:proc.stdin.close();proc.wait(timeout=20)
        actual={'full_regression':False,'prior_task_replay':False}
        if full:
            check=[sys.executable,'-I','-B',str(extracted/'portable_unified/verify_unified.py')]
            out=subprocess.check_output(check,cwd=extracted,text=True,timeout=900)
            assert json.loads(out)==json.loads((extracted/'portable_unified/VERIFICATION.json').read_text())
            task=subprocess.check_output([sys.executable,'-I','-B',str(extracted/'portable_tasks/verify_tasks.py')],cwd=extracted,text=True,timeout=180)
            matched=subprocess.check_output([sys.executable,'-I','-B',str(extracted/'portable_tasks/compare_receipts.py')],input=task,cwd=extracted,text=True,timeout=30)
            assert matched.startswith('MATCH:')
            subprocess.check_call([sys.executable,'-I','-B',str(extracted/'portable_tasks/verify_example_materializer.py')],cwd=extracted,stdout=subprocess.DEVNULL,timeout=30)
            actual={'full_regression':True,'prior_task_replay':True,'prior_frozen_materializer':True,'regression_entrypoints':207,'regression_positive':409,'regression_refusals':739,'regression_gateway':8}
        return {**receipt,'byte_identical_builds':4,'exact_extracted_members':203,'refusal_controls':9,'clean_mcp_distinct_routes':4,'clean_mcp_result_rows':[['Length mm','50.80'],['Workdays','2']],**actual,'scope':'Verified source-only fixed archive; no installation, credentials, provider calls or host activation.'}
if __name__=='__main__':print(json.dumps(run('--quick' not in sys.argv),indent=2))
