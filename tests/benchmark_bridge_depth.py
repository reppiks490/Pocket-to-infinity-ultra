"""Synthetic depth admission cost and decoder non-entry."""
import importlib.util,json,pathlib,statistics,sys,time
from unittest.mock import patch
def load(path,name):
    path=pathlib.Path(path);sys.path.insert(0,str(path.parent))
    try:
        s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
    finally:sys.path.pop(0)
def main():
    a,b=(load(p,'depth_'+str(i)) for i,p in enumerate(sys.argv[1:]))
    valid=json.dumps([{'x':{'y':[i]}} for i in range(3000)])
    deep='['*10000+']'*10000
    def run(m,raw):
        with patch.object(m.json,'loads',wraps=json.loads) as dec:
            start=time.perf_counter_ns()
            try:r=m.strict_bridge_json(raw);result='accepted'
            except m.Refusal:result='refused';r=None
            elapsed=(time.perf_counter_ns()-start)/1e6
            return result,r,dec.call_count,elapsed
    output={}
    for label,raw in [('wide',valid),('deep',deep)]:
        old=[];new=[]
        for i in range(5):
            x=run(a,raw);y=run(b,raw);assert x[:2]==y[:2]
            old.append(x[3]);new.append(y[3])
        output[label]={'old_ms':old,'new_ms':new,'old_decoder_calls':x[2],'new_decoder_calls':y[2],'old_median':statistics.median(old),'new_median':statistics.median(new),'equal_verdict':True}
    print(json.dumps(output))
if __name__=='__main__':main()
