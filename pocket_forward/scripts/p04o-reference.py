import json,sys,math,pathlib
import numpy as np
from scipy.spatial.transform import Rotation
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'execution-bridge'))
from pocket_executor import Executor
from workflow import run_workflow
rng=np.random.default_rng(1616);rows=[]
def add(route,args,expected):rows.append(dict(route=route,args=args,expected=expected))
def inertia(Q):return np.trace(Q)*np.eye(3)-Q
base=np.array([[0,0,0],[1,0,0],[0,1,0],[0,0,1]],float);faces=[[0,2,1],[0,1,3],[0,3,2],[1,2,3]]
C0=np.full((3,3),-1/80);np.fill_diagonal(C0,3/80)
for i in range(24):
 R=Rotation.random(random_state=rng).as_matrix();A=R@np.diag(rng.uniform(.2,3,3));A[0]*=(-1)**i
 points=base@A.T+rng.normal(size=3)*500
 Aactual=(points[1:]-points[0]).T;density=float(rng.uniform(1,500));V=abs(np.linalg.det(Aactual))/6;m=V*density;center=points.mean(axis=0);I=inertia(m*Aactual@C0@Aactual.T)
 add('geometry.mesh_mass_properties',dict(vertices=points.tolist(),faces=faces,density_kg_m3=density),dict(mass_kg=float(m),centroid_m=center.tolist(),inertia_kg_m2=I.tolist(),volume_m3=float(V),topology='closed_connected_edge_manifold; self_intersections_not_tested'))
 P=Rotation.random(random_state=rng).as_matrix();mat=P@I@P.T
 add('physics.rotate_inertia_tensor',dict(inertia_kg_m2=I.tolist(),rotation=P.tolist()),dict(inertia_kg_m2=mat.tolist()))
 clouds=[];weights=[];masses=[];centers=[];tensors=[]
 for j in range(3):
  pts=rng.normal(size=(6,3))+j*4;ws=rng.uniform(.1,2,6);mass=ws.sum();cc=np.average(pts,axis=0,weights=ws);diff=pts-cc;Q=(diff*ws[:,None]).T@diff
  clouds.extend(pts);weights.extend(ws);masses.append(float(mass));centers.append(cc.tolist());tensors.append(inertia(Q).tolist())
 pts=np.asarray(clouds);ws=np.asarray(weights);mass=ws.sum();cc=np.average(pts,axis=0,weights=ws);diff=pts-cc;Q=(diff*ws[:,None]).T@diff
 add('physics.combine_mass_properties',dict(masses_kg=masses,centroids_m=centers,inertias_kg_m2=tensors),dict(mass_kg=float(mass),centroid_m=cc.tolist(),inertia_kg_m2=inertia(Q).tolist()))
boxfaces=[[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],[1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]]
box=np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0],[0,0,1],[1,0,1],[1,1,1],[0,1,1]],float)
for i,d in enumerate([[1,2,3],[.25,2,4],[10,1,2],[1,1,1]]):
 d=np.asarray(d,float);origin=np.array([1e8,-1e8,1e8]) if i%2 else np.zeros(3);v=box*d+origin;rho=2;V=float(np.prod(d));m=rho*V
 I=np.diag([m*(d[(j+1)%3]**2+d[(j+2)%3]**2)/12 for j in range(3)])
 add('geometry.mesh_mass_properties',dict(vertices=v.tolist(),faces=boxfaces if i%2==0 else [list(reversed(f)) for f in boxfaces],density_kg_m3=rho),dict(mass_kg=m,centroid_m=(origin+d/2).tolist(),inertia_kg_m2=I.tolist(),volume_m3=V,topology='closed_connected_edge_manifold; self_intersections_not_tested'))
add('physics.combine_mass_properties',dict(masses_kg=[2,3],centroids_m=[[0,0,0],[5,0,0]],inertias_kg_m2=[[[0,0,0],[0,0,0],[0,0,0]]]*2),dict(mass_kg=5,centroid_m=[3,0,0],inertia_kg_m2=[[0,0,0],[0,30,0],[0,0,30]]))
def match(x,y):
 if isinstance(y,dict):assert set(x)==set(y);[match(x[k],v) for k,v in y.items()]
 elif isinstance(y,list):assert len(x)==len(y),(x,y);[match(a,b) for a,b in zip(x,y)]
 elif isinstance(y,(int,float)):assert math.isclose(x,y,rel_tol=1e-8,abs_tol=1e-8),(x,y)
 else:assert x==y
e=Executor(lambda *a:(_ for _ in ()).throw(AssertionError('network')))
for row in rows:
 r=e.run(row['route'],row['args'],'execute');assert r['status']=='EXECUTED',r;match(r['result'],row['expected']);row['python_result']=r['result']
cases=[x for x in json.loads((root/'execution-bridge/galaxy-cases.json').read_text()) if x['route'] in ('geometry.mesh_mass_properties','physics.rotate_inertia_tensor','physics.combine_mass_properties')];invalid=[dict(route=x['route'],args=x['invalid']) for x in cases]
for x in cases:invalid.extend([dict(route=x['route'],args={**x['args'],'extra':1}),dict(route=x['route'],args={**x['args'],next(iter(x['args'])):True})])
invalid.extend([dict(route='geometry.mesh_mass_properties',args={**cases[0]['args'],'density_kg_m3':0}),dict(route='geometry.mesh_mass_properties',args={**cases[0]['args'],'faces':faces+[faces[0]]}),dict(route='physics.rotate_inertia_tensor',args={**cases[1]['args'],'rotation':[[1,1,0],[0,1,0],[0,0,1]]}),dict(route='physics.rotate_inertia_tensor',args={**cases[1]['args'],'inertia_kg_m2':[[2,1,0],[0,3,0],[0,0,4]]}),dict(route='physics.combine_mass_properties',args={**cases[2]['args'],'masses_kg':[1,0]})])
for row in invalid:
 for mode in ('plan','execute'):assert e.run(row['route'],row['args'],mode)['status']=='REFUSED',row
(root/'p04o-references.json').write_text(json.dumps({'valid':rows,'invalid':invalid},separators=(',',':'),allow_nan=False))
ref=lambda s,p:{'$ref':s,'path':p}
rot=[[0,-1,0],[1,0,0],[0,0,1]]
wf={'rigid_assembly':[{'id':'part','route':'geometry.mesh_mass_properties','arguments':cases[0]['args']},{'id':'rotate','route':'physics.rotate_inertia_tensor','arguments':{'inertia_kg_m2':ref('part','/inertia_kg_m2'),'rotation':rot}},{'id':'assembly','route':'physics.combine_mass_properties','arguments':{'masses_kg':[ref('part','/mass_kg'),ref('part','/mass_kg')],'centroids_m':[ref('part','/centroid_m'),[2,.25,.25]],'inertias_kg_m2':[ref('part','/inertia_kg_m2'),ref('rotate','/inertia_kg_m2')]}}]}
results={}
for name,steps in wf.items():
 r=run_workflow(e,steps,'execute');assert r['status']=='WORKFLOW_EXECUTED',r;results[name]={x['id']:x['receipt']['result'] for x in r['steps']}
a=results['rigid_assembly']['assembly'];assert math.isclose(a['mass_kg'],2) and math.isclose(a['centroid_m'][0],1.125);assert math.isclose(a['inertia_kg_m2'][1][1],.15+2*.875**2)
(root/'p04o-workflows.json').write_text(json.dumps({'workflows':wf,'expected':results},separators=(',',':')))
print(len(rows),'independent analytical tetra/cuboid, rotation and point-cloud assembly positives;',len(invalid),'negative; actual 3-step CAD mass properties workflow PASS',a)
