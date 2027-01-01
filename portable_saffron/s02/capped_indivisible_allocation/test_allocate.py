import unittest,itertools,random
from fractions import Fraction as F
from capped_allocate import allocate
def row(id,w,lo,hi):return dict(id=id,weight=w,minimum=lo,maximum=hi)
class Tests(unittest.TestCase):
 def test_caps_and_remainder(self):
  a=dict(total=12,rows=[row('A',8,1,3),row('B',2,2,9),row('C',1,0,9)])
  p=allocate(a);self.assertEqual([x['allocated'] for x in p['rows']],[3,7,2])
  self.assertEqual([x['ideal_exact'] for x in p['rows']],['3','20/3','7/3'])
  a['rows'].reverse();self.assertEqual(allocate(a),p)
 def test_ties_and_edges(self):
  a=dict(total=1,rows=[row('B',1,0,2),row('A',1,0,2)])
  self.assertEqual([x['allocated'] for x in allocate(a)['rows']],[1,0])
  self.assertEqual(allocate(dict(total=0,rows=[]))['allocated_total'],0)
  self.assertEqual([x['allocated'] for x in allocate(dict(total=6,rows=[row('A',1,2,2),row('B',2,4,4)]))['rows']],[2,4])
 def test_bruteforce(self):
  r=random.Random(44)
  for i in range(100):
   rows=[row(chr(65+k),r.randint(1,5),lo:=r.randint(0,2),lo+r.randint(0,4)) for k in range(3)]
   total=r.randint(sum(x['minimum'] for x in rows),sum(x['maximum'] for x in rows))
   p=allocate(dict(total=total,rows=rows));given=[x['allocated'] for x in p['rows']]
   ideal=[F(x['ideal_exact']) for x in p['rows']]
   self.assertEqual(sum(ideal),total);self.assertEqual(sum(given),total)
   def error(a):return sum(abs(F(x)-y) for x,y in zip(a,ideal))
   legal=[v for v in itertools.product(*(range(x['minimum'],x['maximum']+1) for x in rows)) if sum(v)==total]
   self.assertEqual(error(given),min(map(error,legal)))
 def test_refuse(self):
  a=dict(total=2,rows=[row('A',1,1,3)])
  for bad in [dict(a,total=0),dict(a,total=4),dict(a,total=True),dict(a,rows=[row('A',0,0,3)]),dict(a,rows=[row('A',1,3,1)]),dict(a,rows=a['rows']*2),dict(a,rows=[row('A\n',1,0,3)])]:
   with self.assertRaises(ValueError):allocate(bad)
if __name__=='__main__':unittest.main()
