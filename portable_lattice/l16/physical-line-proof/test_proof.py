import base64,copy,hashlib,json,pathlib,random,subprocess,sys,unittest
HERE=pathlib.Path(__file__).resolve().parent
CLI=HERE/'physical_proof.py';B=HERE.parent/'stream-resume'/'stream_resume.py';C=HERE.parent/'checkpoint-consensus'/'checkpoint_consensus.py'
def enc(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def rawsha(b):return hashlib.sha256(b).hexdigest()
def sha(v):return rawsha(enc(v))
def b64(b):return base64.b64encode(b).decode('ascii')
def proc(path,v):return subprocess.run([sys.executable,'-I','-B',str(path)],input=v if type(v) is bytes else enc(v),capture_output=True)
def actual(path,v):
    r=proc(path,v)
    if r.returncode:raise AssertionError(r.stderr)
    return json.loads(r.stdout)
def chunks(raw,start):
    return [dict(offset=start+i,length=len(raw[i:i+1048576]),sha256=rawsha(raw[i:i+1048576]),base64=b64(raw[i:i+1048576])) for i in range(0,len(raw),1048576)]
def consensus(raw,seams):
    items=[]
    for pos in seams:
        prefix=dict(total_bytes=pos,source_sha256=rawsha(raw[:pos]),chunks=chunks(raw[:pos],0))
        cp=actual(B,dict(operation='checkpoint',prefix=prefix))
        r=dict(prefix=prefix,checkpoint=cp,total_bytes=len(raw),source_sha256=rawsha(raw),suffix_bytes=len(raw)-pos,suffix_sha256=rawsha(raw[pos:]),suffix_chunks=chunks(raw[pos:],pos))
        receipt=actual(B,dict(operation='resume',**r));items.append(dict(resume=r,resume_receipt_sha256=sha(receipt)))
    req=dict(source_base64=b64(raw),source_sha256=rawsha(raw),seams=items)
    return req,actual(C,req)
def oracle(raw,classes):
    # Independent literal binary hash grammar and physical slice handling.
    def u(n):return n.to_bytes(8,'big')
    def frame(x):return u(len(x))+x
    def h(tag,*xs):return hashlib.sha256(b'L16-PHYSICAL-LINE-v1\0'+tag+b'\0'+b''.join(xs)).digest()
    vals=[];offset=0;meta=[];lines=[]
    pieces=raw.split(b'\n');lines=[x+b'\n' for x in pieces[:-1]]+([pieces[-1]] if pieces[-1] else [])
    assert len(lines)==len(classes)
    for i,(line,(status,reason)) in enumerate(zip(lines,classes),1):
        digest=hashlib.sha256(line).digest();term=line.endswith(b'\n')
        vals.append(h(b'line',u(i),u(offset),u(len(line)),digest,b'A' if status=='accepted' else b'R',frame((reason or '').encode()),b'\1' if term else b'\0'))
        m=dict(line=i,offset=offset,length=len(line),sha256=digest.hex(),status=status,terminated_by_lf=term)
        if reason is not None:m['reason']=reason
        meta.append(m);offset+=len(line)
    count=len(vals);acc=sum(s=='accepted' for s,_ in classes);levels=[vals]
    level=1
    while len(levels[-1])>1:
        v=levels[-1];levels.append([h(b'pair',u(level),u(i//2),v[i],v[i+1]) if i+1<len(v) else h(b'odd',u(level),u(i//2),v[i]) for i in range(0,len(v),2)])
        level+=1
    tree=levels[-1][0] if count else h(b'empty')
    root=h(b'root',hashlib.sha256(raw).digest(),u(len(raw)),u(count),u(acc),u(count-acc),tree).hex()
    return root,meta,lines,levels
def build(raw,classes,selected,seams=None):
    req,c=consensus(raw,seams or [0]);root,meta,lines,levels=oracle(raw,classes)
    assert c['line_inventory']==meta
    return dict(operation='prove',consensus_request=req,consensus_receipt_sha256=sha(c),expected_root=root,selected_ordinals=selected),lines,levels
def verify_req(prove,lines,root):
    p=prove['proof']
    return dict(operation='verify',expected_root=root,proof=p,selected_raw_lines=[dict(line=m['line'],base64=b64(lines[m['line']-1])) for m in p['selected_lines']])
def fixture():
    return build(b'{"x":1}\r\n\xff\n\n{"x":1}\n{"x":1}\n{}',[('accepted',None),('rejected','invalid_utf8'),('rejected','blank_line'),('accepted',None),('accepted',None),('accepted',None)],[1,2,4,6],[0,8])
class Tests(unittest.TestCase):
    def test_membership(self):
        q,lines,levels=fixture();y=actual(CLI,q);p=y['proof']
        self.assertEqual(p['root_sha256'],q['expected_root']);self.assertEqual([m['line'] for m in p['selected_lines']],[1,2,4,6])
        self.assertEqual(p['selected_lines'][1]['reason'],'invalid_utf8');self.assertFalse(p['selected_lines'][-1]['terminated_by_lf'])
        for f in p['siblings']:self.assertEqual(f['sha256'],levels[f['level']][f['index']].hex())
        self.assertNotIn('base64',json.dumps(y));self.assertNotIn('record',json.dumps(y))
        z=actual(CLI,verify_req(y,lines,q['expected_root']));self.assertTrue(z['verified']);self.assertEqual(z['selected_count'],4);self.assertFalse(z['whole_source_verified'])
    def test_oracle(self):
        rng=random.Random(6116)
        samples=[(b'{}\n',('accepted',None)),(b'{"n":1}\r\n',('accepted',None)),(b'\n',('rejected','blank_line')),(b'\xff\n',('rejected','invalid_utf8')),(b'[]\n',('rejected','not_object'))]
        for _ in range(25):
            chosen=[rng.choice(samples) for i in range(rng.randint(1,13))];raw=b''.join(x[0] for x in chosen);classes=[x[1] for x in chosen]
            ids=sorted(rng.sample(range(1,len(chosen)+1),rng.randint(1,len(chosen))))
            q,lines,levels=build(raw,classes,ids,[rng.randrange(len(raw)+1)])
            p=actual(CLI,q);self.assertEqual(p['proof']['root_sha256'],q['expected_root'])
            for f in p['proof']['siblings']:self.assertEqual(f['sha256'],levels[f['level']][f['index']].hex())
            # Independent sibling-frontier oracle using sibling parity per selected node.
            known={i-1 for i in ids};coords=set()
            for level,lv in enumerate(levels[:-1]):
                for i in known:
                    sibling=i^1
                    if sibling<len(lv) and sibling not in known:coords.add((level,sibling))
                known={i//2 for i in known}
            self.assertEqual([(f['level'],f['index']) for f in p['proof']['siblings']],sorted(coords))
            self.assertTrue(actual(CLI,verify_req(p,lines,q['expected_root']))['verified'])
    def test_empty_and_odd(self):
        q,lines,_=build(b'',[],[]);y=actual(CLI,q);self.assertEqual(y['proof']['siblings'],[]);self.assertEqual(y['proof']['selected_lines'],[])
        self.assertTrue(actual(CLI,verify_req(y,lines,q['expected_root']))['verified'])
        q,lines,_=build(b'{}\n{}\n{}',[('accepted',None)]*3,[3]);y=actual(CLI,q);self.assertTrue(actual(CLI,verify_req(y,lines,q['expected_root']))['verified'])
    def test_falsifiers(self):
        q1,_,_=build(b'{}\r\n',[('accepted',None)],[1]);q2,_,_=build(b'{}\n',[('accepted',None)],[1]);self.assertNotEqual(q1['expected_root'],q2['expected_root'])
        q3,_,_=build(b'\n',[('rejected','blank_line')],[1]);q4,_,_=build(b'\xff',[('rejected','invalid_utf8')],[1]);self.assertNotEqual(q3['expected_root'],q4['expected_root'])
        q,lines,_=build(b'{}\n{}\n',[('accepted',None)]*2,[1]);p=actual(CLI,q);v=verify_req(p,lines,q['expected_root']);v['selected_raw_lines'][0]['line']=2;self.assertEqual(proc(CLI,v).returncode,2)
    def test_tamper(self):
        q,lines,_=fixture();p=actual(CLI,q);good=verify_req(p,lines,q['expected_root'])
        for mutate in [lambda x:x.update(expected_root='0'*64),lambda x:x['selected_raw_lines'][0].update(base64=b64(b'{"x":1}\n')),lambda x:x['proof']['selected_lines'][0].update(offset=1),lambda x:x['proof']['selected_lines'][1].update(reason='blank_line'),lambda x:x['proof']['selected_lines'][0].update(line=True),lambda x:x['proof']['siblings'].append(x['proof']['siblings'][0]),lambda x:x['proof']['siblings'].pop(),lambda x:x['proof']['siblings'].reverse(),lambda x:x['selected_raw_lines'].reverse(),lambda x:x['proof'].update(total_bytes=1)]:
            v=copy.deepcopy(good);mutate(v);r=proc(CLI,v);self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'')
        for mutate in [lambda x:x.update(expected_root='0'*64),lambda x:x.update(consensus_receipt_sha256='0'*64),lambda x:x.update(selected_ordinals=[1,1]),lambda x:x.update(selected_ordinals=[0]),lambda x:x.update(selected_ordinals=[])]:
            x=copy.deepcopy(q);mutate(x);self.assertEqual(proc(CLI,x).returncode,2)
    def test_caps_and_long(self):
        raw=b'{}\n'*65;classes=[('accepted',None)]*65
        q,lines,_=build(raw,classes,list(range(1,65)));p=actual(CLI,q)
        self.assertEqual(p['selected_count'],64);self.assertTrue(actual(CLI,verify_req(p,lines,q['expected_root']))['verified'])
        q['selected_ordinals'].append(65);self.assertEqual(proc(CLI,q).returncode,2)
        raw=b'a'*65536+b'\n';q,lines,_=build(raw,[('rejected','line_too_long')],[1]);p=actual(CLI,q)
        self.assertTrue(actual(CLI,verify_req(p,lines,q['expected_root']))['verified'])
        q,lines,_=fixture();b=enc(q);self.assertEqual(proc(CLI,b+b' '*(16*1048576-len(b))).returncode,0)
        self.assertEqual(proc(CLI,b+b' '*(16*1048576+1-len(b))).returncode,2)
    def test_physical_count_cap(self):
        raw=b'{}\n'*10000;q,lines,_=build(raw,[('accepted',None)]*10000,[1,10000])
        p=actual(CLI,q);self.assertEqual(p['proof']['counts']['lines'],10000)
        self.assertTrue(actual(CLI,verify_req(p,lines,q['expected_root']))['verified'])
        raw=b'{}\n'*10001;prefix=dict(total_bytes=0,source_sha256=rawsha(b''),chunks=[])
        cp=actual(B,dict(operation='checkpoint',prefix=prefix))
        r=dict(prefix=prefix,checkpoint=cp,total_bytes=len(raw),source_sha256=rawsha(raw),suffix_bytes=len(raw),suffix_sha256=rawsha(raw),suffix_chunks=chunks(raw,0))
        rr=actual(B,dict(operation='resume',**r))
        q=dict(operation='prove',consensus_request=dict(source_base64=b64(raw),source_sha256=rawsha(raw),seams=[dict(resume=r,resume_receipt_sha256=sha(rr))]),consensus_receipt_sha256='0'*64,expected_root='0'*64,selected_ordinals=[1])
        self.assertEqual(proc(CLI,q).returncode,2)
    def test_dependency_gate(self):
        import shutil,tempfile
        q,_,_=fixture()
        with tempfile.TemporaryDirectory() as t:
            base=pathlib.Path(t)/'portable_lattice'/'l16';shutil.copytree(HERE.parent,base);cli=base/HERE.name/CLI.name
            for f in (base/'quarantine.py',base/'chunk-stream'/'stream_quarantine.py',base/'stream-resume'/'stream_resume.py',base/'checkpoint-consensus'/'checkpoint_consensus.py'):
                old=f.read_bytes();marker=base/'MARKER';f.write_bytes(("from pathlib import Path\nPath("+repr(str(marker))+").write_text('bad')\n").encode()+old)
                r=proc(cli,q);self.assertEqual(r.returncode,2);self.assertIn(b'DEPENDENCY_MISMATCH',r.stderr);self.assertFalse(marker.exists());f.write_bytes(old)
if __name__=='__main__':unittest.main()
