import unittest
from pocket_executor import Executor
CUTOFF='2020-03-01T00:00:00Z'
CASES=[
 ('2019','2020-01-01T00:00:00Z','declared_interval_before_cutoff_observed','2019-01-01T00:00:00Z','2019-12-31T23:59:59Z'),
 ('2020-02','2020-03-01T00:00:00Z','declared_interval_before_cutoff_observed','2020-02-01T00:00:00Z','2020-02-29T23:59:59Z'),
 ('2020-02-29','2020-02-29T23:59:59Z','declared_interval_before_cutoff_observed','2020-02-29T00:00:00Z','2020-02-29T23:59:59Z'),
 ('2020-02-29','2020-02-29T12:00:00Z','ambiguous_publication_precision','2020-02-29T00:00:00Z','2020-02-29T23:59:59Z'),
 ('2020-03','2020-03-01T00:00:00Z','ambiguous_publication_precision','2020-03-01T00:00:00Z','2020-03-31T23:59:59Z'),
 ('2020','2020-02-29T23:59:59Z','ambiguous_publication_precision','2020-01-01T00:00:00Z','2020-12-31T23:59:59Z'),
 ('2020-04','2020-04-30T23:59:59Z','published_after_cutoff','2020-04-01T00:00:00Z','2020-04-30T23:59:59Z'),
 ('2020-04','2020-03-31T23:59:59Z','inconsistent_chronology','2020-04-01T00:00:00Z','2020-04-30T23:59:59Z'),
 ('2020-02','2020-03-01T00:00:01Z','not_observed_before_cutoff','2020-02-01T00:00:00Z','2020-02-29T23:59:59Z'),
 ('2020','2020-04-01T00:00:00Z','not_observed_before_cutoff','2020-01-01T00:00:00Z','2020-12-31T23:59:59Z'),
 ('2020-03-01T00:00:00Z','2020-03-01T00:00:00Z','before_cutoff_observed',None,None),
 ('2020-03-01T00:00:01Z','2020-03-01T00:00:01Z','published_after_cutoff',None,None),
 ('2020-02-02T00:00:00Z','2020-02-01T23:59:59Z','inconsistent_chronology',None,None),
 ('2020-02-02T00:00:00Z','2020-03-01T00:00:01Z','not_observed_before_cutoff',None,None),
]
def arguments():return {'cutoff':CUTOFF,'observations':[{'published_at':p,'observed_at':o} for p,o,*_ in CASES]}
class Cutoff(unittest.TestCase):
 def setUp(self):self.e=Executor(lambda *x:self.fail('network forbidden'))
 def test_fixed_interval_oracle(self):
  r=self.e.run('research.cutoff',arguments(),'execute');self.assertEqual(r['status'],'EXECUTED')
  for i,(a,c) in enumerate(zip(r['result']['assessments'],CASES)):
   p,o,status,lo,hi=c;self.assertEqual(a['index'],i);self.assertEqual(a['status'],status,(p,o))
   self.assertEqual(a['publication_interval'],[lo or p,hi or p]);self.assertEqual(a['observed_at'],o);self.assertEqual(a['publication_precision'],'exact_utc_seconds' if lo is None else 'partial_calendar_date')
  self.assertEqual(r['result']['evidence_scope'],'caller_supplied_timestamps_not_authenticated')
 def test_invalid(self):
  for p in ('2019-02-29','2020-13','0001','2020-02-30','2020-01-01T00:00:00+00:00'):
   r=self.e.run('research.cutoff',{'cutoff':CUTOFF,'observations':[{'published_at':p,'observed_at':CUTOFF}]},'execute');self.assertEqual(r['status'],'REFUSED')
if __name__=='__main__':unittest.main()
