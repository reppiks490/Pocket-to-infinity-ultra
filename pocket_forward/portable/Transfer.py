"""Split, check or reassemble exact ZIP bytes for small-file handoff; no unzip or network."""
import argparse,hashlib,json,os,re,stat,sys,tempfile
from pathlib import Path
from contextlib import contextmanager
MIB=1024*1024
MAX_PART=4*MIB
MAX_PARTS=256
MAX_TOTAL=256*MIB
MANIFEST='PARTS.json'
FORMAT='pocket-zip-parts-v1'
class Refused(ValueError):pass
def req(v,msg):
 if not v:raise Refused(msg)
def ishash(v):return isinstance(v,str) and re.fullmatch('[0-9a-f]{64}',v) is not None
def unique(pairs):
 d={}
 for k,v in pairs:
  req(k not in d,'Duplicate manifest key');d[k]=v
 return d
def regular(s):
 return stat.S_ISREG(s.st_mode) and not (getattr(s,'st_file_attributes',0)&getattr(stat,'FILE_ATTRIBUTE_REPARSE_POINT',0x400))
@contextmanager
def opened(path,cap):
 p=Path(path);before=p.lstat();req(regular(before) and 0<before.st_size<=cap,'File type or size outside handoff bounds')
 flags=os.O_RDONLY|getattr(os,'O_BINARY',0)|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0)
 fd=os.open(p,flags)
 try:
  first=os.fstat(fd);req(regular(first) and os.path.samestat(before,first) and 0<first.st_size<=cap,'File changed or unavailable')
  with os.fdopen(fd,'rb',closefd=False) as f:yield f,first.st_size
  last=os.fstat(fd);req(first.st_size==last.st_size and first.st_mtime_ns==last.st_mtime_ns and first.st_ctime_ns==last.st_ctime_ns,'File changed during read')
 finally:os.close(fd)
def filename(index):return f'part-{index:06d}.bin'
def encode(d):return (json.dumps(d,sort_keys=True,indent=2,ensure_ascii=False,allow_nan=False)+'\n').encode('utf-8')
def read_small(path,cap):
 with opened(path,cap) as (f,n):
  b=f.read(cap+1);req(len(b)==n,'File size changed')
  return b
def split_zip(source,output_dir,part_mib=4,expected=None):
 source=Path(source);out=Path(output_dir);req(source.suffix.lower()=='.zip','Select a ZIP file');req(type(part_mib) is int and 1<=part_mib<=4,'Part size must be 1 to 4 MiB')
 if expected is not None:req(ishash(expected),'Invalid independent archive SHA256')
 part_size=part_mib*MIB;parts=[];whole=hashlib.sha256();total=0
 with opened(source,MAX_TOTAL) as (f,size):
  req((size+part_size-1)//part_size<=MAX_PARTS,'Part count cap')
  out.mkdir(parents=False,exist_ok=False)
  while block:=f.read(part_size):
   total+=len(block);req(total<=size,'Source size changed');whole.update(block);index=len(parts)+1;name=filename(index)
   with (out/name).open('xb') as w:w.write(block);w.flush();os.fsync(w.fileno())
   parts.append({'index':index,'name':name,'bytes':len(block),'sha256':hashlib.sha256(block).hexdigest()})
  req(total==size and bool(parts),'Source size changed')
 h=whole.hexdigest()
 if expected is not None:req(h==expected,'Source archive SHA256 mismatch; incomplete folder has no manifest')
 manifest={'format':FORMAT,'archive_bytes':total,'archive_sha256':h,'part_bytes':part_size,'parts':parts}
 raw=encode(manifest)
 with (out/MANIFEST).open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
 return {'status':'SPLIT','parts':len(parts),'archive_bytes':total,'archive_sha256':h,'manifest_sha256':hashlib.sha256(raw).hexdigest(),'max_part_bytes':max(p['bytes'] for p in parts),'output_directory':str(out)}
def verify_manifest(directory,expected,expected_manifest=None,*,strict_contents=True):
 req(ishash(expected),'Independent original archive SHA256 required')
 d=Path(directory);s=d.lstat();req(stat.S_ISDIR(s.st_mode) and not d.is_symlink() and not (getattr(s,'st_file_attributes',0)&getattr(stat,'FILE_ATTRIBUTE_REPARSE_POINT',0x400)),'Select a regular parts folder')
 raw=read_small(d/MANIFEST,256*1024);mh=hashlib.sha256(raw).hexdigest()
 if expected_manifest is not None:req(ishash(expected_manifest) and mh==expected_manifest,'Manifest SHA256 mismatch')
 try:m=json.loads(raw.decode('utf-8'),object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(Refused('Nonfinite manifest')))
 except (UnicodeError,TypeError,ValueError) as e:raise Refused('Invalid manifest') from e
 req(isinstance(m,dict) and set(m)=={'format','archive_bytes','archive_sha256','part_bytes','parts'} and m['format']==FORMAT,'Unknown manifest structure')
 req(m['archive_sha256']==expected,'Archive SHA256 in manifest does not match independent pin')
 total=m['archive_bytes'];size=m['part_bytes'];parts=m['parts'];req(type(total) is int and 1<=total<=MAX_TOTAL and type(size) is int and size in (MIB,2*MIB,3*MIB,4*MIB),'Invalid handoff size')
 req(isinstance(parts,list) and 1<=len(parts)<=MAX_PARTS and len(parts)==(total+size-1)//size,'Missing or invalid part count')
 for i,p in enumerate(parts,1):
  n=min(size,total-(i-1)*size)
  req(isinstance(p,dict) and set(p)=={'index','name','bytes','sha256'} and type(p['index']) is int and p['index']==i and p['name']==filename(i) and type(p['bytes']) is int and p['bytes']==n and ishash(p['sha256']),'Part order, identity, size or hash invalid')
 if strict_contents:req(directory_names(d)=={MANIFEST,*(p['name'] for p in parts)},'Missing or unexpected part files')
 return m,mh
def directory_names(directory):
 names=set()
 for entry in Path(directory).iterdir():
  names.add(entry.name)
  req(len(names)<=MAX_PARTS+1,'Too many files in parts folder')
 return names
def check_parts(directory,expected,expected_manifest=None):
 """Read-only intake receipt. No archive output, no extraction, no network."""
 d=Path(directory);m,mh=verify_manifest(d,expected,expected_manifest,strict_contents=False)
 names=directory_names(d);wanted={p['name'] for p in m['parts']};extra=sorted(names-wanted-{MANIFEST})
 missing=[];invalid=[];valid=[];verified_bytes=0;whole=hashlib.sha256()
 for p in m['parts']:
  name=p['name']
  if name not in names:
   missing.append(name);continue
  try:b=read_small(d/name,MAX_PART)
  except (OSError,Refused):invalid.append(name);continue
  if len(b)!=p['bytes'] or hashlib.sha256(b).hexdigest()!=p['sha256']:
   invalid.append(name);continue
  valid.append(name);verified_bytes+=len(b);whole.update(b)
 complete=not (missing or invalid or extra)
 actual=whole.hexdigest() if complete else None
 complete=complete and verified_bytes==m['archive_bytes'] and actual==expected
 return {'status':'COMPLETE' if complete else 'INCOMPLETE','expected_parts':len(m['parts']),'valid_parts':valid,'missing_parts':missing,'invalid_parts':invalid,'unexpected_files':extra,'verified_bytes':verified_bytes,'expected_bytes':m['archive_bytes'],'expected_archive_sha256':expected,'verified_archive_sha256':actual if complete else None,'manifest_sha256':mh,'whole_hash_mismatch':actual is not None and actual!=expected}
def join_zip(directory,output,expected,expected_manifest=None):
 d=Path(directory);dest=Path(output);req(dest.suffix.lower()=='.zip','Choose a new ZIP output filename')
 req(not os.path.lexists(dest),'Output already exists; choose a new name')
 m,mh=verify_manifest(d,expected,expected_manifest);total=0;whole=hashlib.sha256()
 # Verify in a temporary neighbor, then publish by no-clobber hardlink.
 temp=None
 try:
  with tempfile.NamedTemporaryFile(prefix='.pocket-join-',suffix='.tmp',dir=dest.parent,delete=False) as f:
   temp=Path(f.name)
   for p in m['parts']:
    b=read_small(d/p['name'],MAX_PART)
    req(len(b)==p['bytes'] and hashlib.sha256(b).hexdigest()==p['sha256'],'Part size or SHA256 mismatch: '+p['name'])
    f.write(b);whole.update(b);total+=len(b)
   f.flush();os.fsync(f.fileno())
  h=whole.hexdigest();req(total==m['archive_bytes'] and h==expected,'Reassembled archive SHA256 mismatch')
  try:os.link(temp,dest)
  except OSError as e:raise Refused('Cannot safely create new output on this filesystem; choose a new destination supporting hard links') from e
  return {'status':'REASSEMBLED','parts':len(m['parts']),'archive_bytes':total,'archive_sha256':h,'manifest_sha256':mh,'output':str(dest)}
 finally:
  if temp is not None:temp.unlink(missing_ok=True)
def main(argv=None):
 p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='op',required=True)
 s=sub.add_parser('split');s.add_argument('source');s.add_argument('parts_directory');s.add_argument('--part-mib',type=int,choices=[1,2,3,4],default=4);s.add_argument('--expected-sha256')
 j=sub.add_parser('join');j.add_argument('parts_directory');j.add_argument('output');j.add_argument('--expected-sha256',required=True);j.add_argument('--expected-manifest-sha256')
 c=sub.add_parser('check',help='Verify arrival and report exactly which parts need replacing without writing a ZIP');c.add_argument('parts_directory');c.add_argument('--expected-sha256',required=True);c.add_argument('--expected-manifest-sha256')
 a=p.parse_args(argv)
 try:
  if a.op=='split':result=split_zip(a.source,a.parts_directory,a.part_mib,a.expected_sha256)
  elif a.op=='check':result=check_parts(a.parts_directory,a.expected_sha256,a.expected_manifest_sha256)
  else:result=join_zip(a.parts_directory,a.output,a.expected_sha256,a.expected_manifest_sha256)
  print(json.dumps(result,indent=2));return 1 if result['status']=='INCOMPLETE' else 0
 except (Refused,OSError,ValueError,TypeError) as e:
  print(json.dumps({'status':'REFUSED','detail':str(e) if isinstance(e,Refused) else 'Local handoff file unavailable or destination already exists; no overwrite'}));return 1
if __name__=='__main__':sys.exit(main())
