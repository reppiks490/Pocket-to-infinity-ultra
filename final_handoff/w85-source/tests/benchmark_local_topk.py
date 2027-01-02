"""Exact ranked prefix and additional Python memory, synthetic descriptor inventory."""
import importlib.util,json,pathlib,statistics,sys,time,tracemalloc
from unittest.mock import patch
def load(path,name):
    path=pathlib.Path(path)
    sys.path.insert(0,str(path.parent))
    try:
        s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
    finally:sys.path.pop(0)
def main():
    old,new=(load(p,'bench_'+str(i)) for i,p in enumerate(sys.argv[1:]))
    tools=[{'id':'ultra.matrix.'+str(i),'title':'matrix fixture'}for i in range(10000)][::-1]
    manifest={'tools':tools,'digest':'a'*64};limit=10
    def run(module,bounded,measure=False):
        with patch.object(module.core,'manifest',return_value=manifest):
            if measure:tracemalloc.start()
            start=time.perf_counter_ns()
            rows=module.local_rows('matrix',limit=limit) if bounded else module.local_rows('matrix')[:limit]
            elapsed=(time.perf_counter_ns()-start)/1e6
            peak=tracemalloc.get_traced_memory()[1] if measure else None
            if measure:tracemalloc.stop()
        return rows,elapsed,peak
    old_times=[];new_times=[]
    for _ in range(5):
        a,t,_=run(old,False);b,u,_=run(new,True);assert a==b
        old_times.append(t);new_times.append(u)
    a,_,p=run(old,False,True);b,_,q=run(new,True,True);assert a==b
    print(json.dumps({'descriptors':10000,'selected':10,'old_ms':old_times,'new_ms':new_times,'time_ratio':statistics.median(old_times)/statistics.median(new_times),'old_peak_python_bytes':p,'new_peak_python_bytes':q,'peak_ratio':p/q,'identical_selected_rows':True}))
if __name__=='__main__':main()
