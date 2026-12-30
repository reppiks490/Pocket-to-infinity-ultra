"""Ordinary ClinicalTrials.gov projected registration data, no network."""
import copy,unittest
from universe_rest import execute,validate
from pocket_executor import ProviderError,Refused
R='clinicaltrials.study';A={'nct_id':'NCT04368728'}
def fixture():
 return {'protocolSection':{'identificationModule':{'nctId':A['nct_id'],'briefTitle':'Example registration','officialTitle':'Not selected'},'statusModule':{'overallStatus':'COMPLETED'},'designModule':{'studyType':'INTERVENTIONAL','enrollmentInfo':{'count':25}},'conditionsModule':{'conditions':['Example condition']}}}
class TrialIdentity(unittest.TestCase):
 def test_valid_and_projection(self):
  r=execute(R,validate(R,A),lambda *a:fixture());self.assertEqual(r['records']['protocolSection.identificationModule.nctId'],A['nct_id']);self.assertEqual(r['returned_count'],1)
  self.assertNotIn('officialTitle',str(r));self.assertNotIn('resultsSection',str(r))
 def test_missing_or_wrong_requested_identity_refused(self):
  for ident in ('NCT00000001',None,123,'nct04368728'):
   f=fixture();f['protocolSection']['identificationModule']['nctId']=ident
   with self.subTest(ident=ident),self.assertRaises(ProviderError):execute(R,validate(R,A),lambda *a:f)
  f=fixture();del f['protocolSection']['identificationModule']['nctId']
  with self.assertRaises(ProviderError):execute(R,validate(R,A),lambda *a:f)
 def test_empty_or_wrong_title_refused(self):
  for title in ('',' ',None,42,['Title']):
   f=fixture();f['protocolSection']['identificationModule']['briefTitle']=title
   with self.subTest(title=title),self.assertRaises(ProviderError):execute(R,validate(R,A),lambda *a:f)
  f=fixture();del f['protocolSection']['identificationModule']['briefTitle']
  with self.assertRaises(ProviderError):execute(R,validate(R,A),lambda *a:f)
 def test_optional_metadata_absent_not_invented(self):
  f=fixture();f['protocolSection']={'identificationModule':f['protocolSection']['identificationModule']}
  r=execute(R,validate(R,A),lambda *a:f)
  self.assertEqual(set(r['records']),{'protocolSection.identificationModule.nctId','protocolSection.identificationModule.briefTitle'})
 def test_input_validation(self):
  for bad in ('NCT123','nct04368728','NCT04368728/'):
   with self.assertRaises(Refused):validate(R,{'nct_id':bad})
if __name__=='__main__':unittest.main()
