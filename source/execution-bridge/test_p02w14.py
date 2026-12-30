import unittest
from pocket_executor import ProviderError,Refused
import universe_rest as rest
A='hackernews.feed_ids';B='hackernews.story_metadata'
class HackerNews(unittest.TestCase):
 def test_feed(self):
  a=rest.validate(A,dict(feed='topstories',limit=2));seen=[];r=rest.execute(A,a,lambda url,accept:(seen.append(url) or [5,3,9]))
  self.assertEqual(seen,['https://hacker-news.firebaseio.com/v0/topstories.json']);self.assertEqual(r['records'],[dict(id=5,feed='topstories',rank=1),dict(id=3,feed='topstories',rank=2)])
  for raw in [[5,5],['5'],[True],[-1],None,{'id':3},list(range(1,502))]:
   with self.assertRaises(ProviderError):rest.execute(A,a,lambda *z:raw)
  self.assertEqual(rest.execute(A,a,lambda *z:[])['returned_count'],0)
  for feed in ['item','user','updates','https://example.org']:
   with self.assertRaises(Refused):rest.validate(A,dict(feed=feed))
 def test_item(self):
  a=rest.validate(B,dict(id=8863));raw={'id':8863,'type':'story','title':'Example title','time':1200000000,'score':0,'descendants':0,'by':'omit','text':'omit','kids':[123],'url':'https://example.org'}
  seen=[];r=rest.execute(B,a,lambda url,accept:(seen.append(url) or raw))
  self.assertEqual(seen,['https://hacker-news.firebaseio.com/v0/item/8863.json']);self.assertEqual(r['records'],dict(id=8863,type='story',title='Example title',time=1200000000,score=0,descendants=0,discussion_url='https://news.ycombinator.com/item?id=8863'))
  for q in [None,{**raw,'id':8864},{**raw,'type':'comment'},{**raw,'deleted':True},{**raw,'dead':True},{**raw,'time':'1200000000'},{**raw,'title':''},{**raw,'score':-1},{**raw,'descendants':True}]:
   with self.assertRaises(ProviderError):rest.execute(B,a,lambda *z:q)
  job={k:v for k,v in raw.items() if k not in ('score','descendants')};job['type']='job';r=rest.execute(B,a,lambda *z:job);self.assertEqual(r['records']['type'],'job');self.assertNotIn('score',r['records'])
