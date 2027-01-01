"""Synthetic oversized scalar projection: exact refusal, traced Python memory."""
import importlib.util,json,pathlib,sqlite3,statistics,sys,tempfile,time,tracemalloc
from contextlib import closing
def load(path,name):
    path=pathlib.Path(path);sys.path.insert(0,str(path.parent))
    try:
        s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
    finally:sys.path.pop(0)
def main():
    old,new=(load(p,'meta_'+str(i)) for i,p in enumerate(sys.argv[1:]))
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp)/'fixture.sqlite'
        with closing(sqlite3.connect(p)) as db,db:
            db.executescript('CREATE TABLE invoke_registry(idx,invoke_status,installed_path,entrypoint,blocker);')
            db.execute('INSERT INTO invoke_registry VALUES(1,?,NULL,NULL,NULL)',('x'*(8*1024*1024),))
        def run(m,measure=False):
            pin=m.structure.snapshot(p)
            if measure:tracemalloc.start()
            t=time.perf_counter_ns();r=m.read_route_metadata(p,pin);elapsed=(time.perf_counter_ns()-t)/1e6
            peak=tracemalloc.get_traced_memory()[1] if measure else None
            if measure:tracemalloc.stop()
            return r,elapsed,peak
        a=[];b=[]
        for _ in range(5):
            x,t,_=run(old);y,u,_=run(new);assert x==y==('INVALID_OR_BOUNDED_METADATA',None);a.append(t);b.append(u)
        x,_,p0=run(old,True);y,_,p1=run(new,True);assert x==y
        print(json.dumps({'stored_text_bytes':8*1024*1024,'old_ms':a,'new_ms':b,'median_ratio':statistics.median(a)/statistics.median(b),'old_peak_python_bytes':p0,'new_peak_python_bytes':p1,'equal_refusal':True}))
if __name__=='__main__':main()
