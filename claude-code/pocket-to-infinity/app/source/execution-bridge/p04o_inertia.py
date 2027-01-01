"""Local ideal rigid-body mass properties for supplied CAD geometry; no design certification."""
import math
from pocket_executor import fields,canonical
from science_compute import scalar,vec,matrix,check
from p04i_engineering import compute as mesh_compute
NAMES={
'geometry.mesh_mass_properties':['vertices','faces','density_kg_m3'],
'physics.rotate_inertia_tensor':['inertia_kg_m2','rotation'],
'physics.combine_mass_properties':['masses_kg','centroids_m','inertias_kg_m2'],
}
def dot(a,b):return math.fsum(x*y for x,y in zip(a,b))
def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def det(A):return dot(A[0],cross(A[1],A[2]))
def mat3(v):
 A=matrix(v,True);check(len(A)==3);return A
def psd(A):
 scale=max(abs(x) for row in A for x in row)
 if scale==0:return
 B=[[v/scale for v in row] for row in A];tol=1e-9
 check(all(B[i][i]>=-tol for i in range(3)) and all(B[i][i]*B[j][j]-B[i][j]**2>=-tol for i in range(3) for j in range(i)) and det(B)>=-tol,'Nonphysical inertia tensor')
def tensor(v):
 A=mat3(v);scale=max(1e-12,max(abs(x) for row in A for x in row));check(all(abs(A[i][j]-A[j][i])<=1e-9*scale for i in range(3) for j in range(i)),'Asymmetric inertia tensor')
 A=[[(A[i][j]+A[j][i])/2 for j in range(3)] for i in range(3)]
 tr=sum(A[i][i] for i in range(3));psd(A);psd([[(tr/2 if i==j else 0)-A[i][j] for j in range(3)] for i in range(3)])
 return A
def compute(route,a):
 fields(a,NAMES[route])
 if route=='geometry.mesh_mass_properties':
  v=matrix(a['vertices']);check(len(v[0])==3);density=scalar(a['density_kg_m3']);check(1e-6<=density<=1e6)
  ref=v[0];p=[[x-y for x,y in zip(row,ref)] for row in v];scale=max(math.hypot(*r) for r in p);check(1e-5<=scale<=1000)
  metrics=mesh_compute('geometry.closed_mesh_metrics',{'vertices':p,'faces':a['faces']});C=metrics['centroid'];V=metrics['volume'];mass=density*V;check(0<mass<=1e12)
  # Integrate x_i*x_j over signed tetrahedra relative to their common centroid.
  q=[[x-y for x,y in zip(row,C)] for row in p];sign=1 if metrics['orientation']=='outward' else -1;terms=[[[] for _ in range(3)] for _ in range(3)]
  for face in a['faces']:
   A,B,D=[q[int(i)] for i in face];vol=sign*dot(A,cross(B,D))/6;s=[A[i]+B[i]+D[i] for i in range(3)]
   for i in range(3):
    for j in range(3):terms[i][j].append(density*vol*(s[i]*s[j]+A[i]*A[j]+B[i]*B[j]+D[i]*D[j])/20)
  Q=[[math.fsum(terms[i][j]) for j in range(3)] for i in range(3)];tr=sum(Q[i][i] for i in range(3));I=tensor([[(tr if i==j else 0)-Q[i][j] for j in range(3)] for i in range(3)])
  r={'mass_kg':mass,'centroid_m':[ref[i]+C[i] for i in range(3)],'inertia_kg_m2':I,'volume_m3':V,'topology':'closed_connected_edge_manifold; self_intersections_not_tested'}
 elif route=='physics.rotate_inertia_tensor':
  A=tensor(a['inertia_kg_m2']);R=mat3(a['rotation']);check(all(abs(dot(R[i],R[j])-(1 if i==j else 0))<=1e-9 for i in range(3) for j in range(3)) and abs(det(R)-1)<=1e-9,'Expected proper orthonormal rotation')
  B=[[dot(R[i],list(col)) for col in zip(*A)] for i in range(3)];I=tensor([[dot(B[i],R[j]) for j in range(3)] for i in range(3)])
  r={'inertia_kg_m2':I}
 else:
  m=vec(a['masses_kg'],64);c=matrix(a['centroids_m']);t=a['inertias_kg_m2'];check(isinstance(t,list) and len(m)==len(c)==len(t) and all(x>0 for x in m) and len(c[0])==3)
  T=[tensor(x) for x in t];total=math.fsum(m);check(total<=1e12)
  ref=c[0];local=[[x-y for x,y in zip(row,ref)] for row in c];C=[math.fsum(x*row[i] for x,row in zip(m,local))/total for i in range(3)]
  ds=[[x-y for x,y in zip(row,C)] for row in local];I=tensor([[math.fsum(A[i][j]+x*((dot(d,d) if i==j else 0)-d[i]*d[j]) for A,x,d in zip(T,m,ds)) for j in range(3)] for i in range(3)])
  r={'mass_kg':total,'centroid_m':[ref[i]+C[i] for i in range(3)],'inertia_kg_m2':I}
 canonical(r);return r
