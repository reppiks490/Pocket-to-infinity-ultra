"""Fixed offline L14 chunk-to-L07 global-key qualification; no joins or repair."""
import collections,hashlib,json,math,re,subprocess,sys,tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
PINS=(
    ('portable_lattice/l07/foreign_key_audit.py',5004,'38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17'),
    ('portable_lattice/l14/chunks/chunk_transport.py',6303,'850a4eaaf25da4d72f170e8d3b27f2bedb417d9815836a2e4879f577338488fe'),
    ('portable_lattice/l14/inert_table.py',6389,'fcd500019cc63038ee7e2fde271a13311c788003423bee36e03b8b823dc91c2a'),
)
MAX_INPUT=1024*1024
MAX_OUTPUT=1024*1024
MAX_ROWS=256
MAX_CHUNKS=16
PARENT=('unique','duplicate','absent','null')
CHILD=('valid','ambiguous','orphan','absent','null')
DIGEST=re.compile(r'[0-9a-f]{64}\Z')
class DependencyMismatch(ValueError):pass

def require(condition):
    if not condition:raise ValueError('INVALID_GLOBAL_KEY_ADMISSION')
def exact(v,keys):require(type(v) is dict and set(v)==set(keys))
def integer(v,lo,hi):require(type(v) is int and lo<=v<=hi);return v
def digest(v):return type(v) is str and DIGEST.fullmatch(v) is not None
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
    out={}
    for k,v in pairs:
        require(k not in out);out[k]=v
    return out
def finite(token):
    v=float(token);require(math.isfinite(v));return v
def invalid_number(_):raise ValueError('INVALID_NUMBER')
def parse(raw):
    return json.loads(raw.decode('utf-8','strict'),object_pairs_hook=unique,parse_float=finite,parse_constant=invalid_number)

def preflight():
    result=[]
    for rel,size,wanted in PINS:
        path=ROOT/rel
        if path.is_symlink():raise DependencyMismatch()
        try:
            with path.open('rb') as stream:raw=stream.read(size+1)
        except OSError:raise DependencyMismatch() from None
        if len(raw)!=size or sha(raw)!=wanted:raise DependencyMismatch()
        result.append((rel,raw))
    return result

def cli(stage,request,root):
    if stage=='assembly':
        args=[sys.executable,'-B','-s','-m','portable_lattice.l14.chunks.chunk_transport']
    else:
        require(stage=='fk')
        args=[sys.executable,'-I','-B',str(root/PINS[0][0])]
    wire=canon(request);require(len(wire)<=MAX_INPUT)
    p=subprocess.run(args,cwd=root,input=wire,capture_output=True,
                     env={'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8','TZ':'UTC','PYTHONHASHSEED':'0'},timeout=30)
    require(p.returncode==0 and not p.stderr and 0<len(p.stdout)<=MAX_OUTPUT)
    result=parse(p.stdout)
    require(p.stdout==canon(result)+b'\n')
    return result,sha(p.stdout)

def token(v):
    # Independent exact scalar identity for supplied projected column cells.
    if v is None:return None
    t=type(v)
    if t is float:require(math.isfinite(v));return ('real',v.hex())
    if t is bool:return ('bool',v)
    if t is int:require(abs(v)<1<<53);return ('integer',v)
    require(t is str and len(v)<=4096 and not any(0xD800<=ord(c)<=0xDFFF for c in v))
    return ('text',v)

def expected_fk(rows,pcol,ccol):
    parents=[token(r[pcol]) for r in rows]
    children=[token(r[ccol]) for r in rows]
    locations={}
    for i,k in enumerate(parents):
        if k is not None:locations.setdefault(k,[]).append(i)
    duplicates={k:n for n,k in enumerate(k for k,x in locations.items() if len(x)>1)}
    groups=[dict(group_id=n,parent_indices=locations[k]) for k,n in duplicates.items()]
    pout=[];cout=[]
    for i,k in enumerate(parents):
        if k is None:pout.append(dict(index=i,status='null',absent_positions=[],null_positions=[0]))
        elif k in duplicates:pout.append(dict(index=i,status='duplicate',group_id=duplicates[k]))
        else:pout.append(dict(index=i,status='unique'))
    for i,k in enumerate(children):
        if k is None:cout.append(dict(index=i,status='null',absent_positions=[],null_positions=[0]))
        elif k not in locations:cout.append(dict(index=i,status='orphan'))
        elif k in duplicates:cout.append(dict(index=i,status='ambiguous',group_id=duplicates[k]))
        else:cout.append(dict(index=i,status='valid',parent_index=locations[k][0]))
    def count(result,labels):
        out={'input':len(result),**dict.fromkeys(labels,0)}
        for r in result:out[r['status']]+=1
        return out
    return dict(parent_keys=['id'],child_keys=['ref'],parents=pout,children=cout,
                duplicate_parent_groups=groups,counts=dict(parents=count(pout,PARENT),children=count(cout,CHILD)))

def fk(rows,p,c,root):
    request=dict(parents=[{'id':r[p]} for r in rows],children=[{'ref':r[c]} for r in rows],
                 parent_keys=['id'],child_keys=['ref'])
    result,pin=cli('fk',request,root)
    require(result==expected_fk(rows,p,c))
    return result,pin

def transitions(local,global_,labels):
    require(len(local)==len(global_))
    out={a:dict.fromkeys(labels,0) for a in labels}
    for a,b in zip(local,global_):out[a['status']][b['status']]+=1
    require(sum(sum(r.values()) for r in out.values())==len(local))
    return out

def audit(request):
    exact(request,('bundle','expected_table_sha256','parent_column','child_column','local_stdout_sha256'))
    require(len(canon(request))<=MAX_INPUT)
    bundle=request['bundle']
    exact(bundle,('manifest','chunks'))
    m=bundle['manifest'];require(type(m) is dict)
    total=integer(m.get('total_rows'),0,MAX_ROWS)
    count=integer(m.get('chunk_count'),1,MAX_CHUNKS)
    width=integer(m.get('columns'),2,64)
    p=integer(request['parent_column'],0,width-1);c=integer(request['child_column'],0,width-1);require(p!=c)
    wanted=request['expected_table_sha256'];require(digest(wanted) and wanted==m.get('table_sha256'))
    local_pins=request['local_stdout_sha256']
    require(type(local_pins) is list and len(local_pins)==count and all(digest(x) for x in local_pins))
    chunks=bundle['chunks'];require(type(chunks) is list and len(chunks)==count)
    checked=preflight()
    with tempfile.TemporaryDirectory(prefix='l14-global-key-') as tmp:
        root=Path(tmp)
        for rel,raw in checked:
            f=root/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(raw)
        assembled,_=cli('assembly',dict(operation='assemble',bundle=bundle),root)
        require(assembled['manifest_verified'] is True and assembled['table_sha256']==wanted)
        table=assembled['table'];exact(table,('headers','rows'));rows=table['rows']
        require(len(rows)==total and len(table['headers'])==width and sha(canon(table))==wanted)
        offset=0;locparents=[];locchildren=[];partition_of=[];qualified=0
        for i,ch in enumerate(chunks):
            require(ch['index']==i and ch['offset']==offset)
            n=integer(ch['count'],0,total)
            local,pin=fk(rows[offset:offset+n],p,c,root)
            require(pin==local_pins[i]);offset+=n
            qualified+=int(n>0 and local['counts']['parents']['unique']==n and local['counts']['children']['valid']==n)
            locparents.extend(local['parents']);locchildren.extend(local['children']);partition_of.extend([i]*n)
        require(offset==total)
        global_,_=fk(rows,p,c,root)
    gc=global_['counts']
    pc=transitions(locparents,global_['parents'],PARENT);cc=transitions(locchildren,global_['children'],CHILD)
    local_counts={'parents':{'input':total,**{k:sum(pc[k].values()) for k in PARENT}},
                  'children':{'input':total,**{k:sum(cc[k].values()) for k in CHILD}}}
    require(all(sum(pc[k][j] for k in PARENT)==gc['parents'][j] for j in PARENT))
    require(all(sum(cc[k][j] for k in CHILD)==gc['children'][j] for j in CHILD))
    cross=sum(len({partition_of[i] for i in group['parent_indices']})>1 for group in global_['duplicate_parent_groups'])
    local_ok=total>0 and qualified==count
    global_ok=total>0 and gc['parents']['unique']==total and gc['children']['valid']==total
    out=dict(schema='pocket.lattice.l14.global_key_admission.v1',
             scope='Supplied typed rectangular rows and explicit two-column relation only. No source authenticity, identity, authorization, join or repair.',
             request_sha256=sha(canon(request)),table_sha256=wanted,rows=total,partitions=count,
             locally_qualified_partitions=qualified,local_qualified=local_ok,global_qualified=global_ok,
             status='empty' if total==0 else 'global_qualified' if global_ok else 'global_failed',
             local_counts=local_counts,global_counts=gc,parent_transitions=pc,child_transitions=cc,
             cross_partition_duplicate_groups=cross,raw_values_disclosed=False,
             mutation_performed=False,identity_verified=False,source_authenticity_verified=False)
    require(len(canon(out))+1<=MAX_OUTPUT)
    return out

def main():
    try:
        require(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
        result=audit(parse(raw));sys.stdout.buffer.write(canon(result)+b'\n');return 0
    except DependencyMismatch:
        print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,AttributeError,IndexError,UnicodeError,RecursionError,OverflowError,OSError,subprocess.TimeoutExpired):
        print('{"error":"INVALID_GLOBAL_KEY_ADMISSION"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
