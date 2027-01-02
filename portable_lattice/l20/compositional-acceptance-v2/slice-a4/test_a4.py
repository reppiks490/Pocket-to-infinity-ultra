import base64,copy,hashlib,json,pathlib,random,subprocess,sys,unittest,importlib.util,tempfile,shutil
P=pathlib.Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('slice_a4',P/'slice_a4.py');M=importlib.util.module_from_spec(s);s.loader.exec_module(M)
HEADERS=['physical_ordinal','line_sha256','named_mask','has_other_violations']
CONTRACT=dict(fields=[dict(name='a',types=['integer'],required=True,nullable=False),dict(name='b',types=['string'],required=True,nullable=False)],unknown_fields='reject')
RULES=[dict(name='a_required',field='a',reason='missing_required',observed_kind='absent'),dict(name='b_null',field='b',reason='null_disallowed',observed_kind='null')]
def enc(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def utf(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode('utf-8')
def rawsha(b):return hashlib.sha256(b).hexdigest()
def token(v):return 'L14_'+base64.urlsafe_b64encode(enc(v)).decode().rstrip('=')
def root_for(rows):
 def u(x):return x.to_bytes(8,'big')
 def frame(x):return u(len(x))+x
 def h(tag,*xs):return hashlib.sha256(b'L14-RANGE-v1\0'+tag+b'\0'+b''.join(xs)).digest()
 def line(row):return (','.join(token(x) for x in row)+'\n').encode('ascii')
 n=len(rows);c=len(HEADERS);hd=h(b'header',u(c),frame(line(HEADERS)))
 levels=[h(b'leaf',hd,u(n),u(i),frame(line(r))) for i,r in enumerate(rows)];lv=1
 while len(levels)>1:
  levels=[h(b'pair',u(lv),u(i//2),levels[i],levels[i+1]) if i+1<len(levels) else h(b'odd',u(lv),u(i//2),levels[i]) for i in range(0,len(levels),2)];lv+=1
 tree=levels[0] if levels else h(b'empty',hd,u(0))
 return h(b'root',hd,u(n),u(c),tree).hex()
def ranges(ids):
 out=[]
 for i in sorted(ids):
  if out and out[-1]['end']==i:out[-1]['end']+=1
  else:out.append(dict(start=i,end=i+1))
 return out
def build(rows,query=('a_required',)):
 data=[];accepted=[];table=[];ids=[]
 for i,r in enumerate(rows,1):
  b=utf(r)+b'\n' if type(r) is dict else r;data.append(b)
  if type(r) is not dict:continue
  d=rawsha(b);accepted.append(dict(line=i,sha256=d,record=r))
  mask=int('a' not in r)+2*int('b' in r and r['b'] is None)
  residual=('a'in r and type(r['a']) is not int) or ('b' not in r or ('b'in r and r['b'] is not None and type(r['b']) is not str)) or bool(set(r)-{'a','b'})
  qm=sum(1<<i for i,x in enumerate(('a_required','b_null')) if x in query)
  if mask&qm==qm:ids.append(len(table))
  table.append([i,d,mask,residual])
 raw=b''.join(data);q=dict(source_base64=base64.b64encode(raw).decode(),source_sha256=rawsha(raw),accepted_sha256=rawsha(utf(accepted)),contract=copy.deepcopy(CONTRACT))
 c=dict(q,receipt_sha256=rawsha(utf(M.C.A.audit(q))),rules=copy.deepcopy(RULES))
 return dict(diagnosis=c,diagnosis_sha256=rawsha(utf(M.C.audit(c))),expected_root=root_for(table),ranges=ranges(ids)),table,ids
def fixture():
 l,lt,li=build([{'b':None},b'\xff\n',{'b':'x'},{'a':1,'b':'hidden'}])
 r,rt,ri=build([{'b':None},{'a':2,'b':'changed_hidden'},{'b':None,'z':1}])
 return dict(left=l,right=r,rule_names=['a_required'],pairs=[dict(left_index=li[1],right_index=ri[1]),dict(left_index=li[0],right_index=ri[0])]),lt,rt
def cli(q):return subprocess.run([sys.executable,'-I','-B',str(P/'slice_a4.py')],input=utf(q),capture_output=True,timeout=60)
class Tests(unittest.TestCase):
 def test_fixture(self):
  q,l,r=fixture();v=M.audit(q)
  self.assertEqual(v['comparison']['counts']['paired_rows'],2);self.assertEqual(v['comparison']['counts']['unchanged_rows'],1)
  self.assertEqual(v['comparison']['counts']['changed_rows'],1);self.assertEqual(v['left']['root_sha256'],root_for(l));self.assertEqual(v['right']['root_sha256'],root_for(r))
  self.assertNotIn('changed_hidden',json.dumps(v));self.assertNotIn('selected_rows',json.dumps(v));self.assertNotIn('L14_',json.dumps(v))
 def test_oracle(self):
  rng=random.Random(20261231)
  for _ in range(25):
   def rows():
    out=[]
    for j in range(4):
     r={'b':rng.choice([None,'x',2])}
     if rng.randrange(2):r['z']=1
     out.append(r)
    out.append({'a':1,'b':rng.choice(['x','y','z'])});return out
   left_rows=rows();right_rows=rows();l,lt,li=build(left_rows);r,rt,ri=build(right_rows)
   if l['expected_root']==r['expected_root']:
    right_rows.append({'a':1,'b':'different_hidden'});r,rt,ri=build(right_rows)
   rng.shuffle(ri);pairs=[dict(left_index=x,right_index=y) for x,y in zip(li,ri)]
   q=dict(left=l,right=r,rule_names=['a_required'],pairs=pairs);v=M.audit(q)
   expected=sum(x==y for p in pairs for x,y in zip(lt[p['left_index']],rt[p['right_index']]))
   self.assertEqual(v['comparison']['counts']['unchanged_cells'],expected)
   self.assertEqual(v['comparison']['counts']['same_type_changed_cells'],16-expected)
 def test_refusals(self):
  q,_,_=fixture()
  for change in (lambda z:z['left'].update(expected_root='0'*64),lambda z:z['left'].update(diagnosis_sha256='0'*64),lambda z:z['left'].update(ranges=[dict(start=0,end=1)]),lambda z:z.update(pairs=z['pairs'][:1]),lambda z:z['pairs'][0].update(left_index=2),lambda z:z.update(rule_names=['unknown']),lambda z:z.update(rule_names=['a_required','a_required']),lambda z:z.update(right=copy.deepcopy(z['left']))):
   x=copy.deepcopy(q);change(x);r=cli(x);self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'')
 def test_empty_unequal(self):
  q,_,_=fixture();q['right'],_,_=build([{'a':1,'b':'x'}]);self.assertEqual(cli(q).returncode,2)
  q,_,_=fixture();q['right'],_,_=build([{'b':'x'}]);self.assertEqual(cli(q).returncode,2)
 def test_marker(self):
  for rel,_,_ in M.PINS:
   with tempfile.TemporaryDirectory() as tmp:
    root=pathlib.Path(tmp);shutil.copytree(M.ROOT/'portable_lattice',root/'portable_lattice');mark=root/'mark'
    (root/rel).write_text("from pathlib import Path\nPath("+repr(str(mark))+").write_text('bad')\n")
    r=subprocess.run([sys.executable,'-I','-B',str(root/'portable_lattice/l20/compositional-acceptance-v2/slice-a4/slice_a4.py')],input=b'{}',capture_output=True)
    self.assertEqual(r.returncode,2);self.assertFalse(mark.exists());self.assertEqual(r.stdout,b'')
 def test_cli(self):
  q,_,_=fixture();r=cli(q);self.assertEqual(r.returncode,0);self.assertEqual(r.stdout,enc(M.audit(q))+b'\n')
 def test_axis_refusal(self):
  q,_,_=fixture();spec=q['right'];spec['diagnosis']['rules'][1]['name']='changed_b'
  spec['diagnosis_sha256']=rawsha(utf(M.C.audit(spec['diagnosis'])))
  self.assertEqual(cli(q).returncode,2)
 def test_equal_selected_hidden_diff(self):
  l,lt,li=build([{'b':'x'},{'b':None},{'a':1,'b':'before'}]);r,rt,ri=build([{'b':'x'},{'b':None},{'a':1,'b':'after'}])
  q=dict(left=l,right=r,rule_names=['a_required'],pairs=[dict(left_index=x,right_index=y) for x,y in zip(li,ri)])
  v=M.audit(q);self.assertEqual(v['comparison']['counts']['unchanged_rows'],2);self.assertFalse(v['full_table_comparison_performed'])
 def test_caps(self):
  l,lt,li=build([{'b':'x'}]*128+[{'a':1,'b':'x'}]);r,rt,ri=build([{'b':'x'}]*128+[{'a':1,'b':'y'}])
  q=dict(left=l,right=r,rule_names=['a_required'],pairs=[dict(left_index=x,right_index=y) for x,y in zip(li,ri)])
  self.assertEqual(M.audit(q)['comparison']['counts']['paired_rows'],128)
  q['left'],_,_=build([{'b':'x'}]*129);self.assertEqual(cli(q).returncode,2)
  q['left'],_,_=build([{'b':'x'} if i%2==0 else {'a':1,'b':'x'} for i in range(33)])
  self.assertEqual(cli(q).returncode,2)
 def test_transport(self):
  for raw in (b'{"x":1,"x":2}',b'\xff',b'{}',b' '*(M.MAX_INPUT+1)):
   r=subprocess.run([sys.executable,'-I','-B',str(P/'slice_a4.py')],input=raw,capture_output=True)
   self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'')
 def test_conjunction_rule_order(self):
  l,_,li=build([{'b':None},{'b':'x'},{'b':None,'z':1}],query=('a_required','b_null'))
  r,_,ri=build([{'b':None,'z':1},{'b':None},{'b':'x'}],query=('a_required','b_null'))
  r['diagnosis']['rules'].reverse();r['diagnosis_sha256']=rawsha(utf(M.C.audit(r['diagnosis'])))
  q=dict(left=l,right=r,rule_names=['b_null','a_required'],pairs=[dict(left_index=x,right_index=y) for x,y in zip(li,ri)])
  v=M.audit(q);self.assertEqual(v['comparison']['counts']['paired_rows'],2)
if __name__=='__main__':unittest.main()
