"""Synthetic offline benchmark. Pass paths to old and candidate pocket.py."""
import importlib.util,json,pathlib,sqlite3,statistics,sys,tempfile,time
from contextlib import closing
from unittest.mock import patch

def load(path,name):
    path=pathlib.Path(path)
    sys.path.insert(0,str(path.parent))
    try:
        spec=importlib.util.spec_from_file_location(name,path)
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        return module
    finally:sys.path.pop(0)

def main():
    old,new=(load(path,'bench_'+str(i)) for i,path in enumerate(sys.argv[1:]))
    with tempfile.TemporaryDirectory() as tmp:
        dbpath=pathlib.Path(tmp)/'fixture.sqlite'
        with closing(sqlite3.connect(dbpath)) as db,db:
            db.executescript('CREATE TABLE records(idx,kind,name); CREATE TABLE invoke_registry(idx,kind,name,installed_path,invoke_status,entrypoint,blocker);')
            db.executemany('INSERT INTO records VALUES(?,?,?)',((i,'local','fixture_'+str(i)) for i in range(1,300001)))
            db.execute("INSERT INTO invoke_registry VALUES(1,'local','fixture_1','','invocable_now','[]',?)",('x'*10000,))
        before=dbpath.read_bytes()
        def run(module):
            with patch.object(module,'DB',dbpath),patch.object(module,'CATALOG_MAX_INVOCATION_PAYLOAD_BYTES',128),patch.object(module.core,'manifest',return_value={'tools':[],'digest':'fixture'}),patch.object(module.core,'node_runtime',return_value=None),patch.object(module.activation,'inspect') as inspect:
                start=time.perf_counter_ns();result=module.inventory();elapsed=time.perf_counter_ns()-start
            inspect.assert_not_called()
            assert result['catalog_status']=='invalid' and result['total'] is None
            return result,elapsed/1e6
        results=[[],[]]
        for _ in range(5):
            a,at=run(old);b,bt=run(new)
            assert a==b
            results[0].append(at);results[1].append(bt)
        assert dbpath.read_bytes()==before
        print(json.dumps({'records':300000,'old_ms':results[0],'new_ms':results[1],'speedup':statistics.median(results[0])/statistics.median(results[1]),'identical_results':True}))
if __name__=='__main__':main()
