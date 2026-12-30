"""Ordinary local fixtures for complete GitHub read receipts. No network."""
import unittest,copy
from pocket_executor import Executor,digest
HEAD='a'*40;BASE='b'*40
REPO='owner/project'
pr={'number':7,'state':'open','title':'Example change','draft':False,'merged':False,'mergeable':None,'head':{'sha':HEAD},'base':{'sha':BASE,'repo':{'full_name':'Owner/Project','private':False}}}
repo={'full_name':'Owner/Project','private':False,'default_branch':'main'}
commit={'sha':HEAD,'commit':{'message':'Example metadata'}}
def delkey(obj,key):
 x=copy.deepcopy(obj);x.pop(key);return x
cases=[
 ('github.repository',{'repo':REPO},repo,True),
 ('github.repository',{'repo':REPO},delkey(repo,'full_name'),False),
 ('github.repository',{'repo':REPO},{**repo,'full_name':'owner/other'},False),
 ('github.repository',{'repo':REPO},{**repo,'private':None},False),
 ('github.repository',{'repo':REPO},{**repo,'private':True},False),
 ('github.pull_request',{'repo':REPO,'number':7},pr,True),
 ('github.pull_request',{'repo':REPO,'number':7},{**pr,'number':8},False),
 ('github.pull_request',{'repo':REPO,'number':7},delkey(pr,'base'),False),
 ('github.pull_request',{'repo':REPO,'number':7},{**pr,'head':{'sha':'missing'}},False),
 ('github.pull_request',{'repo':REPO,'number':7},{**pr,'base':{'sha':BASE,'repo':{'full_name':'owner/other','private':False}}},False),
 ('github.pull_request',{'repo':REPO,'number':7},{**pr,'base':{'sha':BASE,'repo':{'full_name':'owner/project','private':True}}},False),
 ('github.pull_request',{'repo':REPO,'number':7},delkey(pr,'merged'),False),
 ('github.pull_request',{'repo':REPO,'number':7},{**pr,'merged':None},False),
 ('github.pull_request',{'repo':REPO,'number':7},{**pr,'state':'unknown'},False),
 ('github.pull_request',{'repo':REPO,'number':7},{**pr,'mergeable':'unknown'},False),
 ('github.pull_request',{'repo':REPO,'number':7},{**pr,'state':'closed','merged':True,'mergeable':None},True),
 ('github.commit',{'repo':REPO,'ref':HEAD},commit,True),
 ('github.commit',{'repo':REPO,'ref':HEAD},{**commit,'sha':BASE},False),
 ('github.commit',{'repo':REPO,'ref':'main'},commit,True),
 ('github.commit',{'repo':REPO,'ref':HEAD},delkey(commit,'sha'),False),
 ('github.commit',{'repo':REPO,'ref':HEAD},delkey(commit,'commit'),False),
 ('github.pull_request',{'repo':REPO,'number':7},{**pr,'merged':True},False),
]
class IdentityTests(unittest.TestCase):
 def test_complete_read_receipts(self):
  for route,args,body,good in cases:
   with self.subTest(route=route,good=good,body=body):
    calls=[];e=Executor(lambda url,*_:calls.append(url) or body)
    r=e.run(route,args,'plan');self.assertEqual(r['status'],'READY_TO_TEST');self.assertEqual(calls,[])
    r=e.run(route,args,'execute');self.assertEqual(len(calls),1);self.assertTrue(r['attempted'])
    self.assertEqual(r['status'],'EXECUTED' if good else 'PROVIDER_FAILED')
    if good:self.assertEqual(r['result_sha256'],digest(r['result']))
    else:self.assertNotIn('result',r);self.assertNotIn('result_sha256',r)
if __name__=='__main__':unittest.main()
