"""Compare fresh task results with committed example without requiring ZIP/PDF timestamps to match."""
import json,math,pathlib,sys
HERE=pathlib.Path(__file__).resolve().parent
def check(a,b,path='value'):
    if isinstance(b,dict):
        if not isinstance(a,dict) or set(a)!=set(b):raise AssertionError(path)
        for k,v in b.items():check(a[k],v,path+'.'+k)
    elif isinstance(b,list):
        if not isinstance(a,list) or len(a)!=len(b):raise AssertionError(path)
        for i,(x,y) in enumerate(zip(a,b)):check(x,y,f'{path}[{i}]')
    elif type(b) in (int,float):
        if type(a) not in (int,float) or not math.isclose(a,b,rel_tol=1e-8,abs_tol=1e-9):raise AssertionError(path)
    elif a!=b:raise AssertionError(path)
def validate(actual,reference):
    # Original committed example has 166 tools; fresh sessions may have newer
    # additive tools. Match the current exact manifest and require the original floor.
    current=sum(len(v) for v in json.loads((HERE.parent/'portable_unified/manifest.json').read_text()).values())
    if actual['entrypoints']!=current or actual['entrypoints']<reference['entrypoints']:raise AssertionError('entrypoint inventory')
    # Exact task results and original task counts on reference-compatible host.
    for k in ('distinct_task_routes','successful_calls','missing_dependency_recovery_calls','refusals','tasks','refusal_controls'):
        check(actual[k],reference[k],k)
    check([x['name'] for x in actual['calls']],[x['name'] for x in reference['calls']],'call order')
    check(sorted(actual['artifacts']),sorted(reference['artifacts']),'artifact names')
    # These are deterministic text artifacts only. Binary package timestamps/encoding
    # can differ; fresh execution independently verifies their actual content/digest.
    for name in ('inventory-input.jsonl','inventory.csv','research-forest.svg','research-report.odt','mountain.svg','mountain-alt.svg'):
        check(actual['artifacts'][name],reference['artifacts'][name],name)
    print('MATCH: three semantic task results, counts, call order, six deterministic text/package artifact hashes.')
if __name__=='__main__':
    if len(sys.argv)!=1:raise SystemExit('Pipe one fresh JSON receipt to stdin.')
    validate(json.load(sys.stdin),json.loads((HERE/'EXAMPLE_RECEIPT.json').read_text(encoding='utf8')))
