import json,hashlib
from benchmark import fixtures
from compact_dispersion import pack,expand,dump
from sparse_dispersion import sparse
def main():
    output={}
    base=fixtures()['128']['values']
    for label,values in [('complete',[{'value':v} for v in base]),('sparse',[{'value':v} if i%7 else {} for i,v in enumerate(base)]),('none',[{}]*128)]:
        d=dict(values=values,places=40,mode='half_even');r=sparse(d);p=pack(d);a=dump(r);b=dump(p);assert dump(expand(json.loads(b)))==a
        output[label]=dict(original_bytes=len(a),compact_bytes=len(b),saved_bytes=len(a)-len(b),original_sha256=hashlib.sha256(a.encode()).hexdigest(),compact_sha256=hashlib.sha256(b.encode()).hexdigest(),full_state=p['full_state'])
    return dict(results=output,scope='Lossless explicit versioned single-copy receipt; re-expansion recomputes exact source data. 512KiB comparison only, not verified host contract.')
if __name__=='__main__':print(json.dumps(main(),sort_keys=True,indent=2))
