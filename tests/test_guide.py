"""Adversarial and recovery cases for the local MCP guide and result views."""
import copy
import json
from pathlib import Path
import shutil
import sys
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from orbit import recipes
from orbit.brief import concise,readback
from orbit.catalog import Catalog
from orbit.flow import Runner
from orbit.guide import Guide
from orbit.pilot import Service
from ultra.common import encode,digest,parse,Refusal


class Planner(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=Catalog()
        cls.examples=json.loads((ROOT/"examples/orbit-inputs.json").read_bytes())

    def setUp(self):
        self.s=Service(self.c)

    def plan(self,**changes):
        args=dict(task="Help me choose the least regret among uncertain scenarios",
                  inputs=self.examples["scenario_choice"])
        args.update(changes)
        return self.s.tool("pocket_guide",args)

    def apply(self,p,**changes):
        args=dict(plan_sha256=p["plan_sha256"],request_id="request1",execute_authorized=True)
        args.update(changes)
        return self.s.tool("pocket_apply",args)

    def test_planning_never_executes_or_substitutes_missing_inputs(self):
        with patch.object(self.c,"execute",side_effect=AssertionError("Planning executed")):
            for name,fields in self.examples.items():
                q=self.plan(task=recipes.RECIPES[name][0],inputs=fields)
                if not all(self.c.entries[x["route"]]["available"] for x in recipes.RECIPES[name][2]()[0]):
                    self.assertEqual(q["status"],"RUNTIME_REQUIRED")
                    continue
                self.assertEqual(q["status"],"PLANNED",name)
                self.assertEqual(q["focus"],"recipe."+name)
                self.assertEqual(q["executed"],0)
                direct=self.s.runner.plan(recipes.prepare(name,fields))
                self.assertEqual(q["plan_sha256"],direct["plan_sha256"])
                self.assertEqual(len(q["steps"]),len(direct["steps"]))
            missing=self.plan(inputs={})
            self.assertEqual(missing["status"],"NEEDS_INPUT")
            self.assertEqual(missing["missing"],{"payoffs":"array","counts":"array"})
            self.assertNotIn("example",missing)

    def test_unknown_generic_ambiguous_and_external(self):
        for task in ["do it","Please just do it","zyxqvwtkjp"]:
            self.assertEqual(self.plan(task=task,inputs={})["status"],"NO_MATCH")
        unclear=self.plan(task="resize a png image and make a contact sheet of photos",inputs={})
        self.assertEqual(unclear["status"],"CHOOSE")
        self.assertGreaterEqual(len(unclear["candidates"]),2)
        for task in ["send my entire quarterly report by email","Calculate totals then upload these rows",
                     "buy a ticket","please publish this and delete the files","execute trades with this forecast"]:
            response=self.plan(task=task,focus="scenario_choice")
            self.assertEqual(response["status"],"EXTERNAL_ACTION")
            self.assertNotIn("plan_sha256",response)
        self.assertEqual(self.plan(task="compare regret scenarios without uploading")["status"],"PLANNED")

    def test_contract_errors_disclose_only_known_field_names(self):
        invalid=self.plan(focus="scenario_choice",inputs={"payoffs":"private value","privateKey":[]})
        self.assertEqual(invalid["status"],"INVALID_INPUT")
        self.assertNotIn(b"private",encode(invalid))
        self.assertEqual(invalid["unexpected_fields"],1)
        self.assertEqual(invalid["invalid_fields"],["payoffs"])
        self.assertEqual(self.plan(focus="text.reading_estimate",
            inputs={"text":"private text","words_per_minute":True})["status"],"INVALID_INPUT")
        for changes in [dict(task=""),dict(task="a"*513),dict(focus="missing"),
                        dict(budget=True),dict(budget=80),dict(budget=65537),dict(inputs=[]),
                        dict(inputs={"x":"z"*400000}),dict(inputs={str(i):1 for i in range(129)})]:
            with self.assertRaises(Refusal):
                self.plan(**changes)

    def test_no_node_keeps_alternatives_discoverable(self):
        with patch("offline_cli.node_runtime",return_value=None):
            s=Service(Catalog())
            result=s.tool("pocket_guide",dict(task="process.variants",inputs={}))
            self.assertEqual(result["status"],"RUNTIME_REQUIRED")
            self.assertIn("Atlas",result["alternative"])
            self.assertFalse(s.guide.proposals)

    def test_bound_flow_is_immutable_and_plan_is_checked(self):
        inputs=copy.deepcopy(self.examples["scenario_choice"])
        p=self.plan(inputs=inputs,budget=1024)
        self.assertLessEqual(len(encode(p)),1024)
        inputs["payoffs"][0][0]=-20
        other=self.plan(inputs=inputs)
        self.assertNotEqual(other["plan_sha256"],p["plan_sha256"])
        for bad in [False,1,"true",None]:
            with self.assertRaises(Refusal):
                self.apply(p,execute_authorized=bad)
        for changes in [dict(plan_sha256="0"*64),dict(unknown=True),dict(resume="bad"),
                        dict(request_id="a/b"),dict(budget=False)]:
            with self.assertRaises(Refusal):
                self.apply(p,**changes)
        self.assertFalse(self.s.runner.cache)
        response=self.apply(p,budget=65536)
        self.assertEqual(response["result"]["minimax"],[1])
        self.assertFalse(response["replayed"])
        with patch.object(self.c,"execute",side_effect=AssertionError("Replayed computation")):
            self.assertTrue(self.apply(p)["replayed"])
            with self.assertRaises(Refusal):
                self.apply(other)
        proof=self.s.guide.proposals[p["plan_sha256"]]
        proof["payload"]=self.s.guide.proposals[other["plan_sha256"]]["payload"]
        with self.assertRaises(Refusal):
            self.apply(p,request_id="new")

    def test_interruption_and_explicit_resume(self):
        original=self.c.execute
        seen=[]
        def flaky(name,args):
            seen.append(name)
            if len(seen)==2:
                raise KeyboardInterrupt()
            return original(name,args)
        p=self.plan()
        with patch.object(self.c,"execute",side_effect=flaky):
            failed=self.apply(p,budget=1024)
            self.assertEqual(failed["status"],"INTERRUPTED")
            self.assertEqual(failed["verified_prefix"],1)
            with self.assertRaises(Refusal):
                self.apply(p)
            with self.assertRaises(Refusal):
                self.s.guide.result(dict(request_id="request1",result_sha256="0"*64))
            retry=self.apply(p,resume=True)
        self.assertEqual(retry["reused_steps"],1)
        self.assertEqual(seen.count(seen[0]),1)

    def test_plan_expiration_eviction_and_explicit_forget(self):
        clock=[100]
        self.s.guide.clock=lambda:clock[0]
        p=self.plan()
        clock[0]+=600
        with self.assertRaises(Refusal):
            self.apply(p)
        p=self.plan()
        for i in range(13):
            self.plan(task="decision.regret",inputs=dict(payoffs=[[i,2],[3,4]]))
        self.assertLessEqual(len(self.s.guide.proposals),12)
        with self.assertRaises(Refusal):
            self.apply(p)
        p=self.plan()
        result=self.apply(p)
        other=self.plan(task="decision.regret",inputs=dict(payoffs=[[1,2],[3,4]]))
        other_result=self.apply(other,request_id="second")
        clear=self.s.tool("pocket_forget",dict(plan_sha256=p["plan_sha256"]))
        self.assertEqual(clear["records_removed"],1)
        self.assertTrue(clear["proposal_removed"])
        with self.assertRaises(Refusal):
            self.apply(p)
        with self.assertRaises(Refusal):
            self.s.guide.result(dict(request_id="request1",result_sha256=result["result_sha256"]))
        self.assertEqual(self.s.guide.result(dict(request_id="second",result_sha256=other_result["result_sha256"]))["status"],"READ")

    def test_explicit_focus_restores_ambiguity(self):
        v=self.plan(task="display a graph",focus="decision.regret",inputs=dict(payoffs=[[1,3],[4,0]]))
        self.assertEqual(v["focus"],"decision.regret")
        self.assertEqual(self.apply(v)["status"],"EXECUTED")

    def test_complete_contract_and_partial_recipe(self):
        matrix=[[3,0],[4,1],[1,6]]
        chosen=self.plan(task="Find the smallest worst case regret across payoff rows",
                         inputs=dict(payoffs=matrix))
        self.assertEqual(chosen["focus"],"decision.regret")
        self.assertEqual(self.apply(chosen)["result"]["value"],3)
        larger=self.plan(task="Rank options and measure the value of information across scenarios",
                         inputs=dict(payoffs=matrix,counts=[[1,2],[3,1]]))
        self.assertEqual(larger["focus"],"recipe.scenario_choice")


class Retrieval(unittest.TestCase):
    def setUp(self):
        self.runner=Runner(None)
        self.value={"large":"😃\n雪"+'a"b\\c𐍈🚀\t'*1200,"exact":-23.5,
                    "numbers":list(range(1400)),"true":True,"nested":{"$input":"static","path":["🤔"]}}
        self.request=dict(request_id="demo",result_sha256=digest(self.value))
        self.body=dict(self.request,status="EXECUTED",plan_sha256="c"*64,steps=[],result=self.value,
                       reused_steps=0,replayed=False)
        self.runner.remember("demo",dict(done=True,plan=self.body["plan_sha256"],payload=encode(self.body)))

    def read(self,**changes):
        payload=dict(self.request,budget=1024)
        payload.update(changes)
        result=readback(self.runner,payload)
        self.assertLessEqual(len(encode(result)),payload["budget"])
        return result

    def test_complete_multibyte_json_reassembly_and_integrity(self):
        for path in [[],["large"],["numbers"],["nested"]]:
            offset=0
            parts=[]
            while offset is not None:
                page=self.read(mode="page",path=path,offset=offset)
                self.assertEqual(page["offset"],offset)
                parts.append(page["json_utf8"])
                if page["next_byte"] is not None:
                    self.assertEqual(page["next_byte"],offset+len(parts[-1].encode()))
                offset=page["next_byte"]
            value=parse("".join(parts))
            self.assertEqual(digest(value),page["node_sha256"])
            self.assertEqual(value,self.value if not path else self.value[path[0]])
        with self.assertRaises(Refusal):
            self.read(mode="page",path=["large"],offset=2)

    def test_contract_and_truncated_outline(self):
        self.assertEqual(self.read()["status"],"PARTIAL")
        self.assertEqual(self.read(path=["exact"])["value"],-23.5)
        self.assertEqual(self.read(path=["nested","$input"])["value"],"static")
        short=concise(self.body,1024)
        self.assertLessEqual(len(encode(short)),1024)
        self.assertNotIn("result",short)
        self.assertIn("outline",short)
        self.assertEqual(self.read(mode="receipt")["plan_sha256"],"c"*64)
        c=self.read(mode="check",checks=[
            dict(path=["numbers",0],equals=0),dict(path=["true"],equals=1),
            dict(path=["exact"],min=-24,max=-22),dict(path=["missing"],equals=True),
            dict(path=["large"],sha256=digest(self.value["large"]))])
        self.assertFalse(c["passed"])
        self.assertEqual(c["failed"],[1,3])
        for bad in [dict(path=[True]),dict(path=["numbers",-1]),dict(path=["unknown"]),
                    dict(mode="page",offset=2**50),dict(offset=0),dict(mode="receipt",path=["exact"]),
                    dict(mode="check",checks=[]),dict(mode="predict"),dict(budget=None),
                    dict(result_sha256="f"*64),dict(request_id="other")]:
            with self.assertRaises(Refusal):
                self.read(**bad)

    def test_corrupt_cache_never_yields_partial_data(self):
        entry=self.runner.cache["demo"]
        entry["payload"]=b"{}"
        with self.assertRaises(Refusal):
            self.read()


if __name__=="__main__":
    unittest.main()
