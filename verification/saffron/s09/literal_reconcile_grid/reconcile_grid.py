import csv,io,json,hashlib
from reconcile_csv import encode,decode
def run():
    b=dict(header_units=1,row_units=[i%10 for i in range(512)],row_limit=1,unit_limit=11)
    parts=[dict(part=i+1,start=i,end_exclusive=i+1,data_rows=1,literal_units=1+i%10) for i in range(512)]
    ds=[]
    sparse=dict(kind='sparse',data=dict(budget=b,slots=[{'receipt':p} if i%2==0 else {} for i,p in enumerate(parts)]))
    delta=dict(kind='delta',data=dict(input=dict(budget=b,observed_parts=[dict(p,literal_units=p['literal_units']+(1 if i%2==0 else -1)) for i,p in enumerate(parts)]),places=0,mode='half-even'))
    for d in (sparse,delta):
      s=encode(d);rows=[{k:json.loads(v) for k,v in r.items()} for r in csv.DictReader(io.StringIO(s,newline=''),strict=True)]
      assert len(rows)==513 and len(decode(s))==513
      for i,(p,r) in enumerate(zip(parts,rows[1:],strict=True)):
        assert r['part']==i+1 and r['start']==i and r['end_exclusive']==i+1 and r['computed_units']==p['literal_units']
        if d['kind']=='sparse':
          assert r['state']==('matched' if i%2==0 else 'absent')
          assert r['claimed_units']==(p['literal_units'] if i%2==0 else None)
        else:assert r['delta']==(1 if i%2==0 else -1) and r['state']=='mismatch'
      assert rows[0]['canonical'] is False
      assert rows[0]['covered_rows']==(256 if d['kind']=='sparse' else 512)
      if d['kind']=='delta':assert rows[0]['delta']==0
      ds.append(dict(kind=d['kind'],positions=513*16,rows=len(rows),sha256=hashlib.sha256(s.encode()).hexdigest()))
    return dict(cases=ds,scope='Independent maximum typed projection position readback, actual isolated.')
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
