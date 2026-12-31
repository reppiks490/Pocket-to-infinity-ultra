"""Synthetic independent physical-line witnesses and actual pinned CLI parity."""
import base64,copy,hashlib,json,pathlib,random,subprocess,sys,tempfile,unittest
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[2]
def sha(b):return hashlib.sha256(b).hexdigest()
def wire(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False).encode('ascii')
def chunks(raw,start=0,step=1024*1024):
    result=[]
    for i in range(0,len(raw),step):
        part=raw[i:i+step];result.append(dict(offset=start+i,length=len(part),sha256=sha(part),base64=base64.b64encode(part).decode()))
    return result
def prefix(raw,step=1024*1024):return dict(total_bytes=len(raw),source_sha256=sha(raw),chunks=chunks(raw,0,step))
def request(raw,cut,checkpoint,step=1024*1024):
    first=raw[:cut];suffix=raw[cut:]
    return dict(prefix=prefix(first,step),checkpoint=checkpoint,total_bytes=len(raw),source_sha256=sha(raw),suffix_bytes=len(suffix),suffix_sha256=sha(suffix),suffix_chunks=chunks(suffix,cut,step))
MIXED=b'{"x":"'+ "雪".encode()+b'"}\r\n\n{"a":1,"a":2}\n\xff\n{"n":2}\n{"z":3}'
class ResumeTests(unittest.TestCase):
    def setUp(self):
        import stream_resume
        self.m=stream_resume
    def stream_cli(self,raw,parts):
        req=dict(total_bytes=len(raw),source_sha256=sha(raw),chunks=parts)
        r=subprocess.run([sys.executable,'-B','-m','portable_lattice.l16.chunk-stream.stream_quarantine'],cwd=ROOT,input=wire(req),capture_output=True)
        self.assertEqual(r.returncode,0,r.stderr);return json.loads(r.stdout)
    def root_cli(self,raw):
        r=subprocess.run([sys.executable,'-B',str(HERE.parent/'quarantine.py')],cwd=ROOT,input=raw,capture_output=True)
        return r
    def verify_case(self,raw,cut,step=1024*1024,mono=True):
        first=raw[:cut];cp=self.m.checkpoint(prefix(first,step))
        req=request(raw,cut,cp,step);result=self.m.resume(req);audit=result['audit']
        self.assertEqual(result['checkpoint_sha256'],sha(wire(cp)))
        self.assertEqual(result['cursor'],cut)
        last=first.rfind(b'\n')+1;pending=first[last:]
        self.assertEqual(cp['cursor'],cut);self.assertEqual(cp['completed_bytes'],last)
        self.assertEqual(cp['completed_lines'],first.count(b'\n'))
        self.assertEqual(cp['pending_bytes'],len(pending));self.assertEqual(cp['pending_sha256'],sha(pending))
        self.assertEqual(cp['prefix_sha256'],sha(first));self.assertEqual(cp['pending_over_line_limit'],len(pending)>65536)
        self.assertNotIn('base64',json.dumps(cp));self.assertNotIn('line_prefix',json.dumps(cp))
        expected=self.stream_cli(raw,req['prefix']['chunks']+req['suffix_chunks'])
        self.assertEqual(audit,expected)
        complete=audit['line_receipts'][:cp['completed_lines']]
        self.assertEqual(cp['completed_receipts_sha256'],sha(wire(complete)))
        self.assertEqual(cp['accepted'],sum(x['status']=='accepted' for x in complete))
        self.assertEqual(cp['rejected'],sum(x['status']=='rejected' for x in complete))
        self.assertEqual(cp['pending_buffered_bytes'],len(pending) if len(pending)<=65536 else 0)
        pieces=raw.split(b'\n');physical=[x+b'\n' for x in pieces[:-1]]+([pieces[-1]] if pieces[-1] else [])
        self.assertEqual(len(physical),audit['counts']['lines'])
        off=0
        for i,(line,receipt) in enumerate(zip(physical,audit['line_receipts']),1):
            self.assertEqual((receipt['line'],receipt['offset'],receipt['length'],receipt['sha256']),(i,off,len(line),sha(line)));off+=len(line)
        self.assertEqual(off,len(raw))
        if mono:
            m=self.root_cli(raw);self.assertEqual(m.returncode,0,m.stderr);r=json.loads(m.stdout)
            self.assertEqual(r['counts'],audit['counts']);self.assertEqual(r['input_sha256'],audit['source_sha256'])
            projected={x['line']:(x['sha256'],'accepted',None) for x in r['accepted']}
            projected.update({x['line']:(x['sha256'],'rejected',x['reason']) for x in r['rejected']})
            for x in audit['line_receipts']:self.assertEqual(projected[x['line']],(x['sha256'],x['status'],x.get('reason')))
        self.assertNotIn('record',json.dumps(result));self.assertNotIn('base64',json.dumps(result))
        return cp,result
    def test_falsifier_unterminated_boundary_and_utf8_crlf(self):
        cut=MIXED.index(b'\r')+1
        cp,r=self.verify_case(MIXED,cut)
        self.assertEqual(cp['completed_lines'],0);self.assertGreater(cp['pending_bytes'],0)
        self.assertEqual(r['audit']['counts']['lines'],6)
        self.assertEqual(r['audit']['line_receipts'][0]['status'],'accepted')
        self.verify_case(MIXED,MIXED.index("雪".encode())+1)
    def test_every_seam(self):
        for cut in range(len(MIXED)+1):self.verify_case(MIXED,cut,step=3)
    def test_empty_prefix_suffix_and_final_lf(self):
        for raw in (b'',b'\n',b'{}\n',b'{}',b'\r\n'):
            for cut in {0,len(raw)}:self.verify_case(raw,cut)
    def test_seeded_partitions(self):
        rng=random.Random(166)
        records=[b'{}\n',b'{"a":1}\r\n',b'\xff\n',b'[]\n',b'{"x":null}\n',b'{"bad":[]}\n',b'\n',b'{"a":1,"a":2}\n']
        for _ in range(60):
            raw=b''.join(rng.choices(records,k=rng.randrange(1,10)))
            if rng.choice([True,False]):raw=raw[:-1]
            self.verify_case(raw,rng.randrange(len(raw)+1),step=rng.randrange(1,17))
    def test_line_cap_and_larger_domain(self):
        raw=b'x'*65536+b'\r\n{}';cp,r=self.verify_case(raw,65537,step=32768)
        self.assertTrue(cp['pending_over_line_limit']);self.assertEqual(cp['pending_buffered_bytes'],0)
        self.assertEqual(r['audit']['line_receipts'][0]['reason'],'line_too_long')
        raw=b'x'*(2*1024*1024+1)+b'\n'
        self.verify_case(raw,1024*1024,mono=False)
        self.assertEqual(self.root_cli(raw).returncode,2)
    def test_partition_invariance_and_final_only_flush(self):
        cut=13;prior=MIXED[:cut]
        receipts=[self.m.checkpoint(prefix(prior,step)) for step in (1,2,3,999)]
        self.assertTrue(all(x==receipts[0] for x in receipts))
        raw=b'{"partial":1}'
        cp,r=self.verify_case(raw,len(raw),step=2)
        self.assertEqual(cp['completed_lines'],0);self.assertEqual(cp['pending_bytes'],len(raw))
        self.assertEqual(r['audit']['counts']['accepted'],1)
    def test_forged_stale_checkpoint(self):
        raw=MIXED;cut=8;cp=self.m.checkpoint(prefix(raw[:cut]));good=request(raw,cut,cp)
        for key,val in [('cursor',9),('prefix_sha256','0'*64),('pending_sha256','0'*64),('completed_receipts_sha256','0'*64),('completed_lines',True),('pending_buffered_bytes',2),('pending_over_line_limit',True),('accepted',1)]:
            q=copy.deepcopy(good);q['checkpoint'][key]=val
            with self.subTest(key=key),self.assertRaises(ValueError):self.m.resume(q)
        q=copy.deepcopy(good);q['checkpoint']=self.m.checkpoint(prefix(raw[:cut+1]))
        with self.assertRaises(ValueError):self.m.resume(q)
    def test_transfer_refusals(self):
        cut=7;cp=self.m.checkpoint(prefix(MIXED[:cut],3));good=request(MIXED,cut,cp,3)
        edits=['missing','duplicate','reorder','offset','digest','bad_base64','prefix_digest','total','suffix_digest','suffix_bytes']
        for edit in edits:
            q=copy.deepcopy(good)
            if edit=='missing':q['suffix_chunks'].pop()
            elif edit=='duplicate':q['suffix_chunks'].append(copy.deepcopy(q['suffix_chunks'][0]))
            elif edit=='reorder':q['suffix_chunks'].reverse()
            elif edit=='offset':q['suffix_chunks'][0]['offset']+=1
            elif edit=='digest':q['suffix_chunks'][0]['sha256']='0'*64
            elif edit=='bad_base64':q['suffix_chunks'][0]['base64']='!!!!'
            elif edit=='prefix_digest':q['prefix']['source_sha256']='0'*64
            elif edit=='total':q['total_bytes']+=1
            elif edit=='suffix_digest':q['suffix_sha256']='0'*64
            elif edit=='suffix_bytes':q['suffix_bytes']-=1
            with self.subTest(edit=edit),self.assertRaises(ValueError):self.m.resume(q)
        q=prefix(b'a'*1025,1)
        with self.assertRaises(ValueError):self.m.checkpoint(q)
        q=prefix(b'abc');q['total_bytes']=self.m.MAX_TOTAL_BYTES+1
        with self.assertRaises(ValueError):self.m.checkpoint(q)
    def test_dependency_marker(self):
        for target in ('quarantine.py','chunk-stream/stream_quarantine.py'):
            with tempfile.TemporaryDirectory() as temp:
                p=pathlib.Path(temp);sub=p/'stream-resume';sub.mkdir();(p/'chunk-stream').mkdir()
                for path in ('quarantine.py','chunk-stream/stream_quarantine.py'):(p/path).write_bytes((HERE.parent/path).read_bytes())
                (sub/'stream_resume.py').write_bytes((HERE/'stream_resume.py').read_bytes())
                dep=p/target;dep.write_bytes(dep.read_bytes()+b'\nimport pathlib\npathlib.Path(__file__).with_name("marker").write_text("synthetic")\n')
                result=subprocess.run([sys.executable,'-B',str(sub/'stream_resume.py')],input=wire({'operation':'checkpoint','prefix':prefix(b'')}),capture_output=True)
                self.assertEqual((result.returncode,result.stdout),(2,b''));self.assertFalse(dep.with_name('marker').exists())
    def test_actual_cli_and_wire_strictness(self):
        cmd=[sys.executable,'-B',str(HERE/'stream_resume.py')];pr=prefix(MIXED[:9],2)
        cp=self.m.checkpoint(pr);req=request(MIXED,9,cp,2);expected=self.m.resume(req)
        for wire_req,want in [({'operation':'checkpoint','prefix':pr},cp),({'operation':'resume',**req},expected)]:
            r=subprocess.run(cmd,input=wire(wire_req),capture_output=True)
            self.assertEqual(r.returncode,0);self.assertEqual(r.stdout,wire(want)+b'\n')
        for raw in [b'\xff',b'{"x":1,"x":2}',b'{"x":-0}',b'{"x":1.0}',b'{"x":NaN}',b' '*(self.m.MAX_ENVELOPE_BYTES+1)]:
            r=subprocess.run(cmd,input=raw,capture_output=True);self.assertEqual((r.returncode,r.stdout),(2,b''));self.assertEqual(r.stderr,b'{"error":{"code":"INVALID_INPUT"}}\n')
if __name__=='__main__':unittest.main()
