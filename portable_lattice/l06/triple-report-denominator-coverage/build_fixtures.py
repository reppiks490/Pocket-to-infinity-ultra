"""Fixed synthetic fixture generator; no caller-selected paths or commands."""
import hashlib,json,subprocess,sys
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[2]
C=ROOT/'portable_lattice/l12/cross-horizon-joint/cross_horizon.py';J=ROOT/'portable_lattice/l12/three-wave-common-support/three_common.py';E=ROOT/'portable_lattice/l20/compositional-acceptance-v2/slice-e7/slice_e7.py'
A=ROOT/'portable_lattice/l06/observed-frontier/observed_frontier.py';D=ROOT/'portable_lattice/l06/paired-outcome-denominators/denominators.py';I=ROOT/'portable_lattice/l06/paired-discordance/discordance.py'
M=ROOT/'portable_lattice/l06/declared-stratum-triple-reference/triple_reference.py';N=ROOT/'portable_lattice/l06/triple-reference-table-handoff/handoff.py'
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=180)
def digest(p,q):
 r=call(p,q);assert (r.returncode,r.stderr)==(0,b''),r.stderr;return sha(r.stdout)
def pair(s,rows):
 a=dict(required_columns=[],candidates=[dict(column=k,cost=0) for k in ('left_outcome','right_outcome')],strata=[dict(stratum_id=s,minimum_complete=0,rows=rows)])
 d=dict(frontier_request=a,frontier_stdout_sha256=digest(A,a),analyses=[dict(analysis_id=x,outcome_column=x+'_outcome',optional_columns=[x+'_outcome']) for x in ('left','right')])
 i=dict(denominator_request=d,denominator_stdout_sha256=digest(D,d),weights=[dict(stratum_id=s,weight=1)])
 return dict(request=i,stdout_sha256=digest(I,i))
def report(data):
 ids=[i for i,_ in data];waves=['w0','w1','w2']
 records=[dict(id=i,wave=w,eligible=x!='I',observed=x=='O') for i,v in data for w,x in zip(waves,v)]
 c=dict(coupled_request=dict(panel=dict(baseline_roster=ids,later_waves=waves,selected_waves=waves,records=records),equality_groups=[]),targets=[dict(wave=w,mode='repeat',measure='eligible_count',op='>=',value='0') for w in waves])
 j=dict(joint_request=c,joint_stdout_sha256=digest(C,c),target_indices=[0,1,2])
 selected=[v for _,v in sorted(data) if 'I' not in v]
 def rows(k):return [dict(left_outcome=v[k]=='O',right_outcome=v[k+1]=='O') for v in selected]
 e=dict(panel_request=j,panel_stdout_sha256=digest(J,j),compatibility={'mode':'fully_reported_three_wave_common_to_adjacent_pairs'},ordinary_pairs=[pair('triple_common',rows(k)) for k in (0,1)] if selected else None)
 m=dict(e7_request=e,e7_stdout_sha256=digest(E,e),strata=[dict(stratum_id='one',roster_ids=ids,weight=1)],weighted_pairs=[pair('one',rows(k)) for k in (0,1)] if selected else None)
 n=dict(reference_request=m,reference_stdout_sha256=digest(M,m),bundle=None,bundle_sha256=None)
 r=call(N,n);assert (r.returncode,r.stderr)==(0,b''),r.stderr
 o=json.loads(r.stdout);n.update(bundle=o['bundle'],bundle_sha256=o['bundle_sha256'])
 return dict(request=n,stdout_sha256=digest(N,n))
def build():
 data=[('hidden-synthetic-'+str(i),v) for i,v in enumerate(['OMO','MOM','OMO','MOM','OOI'])]
 parent=report(data);sets=[data[:2],data[2:4],data[4:]];reports=[report(x) for x in sets]
 for n,which in [('complete',[0,1,2]),('half',[0]),('zero-only',[2]),('missing-zero',[0,1]),('none',[])]:
  q=dict(parent=parent,groups=[dict(group_id='g'+str(i),roster_ids=[k for k,_ in part],received=reports[i] if i in which else None) for i,part in enumerate(sets)])
  (P/(n+'.json')).write_bytes(canon(q)+b'\n')
if __name__=='__main__':build()
