import unittest,sqlite3,json,random
from pocket_executor import Executor
ROUTES=['data.asof_lookup','data.group_lag','data.interval_coverage']
def group(x):return json.dumps([type(x).__name__,x])
class TemporalTests(unittest.TestCase):
 def setUp(self):self.e=Executor(lambda *x:self.fail('unexpected provider'))
 def check(self,r,a,x):
  self.assertEqual(self.e.run(r,a,'plan')['status'],'READY_TO_TEST');v=self.e.run(r,a,'execute');self.assertEqual(v['status'],'EXECUTED',v);self.assertEqual(v['result'],x)
 def test_asof_sql_reference(self):
  rng=random.Random(102);left=[{'g':g,'t':rng.randrange(20)} for g in ['a','b',True,1] for _ in range(8)];right=[{'g':g,'t':t} for g in ['a','b',True,1] for t in [2,5,9,15]];rng.shuffle(right);rng.shuffle(left)
  db=sqlite3.connect(':memory:');db.execute('create table r(i,g,t)');db.executemany('insert into r values(?,?,?)',[(i,group(v['g']),v['t']) for i,v in enumerate(right)])
  for tol in [0,3,20]:
   matches=[]
   for i,v in enumerate(left):
    t=v['t'];r=db.execute('select i,t from r where g=? and t<=? and t>=? order by t desc limit 1',(group(v['g']),t,t-tol)).fetchone();matches.append({'left_index':i,'right_index':r[0] if r else None,'distance':t-r[1] if r else None})
   n=sum(x['right_index'] is not None for x in matches);self.check(ROUTES[0],{'left':left,'right':right,'group_keys':['g'],'left_time':'t','right_time':'t','tolerance':tol},{'matches':matches,'matched':n,'unmatched':len(left)-n})
  db.close()
 def test_lag_sql_reference(self):
  rr=[{'g':'a','t':3,'v':5},{'g':'a','t':1,'v':None},{'g':'b','t':1,'v':8},{'g':'a','t':2},{'g':'a','t':4,'v':9}];db=sqlite3.connect(':memory:');db.execute('create table r(i,g,t,v,missing)');db.executemany('insert into r values(?,?,?,?,?)',[(i,r['g'],r['t'],r.get('v'),int('v' not in r)) for i,r in enumerate(rr)])
  for n in [1,2,9]:
   sql=f'select i,lag(i,{n}) over(partition by g order by t),lag(v,{n}) over(partition by g order by t),lag(missing,{n},1) over(partition by g order by t) from r order by i';expected=[{'row':i,'prior_index':j,'prior_value':v,'prior_missing':bool(m)} for i,j,v,m in db.execute(sql)];self.check(ROUTES[1],{'rows':rr,'group_keys':['g'],'order':'t','value':'v','offset':n},{'rows':expected})
  db.close()
 def test_coverage_brute_integer_cells(self):
  rr=[{'g':'a','s':4,'e':7},{'g':'a','s':1,'e':3},{'g':'a','s':3,'e':5},{'g':'a','s':10,'e':12},{'g':'b','s':0,'e':2}];out=[]
  for g in ['a','b']:
   cells=sorted(set(t for r in rr if r['g']==g for t in range(r['s'],r['e'])));segments=[]
   for t in cells:
    if segments and segments[-1][1]==t:segments[-1][1]+=1
    else:segments.append([t,t+1])
   gaps=[[a[1],b[0]] for a,b in zip(segments,segments[1:])];out.append({'group':[g],'covered':segments,'gaps':gaps,'covered_duration':len(cells),'gap_duration':sum(b-a for a,b in gaps)})
  self.check(ROUTES[2],{'rows':rr,'group_keys':['g'],'start':'s','end':'e'},{'groups':out,'boundary':'half_open'})
 def test_reject_ambiguous_or_invalid(self):
  neg=[(ROUTES[0],{'left':[],'right':[{'g':1,'t':1},{'g':1,'t':1.0}],'group_keys':['g'],'left_time':'t','right_time':'t','tolerance':1}),(ROUTES[0],{'left':[{'g':None,'t':1}],'right':[],'group_keys':['g'],'left_time':'t','right_time':'t','tolerance':1}),(ROUTES[1],{'rows':[{'g':'a','t':1},{'g':'a','t':1}],'group_keys':['g'],'order':'t','value':'v','offset':1}),(ROUTES[2],{'rows':[{'g':'a','s':3,'e':2}],'group_keys':['g'],'start':'s','end':'e'})]
  for r,a in neg:self.assertEqual(self.e.run(r,a,'execute')['status'],'REFUSED')
 def test_scale_and_boundary_controls(self):
  rr=[{'g':1,'s':i,'e':i+1} for i in range(1000)];self.check(ROUTES[2],{'rows':rr,'group_keys':['g'],'start':'s','end':'e'},{'groups':[{'group':[1],'covered':[[0,1000]],'gaps':[],'covered_duration':1000,'gap_duration':0}],'boundary':'half_open'})
  self.assertEqual(self.e.run(ROUTES[2],{'rows':rr+[{'g':1,'s':1000,'e':1001}],'group_keys':['g'],'start':'s','end':'e'},'execute')['status'],'REFUSED')
  left=[{'g':'a','t':i*2+1} for i in range(500)];right=[{'g':'a','t':i*2} for i in reversed(range(500))];expected=[{'left_index':i,'right_index':499-i,'distance':1}for i in range(500)];self.check(ROUTES[0],{'left':left,'right':right,'group_keys':['g'],'left_time':'t','right_time':'t','tolerance':1},{'matches':expected,'matched':500,'unmatched':0})
if __name__=='__main__':unittest.main()
