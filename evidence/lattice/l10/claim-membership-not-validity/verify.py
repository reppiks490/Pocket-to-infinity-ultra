"""Prove membership of an explicitly mismatched synthetic claim; not validity."""
import base64,copy,hashlib,json,os,pathlib,subprocess,sys,tempfile
from fractions import Fraction
R='portable_lattice/l10/partition-horizon-receipt-compiler/receipt_compiler.py'
T='portable_lattice/l14/inert_table.py'
P='portable_lattice/l14/range-proof/range_proof.py'
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def token(x):return 'L14_'+base64.urlsafe_b64encode(canon(x)).decode().rstrip('=')
def run():
 d=pathlib.Path(__file__).resolve().parent;root=d.parents[3]
 manifest=(d/'SOURCE_PINS.json').read_bytes();pre=(d/'PREREGISTRATION.json').read_bytes()
 assert sha(manifest)=='bf481d0834a14c59d8f35f07285f54ab38ef7d770ae2483430985cacc418d407' and sha(pre)=='c49c5509389463a7c97e24a264ab97ab75638bfbf3703d92582824d14c98481c'
 pins=json.loads(manifest);held={}
 for x in pins['runtime']+pins['fixtures']:
  p=pathlib.PurePosixPath(x['path']);assert p.parts[0]=='portable_lattice' and not p.is_absolute() and '..' not in p.parts
  f=root/x['path'];assert not f.is_symlink();b=f.read_bytes();assert len(b)==x['bytes'] and sha(b)==x['sha256'] and hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==x['blob'];held[x['path']]=b
 assert len(pins['runtime'])==13 and len(pins['fixtures'])==4
 env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'};ledger=[];exp=json.loads(pre)['expected']
 with tempfile.TemporaryDirectory(prefix='lattice-survey-range-') as tmp:
  p=pathlib.Path(tmp)
  for x in pins['runtime']:
   n=x['path'];f=p/n;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(held[n])
  def call(entry,q):
   assert entry in (R,T,P);raw=q if isinstance(q,bytes) else canon(q)
   return subprocess.run([sys.executable,'-I','-B',str(p/entry)],cwd=p,env=env,input=raw,capture_output=True,timeout=400)
  def actual(entry,q,stage):
   raw=q if isinstance(q,bytes) else canon(q);z=call(entry,raw);assert z.returncode==0 and not z.stderr,(stage,z.returncode,z.stderr)
   v=json.loads(z.stdout);assert canon(v)+b'\n'==z.stdout;ledger.append(dict(stage=stage,input_sha256=sha(raw),stdout_sha256=sha(z.stdout),stdout_bytes=len(z.stdout)));return v,z.stdout
  prefix=R.rsplit('/',1)[0]+'/';rows=[];reports={}
  for label in ('matched','mismatch'):
   raw=held[prefix+label+'.json'];leaf=json.loads(raw);v,b=actual(R,raw,label+' actual survey compiler');assert b==held[prefix+label+'.expected.json'] and not v['claims_modified'] and not v['identity_inferred']
   r=v['q_report'];f=r['survey_report_match'];assert f['parent_report_matches'] is True and f['cohort_report_matches']==exp[label+'_cohorts']
   assert len(r['survey_margins'])==len(leaf['survey']['cohorts'])==2
   for i,(m,c,matched) in enumerate(zip(r['survey_margins'],leaf['survey']['cohorts'],f['cohort_report_matches'])):
    report=c['report'];assert sha(canon(report))==v['claims_sha256'][i+1] and m['cohort_ordinal']==i
    claim=report['metric_claims'][0];assert claim['metric']=='complete_over_domain'
    n=sum(m['actual_disposition_matrix']['complete'].values());den=m['actual_domain_count'];ratio=str(Fraction(n,den))
    assert (claim['ratio']==ratio)==matched
    rows.append([label,i,claim['ratio'],ratio,matched,n,den])
   reports[label]=dict(report_match=f,actual_margins=r['survey_margins'],linked_summary=r['linked_summary'],claim_hashes=v['claims_sha256'])
  assert reports['matched']['actual_margins']==reports['mismatch']['actual_margins'] and reports['matched']['linked_summary']==reports['mismatch']['linked_summary']
  assert rows[2]==['mismatch',0,'0','1',False,1,1]
  table=dict(headers=['case','cohort_ordinal','claimed_ratio','actual_ratio','claim_matches','complete_count','domain_count'],rows=rows)
  bundle,_=actual(T,dict(operation='encode',table=table),'actual inert encode')
  restored,_=actual(T,dict(operation='decode',**bundle),'actual inert decode');assert canon(restored)==canon(table)
  cm,_=actual(P,dict(operation='commit',bundle=bundle),'actual commitment')
  proof,_=actual(P,dict(operation='prove',bundle=bundle,start=2,end=3),'actual mismatched row proof');assert proof['root_sha256']==cm['root_sha256']
  tokens=[s.split(',') for s in bundle['transport'][:-1].split('\n')]
  q=dict(operation='verify',proof=proof,expected_root=cm['root_sha256'],header_tokens=tokens[0],selected_rows=tokens[3:4])
  assert q['selected_rows'][0][2]==token('0') and q['selected_rows'][0][4]==token(False)
  ver,_=actual(P,q,'actual mismatched claim membership');assert ver['verified'] is True and ver['membership_rows']==1
  bad=copy.deepcopy(q);bad['selected_rows'][0][2]=token('1');z=call(P,bad);assert z.returncode==2 and not z.stdout and z.stderr==b'{"error":{"code":"INVALID_INPUT"}}\n'
  assert {str(x.relative_to(p)) for x in p.rglob('*') if x.is_file()}=={x['path'] for x in pins['runtime']}
  for x in pins['runtime']:assert (p/x['path']).read_bytes()==held[x['path']]
 for n,b in held.items():assert (root/n).read_bytes()==b
 out=dict(schema='lattice.l10.claim-membership-not-validity.v1',runtime_files=13,source_pin_manifest_sha256=sha(manifest),preregistration_sha256=sha(pre),direct_receipts=ledger,actual_report_counts_equal=True,matched_cohorts=reports['matched']['report_match']['cohort_report_matches'],mismatch_cohorts=reports['mismatch']['report_match']['cohort_report_matches'],selected_membership_rows=1,selected_claim_matches=False,selected_claimed_ratio='0',selected_actual_ratio='1',caller_root=cm['root_sha256'],negative=dict(case='silently correct claimed ratio at original root',exit=z.returncode,stdout_bytes=0,stderr=z.stderr.decode()),pre_post_source_exact=True,new_functional_credit=0,scope='Actual fixed synthetic survey-report mismatch retained as committed inert bytes. Membership is not substantive claim validity; no report rewrite, raw rows output, authentication, population inference, host or deployment.')
 print(canon(out).decode('ascii'))
if __name__=='__main__':run()
