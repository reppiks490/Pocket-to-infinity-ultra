"""Fixed supplied-evidence composition; no inferred time, duration or source truth."""
import collections,datetime as dt,hashlib,html,json,os,pathlib,stat,subprocess,sys,tempfile,unicodedata
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[3]
MAX_INPUT=524288
MAX_OUTPUT=4*1024*1024
PINS={"portable_lattice/l03/grid_coverage.py":[5739,"eaabd97615949c59808ada2d2c5e8a46a05a9d7432e96376df65b6c9d4696868"],"portable_lattice/l03/uncertain-grid/uncertain_grid.py":[5617,"a7e58dac28f4e411748331f876db8c039bb73307838145ab890f5ae6e68f3f22"],"portable_lattice/l09/interval_ledger.py":[6380,"8df39a633a64d242854058cd0f004b2c0f708e3bd6f6c40b4a55ea3da1b98309"],"portable_lattice/l09/capacity-envelope/envelope.py":[9560,"787855d000eb5aae2b61aef1f2a330a9ea8aa6397724c2bb4cf3898d1d9eeb89"],"portable_lattice/l19/exception-dossier/dossier.py":[15187,"ba537136e99b0beee5035774de6e7c5597d1b9bf15e56ad9ba0869674923d688"],"portable_lattice/l18/frontier/frontier.py":[5828,"12459756e223d8971ee047c888820ee762b8168b49bf43a1d6e213b51668d6c0"],"portable_lattice/l18/intervals/bounds_audit.py":[6536,"2d2b5c13d83fc82d2ff1873639a2c9ed9ee9f6c1decb132b9fb154911e3e1cf8"],"portable_lattice/l18/reconcile.py":[5846,"d8cf3106af25f4ac0679811b8f1dc6e27e1823c78f5030e81cb1f6d5439886c8"]}
class Refused(ValueError):pass
def require(ok):
    if not ok:raise Refused('invalid_slice_d')
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(v):return sha(canon(v))
def keys(v,names):require(type(v) is dict and set(v)==set(names))
def hex64(v):return type(v) is str and len(v)==64 and all(c in '0123456789abcdef' for c in v)
def label(v):
    require(type(v) is str and bool(v.strip()) and len(v.encode('utf-8','strict'))<=128)
    require(not any(unicodedata.category(c) in {'Cc','Cf','Cs','Zl','Zp'} for c in v))
def stamp(s):
    require(type(s) is str and len(s)==20 and s.endswith('Z'))
    v=dt.datetime.fromisoformat(s[:-1]+'+00:00')
    require(v.isoformat().replace('+00:00','Z')==s)
    return v
def seconds(a,b):
    q=b-a;return q.days*86400+q.seconds
def fmt(t):return t.isoformat().replace('+00:00','Z')
def preflight():
    frozen={}
    # Literal names and SHA/length only. No input-selected source path or imports.
    for n,(size,h) in PINS.items():
        p=ROOT/n
        require(not p.is_symlink() and p.is_file() and p.stat().st_size==size)
        require(all(not x.is_symlink() for x in p.parents if x!=ROOT.parent))
        with p.open('rb') as f:b=f.read(size+1)
        require(len(b)==size and sha(b)==h)
        frozen[n]=b
    return frozen
def call(root,args,request):
    # Every argument vector originates at a fixed call-site below; no shell,
    # input-selected route, provider, or command expression.
    env={'PATH':os.defpath,'PYTHONPATH':str(root),'PYTHONDONTWRITEBYTECODE':'1'}
    p=subprocess.run([sys.executable,*args],input=canon(request),cwd=root,env=env,
                     capture_output=True,timeout=30)
    require(p.returncode==0 and not p.stderr and len(p.stdout)<=MAX_OUTPUT)
    return json.loads(p.stdout)
def maximum(edges,n,excluded=None):
    # Independent breadth-first augmenting-path witness, not producer DFS.
    left={};right={}
    for i0 in range(len(edges)):
        queue=collections.deque([i0]);seen={i0};prev={};free=None
        while queue and free is None:
            i=queue.popleft()
            for j in edges[i]:
                if j==excluded or j in prev or left.get(i)==j:continue
                prev[j]=i
                if j not in right:free=j;break
                i2=right[j]
                if i2 not in seen:seen.add(i2);queue.append(i2)
        if free is not None:
            j=free
            while True:
                i=prev[j];old=left.get(i);right[j]=i;left[i]=j
                if old is None:break
                j=old
    return len(left)
def verify_uncertain(q,u):
    begin,end=stamp(q['start']),stamp(q['end']);step=q['step_seconds']
    n=(seconds(begin,end)+step-1)//step
    require(0<=n<=64 and n==u['expected_buckets'] and u['input_sha256']==digest(q))
    points=[begin+dt.timedelta(seconds=i*step) for i in range(n)]
    ids=[r['id'] for r in q['observations']]
    edges=[[j for j,t in enumerate(points) if stamp(r['earliest'])<=t<stamp(r['end_exclusive'])] for r in q['observations']]
    require(u['observations']==[dict(r,feasible_bucket_indices=e) for r,e in zip(q['observations'],edges)])
    k=maximum(edges,n)
    require(k==u['maximum_distinct_coverage'] and len(ids)==u['total_observations'] and u['unmatched_at_maximum_coverage']==len(ids)-k)
    require(u['maximum_coverage_fraction']==({'numerator':k,'denominator':n} if n else None))
    ididx={v:i for i,v in enumerate(ids)}
    matched=[(ididx[x['observation_id']],x['bucket_index']) for x in u['maximum_matching_witness']]
    require(len(matched)==k and len({i for i,j in matched})==k and len({j for i,j in matched})==k and all(j in edges[i] for i,j in matched))
    cover=u['minimum_vertex_cover'];cl={ididx[i] for i in cover['observation_ids']};cr=set(cover['bucket_indices'])
    require(len(cl)==len(cover['observation_ids']) and len(cr)==len(cover['bucket_indices']) and cr<=set(range(n)))
    require(cover['size']==k==len(cl)+len(cr) and all(i in cl or j in cr for i,e in enumerate(edges) for j in e))
    hall=u['hall_bottleneck'];hl={ididx[i] for i in hall['observation_ids']};hn={j for i in hl for j in edges[i]}
    require(len(hl)==len(hall['observation_ids']) and sorted(hn)==hall['neighbor_bucket_indices'] and len(hl)-len(hn)==hall['deficiency']==len(ids)-k)
    connected={j for e in edges for j in e};buckets=[]
    for j,t in enumerate(points):
        w=maximum(edges,n,j);status='uncoverable' if j not in connected else 'forced' if w<k else 'optional'
        buckets.append({'index':j,'grid_timestamp':fmt(t),'maximum_without_bucket':w,'status':status})
    require(u['buckets']==buckets)
    require(u['classification_counts']=={s:sum(x['status']==s for x in buckets) for s in ('forced','optional','uncoverable')})
    require(u['actual_timestamps_inferred'] is False)
def bound(a,b):return {'min':str(a),'max':str(b)}
def verify_capacity(q,c,ledger):
    lo,hi=q['window'];intervals=q['intervals'];schedule=q['schedule'];points={lo,hi}
    for i in intervals:
        a,b=max(lo,i['start']),min(hi,i['end'])
        if a<b:points.update((a,b))
    for s in schedule:points.update((s['start'],s['end']))
    times=sorted(points);segments=[];dur=dict.fromkeys(('known','unknown','guaranteed_overload','possible_only_overload','possible_overload','no_overload_possible','idle','empty','zero_weight_only'),0)
    dur['window']=hi-lo
    known_demand=unknown_demand=caplo=caphi=deflo=defhi=unlo=unhi=peak=0
    union=gap=double=mult=0
    for a,b in zip(times,times[1:]):
        length=b-a;active=[x for x in intervals if x['start']<=a and b<=x['end']]
        n=len(active);load=sum(x['weight'] for x in active);zeros=sum(x['weight']==0 for x in active)
        peak=max(peak,load);dur['idle']+=length*(load==0);dur['empty']+=length*(n==0);dur['zero_weight_only']+=length*(n>0 and load==0)
        union+=length*(n>0);gap+=length*(n==0);double+=length*(n>1);mult+=length*n
        covering=[s for s in schedule if s['start']<=a and b<=s['end']]
        require(len(covering)<=1)
        cp=cu=de=unused=None
        if not covering:
            status='unknown';dur['unknown']+=length;unknown_demand+=load*length
        else:
            s=covering[0];x,y=s['min_capacity'],s['max_capacity'];cp={'min':x,'max':y}
            status='guaranteed_overload' if load>y else 'possible_only_overload' if load>x else 'no_overload_possible'
            dur['known']+=length;dur[status]+=length;dur['possible_overload']+=length*(load>x);known_demand+=load*length
            a1,b1=x*length,y*length;a2,b2=max(0,load-y)*length,max(0,load-x)*length;a3,b3=max(0,x-load)*length,max(0,y-load)*length
            caplo+=a1;caphi+=b1;deflo+=a2;defhi+=b2;unlo+=a3;unhi+=b3
            cu=bound(a1,b1);de=bound(a2,b2);unused=bound(a3,b3)
        segments.append({'start':a,'end':b,'load':load,'active_count':n,'zero_weight_count':zeros,'capacity':cp,'status':status,'demand_unit_time':str(load*length),'deficit_unit_time':de,'unused_unit_time':unused,'capacity_unit_time':cu})
    require(c['segments']==segments and c['durations']==dur and c['peak_load']==peak)
    raw=sum((x['end']-x['start'])*x['weight'] for x in intervals)
    inside=sum(max(0,min(hi,x['end'])-max(lo,x['start']))*x['weight'] for x in intervals)
    av=dur['known']>0
    expected={'capacity':bound(caplo,caphi) if av else None,'deficit':bound(deflo,defhi) if av else None,'unused':bound(unlo,unhi) if av else None,'demand_raw':str(raw),'demand_inside':str(inside),'demand_outside':str(raw-inside),'known_demand':str(known_demand),'unknown_demand':str(unknown_demand)}
    require(c['unit_time']==expected and c['known_capacity_bounds_available'] is av and all(v is True for v in c['conservation'].values()))
    require(c['request_canonical_sha256']==digest({'window':q['window'],'intervals':sorted(intervals,key=lambda r:r['id']),'schedule':sorted(schedule,key=lambda r:(r['start'],r['end'],r['min_capacity'],r['max_capacity']))}))
    require(c['root_interval_ledger_sha256']==digest(ledger))
    require(ledger['durations']=={'window':hi-lo,'gap':gap,'union':union,'double_covered':double,'multiplicity':mult,'excess_multiplicity':mult-union})
    require(c['actual_capacity_measured'] is False and c['resource_allocation_performed'] is False and c['source_completeness_verified'] is False)
def section(source,dimension,request,receipt):
    b={'source_id':source,'dimension':dimension,'request':request}
    return dict(b,source_binding_sha256=digest(b),receipt_sha256=None if receipt is None else digest(receipt))
def supplement(u,c,labels,mode):
    # Standalone static supplement. It does not alter/pair the original L19 outputs.
    ur=[('Expected grid points',u['expected_buckets']),('Maximum feasible distinct points (not observed)',u['maximum_distinct_coverage']),('Forced among maximum matchings',u['classification_counts']['forced']),('Optional among maximum matchings',u['classification_counts']['optional']),('Uncoverable points',u['classification_counts']['uncoverable']),('Matching deficiency',u['hall_bottleneck']['deficiency'])]
    cd=c['durations'];cr=[('Known schedule duration',cd['known']),('Unknown schedule duration',cd['unknown']),('Guaranteed overload duration',cd['guaranteed_overload']),('Possible-only overload duration',cd['possible_only_overload']),('Known zero versus unknown', 'Known zero retained; unknown not zero-filled'),('Deficit unit-time (minimum to maximum)',c['unit_time']['deficit'])]
    esc=lambda v:html.escape(str(v),quote=True)
    def textval(v):return 'Unavailable' if v is None else canon(v).decode('ascii') if type(v) is dict else str(v)
    heads=[('Uncertain UTC grid — point counts only',labels[0],ur),('Declared capacity — duration units and unit-time only',labels[1],cr)]
    html_out=['<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Separate uncertainty evidence</title><style>body{font:1rem/1.5 system-ui;color:#182133;background:#fff;margin:1rem}table{border-collapse:collapse}th,td{border:1px solid #657084;padding:.4rem;text-align:left}section{overflow:auto;margin:1rem 0}</style></head><body><main><h1>Separate uncertainty evidence</h1><p>Feasible point matching is not observed occupancy. Declared capacity is not a measurement. Neither section establishes source truth or a combined score.</p>']
    text=['Separate uncertainty evidence','Feasible point matching is not observed occupancy. Declared capacity is not a measurement. No combined score.']
    for title,name,rows in heads:
        html_out.append('<section><h2>'+esc(title)+'</h2><p>Source: '+esc(name)+'</p><table><caption>'+esc(title)+'</caption><thead><tr><th scope="col">Metric</th><th scope="col">Value</th></tr></thead><tbody>')
        text.extend([title,'Source: '+name,'Metric\tValue'])
        for k,v in rows:
            value=textval(v);html_out.append('<tr><th scope="row">'+esc(k)+'</th><td>'+esc(value)+'</td></tr>');text.append(k+'\t'+value)
        html_out.append('</tbody></table></section>')
    html_out.append('</main></body></html>');h=''.join(html_out);t='\n'.join(text)+'\n'
    return {'html':h,'text':t,'html_sha256':sha(h.encode()),'text_sha256':sha(t.encode()),'alignment_status':mode}
def audit(request):
    keys(request,('uncertain_grid','capacity','alignment'))
    uin,cin,a=(request[k] for k in ('uncertain_grid','capacity','alignment'))
    for item in (uin,cin):
        keys(item,('source_id','request','receipt_sha256'));label(item['source_id']);require(hex64(item['receipt_sha256']))
    labels=[uin['source_id'],cin['source_id'],'Measurement not supplied']
    require(len(set(labels))==3)
    uq,cq=uin['request'],cin['request']
    keys(uq,('start','end','step_seconds','observations'));keys(cq,('window','intervals','schedule'))
    require(type(uq['observations']) is list and len(uq['observations'])<=64)
    require(type(cq['intervals']) is list and type(cq['schedule']) is list and len(cq['intervals'])<=64 and len(cq['schedule'])<=64)
    require(type(a) is dict)
    mode=a.get('mode');require(mode in ('separate','declared_second_offsets'))
    if mode=='separate':keys(a,('mode',))
    else:keys(a,('mode','origin'))
    frozen=preflight()
    with tempfile.TemporaryDirectory(prefix='lattice-slice-d-') as td:
        r=pathlib.Path(td)
        for n,b in frozen.items():
            p=r/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        # Direct fixed local CLIs; dependency tree contains verified files only, no cache or third-party code.
        u=call(r,['-I','-B','-S','portable_lattice/l03/uncertain-grid/uncertain_grid.py'],uq)
        c=call(r,['-I','-B','-S','portable_lattice/l09/capacity-envelope/envelope.py'],cq)
        require(digest(u)==uin['receipt_sha256'] and digest(c)==cin['receipt_sha256'])
        verify_uncertain(uq,u)
        projected={'window':cq['window'],'intervals':[{k:x[k] for k in ('id','start','end')} for x in cq['intervals']]}
        ledger=call(r,['-I','-B','-S','portable_lattice/l09/interval_ledger.py'],projected)
        verify_capacity(cq,c,ledger)
        exact_request=exact=None
        if mode=='declared_second_offsets':
            require(a['origin']==uq['start'] and uq['step_seconds']==1 and cq['window']==[0,seconds(stamp(uq['start']),stamp(uq['end']))])
            require(all(seconds(stamp(o['earliest']),stamp(o['end_exclusive']))==1 for o in uq['observations']))
            # Caller explicitly declares these one-second tags and aligned offsets; no physical occurrence inferred.
            exact_request={'start':uq['start'],'end':uq['end'],'step_seconds':1,'observations':[o['earliest'] for o in uq['observations']]}
            exact=call(r,['-I','-B','-S','portable_lattice/l03/grid_coverage.py'],exact_request)
            within=[o for o in exact_request['observations'] if uq['start']<=o<uq['end']]
            require(exact['observed_buckets']==len(set(within))==u['maximum_distinct_coverage'])
            require(exact['expected_buckets']==u['expected_buckets'] and exact['duplicate_on_grid_observations']==len(within)-len(set(within)) and exact['out_of_window_observations']==len(uq['observations'])-len(within) and exact['off_grid_observations']==0)
            require(u['classification_counts']=={'forced':len(set(within)),'optional':0,'uncoverable':u['expected_buckets']-len(set(within))})
            status='explicit_degenerate_point_tags'
        else:status='separate_domains'
        dr={'grid':section(labels[0],'utc_grid_points',exact_request,exact),
            'interval':section(labels[1],'caller_integer_duration_units',projected,ledger),
            'frontier':section(labels[2],'closed_measurement_bounds',None,None)}
        dossier=call(r,['-B','-S','-m','portable_lattice.l19.exception-dossier.dossier'],dr)
        machine=dossier['machine'];require(machine['canonical_request_sha256']==digest(dr) and machine['combined_score_available'] is False)
        for part in dr:
            require(all(machine[part][k]==dr[part][k] for k in ('source_id','dimension','source_binding_sha256','receipt_sha256')))
        require(digest(machine)==dossier['machine_sha256'] and sha(dossier['html'].encode())==dossier['html_sha256'] and sha(dossier['text'].encode())==dossier['text_sha256'])
        require({p.relative_to(r).as_posix():sha(p.read_bytes()) for p in r.rglob('*') if p.is_file()}=={n:sha(b) for n,b in frozen.items()})
    result={'schema':'pocket.lattice.l20.slice_d.v1','executed_families':['L03','L09','L19'],'observed_measurement_family_invoked':False,'alignment_status':status,
            'physical_timestamp_inferred':False,'physical_duration_inferred':False,'source_truth_verified':False,'combined_score_available':False,
            'input_sha256':digest(request),'uncertain_grid_receipt':u,'uncertain_grid_receipt_sha256':digest(u),'capacity_receipt':c,'capacity_receipt_sha256':digest(c),
            'exact_point_grid_receipt':exact,'dossier_request':dr,'dossier':dossier,'dossier_sha256':digest(dossier),'supplement':supplement(u,c,labels,status),
            'scope':'Separate supplied uncertainty and declared capacity evidence; no physical time or duration inferred, completeness, source truth, allocation, joint score or external action.'}
    require(len(canon(result))+1<=MAX_OUTPUT)
    return result
def _pairs(pairs):
    d={}
    for k,v in pairs:require(k not in d);d[k]=v
    return d
def _integer(s):require(s!='-0' and len(s)<=11);return int(s)
def _reject(s):raise Refused('invalid_slice_d')
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
        request=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=_pairs,parse_int=_integer,parse_float=_reject,parse_constant=_reject)
        output=canon(audit(request))+b'\n'
    except (ValueError,TypeError,UnicodeError,RecursionError,OverflowError,KeyError,OSError,subprocess.SubprocessError):
        print('{"error":"invalid_slice_d"}',file=sys.stderr);return 2
    sys.stdout.buffer.write(output);return 0
if __name__=='__main__':raise SystemExit(main())
