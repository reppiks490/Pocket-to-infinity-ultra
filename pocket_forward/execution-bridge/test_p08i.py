import unittest
import universe_rest as u
from pocket_executor import Refused,ProviderError
ROW={'id':'https://ror.org/03yrm5c26','names':[{'value':'California Digital Library','types':['ror_display']}],'status':'active','admin':{'created':{'date':'2020-01-01'},'last_modified':{'date':'2026-01-01'}}}
class ROR(unittest.TestCase):
 def test_ids(self):
  for v in ('03yrm5c26','01y2jtd41','00tjv0s33','015w2mp89'):self.assertTrue(u.ror_id_valid(v))
  for v in ('03yrm5c27','03yrm5i26','https://ror.org/03yrm5c26','../abc'):
   self.assertFalse(u.ror_id_valid(v))
   with self.assertRaises(Refused):u.validate('ror.organization',{'id':v})
 def test_identity(self):
  args={'id':'03yrm5c26'}
  self.assertEqual(u.execute('ror.organization',args,lambda *x:dict(ROW,status='inactive'))['records']['status'],'inactive')
  for row in [dict(ROW,id='https://ror.org/01y2jtd41'),dict(ROW,id='https://evil.test/03yrm5c26'),dict(ROW,status='unknown'),dict(ROW,names=[])]:
   with self.assertRaises(ProviderError):u.execute('ror.organization',args,lambda *x:row)
 def test_search(self):
  args=u.validate('ror.search',{'query':'California Digital Library','limit':2})
  for rows in [[ROW,ROW],[dict(ROW,status='inactive')],[dict(ROW,id='https://ror.org/03yrm5c27')]]:
   with self.assertRaises(ProviderError):u.execute('ror.search',args,lambda *x:{'items':rows})
  self.assertEqual(u.execute('ror.search',args,lambda *x:{'items':[]})['returned_count'],0)
  for a in [{'query':'foo*'},{'query':'foo&all_status=true'},{'query':'foo','limit':11},{'query':'foo','page':2}]:
   with self.assertRaises(Refused):u.validate('ror.search',a)
if __name__=='__main__':unittest.main()
