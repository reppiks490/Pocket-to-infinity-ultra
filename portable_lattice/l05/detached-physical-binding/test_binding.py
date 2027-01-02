import base64,copy,hashlib,json,os,pathlib,struct,subprocess,sys,tempfile,unittest
P=pathlib.Path(__file__).resolve().parent
R=P.parents[2]
D='portable_lattice/l16/physical-line-proof/physical_proof.py'
G='portable_lattice/l05/detached-payload-membership/verify_witness.py'
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def call(path,q,root=R):
    return subprocess.run([sys.executable,'-I','-B',str(root/path)],input=canon(q),capture_output=True,timeout=60)
def receipt(path,q):
    p=call(path,q);assert p.returncode==0,p.stderr;return sha(p.stdout)
def frame(e,n,r,b,p):
    f=lambda s:len(s.encode()).to_bytes(4,'big')+s.encode()
    return sha(b'pocket.lattice.l05.payload-chain.v1\0'+f(e)+n.to_bytes(8,'big')+f(r)+len(b).to_bytes(8,'big')+hashlib.sha256(b).digest()+bytes.fromhex(p))
def request(change=None,hidden=True):
    d=json.loads((P/'synthetic-physical.json').read_bytes())
    raw=[base64.b64decode(x['base64']) for x in d['selected_raw_lines']]
    if change:raw=change(raw)
    # selected bytes are exact actual physical bytes; synthetic hidden bytes never supplied
    lo=10; anchor={'sequence':lo,'entry_sha256':'1'*64};prev=anchor['entry_sha256']
    selected=[];rows=[];payloads=[];mapping=[]
    for i,b in enumerate(raw+([b'undisclosed synthetic'] if hidden else []),lo+1):
        rid='revision-'+str(i);h=frame('synthetic',i,rid,b,prev)
        rows.append(dict(sequence=i,revision_id=rid,payload_length=len(b),payload_sha256=sha(b),previous_entry_sha256=prev,entry_sha256=h));prev=h
        if i-lo<=len(raw):
            selected.append(i);payloads.append(dict(sequence=i,payload_base64=base64.b64encode(b).decode()))
            mapping.append(dict(line=d['selected_raw_lines'][i-lo-1]['line'],sequence=i))
    tip=dict(sequence=lo+len(rows),entry_sha256=prev)
    w=dict(schema='pocket.lattice.l05.detached_payload_witness.v1',entity_id='synthetic',anchor=anchor,tip=tip,custody_stdout_sha256='2'*64,selected_sequences=selected,entries=rows)
    g=dict(witness=w,expected_witness_sha256=sha(canon(w)),expected_anchor=anchor,expected_tip=tip,expected_selected_sequences=selected,selected_payloads=payloads)
    return dict(physical_request=d,chain_request=g,physical_stdout_sha256=receipt(D,d),chain_stdout_sha256=receipt(G,g),expected_root=d['expected_root'],expected_anchor=anchor,expected_tip=tip,mapping=mapping)
def own(q,root=R):
    return call('portable_lattice/l05/detached-physical-binding/detached_binding.py',q,root)
class Tests(unittest.TestCase):
    def ok(self,q):
        p=own(q);self.assertEqual(p.returncode,0,p.stderr);return json.loads(p.stdout)
    def refuse(self,q):
        p=own(q);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b'')
    def test_selected_only(self):
        q=request();o=self.ok(q)
        self.assertEqual((o['bound_count'],o['bound_bytes'],o['chain_hidden_unverified_count'],o['physical_unselected_count']),(4,21,1,2))
        self.assertEqual((o['accepted_bound'],o['rejected_bound']),(3,1))
        self.assertFalse(o['mapping_authenticity_verified'])
        self.assertNotIn('synthetic',str(o));self.assertNotIn('sequence',str(o))
    def test_exact_bytes_not_parsed(self):
        q=request(lambda raw:[raw[0].replace(b'\r\n',b'\n')]+raw[1:]);self.refuse(q)
    def test_explicit_bijection(self):
        q=request();q['mapping'].reverse();self.ok(q)
        for key in ('line','sequence'):
            z=copy.deepcopy(q);z['mapping'][0][key]=z['mapping'][1][key];self.refuse(z)
        z=copy.deepcopy(q);z['mapping'].pop();self.refuse(z)
        z=copy.deepcopy(q);z['mapping'][0]['sequence']=z['expected_tip']['sequence'];self.refuse(z)
        z=copy.deepcopy(q);z['mapping'][0]['line']=True;self.refuse(z)
    def test_pins(self):
        q=request()
        for key in ('physical_stdout_sha256','chain_stdout_sha256','expected_root'):
            z=copy.deepcopy(q);z[key]='0'*64;self.refuse(z)
        z=copy.deepcopy(q);z['expected_tip']['entry_sha256']='0'*64;self.refuse(z)
        z=copy.deepcopy(q);z['chain_request']['selected_payloads'][0]['payload_base64']='e30=';self.refuse(z)
    def test_mapping_swap(self):
        q=request();q['mapping'][0]['sequence'],q['mapping'][2]['sequence']=q['mapping'][2]['sequence'],q['mapping'][0]['sequence'];self.refuse(q)
    def test_full_chain_still_not_physical_full(self):
        o=self.ok(request(hidden=False));self.assertEqual(o['chain_hidden_unverified_count'],0);self.assertEqual(o['physical_unselected_count'],2);self.assertFalse(o['whole_physical_source_verified'])
    def test_lexical(self):
        p=subprocess.run([sys.executable,'-I','-B',str(P/'detached_binding.py')],input=b'{"x":1,"x":2}',capture_output=True)
        self.assertEqual((p.returncode,p.stdout),(2,b''))
    def test_dependency(self):
        import shutil
        q=request()
        with tempfile.TemporaryDirectory() as t:
            root=pathlib.Path(t);shutil.copytree(R/'portable_lattice',root/'portable_lattice')
            self.assertEqual(own(q,root).returncode,0)
            for rel in (G,D):
                p=root/rel;b=p.read_bytes();marker=root/'marker'
                p.write_bytes(('from pathlib import Path\nPath('+repr(str(marker))+').touch()\n').encode()+b)
                z=own(q,root);self.assertEqual((z.returncode,z.stdout),(2,b''));self.assertFalse(marker.exists());p.write_bytes(b)
                self.assertEqual(own(q,root).returncode,0)
if __name__=='__main__':unittest.main()
