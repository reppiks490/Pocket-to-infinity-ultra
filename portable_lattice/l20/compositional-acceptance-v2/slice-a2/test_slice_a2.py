"""Synthetic fixed composition, independent physical/typed projection witnesses."""
import base64,copy,hashlib,json,pathlib,random,struct,subprocess,sys,tempfile,unittest
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[3]
def sha(b):return hashlib.sha256(b).hexdigest()
def b64(b):return base64.b64encode(b).decode('ascii')
def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False).encode()
def c_utf(v):return json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode('utf-8')
def chunks(raw,start=0,step=3):
    return [dict(offset=start+i,length=len(raw[i:i+step]),sha256=sha(raw[i:i+step]),base64=b64(raw[i:i+step])) for i in range(0,len(raw),step)]
def raw_lines(raw):
    parts=raw.split(b'\n');return [p+b'\n' for p in parts[:-1]]+([parts[-1]] if parts[-1] else [])
GOOD=b'{"a":1,"b":null}\r\n{"a":1.0}\n{"a":true,"b":"=literal"}'
CONTRACT=dict(fields=[dict(name='a',types=['integer','real','boolean'],required=True,nullable=False),dict(name='b',types=['string'],required=False,nullable=True)],unknown_fields='reject')
def table_oracle(accepted,fields):
    headers=['line','line_sha256']
    for i,k in enumerate(fields):headers.extend([f'{i}:state:{k}',f'{i}:value:{k}'])
    rows=[]
    for entry in accepted:
        r=entry['record'];out=[entry['line'],entry['sha256']]
        for k in fields:
            if k not in r:out.extend(['ABSENT',None])
            elif r[k] is None:out.extend(['NULL',None])
            else:out.extend([{bool:'BOOLEAN',int:'INTEGER',float:'REAL',str:'STRING'}[type(r[k])],r[k]])
        rows.append(out)
    return dict(headers=headers,rows=rows)
def tree_oracle(table):
    D=b"L14-RANGE-v1\0"
    def H(tag,*parts):return hashlib.sha256(D+tag+b"\0"+b"".join(parts)).digest()
    def U(x):return struct.pack(">Q",x)
    def F(b):return U(len(b))+b
    def token(v):return b"L14_"+base64.urlsafe_b64encode(canon(v)).rstrip(b"=")
    def line(row):return b",".join(token(v) for v in row)+b"\n"
    n=len(table['rows']);c=len(table['headers'])
    hd=H(b"header",U(c),F(line(table['headers'])))
    nodes=[H(b"leaf",hd,U(n),U(i),F(line(row))) for i,row in enumerate(table['rows'])]
    level=1
    while len(nodes)>1:
        nodes=[H(b"pair",U(level),U(i//2),nodes[i],nodes[i+1]) if i+1<len(nodes) else H(b"odd",U(level),U(i//2),nodes[i]) for i in range(0,len(nodes),2)]
        level+=1
    tree=nodes[0] if n else H(b"empty",hd,U(0))
    return H(b"root",hd,U(n),U(c),tree).hex()
def make_request(m,raw=GOOD,cut=8,contract=CONTRACT,range_on=True):
    mods=m._modules();pr=dict(total_bytes=cut,source_sha256=sha(raw[:cut]),chunks=chunks(raw[:cut]))
    cp=mods['resume'].checkpoint(pr)
    resume=dict(prefix=pr,checkpoint=cp,total_bytes=len(raw),source_sha256=sha(raw),suffix_bytes=len(raw)-cut,suffix_sha256=sha(raw[cut:]),suffix_chunks=chunks(raw[cut:],cut))
    q=mods['root'].quarantine(raw);parts=raw_lines(raw);spans=[]
    # Two independent contiguous physical ranges; empty source one explicit span.
    steps=[(0,1),(1,len(parts))] if len(parts)>1 else [(0,len(parts))]
    for idx,(lo,hi) in enumerate(steps):
        a=sum(map(len,parts[:lo]));b=sum(map(len,parts[:hi]));ident='part-'+str(idx)
        before=dict(byte_start=0,byte_end=0,ordinal_start=1,ordinal_end=1,sha256=sha(b''))
        after=dict(byte_start=a,byte_end=b,ordinal_start=lo+1,ordinal_end=hi+1,sha256=sha(raw[a:b]))
        assigned=[x['record'] for x in q['accepted'] if lo+1<=x['line']<hi+1]
        spans.append(dict(chunk_id=ident,before=before,after=after,receipt=mods['chunks'].produce(ident,[],assigned)))
    partition=dict(policy='accepted_only',before_base64='',after_base64=b64(raw),chunks=spans)
    rr=None
    if range_on:
        table=table_oracle(q['accepted'],[f['name'] for f in contract['fields']])
        inert=mods['inert'].encode(table);p=mods['range'].prove(inert,1,len(q['accepted']))
        lines=[r.split(',') for r in inert['transport'][:-1].split('\n')]
        rr=dict(start=1,end=len(q['accepted']),expected_root=p['root_sha256'],proof=p,header_tokens=lines[0],selected_rows=lines[2:])
    return dict(resume=resume,partition=partition,contract=contract,accepted_sha256=sha(c_utf(q['accepted'])),range=rr)
class A2Tests(unittest.TestCase):
    def setUp(self):
        import slice_a2
        self.m=slice_a2
    def test_falsifier_typed_exact_range(self):
        req=make_request(self.m);r=self.m.audit(req)
        self.assertEqual(r['status'],'verified');self.assertEqual(r['counts'],{'lines':3,'accepted':3,'rejected':0,'contract_invalid':0})
        self.assertEqual(r['range']['selected_line_ordinals'],[2,3])
        self.assertEqual(r['range']['root_sha256'],req['range']['expected_root'])
        self.assertEqual(r['range']['membership_rows'],2)
        expected=[dict(line=i+1,sha256=sha(part),record=json.loads(part)) for i,part in enumerate(raw_lines(GOOD))]
        t=table_oracle(expected,['a','b'])
        # Actual table producer exact canonical ASCII digest; independent oracle
        # distinguishes null, absence, bool/int/real and literal formula text.
        self.assertEqual(r['table']['table_sha256'],sha(canon(t)))
        self.assertEqual(r['range']['root_sha256'],tree_oracle(t))
        self.assertEqual(r['profiles'],[dict(column='a',denominator=3,absent=0,null=0,observed=3,unobserved=0),dict(column='b',denominator=3,absent=1,null=1,observed=1,unobserved=2)])
        self.assertEqual(t['rows'][0][2:],['INTEGER',1,'NULL',None])
        self.assertEqual(t['rows'][1][2:],['REAL',1.0,'ABSENT',None])
        self.assertEqual(t['rows'][2][2:],['BOOLEAN',True,'STRING','=literal'])
        self.assertNotIn('=literal',json.dumps(r));self.assertNotIn('L14_',json.dumps(r))
    def test_signed_zero_and_literal_strings(self):
        raw=b'{"a":-0.0,"b":"0001"}\n{"a":0.0}\n{"a":0,"b":null}'
        req=make_request(self.m,raw);r=self.m.audit(req)
        self.assertEqual(r['status'],'verified')
        expected=[dict(line=i+1,sha256=sha(part),record=json.loads(part)) for i,part in enumerate(raw_lines(raw))]
        t=table_oracle(expected,['a','b']);self.assertEqual(r['table']['table_sha256'],sha(canon(t)));self.assertEqual(r['range']['root_sha256'],tree_oracle(t))
    def test_seeded_independent_tree_and_typed_profiles(self):
        rng=random.Random(2020)
        for _ in range(30):
            rows=[]
            for j in range(rng.randrange(2,7)):
                row={'a':rng.choice([True,False,0,1,-0.0,0.0,1.0,42])}
                if rng.choice([True,False]):row['b']=rng.choice([None,'','0001','=literal','雪'])
                rows.append(row)
            raw=b'\r\n'.join(canon(row) for row in rows)
            if rng.choice([True,False]):raw+=b'\n'
            q=make_request(self.m,raw,rng.randrange(len(raw)+1));result=self.m.audit(q)
            accepted=[dict(line=i+1,sha256=sha(part),record=json.loads(part)) for i,part in enumerate(raw_lines(raw))]
            t=table_oracle(accepted,['a','b'])
            self.assertEqual(result['table']['table_sha256'],sha(canon(t)))
            self.assertEqual(result['range']['root_sha256'],tree_oracle(t))
            self.assertEqual(result['range']['selected_line_ordinals'],list(range(2,len(rows)+1)))
            for profile,name in zip(result['profiles'],('a','b')):
                absent=sum(name not in row for row in rows);null=sum(name in row and row[name] is None for row in rows)
                self.assertEqual(profile,dict(column=name,denominator=len(rows),absent=absent,null=null,observed=len(rows)-absent-null,unobserved=absent+null))
    def test_withheld_quarantine_invalid_empty(self):
        for raw,why in [(GOOD+b'\n\xff','quarantined_lines'),(b'{"a":"bad"}','contract_invalid'),(b'','no_accepted_rows'),(b'{"a":1,"unknown":true}','contract_invalid')]:
            q=make_request(self.m,raw,cut=min(3,len(raw)),range_on=False);r=self.m.audit(q)
            self.assertEqual(r['status'],'withheld');self.assertIn(why,r['withheld_reasons'])
            self.assertNotIn('table',r);self.assertNotIn('range',r)
    def test_checkpoint_and_source_binding(self):
        q=make_request(self.m)
        for field in ['pending_sha256','completed_receipts_sha256','cursor']:
            r=copy.deepcopy(q);r['resume']['checkpoint'][field]='0'*64 if field!='cursor' else 0
            with self.assertRaises(ValueError):self.m.audit(r)
        r=copy.deepcopy(q);r['partition']['after_base64']=b64(GOOD+b'\n')
        with self.assertRaises(ValueError):self.m.audit(r)
        r=copy.deepcopy(q);r['accepted_sha256']='0'*64
        with self.assertRaises(ValueError):self.m.audit(r)
    def test_partition_forged_ordinals_counts(self):
        q=make_request(self.m)
        for key,val in [('ordinal_start',2),('ordinal_end',3),('byte_end',0)]:
            r=copy.deepcopy(q);r['partition']['chunks'][0]['after'][key]=val
            with self.assertRaises(ValueError):self.m.audit(r)
        r=copy.deepcopy(q);r['partition']['chunks'][0]['receipt']['rows_after']+=1
        with self.assertRaises(ValueError):self.m.audit(r)
    def test_wrong_range_root_or_typed_tokens(self):
        q=make_request(self.m)
        for key in ['expected_root','start','end','header_tokens','selected_rows','proof']:
            r=copy.deepcopy(q)
            if key=='expected_root':r['range'][key]='0'*64
            elif key=='start':r['range'][key]=0
            elif key=='end':r['range'][key]=2
            elif key=='header_tokens':r['range'][key].reverse()
            elif key=='selected_rows':r['range'][key].reverse()
            else:r['range'][key]['row_count']+=1
            with self.assertRaises(ValueError):self.m.audit(r)
        r=copy.deepcopy(q);r['range']['selected_rows'][0][3]='L14_MQ' # integer 1, replaces exact real 1.0 token
        with self.assertRaises(ValueError):self.m.audit(r)
    def test_scope_refusal(self):
        q=make_request(self.m)
        r=copy.deepcopy(q);r['partition']['before_base64']='e30='
        with self.assertRaises(ValueError):self.m.audit(r)
        r=copy.deepcopy(q);r['contract']['unknown_fields']='allow'
        with self.assertRaises(ValueError):self.m.audit(r)
        r=copy.deepcopy(q);r['range']=None
        with self.assertRaises(ValueError):self.m.audit(r)
    def test_dependency_marker_preflight(self):
        q=make_request(self.m)
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp);pr=root/'portable_lattice/l20/compositional-acceptance-v2/slice-a2';pr.mkdir(parents=True)
            (pr/'slice_a2.py').write_bytes((HERE/'slice_a2.py').read_bytes())
            for _,path,_,_ in self.m.PINS:
                target=root/path;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((ROOT/path).read_bytes())
            dep=root/'portable_lattice/l01/schema_drift.py'
            dep.write_bytes(dep.read_bytes()+b'\nimport pathlib\npathlib.Path(__file__).with_name("marker").write_text("synthetic")\n')
            p=subprocess.run([sys.executable,'-B',str(pr/'slice_a2.py')],input=canon(q),capture_output=True)
            self.assertEqual((p.returncode,p.stdout),(2,b''));self.assertFalse(dep.with_name('marker').exists())
    def test_outer_wire_metadata_lexical(self):
        cmd=[sys.executable,'-B',str(HERE/'slice_a2.py')]
        raw=canon(make_request(self.m));altered=raw.replace(b'"byte_start":0',b'"byte_start":-0',1)
        self.assertNotEqual(raw,altered)
        p=subprocess.run(cmd,input=altered,capture_output=True)
        self.assertEqual((p.returncode,p.stdout),(2,b''))
    def test_cli_positive_withheld(self):
        cmd=[sys.executable,'-B',str(HERE/'slice_a2.py')]
        for q in [make_request(self.m),make_request(self.m,b'{"a":"bad"}',3,range_on=False)]:
            p=subprocess.run(cmd,input=canon(q),capture_output=True)
            self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(p.stdout,canon(self.m.audit(q))+b'\n')
        for b in [b'\xff',b'{"x":1,"x":2}',b'{"x":NaN}']:
            p=subprocess.run(cmd,input=b,capture_output=True)
            self.assertEqual((p.returncode,p.stdout),(2,b''))
if __name__=='__main__':unittest.main()
