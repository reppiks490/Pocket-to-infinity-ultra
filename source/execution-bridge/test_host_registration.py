import unittest, threading, copy, json, pathlib, random
from host_registration import LocalAdapter, OneShotRegistry, Rejected
from host_negotiation import declaration_sha256, reconcile

G="mcp__codex_apps__github_get_repo"
S="mcp__codex_apps__github_search_repositories"
TARGET="octocat/Hello-World"
def decl(n,v=1):return "declare const tools: { "+n+"(args: { version: "+str(v)+"; }): Promise<CallToolResult>; };"
def row(n=G,v=1):return {"name":n,"declaration":decl(n,v)}
def digest(n=G,v=1):return declaration_sha256(n,decl(n,v))
def public(name=TARGET,visibility="public"):
 return {"structuredContent":{"repository_full_name":name,"visibility":visibility,"default_branch":"master","archived":False,"permissions":{"admin":False}}}
class TestOneShot(unittest.TestCase):
 def setUp(self):
  self.now=1000;self.calls=[]
  self.info={"session_id":"session-A","generation":"g1","connection":"OWNER_CONNECTED","declarations":[row(),row(S)]}
  self.result=public()
  self.reg=OneShotRegistry(clock=lambda:self.now)
  self.adapter=LocalAdapter("adapter-A","session-A",lambda:copy.deepcopy(self.info),self.invoke)
  self.reg.register(self.adapter)
 def invoke(self,name,args):
  self.calls.append((name,args));return self.result
 def review(self,**kw):
  args={"adapter_id":"adapter-A","tool":G,"target":TARGET,"reviewed_fingerprint":digest(),**kw}
  return self.reg.request_review(**args)
 def approve(self,r,**kwargs):
  return self.reg.approve_local(r["review_id"],r["review_sha256"],**({"explicitly_confirmed":True}|kwargs))
 def execute(self,r):return self.reg.execute_once(r["review_id"],r["review_sha256"])
 def test_positive_exact_one_shot(self):
  r=self.review();self.assertEqual(r["status"],"REVIEW_REQUIRED");self.assertFalse(self.calls)
  self.assertEqual(self.execute(r)["status"],"REFUSED")
  self.assertEqual(self.approve(r)["status"],"APPROVED_ONCE");self.assertFalse(self.calls)
  out=self.execute(r);self.assertEqual(out["status"],"HOST_CALLBACK_SUCCEEDED")
  self.assertEqual(self.calls,[(G,{"repository_full_name":TARGET})]);self.assertFalse(out["verified_provider_execution"])
  self.assertFalse(out["automatic_fallback"]);self.assertNotIn("permissions",out["result"])
  self.assertEqual(self.execute(r)["status"],"REFUSED");self.assertEqual(len(self.calls),1)
 def test_explicit_approval_and_digest(self):
  r=self.review()
  for value in (False,1,"true",None):
   with self.assertRaises(Rejected):self.approve(r,explicitly_confirmed=value)
  with self.assertRaises(Rejected):self.reg.approve_local(r["review_id"],"0"*64,explicitly_confirmed=True)
  self.assertEqual(self.execute(r)["status"],"REFUSED");self.assertFalse(self.calls)
 def test_disconnected_wrong_session_duplicate_missing(self):
  for changes in ({"connection":"NOT_CONNECTED"},{"session_id":"session-B"},{"declarations":[row(),row()]},{"declarations":[]},{"generation":"bad\nvalue"}):
   original=copy.deepcopy(self.info);self.info.update(changes)
   with self.assertRaises(Rejected):self.review()
   self.info=original
  self.assertFalse(self.calls)
 def test_generation_drift_even_same_schema_refuses(self):
  r=self.review();self.approve(r);self.info["generation"]="g2";self.assertEqual(self.execute(r)["status"],"REFUSED");self.assertFalse(self.calls)
 def test_schema_drift_at_approval(self):
  r=self.review();self.info["declarations"][0]=row(G,2)
  with self.assertRaises(Rejected):self.approve(r)
  self.assertEqual(self.execute(r)["status"],"REFUSED");self.assertFalse(self.calls)
 def test_other_schema_change_after_approval_refuses(self):
  r=self.review();self.approve(r);self.info["declarations"][1]=row(S,2);self.assertEqual(self.execute(r)["status"],"REFUSED");self.assertFalse(self.calls)
 def test_expiry_and_clock_rollback(self):
  r=self.review(ttl=1);self.approve(r);self.now=1001;self.assertEqual(self.execute(r)["status"],"REFUSED")
  self.now=999;self.assertEqual(self.execute(r)["status"],"REFUSED");self.assertFalse(self.calls)
 def test_revocation_reconnect_and_changed_registration(self):
  r=self.review();self.approve(r);self.reg.disconnect("adapter-A");self.reg.register(self.adapter)
  self.assertEqual(self.execute(r)["status"],"REFUSED");self.assertFalse(self.calls)
 def test_explicit_revoke(self):
  r=self.review();self.approve(r);self.reg.revoke(r["review_id"]);self.assertEqual(self.execute(r)["status"],"REFUSED")
 def test_fallback_discovery_never_dispatches(self):
  x=self.reg.fallback_hint(G);self.assertEqual(x["public_route"],"github.repository")
  self.assertFalse(x["equivalent"]);self.assertFalse(x["authorized"]);self.assertFalse(x["automatic_dispatch"])
  self.assertFalse(self.calls)
 def test_scope_and_wrong_fingerprint(self):
  for args in ({"target":"other/repo"},{"tool":"mcp__codex_apps__github_delete_file"},{"reviewed_fingerprint":"0"*64},{"ttl":301},{"ttl":True}):
   with self.assertRaises(Rejected):self.review(**args)
  self.assertFalse(self.calls)
 def test_callback_failure_consumes(self):
  r=self.review();self.approve(r);self.result={"isError":True}
  out=self.execute(r);self.assertEqual(out["status"],"HOST_CALLBACK_FAILED");self.assertTrue(out["attempted"])
  self.assertEqual(self.execute(r)["status"],"REFUSED");self.assertEqual(len(self.calls),1)
 def test_private_output_refused(self):
  r=self.review();self.approve(r);self.result=public(visibility="private")
  out=self.execute(r);self.assertEqual(out["status"],"HOST_CALLBACK_FAILED");self.assertNotIn("result",out)
 def test_duplicate_adapter_no_replacement(self):
  with self.assertRaises(Rejected):self.reg.register(self.adapter)
 def test_concurrent_claim_exactly_once(self):
  r=self.review();self.approve(r);barrier=threading.Barrier(17);outs=[]
  def worker():
   barrier.wait();outs.append(self.execute(r)["status"])
  threads=[threading.Thread(target=worker) for _ in range(16)]
  for t in threads:t.start()
  barrier.wait()
  for t in threads:t.join(2);self.assertFalse(t.is_alive())
  self.assertEqual(outs.count("HOST_CALLBACK_SUCCEEDED"),1);self.assertEqual(outs.count("REFUSED"),15);self.assertEqual(len(self.calls),1)
 def test_clock_advanced_during_snapshot(self):
  def slow():
   self.now+=2;return copy.deepcopy(self.info)
  self.reg.disconnect("adapter-A");self.reg.register(LocalAdapter("adapter-A","session-A",slow,self.invoke))
  with self.assertRaises(Rejected):self.review(ttl=1)
 def test_reentrant_disconnect_on_snapshot(self):
  state={"go":False}
  def snap():
   if state["go"]:self.reg.disconnect("adapter-A")
   return copy.deepcopy(self.info)
  self.reg.disconnect("adapter-A");self.reg.register(LocalAdapter("adapter-A","session-A",snap,self.invoke))
  r=self.review();self.approve(r);state["go"]=True
  self.assertEqual(self.execute(r)["status"],"REFUSED");self.assertFalse(self.calls)
 def test_capacity_and_expiry_prune(self):
  rs=[self.review(ttl=1) for _ in range(128)]
  with self.assertRaises(Rejected):self.review()
  self.now+=1
  self.assertEqual(self.review()["status"],"REVIEW_REQUIRED");self.assertFalse(self.calls)
 def test_random_200_interleavings(self):
  rng=random.Random(702)
  for _ in range(200):
   self.setUp();r=self.review();approved=False;consumed=False;invalid=False
   for op in (rng.choice(["approve","execute","expire","drift","disconnect","revoke"]) for _ in range(10)):
    if op=="approve":
     if not approved and not invalid:
      self.approve(r);approved=True
     else:
      with self.assertRaises(Rejected):self.approve(r)
    elif op=="execute":
     out=self.execute(r)
     if approved and not invalid and not consumed:
      self.assertEqual(out["status"],"HOST_CALLBACK_SUCCEEDED");consumed=True
     else:self.assertEqual(out["status"],"REFUSED")
    elif op=="expire":self.now=1201;invalid=True
    elif op=="drift":self.info["generation"]="changed";invalid=True
    elif op=="disconnect":self.reg.disconnect("adapter-A");invalid=True
    elif op=="revoke":self.reg.revoke(r["review_id"]);invalid=True
   self.assertLessEqual(len(self.calls),1)
if __name__=="__main__":unittest.main()
