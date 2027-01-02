"""Same invalid taxonomy result without unrelated invocation scans."""
import importlib.util,json,pathlib,sqlite3,statistics,sys,tempfile,time,tracemalloc
from contextlib import closing
from unittest.mock import patch
def load(path,name):
    path=pathlib.Path(path);sys.path.insert(0,str(path.parent))
    try:
        s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
    finally:sys.path.pop(0)
def main():
    a,b=(load(p,'tax_'+str(i)) for i,p in enumerate(sys.argv[1:]))
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp)/'fixture.sqlite'
        with closing(sqlite3.connect(p)) as db,db:
            db.executescript('CREATE TABLE records(idx,kind,name); CREATE TABLE invoke_registry(idx,kind,name,installed_path,invoke_status,entrypoint);')
            db.executemany('INSERT INTO records VALUES(?,?,?)',((i,'offline' if i==0 else 'local','fixture_'+str(i))for i in range(30000)))
            db.executemany('INSERT INTO invoke_registry VALUES(?,?,?,?,?,?)',((i,'local','fixture_'+str(i),'x'*100,'metadata_only','')for i in range(30000)))
        def run(mod,measure=False):
            with patch.object(mod,'DB',p),patch.object(mod.core,'manifest',return_value={'tools':[],'digest':'fixture'}),patch.object(mod.core,'node_runtime',return_value=None),patch.object(mod.activation,'inspect') as inspect:
                if measure:tracemalloc.start()
                t=time.perf_counter_ns();r=mod.inventory();elapsed=(time.perf_counter_ns()-t)/1e6
                peak=tracemalloc.get_traced_memory()[1] if measure else None
                if measure:tracemalloc.stop()
            inspect.assert_not_called();return r,elapsed,peak
        old=[];new=[]
        for _ in range(5):
            x,t,_=run(a);y,u,_=run(b);assert x==y and x['catalog_status']=='invalid';old.append(t);new.append(u)
        x,_,p0=run(a,True);y,_,p1=run(b,True);assert x==y
        print(json.dumps({'records':30000,'invocations':30000,'old_ms':old,'new_ms':new,'median_ratio':statistics.median(old)/statistics.median(new),'old_peak_python_bytes':p0,'new_peak_python_bytes':p1,'identical_refusal':True}))
if __name__=='__main__':main()
