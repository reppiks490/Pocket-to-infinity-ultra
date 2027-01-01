"""Fixed multi-view synthetic selected-byte support; not source independence."""
import base64,hashlib,json,os,re,subprocess,sys,tempfile
from collections import Counter
from itertools import combinations
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(
    ("portable_lattice/l16/window-evidence-quality-contract/window_quality.py",9111,"0294372dbc507f9fbdac6b2ee78169a8c7362d1a67e833f645a5865a14165ca8"),
    ("portable_lattice/l16/multi-window-seam-custody/window_custody.py",11582,"8bb64f411ddeb70ecebf8188fe5827a88eb7c5451fdeeb173775a116e1378721"),
    ("portable_lattice/l16/partition-seam-audit/partition_seam.py",9624,"35e39a1fc3d0d73d214aaf78e352de6003844ba5d6bb529c0e47555d7b6e6962"),
    ("portable_lattice/l16/cross-root-byte-concordance/cross_root_concordance.py",10467,"5be1ae23823365696301a9e1067f2de6ef8f5671abee629421ce987ccfc44c92"),
    ("portable_lattice/l16/byte-range-cover/byte_range_cover.py",11509,"5f0790d37daf89369a9bd1aefe2c0532711ba4a4cdac26d6983e9115e3c3d8b7"),
    ("portable_lattice/l16/physical-line-proof/physical_proof.py",11216,"1817d508bbb95de10e315d2b0095fd7b85f63ff15a657f85fe31098e5d1c8f84"),
    ("portable_lattice/l16/checkpoint-consensus/checkpoint_consensus.py",11117,"1e8cada1780367cd7fd471ceaeb02090ad3e5a3484aaea2c3601ce4691ab49a7"),
    ("portable_lattice/l16/stream-resume/stream_resume.py",9453,"88e3b9738787dd3783e1f3c6ef8b241e8bf662b90a8def5d500ccca0ed2c15a0"),
    ("portable_lattice/l16/chunk-stream/stream_quarantine.py",6403,"9ff18bcfa6cbbc21635a06cb04b23c9db17de11fc3363837a3194747ebbc7c0d"),
    ("portable_lattice/l16/quarantine.py",4694,"7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0"),
)
L=PINS[0][0];MAX_SOURCE=2*1024*1024;LIMIT=32*1024*1024+12288;MAX_IN=32*1024*1024+16384;MAX_OUT=2*1024*1024
STATES=('accepted_verified','rejected_verified','within_window_unverified','undeclared_gap')
class PinError(ValueError):pass
def check(x):
    if not x:raise ValueError('INVALID_DISCLOSURE_SUPPORT')
def keys(x,k):check(type(x)is dict and set(x)==set(k))
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(x):check(type(x)is str and re.fullmatch('[0-9a-f]{64}',x) is not None);return x
def unique(pairs):
    out={}
    for k,v in pairs:check(k not in out);out[k]=v
    return out
def integer(s):check(s!='-0' and len(s)<=12);return int(s)
def no(_):raise ValueError('INVALID_DISCLOSURE_SUPPORT')
def parse(raw):return json.loads(raw.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=no,parse_constant=no)
def held():
    out=[]
    for rel,n,h in PINS:
        p=ROOT/rel
        try:
            if any(x.is_symlink() for x in (p,*p.parents) if ROOT in (x,*x.parents)):raise PinError()
            with p.open('rb') as f:b=f.read(n+1)
        except OSError:raise PinError() from None
        if len(b)!=n or sha(b)!=h:raise PinError()
        out.append((rel,b))
    return out
def validate(q):
    keys(q,('minimum_view_count','views'));views=q['views'];k=q['minimum_view_count']
    check(type(views)is list and 3<=len(views)<=4 and type(k)is int and 2<=k<=len(views));seen=set()
    baseline=None
    for v in views:
        keys(v,('request','stdout_sha256'));digest(v['stdout_sha256']);r=v['request'];keys(r,('window_request','window_receipt_sha256','bands'));digest(r['window_receipt_sha256'])
        raw=canon(r);check(len(raw)<=LIMIT);h=sha(raw);check(h not in seen);seen.add(h)
        w=r['window_request'];keys(w,('expected_root','expected_range','windows'));digest(w['expected_root'])
        binding=(w['expected_root'],canon(w['expected_range']),canon(r['bands']))
        if baseline is None:baseline=binding
        else:check(binding==baseline)
    r=views[0]['request'];ex=r['window_request']['expected_range'];keys(ex,('start_offset','end_offset_exclusive'));a,b=ex['start_offset'],ex['end_offset_exclusive'];check(type(a)is int and type(b)is int and 0<=a<b<=MAX_SOURCE)
    bands=r['bands'];check(type(bands)is list and 1<=len(bands)<=8);cursor=a
    for z in bands:
        keys(z,('start_offset','end_offset_exclusive','max_withheld_bytes','max_undeclared_gap_bytes','max_rejected_bytes'));l,h=z['start_offset'],z['end_offset_exclusive'];check(type(l)is int and type(h)is int and cursor==l<h<=b);cursor=h
        check(all(type(z[x])is int and 0<=z[x]<=MAX_SOURCE for x in ('max_withheld_bytes','max_undeclared_gap_bytes','max_rejected_bytes')))
    check(cursor==b)
    return a,b,bands
def actual(q):
    buffers=held();out=[]
    with tempfile.TemporaryDirectory(prefix='l16-reviewed-multiview-') as td:
        root=Path(td)
        for name,b in buffers:
            p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        for v in q['views']:
            raw=canon(v['request']);check(len(raw)<=LIMIT)
            z=subprocess.run([sys.executable,'-I','-B',str(root/L)],input=raw,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},capture_output=True,timeout=300)
            check(z.returncode==0 and not z.stderr and len(z.stdout)<=262144 and sha(z.stdout)==v['stdout_sha256'])
            r=parse(z.stdout);check(canon(r)+b'\n'==z.stdout and r['schema']=='pocket.lattice.l16.window_quality_contract.v1' and r['request_sha256']==sha(raw) and r['window_receipt_sha256']==v['request']['window_receipt_sha256'])
            check(all(r[x] is False for x in ('rejected_upper_bound_sharpness_verified','source_authenticity_verified','source_completeness_verified','missing_bytes_recovered','raw_payload_disclosed')));out.append(r)
    return out
def geometry(q,a,b):
    # Reconstruct exact own-scope clips only AFTER actual L proof validation.
    windows=[];clips=[];header=None;lines={}
    for w in q['window_request']['windows']:
        h=w['seam_request'];lo,hi=h['target']['start_offset'],h['target']['end_offset_exclusive']
        check(a<=lo<hi<=b and (not windows or windows[-1][1]<=lo));windows.append((lo,hi));cursor=lo
        for p in h['partitions']:
            r=p['range'];l,t=r['start_offset'],r['end_offset_exclusive'];check(cursor==l<t<=hi);cursor=t
            d=p['disclosure']
            if d is None:continue
            f=d['cover_request']['physical_request'];proof=f['proof'];head=(proof['source_sha256'],proof['total_bytes'],canon(proof['counts']))
            if header is None:header=head
            else:check(head==header)
            check(proof['root_sha256']==q['window_request']['expected_root'] and b<=proof['total_bytes'])
            raw=f['selected_raw_lines'];meta=proof['selected_lines'];check(len(raw)==len(meta))
            for m,wire in zip(meta,raw):
                s,u=m['offset'],m['offset']+m['length'];check(0<=s<u<=MAX_SOURCE and m['status'] in ('accepted','rejected') and m['line']==wire['line'])
                rb=base64.b64decode(wire['base64'],validate=True);check(len(rb)==m['length'] and sha(rb)==m['sha256'])
                ordinal=m['line'];row=(s,u,canon(m),rb)
                if ordinal in lines:check(lines[ordinal]==row)
                else:lines[ordinal]=row
                x,y=max(l,s),min(t,u)
                if x<y:clips.append((x,y,m['status']+'_verified',rb[x-s:y-s]))
        check(cursor==hi)
    clips.sort(key=lambda x:x[:2]);check(header is not None and len(clips)<=1024 and all(i==0 or clips[i-1][1]<=z[0] for i,z in enumerate(clips)))
    return (windows,clips),header,lines
def combined_geometry(lines,header):
    # All actually disclosed metadata, even outside an own clip, may constrain
    # structural consistency, but never credits a byte to any view.
    _,total,raw_counts=header;counts=parse(raw_counts);ordered=sorted(lines)
    check(len(ordered)<=counts['lines']);accepted=rejected=0
    for k in ordered:
        a,b,raw_meta,raw=lines[k];m=parse(raw_meta)
        check(type(k)is int and 1<=k<=counts['lines'] and m['line']==k and 0<=a<b<=total and len(raw)==b-a and m['offset']==a and m['length']==b-a)
        check(m['status'] in ('accepted','rejected'));accepted+=m['status']=='accepted';rejected+=m['status']=='rejected'
        check(a>=k-1 and total-b>=counts['lines']-k and (k!=1 or a==0) and (k!=counts['lines'] or b==total))
    check(accepted<=counts['accepted'] and rejected<=counts['rejected'])
    for u,v in zip(ordered,ordered[1:]):
        a,b,_,_=lines[u];c,d,_,_=lines[v]
        check(c>=b and c-b>=v-u-1 and (v!=u+1 or c==b))
def patterns(geometries,a,b):
    cuts={a,b}
    for windows,clips in geometries:
        for z in (*windows,*clips):
            for x in z[:2]:
                if a<x<b:cuts.add(x)
    cuts=sorted(cuts);check(len(cuts)<=8240);n=len(geometries);wi=[0]*n;ci=[0]*n;result=Counter()
    for a,b in zip(cuts,cuts[1:]):
        statuses=[];known=None;known_status=None
        for j,(windows,clips) in enumerate(geometries):
            while wi[j]<len(windows) and windows[wi[j]][1]<=a:wi[j]+=1
            while ci[j]<len(clips) and clips[ci[j]][1]<=a:ci[j]+=1
            if ci[j]<len(clips) and clips[ci[j]][0]<=a:
                l,h,s,rb=clips[ci[j]];check(l<=a<b<=h and len(rb)==h-l and s in STATES[:2]);z=rb[a-l:b-l]
                if known is None:known=z;known_status=s
                else:check(known_status==s and known==z)
            else:s=STATES[2] if wi[j]<len(windows) and windows[wi[j]][0]<=a else STATES[3]
            statuses.append(s)
        result[tuple(statuses)]+=b-a
    check(len(result)<=4**n and sum(result.values())==cuts[-1]-cuts[0]);return result
def margin(p,j):
    a,r,w,g=(sum(v for st,v in p.items() if st[j]==s) for s in STATES)
    return dict(covered_bytes=a+r,accepted_verified_bytes=a,rejected_verified_bytes=r,within_window_unverified_bytes=w,undeclared_gap_bytes=g,rejected_lower_bytes=r,rejected_upper_bytes=r+w+g)
def status(c,b):
    return dict(withheld_contract_status='violated' if c['within_window_unverified_bytes']>b['max_withheld_bytes'] else 'satisfied',gap_contract_status='violated' if c['undeclared_gap_bytes']>b['max_undeclared_gap_bytes'] else 'satisfied',rejected_contract_status='violated' if c['rejected_lower_bytes']>b['max_rejected_bytes'] else 'satisfied_conservative_upper' if c['rejected_upper_bytes']<=b['max_rejected_bytes'] else 'withheld_unknown')
def qualify(st):
    return 'violated_on_supplied_evidence' if 'violated' in st else 'withheld_unknown' if 'withheld_unknown' in st else 'satisfied_on_supplied_evidence'
def summarize(p,actual_rows,n,k):
    total=sum(p.values());views=[]
    for j,row in enumerate(actual_rows):
        count=margin(p,j);check(all(row[x]==v for x,v in count.items()) and sum(count[x] for x in ('accepted_verified_bytes','rejected_verified_bytes','within_window_unverified_bytes','undeclared_gap_bytes'))==total)
        views.append(dict(view_ordinal=j,**count))
    known=lambda st:sum(x in STATES[:2] for x in st)
    union=sum(v for st,v in p.items() if known(st)>0);never=total-union
    accepted=sum(v for st,v in p.items() if STATES[0] in st);rejected=sum(v for st,v in p.items() if STATES[1] in st);check(accepted+rejected==union)
    qualified=sum(v for st,v in p.items() if known(st)>=k)
    qa=sum(v for st,v in p.items() if known(st)>=k and STATES[0] in st);qr=sum(v for st,v in p.items() if known(st)>=k and STATES[1] in st);check(qa+qr==qualified)
    frag=sum(v for st,v in p.items() if known(st)==k);robust=sum(v for st,v in p.items() if known(st)>k);check(frag+robust==qualified)
    gaps=sum(v for st,v in p.items() if all(x==STATES[3] for x in st));no_known_within=sum(v for st,v in p.items() if known(st)==0 and STATES[2] in st);check(gaps+no_known_within==never)
    pairs=[dict(left_view=i,right_view=j,verified_intersection_bytes=sum(v for st,v in p.items() if st[i] in STATES[:2] and st[j] in STATES[:2])) for i,j in combinations(range(n),2)]
    omission=[]
    for j in range(n):
        u=sum(v for st,v in p.items() if known(st)-(st[j] in STATES[:2])>0);s=sum(v for st,v in p.items() if known(st)-(st[j] in STATES[:2])>=k)
        check(0<=u<=union and robust<=s<=qualified)
        omission.append(dict(omitted_view=j,verified_union_bytes=u,verified_at_least_k_bytes=s,verified_union_lost_bytes=union-u,at_least_k_lost_bytes=qualified-s))
    return dict(bytes=total,views=views,patterns=[dict(states=list(st),bytes=v) for st,v in sorted(p.items())],pair_intersections=pairs,verified_union_bytes=union,never_verified_bytes=never,never_verified_all_gap_bytes=gaps,never_verified_within_window_bytes=no_known_within,verified_accepted_union_bytes=accepted,verified_rejected_union_bytes=rejected,verified_at_least_k_bytes=qualified,verified_accepted_at_least_k_bytes=qa,verified_rejected_at_least_k_bytes=qr,known_below_k_bytes=union-qualified,fragile_at_k_bytes=frag,robust_after_any_one_omitted_bytes=robust,rejected_lower_bytes=rejected,rejected_upper_bytes=rejected+never,leave_one_out=omission)
def audit(q):
    a,b,bands=validate(q);reports=actual(q);geom=[];header=None;all_lines={}
    for v in q['views']:
        z,h,lines=geometry(v['request'],a,b)
        if header is None:header=h
        else:check(h==header)
        for ordinal,row in lines.items():
            if ordinal in all_lines:check(all_lines[ordinal]==row)
            else:all_lines[ordinal]=row
        geom.append(z)
    combined_geometry(all_lines,header)
    n=len(geom);k=q['minimum_view_count'];out=[];total=Counter();st=[[] for _ in range(n)]
    check(all(len(x['bands'])==len(bands) for x in reports))
    for i,band in enumerate(bands):
        p=patterns(geom,band['start_offset'],band['end_offset_exclusive']);rows=[x['bands'][i] for x in reports]
        result=summarize(p,rows,n,k)
        for j,r in enumerate(rows):
            check(r['band_ordinal']==i and all(r[x]==v for x,v in band.items()))
            policy=status(margin(p,j),band);check(all(r[x]==v for x,v in policy.items()));st[j].extend(policy.values())
        out.append(dict(band_ordinal=i,**result));total.update(p)
    check(total==patterns(geom,a,b) and sum(total.values())==b-a)
    check(all(qualify(x)==r['qualification'] for x,r in zip(st,reports)))
    return dict(schema='pocket.lattice.l16.multi_view_disclosure_support.v1',request_sha256=sha(canon(q)),view_stdout_sha256=[v['stdout_sha256'] for v in q['views']],view_qualifications=[r['qualification'] for r in reports],minimum_view_count=k,view_count=n,band_count=len(bands),bands=out,global_summary=summarize(total,[r['totals'] for r in reports],n,k),same_declared_root_and_header_verified=True,exact_overlapping_own_clips_verified=True,scope='Counts of supplied distinct declared views over identical pinned proof geometry; not independent sources, source authenticity, observed recovery or policy recommendation. Rejection upper bound conservative, not sharp.',source_authenticity_verified=False,source_completeness_verified=False,source_independence_verified=False,missing_bytes_recovered=False,hidden_classification_inferred=False,raw_payload_disclosed=False)
def main():
    try:
        check(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_IN+1);check(len(raw)<=MAX_IN);q=parse(raw);check(len(canon(q))<=MAX_IN)
        out=canon(audit(q))+b'\n';check(len(out)<=MAX_OUT);sys.stdout.buffer.write(out);return 0
    except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError,RecursionError,OSError,subprocess.SubprocessError):print('{"error":"INVALID_DISCLOSURE_SUPPORT"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
