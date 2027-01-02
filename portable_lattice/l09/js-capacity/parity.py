"""Fixed test-only Python mathematical projection from exact L09-B pin."""
import json,sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[3]))
from portable_lattice.l09.capacity.capacity_audit import audit
FIELDS=('capacity','window','peak_load','durations','unit_time','segments','interval_accounting','conservation')
def project(r):
    x={k:r[k] for k in FIELDS}
    x['conservation']={k:v for k,v in r['conservation'].items() if k!='segment_alignment'}
    return x
if __name__=='__main__':
    raw=sys.stdin.buffer.read(4*1024*1024+1)
    if len(raw)>4*1024*1024:raise ValueError('test input limit')
    cases=json.loads(raw)
    if type(cases) is not list or len(cases)>500:raise ValueError('test case limit')
    print(json.dumps([project(audit(**c)) for c in cases],ensure_ascii=True,separators=(',',':')))
