import json,subprocess,random,hashlib
from literal_revision import compare
from revision_grid import fixtures
def run():
 rng=random.Random(950);v=[];alphabet=['','é','e\u0301','🙂','\r\n','漢','\u2028']
 for i in range(250):
    def snap():
      ids=rng.sample(list('abcdefghi'),rng.randrange(10))
      return dict(header=['x','y'],rows=[dict(id=k,cells=rng.choices(alphabet,k=2)) for k in ids])
    v.append(dict(before=snap(),after=snap()))
 v.append(fixtures()[0]);raw=json.dumps(v,ensure_ascii=False,separators=(',',':')).encode();a=json.loads(subprocess.run(['node','revision_reference.mjs'],input=raw,check=True,capture_output=True).stdout)
 for x,y in zip(v,a,strict=True):
    p=compare(x);assert {k:p[k] for k in y}==y
 return dict(cases=len(v),scalar_fields=len(v)*8,input_sha256=hashlib.sha256(raw).hexdigest(),mismatches=0,scope='Local Node and Python parsed valid literal snapshots; independent stable ID and canonical source digests. No generic schema validation or installed host claim.')
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
