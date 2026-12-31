"""Independent actual Node CLI vs exact original L11-B and hash threshold oracle."""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
MAX=4*1024*1024
PINS={
 'portable_lattice/l11/group_split.py':('3896aa041aad416c8389b14b11b05bc784e1af60572fe972a670021195221e59','fa8d037f796e531ac288fb28c2f1791a4aa9b61a',5953),
 'portable_lattice/l11/stability/stability_audit.py':('f60c3f772b2c4a68889939ac0586fe9e597c4757b0be33f3d0800e31f86f0922','135109061898f639b8a042f9bf8bb9e672fcae86',6905)}
sha=lambda b:hashlib.sha256(b).hexdigest()
def need(x):
    if not x:raise ValueError('Independent witness mismatch')
def canon(o,ascii=True):return json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=ascii,allow_nan=False).encode('utf-8')
def dhash(domain,v):return sha(('pocket-lattice-l11-'+domain+'-v1\0').encode('ascii')+canon(v,False))
def check_pins():
    for n,(h,g,size) in PINS.items():
        p=ROOT/n;need(p.is_file() and not p.is_symlink() and p.resolve()==p and p.stat().st_size==size)
        b=p.read_bytes();need(sha(b)==h and hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==g)
def oracle(spec,report):
    parts=sorted(spec['partitions'],key=lambda p:p['partition'])
    total=sum(p['weight'] for p in parts);expected_config=dhash('config',{'salt':spec['salt'],'partitions':parts})
    group_check_count=0;sides={}
    for side in ('before','after'):
        rows=sorted(spec[side],key=lambda r:r['record_id']);groups=Counter(r['group_id'] for r in rows)
        m=report[side]['manifest'];need(m['config_sha256']==expected_config and m['total_weight']==total)
        need(m['record_set_sha256']==dhash('records',rows))
        choices={};digests={}
        for group in groups:
            h=dhash('group',[spec['salt'],group]);digests[group]=h
            # Strict integer inequality, not the implementation's quotient bucket.
            scaled=int(h,16)*total;boundary=0
            for p in parts:
                boundary+=p['weight']
                if scaled<boundary*(1<<256):
                    choices[group]=p['partition'];break
            need(group in choices);group_check_count+=1
        expected_groups=[{'group_id':g,'partition':choices[g],'record_count':groups[g],'group_sha256':digests[g]} for g in sorted(groups)]
        expected_assignments=[{**r,'partition':choices[r['group_id']]} for r in rows]
        need(m['groups']==expected_groups and m['assignments']==expected_assignments)
        need(m['assignment_sha256']==dhash('assignments',expected_assignments))
        need(m['counts']=={'records':len(rows),'groups':len(groups)})
        need(report[side]['manifest_sha256']==sha(canon(m)))
        witnesses=[]
        for p in parts:
            label=p['partition'];rs=[r['record_id'] for r in expected_assignments if r['partition']==label];gs=[g for g in sorted(groups) if choices[g]==label]
            witnesses.append({**p,'record_count':len(rs),'group_count':len(gs),'record_ids_sha256':sha(canon(rs)),'group_ids_sha256':sha(canon(gs))})
        need(report[side]['partition_witnesses']==witnesses)
        need(m['partitions']==[{k:v for k,v in w.items() if not k.endswith('_sha256')} for w in witnesses])
        sides[side]=({r['record_id']:(r['group_id'],r['partition']) for r in expected_assignments},groups,choices)
    left,lg,lc=sides['before'];right,rg,rc=sides['after']
    count=Counter()
    ids=sorted(left.keys()&right.keys())
    classified={'stable_membership':[],'moved_group_same_partition':[],'moved_group_changed_partition':[],'same_group_partition_changed':[]}
    for rid in ids:
        g,p=left[rid];h,q=right[rid]
        bucket='stable_membership' if (g,p)==(h,q) else 'same_group_partition_changed' if g==h else 'moved_group_same_partition' if p==q else 'moved_group_changed_partition'
        witness=rid if bucket=='stable_membership' else {'record_id':rid,'before_group':g,'after_group':h,'before_partition':p,'after_partition':q}
        classified[bucket].append(witness)
    added=sorted(right.keys()-left.keys());removed=sorted(left.keys()-right.keys())
    need(report['records']['added']==added and report['records']['removed']==removed)
    for k,v in classified.items():need(report['records'][k]==v)
    need(report['records']['counts']=={'before':len(left),'after':len(right),'shared':len(ids),'added':len(added),'removed':len(removed),**{k:len(v) for k,v in classified.items()}})
    gshared=sorted(lg.keys()&rg.keys());gadded=sorted(rg.keys()-lg.keys());gremoved=sorted(lg.keys()-rg.keys())
    need(report['groups']['shared']==[{'group_id':g,'before_records':lg[g],'after_records':rg[g],'before_partition':lc[g],'after_partition':rc[g],'stable_assignment':True} for g in gshared])
    need(report['groups']['added']==gadded and report['groups']['removed']==gremoved and report['groups']['changed_assignment']==[])
    need(report['groups']['counts']=={'before':len(lg),'after':len(rg),'shared':len(gshared),'added':len(gadded),'removed':len(gremoved),'changed_assignment':0})
    need(report['shared_group_assignment_stable'] is True and report['config_sha256']==expected_config)
    return group_check_count

def row(r,g):return {'record_id':r,'group_id':g}
def part(n,w):return {'partition':n,'weight':w}
def req(b,a,s='salt',p=None):return {'before':b,'after':a,'salt':s,'partitions':p if p is not None else [part('train',3),part('test',1)]}
def positive():
    fixed=[
      ('empty',req([],[])),('one-sided',req([],[row('r','g')])),
      ('order-and-membership',req([row('z','same'),row('a','same'),row('removed','old')],[row('new','same'),row('a','same'),row('z','same')])),
      ('astral-codepoint-order',req([row('𐀀','\uE000'),row('\uE000','𐀀'),row('é','e\u0301')],[row('𐀀','𐀀'),row('\uE000','\uE000'),row('e\u0301','é')],s='\ufeff雪\u0000',p=[part('𐀀',1),part('\uE000',1)])),
      ('controls-and-del',req([row('a\u007f','g\u0000'),row('a\n','g\t')],[row('a\u007f','g\t')],s='s\u0085\u2028\u2029')),
      ('single-partition',req([row('r','a')],[row('r','b')],p=[part('only',1000000)])),
      ('weight-extremes',req([row(str(i),f'g{i}') for i in range(30)],[row(str(i),f'g{i+1}') for i in range(30)],p=[part('low',1),part('high',1000000)])),
      ('max-partitions',req([row('r'+str(i),'g'+str(i)) for i in range(64)],[row('r'+str(i),'g'+str(i+3)) for i in range(64)],p=[part(f'p{i:02}',1000000 if i%2 else 1) for i in range(32)])),
      ('identifier-bound',req([row('😀'*256,'a'*256)],[row('😀'*256,'雪'*256)],s='𝄞'*256)),
      ('max-records',req([row(f'r{i:05}','g') for i in range(10000)],[row('r00000','g'),row('r-new','other')]))
    ]
    for name,x in fixed:yield name,'fixed',canon(x,False)
    b=canon(req([],[]));yield 'exact-byte-bound','fixed',b+b' '*(MAX-len(b))
    rng=random.Random(1120261231)
    groups=['g0','g1','g2','é','e\u0301','雪','\uE000','𐀀','😀','g\u0085','\ufeff','x\u2028y']
    labels=['partA','partZ','\uE000','𐀀','雪','é','e\u0301','\ufeff']
    for i in range(128):
        ids=[f'r{j:02}' for j in range(rng.randrange(0,25))]
        b=[row(k,rng.choice(groups)) for k in ids if rng.randrange(5)<4]
        a=[row(k,rng.choice(groups)) for k in ids if rng.randrange(5)<4]+[row(f'new{j}',rng.choice(groups)) for j in range(rng.randrange(0,5))]
        rng.shuffle(b);rng.shuffle(a)
        parts=[part(x,rng.choice([1,2,7,999999,1000000])) for x in rng.sample(labels,rng.randrange(1,len(labels)+1))]
        yield f'generated-{i:03d}','generated',canon(req(b,a,s=f's-{i}-雪\u0000',p=parts),i%2==0)
def negative():
    good=canon(req([],[]))
    inputs=[
      ('duplicate-envelope',b'{"before":[],"before":[],"after":[],"salt":"s","partitions":[]}'),
      ('duplicate-escaped-key',b'{"before":[],"after":[],"salt":"s","\\u0073alt":"t","partitions":[]}'),
      ('duplicate-row-key',b'{"before":[{"record_id":"a","record_id":"b","group_id":"g"}],"after":[],"salt":"s","partitions":[{"partition":"p","weight":1}]}'),
      ('float-weight',good.replace(b'"weight":3',b'"weight":3.0')),('exponent-weight',good.replace(b'"weight":3',b'"weight":3e0')),
      ('overlong-integer',good.replace(b'"weight":3',b'"weight":100000000')),
      ('bool-weight',canon(req([],[],p=[part('p',True)]))),('zero-weight',canon(req([],[],p=[part('p',0)]))),
      ('overweight',canon(req([],[],p=[part('p',1000001)]))),('invalid-json',good+b'!'),
      ('duplicate-record',canon(req([row('r','g'),row('r','h')],[]))),
      ('duplicate-partition',canon(req([],[],p=[part('p',1),part('p',2)]))),
      ('surrogate',good.replace(b'"salt":"salt"',b'"salt":"\\ud800"')),
      ('python-whitespace',canon(req([],[],s='\u0085\u001c'))),
      ('unknown-field',canon({**req([],[]),'extra':True})),
      ('too-long-id',canon(req([row('x'*257,'g')],[]))),
      ('too-many-records',canon(req([row(str(i),'g') for i in range(10001)],[]))),
      ('too-many-partitions',canon(req([],[],p=[part(str(i),1) for i in range(33)]))),
      ('invalid-utf8',b'\xff'),('bom',b'\xef\xbb\xbf'+good),
      ('oversize',good+b' '*(MAX+1-len(good)))]
    yield from inputs
def invoke_node(node,raw):
    return subprocess.run([node,str(HERE/'cli.mjs')],cwd=ROOT,input=raw,capture_output=True,timeout=120,
                          env={'PATH':os.defpath,'LC_ALL':'C.UTF-8','TZ':'UTC'})
def run():
    check_pins()
    sys.path.insert(0,str(ROOT))
    from portable_lattice.l11.stability.stability_audit import audit
    node=shutil.which('node');need(bool(node))
    version=subprocess.run([node,'--version'],capture_output=True,check=True,timeout=5).stdout.decode().strip()
    cases=[]
    for name,kind,raw in positive():
        spec=json.loads(raw);py=audit(spec);expected=canon(py)+b'\n'
        p=invoke_node(node,raw)
        # Full canonical byte equality plus independent threshold and count checks.
        match=p.returncode==0 and not p.stderr and p.stdout==expected
        group_checks=oracle(spec,json.loads(p.stdout)) if p.returncode==0 and p.stdout else 0
        cases.append({'id':name,'group':kind,'input_sha256':sha(raw),'input_bytes':len(raw),'python_stdout_sha256':sha(expected),
                      'node_stdout_sha256':sha(p.stdout),'node_exit':p.returncode,'exact_match':match,'independent_group_checks':group_checks,'passed':match})
    for name,raw in negative():
        n=invoke_node(node,raw)
        p=subprocess.run([sys.executable,'-B','-m','portable_lattice.l11.stability.stability_audit'],cwd=ROOT,input=raw,capture_output=True,timeout=120,
                         env={'PATH':os.defpath,'LC_ALL':'C.UTF-8','TZ':'UTC'})
        passed=n.returncode==2 and not n.stdout and n.stderr==b'{"error":"INVALID_STABILITY_REQUEST"}\n' and p.returncode==2
        cases.append({'id':name,'group':'negative','input_sha256':sha(raw),'input_bytes':len(raw),'node_exit':n.returncode,'node_stdout_bytes':len(n.stdout),
                      'python_exit':p.returncode,'node_stderr_sha256':sha(n.stderr),'passed':passed})
    counts={g:sum(c['group']==g for c in cases) for g in ('fixed','generated','negative')}
    counts.update(node_cli_invocations=len(cases),passed=sum(c['passed'] for c in cases),failed=sum(not c['passed'] for c in cases),
                  independent_group_checks=sum(c.get('independent_group_checks',0) for c in cases))
    result={'schema':'lattice-l11-c-parity-v1','claim_comment':8245268519,'python_runtime':sys.version.split()[0],'node_runtime':version,
      'source_pins':{n:{'sha256':h,'git_blob_sha1':g,'bytes':size} for n,(h,g,size) in PINS.items()},'counts':counts,'cases':cases}
    print(json.dumps(result,sort_keys=True,indent=2))
    return 0 if counts['failed']==0 else 2

if __name__=='__main__':raise SystemExit(run())
