import unittest,random,itertools
from fractions import Fraction as F
from convex_hull import evaluate
def ref(pts):
 pts=sorted(set(pts))
 if len(pts)==1:return {pts[0]},F(0),0
 edges=set()
 for a,b in itertools.permutations(pts,2):
  dx,dy=b[0]-a[0],b[1]-a[1]
  side=[dx*(c[1]-a[1])-dy*(c[0]-a[0]) for c in pts]
  if min(side)<0:continue
  on=[c for c,s in zip(pts,side) if not s]
  projection=lambda c:dx*c[0]+dy*c[1]
  if a==min(on,key=projection) and b==max(on,key=projection):edges.add((a,b))
 vertices={p for e in edges for p in e}
 area=sum((a[0]*b[1]-b[0]*a[1] for a,b in edges),F(0))/2
 return vertices,area,2 if area else 1
class T(unittest.TestCase):
 def test_reference(self):
  rng=random.Random(5069)
  for i in range(256):
   pts=[(F(rng.randint(-5,5),rng.randint(1,3)),F(rng.randint(-5,5),rng.randint(1,3))) for j in range(rng.randint(1,18))]
   if i%5==0:pts=[(x,2*x+1) for x,y in pts]
   expect,area,dim=ref(pts)
   z=evaluate(dict(points=[list(map(str,p)) for p in pts]))
   h=[tuple(map(F,p)) for p in z["vertices"]]
   self.assertEqual(set(h),expect);self.assertEqual(F(z["area"]),area);self.assertEqual(z["dimension"],dim);self.assertEqual(h[0],min(expect));self.assertEqual(len(h),len(set(h)));self.assertEqual(z["unique_points"],len(set(pts)))
 def test_refusals(self):
  for a in ({},dict(points=[]),dict(points=[["0","0"]]*65),dict(points=[["0"]]),dict(points=[[False,"0"]]),dict(points=[["1/0","0"]]),dict(points=[["1.5","0"]]),dict(points=[["1000000000","0"]])):
   with self.assertRaises(ValueError):evaluate(a)
if __name__=="__main__":unittest.main()
