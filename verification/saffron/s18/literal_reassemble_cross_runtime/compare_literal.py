import copy,hashlib,json,subprocess,random
from test_literal_reassemble import envelope
from literal_reassemble import reassemble
from literal_grid_units import measure
def run():
 r=random.Random(94);g=[];alphabet=['a','é','e\u0301','漢','🙂','\r\n','"','\\','\u2028','']
 for i in range(40):
    g.append(dict(header=['h','列'],rows=[[''.join(r.choices(alphabet,k=r.randrange(0,15))),''.join(r.choices(alphabet,k=r.randrange(0,15)))] for _ in range(i+1)]))
 g.append(dict(header=['h'],rows=[['🙂'*500]]*512))
 v=[envelope(d) for d in g]
 for d in v[:40]:
    a=copy.deepcopy(d);a['parts'][0]['rows'][0][0]+='x';v.append(a)
 a=copy.deepcopy(v[40]);a['parts'].pop();v.append(a)
 a=copy.deepcopy(v[40]);a['parts'][0]['header']=['changed'];v.append(a)
 raw=json.dumps(v,ensure_ascii=False,separators=(',',':')).encode('utf8');out=json.loads(subprocess.run(['node','literal_oracle.mjs'],input=raw,check=True,capture_output=True).stdout)
 bad=0
 for d,y in zip(v,out,strict=True):
    try:z=reassemble(d);m=measure(z['grid']);p=dict(hash=z['source_sha256'],rows=z['data_rows'],units=m['total_source_units'])
    except ValueError:p=None;bad+=1
    assert p==y
 return dict(cases=len(v),refusals=bad,mismatches=0,scope='Parsed known synthetic canonical arrays; local Python/Node source digest and row/UTF16 counts only. Not generic input validation or browser execution.')
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
