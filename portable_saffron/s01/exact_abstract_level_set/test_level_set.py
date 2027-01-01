import unittest
from level_set import evaluate
def run(rows,t='0'):return evaluate(dict(points=[dict(x=x,y=y) for x,y in rows],target=t))
class Test(unittest.TestCase):
 def test_example(self):
  r=run([('0','-1'),('2','1'),('3','0'),('4','0'),('6','1')]);self.assertEqual(r['components'],[dict(lower='1',upper='1',kind='point'),dict(lower='3',upper='4',kind='interval')]);self.assertEqual(r['total_interval_width'],'1')
 def test_plateau(self):self.assertEqual(run([('0','0'),('1','0'),('2','0')])['components'],[dict(lower='0',upper='2',kind='interval')])
 def test_single(self):self.assertEqual(run([('2','0')])['component_count'],1);self.assertEqual(run([('2','1')])['component_count'],0)
 def test_max(self):
  r=run([(str(10**22+i),str((-1)**i)) for i in range(64)]);self.assertEqual(r['component_count'],63);self.assertEqual(r['components'][0]['lower'],'20000000000000000000001/2')
 def test_refusal(self):
  for rows in ([],[('0','1'),('0.0','1')],[('1','1'),('0','1')],[('x','1')],[('0','1/0')]):
   with self.assertRaises(ValueError):run(rows)
if __name__=='__main__':unittest.main()
