import json,hashlib,random,subprocess,sys,unittest
from pathlib import Path
P=Path(__file__).parent;ROOT=P.parents[2]
def run(raw):
    return [subprocess.run(c,input=raw,capture_output=True,cwd=ROOT,timeout=30) for c in [['node',str(P/'cli.mjs')],[sys.executable,'-B','-m','portable_lattice.l11.group_split']]]
def digest(domain,x):return hashlib.sha256(('pocket-lattice-l11-'+domain+'-v1\0'+json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'))).encode()).hexdigest()
def oracle(q,r):
    config=sorted(q['partitions'],key=lambda x:x['partition']);total=sum(p['weight'] for p in config)
    def choose(g):
        h=digest('group',[q['salt'],g]);bucket=int(h,16)*total//2**256
        for p in config:
            if bucket<p['weight']:return p['partition'],h
            bucket-=p['weight']
    records=sorted(q['records'],key=lambda x:x['record_id']);assign=[dict(x,partition=choose(x['group_id'])[0]) for x in records]
    assert r['assignments']==assign and r['assignment_sha256']==digest('assignments',assign)
    assert r['record_set_sha256']==digest('records',records) and r['config_sha256']==digest('config',dict(salt=q['salt'],partitions=config))
    for g in r['groups']:
        part,h=choose(g['group_id']);assert g['group_sha256']==h and g['partition']==part and g['record_count']==sum(x['group_id']==g['group_id'] for x in records)
    if 'assignments' not in q:assert 'audit' not in r;return
    real={x['record_id']:x for x in assign};claimed={x['record_id']:x for x in q['assignments']};common=set(real)&set(claimed)
    missing=sorted(set(real)-set(claimed));unknown=sorted(set(claimed)-set(real))
    wrong=sorted(i for i in common if real[i]['group_id']!=claimed[i]['group_id'])
    disagree=sorted(i for i in common if real[i]['partition']!=claimed[i]['partition'])
    leaked=sorted(g for g in {real[i]['group_id'] for i in common} if len({claimed[i]['partition'] for i in common if real[i]['group_id']==g})>1)
    assert r['audit']==dict(missing_record_ids=missing,unknown_record_ids=unknown,wrong_group_record_ids=wrong,differing_partition_record_ids=disagree,leaked_group_ids=leaked,passes=not any((missing,unknown,wrong,disagree,leaked)))
def req(records,parts=None,assignments=None):
    q=dict(records=records,salt='synthetic-é😀',partitions=parts or [dict(partition='test',weight=2),dict(partition='train',weight=3)])
    if assignments is not None:q['assignments']=assignments
    return q
def row(i,g):return dict(record_id=i,group_id=g)
class Assignment(unittest.TestCase):
    def compare(self,q):
        a,b=run(json.dumps(q,ensure_ascii=True).encode());self.assertEqual((a.returncode,b.returncode),(0,0),(a.stderr,b.stderr));x=json.loads(a.stdout);self.assertEqual(x,json.loads(b.stdout));oracle(q,x)
    def test_seeded(self):
        rng=random.Random(519)
        for j in range(110):
            rows=[row(str(i),rng.choice(['g','h','é','😀','\ue000'])) for i in range(rng.randrange(20))];rng.shuffle(rows)
            proposal=[dict(x,group_id=rng.choice([x['group_id'],'fake']),partition=rng.choice(['test','train'])) for x in rows if rng.randrange(3)]
            if rng.randrange(2):proposal.append(dict(row('unknown','g'),partition='test'))
            self.compare(req(rows,assignments=proposal if j%3 else None))
    def test_boundaries(self):
        for q in [req([]),req([],assignments=[]),req([row('😀','x'),row('\ue000','x'),row('é','x')],assignments=[dict(row('😀','fake'),partition='test'),dict(row('\ue000','x'),partition='train')]),req([row('a'*256,'😀'*256)],parts=[dict(partition='one',weight=1000000)]),req([row(str(i),'same') for i in range(10000)]),req([row('a','g')],parts=[dict(partition='x'+str(i),weight=1000000) for i in range(32)]),req([row('a','g')],assignments=[dict(row('a','g'),partition='test')])]:
            self.compare(q)
    def test_refusal(self):
        q=req([row('a','g')]);bad=[dict(q,assignments=None),dict(q,assignments=[dict(row('a','g'),partition='bad')]),dict(q,assignments=[dict(row('a','g'),partition='test')]*2),dict(q,records=q['records']*2),dict(q,partitions=[dict(partition='x',weight=True)]),dict(q,partitions=[dict(partition='x',weight=0)]),dict(q,partitions=[dict(partition='x',weight=2)]*2),dict(q,records=[row(' ','g')]),dict(q,records=[row('\ud800','g')]),dict(q,records=[row('a','g'*257)]),dict(q,extra=True),dict(q,records=[row(str(i),'g') for i in range(10001)])]
        for raw in [json.dumps(x).encode() for x in bad]+[b'\xff',b'{}',b'{"records":[],"records":[],"salt":"x","partitions":[{"partition":"p","weight":1}]}',b' '*4194305,json.dumps(q).replace('"weight": 2','"weight": 2.0').encode()]:
            a,b=run(raw);self.assertEqual((a.returncode,b.returncode),(2,2))
    def test_narrower_budget(self):
        q=req([row(str(i),'é'*256) for i in range(3000)])
        raw=json.dumps(q,ensure_ascii=False,separators=(',',':')).encode()
        self.assertLess(len(raw),4194304)
        self.assertGreater(len(json.dumps(q,ensure_ascii=True,separators=(',',':')).encode()),4194304)
        a,b=run(raw);self.assertEqual((a.returncode,b.returncode),(2,0))
        self.compare(req([row('a','g')],parts=[dict(partition='only',weight=1)],assignments=[dict(row('a','g'),partition='only')]))
    def test_fixture(self):
        raw=(P/'example.json').read_bytes();self.compare(json.loads(raw));self.assertEqual(run(raw)[0].stdout,(P/'example.expected.json').read_bytes())
if __name__=='__main__':unittest.main()
