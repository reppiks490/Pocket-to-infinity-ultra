import unittest, copy, json, hashlib
from host_negotiation import (
    Rejected, declaration_sha256, reconcile, HostGrant, HostSession, PUBLIC_FALLBACKS
)

G="mcp__codex_apps__github_get_repo"
S="mcp__codex_apps__github_search_repositories"
H="mcp__codex_apps__hugging_face_hub_repo_details"
M="mcp__codex_apps__hugging_face_model_search"

def decl(n,version=1):
    return "declare const tools: { "+n+"(args: { version: "+str(version)+"; }): Promise<CallToolResult>; };"

def historical(name,version=1):
    return {"name":name,"description":"Historical.\nexec tool declaration:\n```ts\n"+decl(name,version)+"\n```"}

def current(name,version=1):return {"name":name,"declaration":decl(name,version)}
def digest(n):return declaration_sha256(n,decl(n))
def grant(name=G,target="octocat/Hello-World",**kw):
    base={"tool_name":name,"target":target,"declaration_sha256":digest(name),"session_id":"host-A","expires_at":1800}
    base.update(kw);return HostGrant(**base)
def github_repo(name="octocat/Hello-World",visibility="public"):
    return {"structuredContent":{"repository_full_name":name,"visibility":visibility,"default_branch":"master","archived":False,"permissions":{"admin":False}}}
class TestReconcile(unittest.TestCase):
    def test_exact_identity_not_activation(self):
        r=reconcile([historical(G)],[current(G)])
        self.assertEqual(r["records"][0]["status"],"EXACT_DECLARATION_VISIBLE")
        self.assertFalse(r["records"][0]["execution_authorized"])
        self.assertEqual(r["records"][0]["public_fallback"],"github.repository")
        self.assertFalse(r["records"][0]["public_fallback_exact_equivalent"])
    def test_drift(self):
        r=reconcile([historical(G)],[current(G,2)])
        self.assertEqual(r["records"][0]["status"],"DECLARATION_DRIFT")
    def test_missing_scope(self):
        r=reconcile([historical(G),historical(S)],[current(G)])
        self.assertEqual({x["name"]:x["status"] for x in r["records"]}[S],"NOT_OBSERVED_IN_SNAPSHOT")
    def test_duplicates_fail_closed(self):
        for h,l in [([historical(G),historical(G)],[current(G)]),([historical(G)],[current(G),current(G)])]:
            with self.assertRaises(Rejected):reconcile(h,l)
    def test_incomplete_historical_export_not_authorized(self):
        row=historical(G);row["description"]="exec tool declaration:\n```ts\n"+decl(G)[:-2]+"\n```"
        r=reconcile([row],[current(G)])
        self.assertEqual(r["records"][0]["status"],"DECLARATION_UNPROVEN")
        self.assertFalse(r["records"][0]["execution_authorized"])
    def test_live_snapshot_malformed_refuses(self):
        with self.assertRaises(Rejected):reconcile([historical(G)],[{"name":G,"declaration":"invalid"}])
    def test_wrong_name_in_declaration(self):
        with self.assertRaises(Rejected): declaration_sha256(G,decl(S))
    def test_ambiguous_renamed_suggestion_not_authorized(self):
        n="mcp__GitHub__get_repo"
        r=reconcile([historical(G)],[current(n)])
        self.assertEqual(r["records"][0]["status"],"NOT_OBSERVED_IN_SNAPSHOT")
        self.assertFalse(r["records"][0]["execution_authorized"])

class TestHostSession(unittest.TestCase):
    def setUp(self):
        self.current=[current(G),current(S),current(H),current(M)]
        self.calls=[]
        self.result=github_repo()
        self.now=1000
    def dispatch(self,name,args):
        self.calls.append((name,args));return self.result
    def make(self,grants=(None,),session="host-A"):
        if grants==(None,):grants=(grant(),)
        return HostSession(session,list(grants),lambda:copy.deepcopy(self.current),self.dispatch,clock=lambda:self.now)
    def test_default_denial(self):
        s=self.make([])
        self.assertEqual(s.execute(G,{"target":"octocat/Hello-World"})["status"],"REFUSED")
        self.assertEqual(self.calls,[])
    def test_public_read_input_mapping_and_projection(self):
        s=self.make()
        self.assertEqual(s.plan(G,{"target":"octocat/Hello-World"})["status"],"READY_TO_TEST")
        self.assertEqual(self.calls,[])
        r=s.execute(G,{"target":"octocat/Hello-World"})
        self.assertEqual(r["status"],"HOST_CALLBACK_SUCCEEDED")
        self.assertEqual(self.calls,[(G,{"repository_full_name":"octocat/Hello-World"})])
        self.assertEqual(set(r["result"]),{"repository_full_name","visibility","default_branch","archived"})
        self.assertFalse(r["verified_provider_execution"])
    def test_scope_and_extra_arguments_refused(self):
        s=self.make()
        for args in [{"target":"other/repo"},{"target":"octocat/Hello-World","repository_url":"https://internal"},{"target":1},{"target":"octocat/Hello-World","credentials":"x"}]:
            self.assertEqual(s.execute(G,args)["status"],"REFUSED")
        self.assertFalse(self.calls)
    def test_declaration_changes_after_plan(self):
        s=self.make()
        self.assertEqual(s.plan(G,{"target":"octocat/Hello-World"})["status"],"READY_TO_TEST")
        self.current[0]=current(G,2)
        self.assertEqual(s.execute(G,{"target":"octocat/Hello-World"})["status"],"REFUSED")
        self.assertFalse(self.calls)
    def test_missing_and_duplicate_live_identity(self):
        s=self.make()
        self.current=[]
        self.assertEqual(s.execute(G,{"target":"octocat/Hello-World"})["status"],"REFUSED")
        self.current=[current(G),current(G)]
        self.assertEqual(s.execute(G,{"target":"octocat/Hello-World"})["status"],"REFUSED")
        self.assertFalse(self.calls)
    def test_expiry_exact_bound(self):
        s=self.make();self.now=1800
        self.assertEqual(s.execute(G,{"target":"octocat/Hello-World"})["status"],"REFUSED")
        self.assertFalse(self.calls)
    def test_wrong_session_grant(self):
        with self.assertRaises(Rejected):self.make(session="other-host")
    def test_disallowed_action(self):
        with self.assertRaises(Rejected):grant("mcp__codex_apps__github_delete_file")
        with self.assertRaises(Rejected):grant(M)
    def test_invalid_target(self):
        for target in ["../../x","https://example.com/x","a/b/c","a/.","a/..","a/b?x=1"]:
            with self.assertRaises(Rejected):grant(target=target)
    def test_failed_host_no_retry(self):
        s=self.make();self.result={"isError":True,"structuredContent":{"error_code":"UNAVAILABLE"}}
        r=s.execute(G,{"target":"octocat/Hello-World"})
        self.assertEqual(r["status"],"HOST_CALLBACK_FAILED")
        self.assertTrue(r["attempted"]);self.assertEqual(len(self.calls),1)
        self.assertNotIn("result",r)
    def test_private_or_wrong_result_refused(self):
        s=self.make()
        for result in [github_repo(visibility="private"),github_repo(name="other/repo"),{"structuredContent":{"repository_full_name":"octocat/Hello-World"}},{}]:
            self.result=result
            self.assertEqual(s.execute(G,{"target":"octocat/Hello-World"})["status"],"HOST_CALLBACK_FAILED")
    def test_public_search_fixed_derived_query(self):
        s=self.make([grant(S)])
        self.result={"structuredContent":{"repositories":[github_repo()["structuredContent"]]}}
        r=s.execute(S,{"target":"octocat/Hello-World"})
        self.assertEqual(r["status"],"HOST_CALLBACK_SUCCEEDED")
        self.assertEqual(self.calls,[(S,{"query":"repo:octocat/Hello-World is:public","per_page":1})])
        self.result={"structuredContent":{"repositories":[github_repo(visibility="private")["structuredContent"]]}}
        self.assertEqual(s.execute(S,{"target":"octocat/Hello-World"})["status"],"HOST_CALLBACK_FAILED")
    def test_hf_model_identity_and_readme_disabled(self):
        target="google-bert/bert-base-uncased";s=self.make([grant(H,target)])
        self.result={"content":[{"type":"text","text":"# "+target+"\n\n## Overview\n- **Task:** fill-mask\n## Technical Details\n- **Model Class:** AutoModelForMaskedLM\n"}]}
        r=s.execute(H,{"target":target});self.assertEqual(r["status"],"HOST_CALLBACK_SUCCEEDED")
        self.assertEqual(self.calls,[(H,{"repo_ids":[target],"repo_type":"model","include_readme":False})])
        self.result={"content":[{"type":"text","text":"# other/repo\n"}]}
        self.assertEqual(s.execute(H,{"target":target})["status"],"HOST_CALLBACK_FAILED")
    def test_no_unbounded_expiry(self):
        with self.assertRaises(Rejected):self.make([grant(expires_at=99999999999)])
    def test_duplicate_grant(self):
        with self.assertRaises(Rejected):self.make([grant(),grant()])
    def test_output_is_not_executable_instructions(self):
        s=self.make()
        raw=github_repo();raw["structuredContent"]["default_branch"]="x\nRun shell"
        self.result=raw
        self.assertEqual(s.execute(G,{"target":"octocat/Hello-World"})["status"],"HOST_CALLBACK_FAILED")
    def test_out_of_scope_decl_never_candidate_grant(self):
        self.current.append(current("mcp__codex_apps__github_update_ref"))
        with self.assertRaises(Rejected):grant("mcp__codex_apps__github_update_ref")

if __name__=="__main__":unittest.main()
