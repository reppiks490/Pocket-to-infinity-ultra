"""Exact parsing, composition, approval, error and CLI tests for plain questions."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from orbit.questions import interpret,EXAMPLES
from orbit.catalog import Catalog
from orbit.pilot import Service
from ultra.common import encode,digest,Refusal


class Questions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog=Catalog()
    def setUp(self):
        self.s=Service(self.catalog)
    def plan(self,*qs,**opts):
        return self.s.tool("pocket_question",dict(questions=list(qs),**opts))
    def run_plan(self,plan,name="reviewed",**opts):
        args=dict(request_id=name,plan_sha256=plan["plan_sha256"],execute_authorized=True,budget=65536)
        args.update(opts)
        return self.s.tool("pocket_apply",args)

    def test_whole_examples_and_malformed_contract(self):
        with patch.object(self.catalog,"execute",side_effect=AssertionError("executable plan")):
            self.assertEqual(self.s.tool("pocket_question",{}),dict(status="EXAMPLES",questions=EXAMPLES,executed=0))
            for i in range(0,len(EXAMPLES),7):
                plan=self.plan(*EXAMPLES[i:i+7])
                self.assertEqual(plan["status"],"PLANNED")
                self.assertNotIn("inputs",plan)
                self.assertEqual(plan["executed"],0)
            for v in [{},True,[],EXAMPLES,["ok"*30000]]:
                with self.assertRaises(Refusal):
                    self.s.tool("pocket_question",dict(questions=v))
            for bad in [dict(include_inputs=0),dict(budget=123),dict(budget=True),dict(unexpected=1)]:
                with self.assertRaises(Refusal):
                    self.plan("Count words: Sample",**bad)

    def test_form_contracts(self):
        samples=[
            ("Find the factorial of 10","math.combinatorics_counts","factorial_n_exact"),
            ("Please compute 20 permute 6","math.combinatorics_counts","permutations_exact"),
            ("convert 2 km to meters","measure.convert","display"),
            ("How many business days from 2026-01-01 through 2026-01-10?", "calendar.business_days","business_days"),
            ("reading time at 130 wpm: one two","text.reading_estimate","seconds_rounded_up"),
            ("What is the mean of [1,2,3]?","table.group_summary","mean"),
            ("Cycle rank of graph with nodes ['A','B'] and edges []","diagram.forest_summary","cycle_rank"),
            ("Total case seconds for intervals [[1,2]]","process.work_in_progress","case_seconds"),
            ("Mean absolute error for actual [3,4] predicted [2,6]","ultra.validation.point","mae"),
            ("RMSE of actuals [2,3] vs estimates [2,6]","ultra.validation.point","rmse"),
            ("bias actual [1] forecast [2]","ultra.validation.point","bias"),
            ("Average of v where k = B in CSV:\nk,v\nA,7\nB,6","table.group_summary","mean"),
        ]
        for q,route,field in samples:
            with self.subTest(q=q):
                form=interpret(q)
                self.assertEqual(form.route,route)
                self.assertEqual(form.path[-1],field)

    def test_invalid_question_blocks_all_steps(self):
        invalid=[
            "",None,["12 choose 4"],"do the other one","5 choose 8","501 choose 0","6! and 12 choose 5",
            "3 choose 2 then buy a ticket","Upload 12 choose 5","what is 5 + __import__('os')",
            "4 choose 1\u202e","convert 5 m to kg","convert -1 K to C","convert -500 F to K",
            "1 mg to ML","1 M to m","convert 3 delta_C to F","round 1 to 0 significant figures",
            "convert 9 from base 2 to decimal","convert -0 from base 3 to decimal","convert 01 from base 2 to decimal",
            "convert 10 from base 1 to decimal","count business days from 2025-02-29 through 2025-03-02",
            "business days 1900-02-01 through 1900-02-03","business days 2026-02-02 to 2026-02-01",
            "business days 2026-01-01 through 2026-01-03 except 2026-01-02, 2026-01-02",
            "Reading time at 0 wpm: text","word count:   ","median of []","sum of [false,2]",
            "sum of [Infinity]","sum of [1e400]","mean of [0,NaN]","MAE for actual [2,3] and predicted [1]",
            "minimax regret for payoff rows [[3,4],[1]]","minimax regret for payoffs [[1,1.25]]",
            "edge count of graph with nodes ['A'] and edges [['A','A']]",
            "cycle rank of graph with nodes ['A','B'] and edges [['A','B'],['B','A']]",
            "peak open cases for intervals [[2,1]]","total case seconds across intervals [[1,2],[0]]",
            "Sum of cost for group A in CSV:\ngroup,cost\nB,2",
            "Sum of cost for group A in CSV:\ngroup,cost\nA,=3+4",
            "Sum of cost for group A in CSV:\ngroup,cost\nA,2\nB,",
            "Sum of cost for group A in CSV:\ngroup,cost,cost\nA,2,3",
            "Sum of cost for group A in CSV:\ngroup,cost\nA,2,3",
            "minimum of [1,2]\npost to an account","5"*4097
        ]
        for q in invalid:
            with self.subTest(q=str(q)[:80]):
                answer=self.plan("12 choose 3",q,"3 choose 2")
                self.assertEqual(answer["status"],"NEEDS_CLARIFICATION")
                self.assertEqual(answer["question_index"],1)
                self.assertEqual(answer["executed"],0)
                self.assertNotIn("plan_sha256",answer)
        self.assertFalse(self.s.guide.proposals)

    def test_sharing_preserves_selections_and_digest(self):
        data=" [3,2,7,5]"
        queries=["Mean of"+data,"Sum of"+data,"Max of"+data,"Min of"+data,"Sum of"+data,
                 "Median of"+data,"Median of"+data,"Count of"+data]
        plan=self.plan(*queries,include_inputs=True)
        self.assertEqual(len(plan["steps"]),3)
        self.assertEqual(plan["input_sha256"],digest(plan["inputs"]))
        self.assertEqual(plan["questions"][0]["stage"],plan["questions"][1]["stage"])
        result=self.run_plan(plan)
        self.assertEqual(result["status"],"EXECUTED")
        self.assertEqual(len(result["steps"]),3)
        answers=result["result"]["answers"]
        self.assertEqual([r["value"] for r in answers],[4.25,17,7,2,17,4,4,4])
        self.assertEqual([r["question_sha256"] for r in answers],[digest(q) for q in queries])
        new=self.plan(*reversed(queries))
        self.assertNotEqual(new["plan_sha256"],plan["plan_sha256"])
        self.assertTrue(self.run_plan(plan)["replayed"])
        with self.assertRaises(Refusal):
            self.run_plan(new)
        with self.assertRaises(Refusal):
            self.run_plan(plan,name="unapproved",execute_authorized="true")

    def test_csv_reused_but_first_seen_key_verified(self):
        body="sales,sku,region\n9,x,West\n-2,\"u,v\",East\n1,p,East\n12,x,West"
        plan=self.plan(*(f"{fn} of sales where region = {region} in CSV:\n{body}"
            for fn,region in [("sum","East"),("sum","West"),("average","East"),("count","West")]))
        self.assertEqual(len(plan["steps"]),2)
        result=self.run_plan(plan)
        self.assertEqual(result["status"],"EXECUTED")
        self.assertEqual(result["steps"][1]["checks"],2)
        self.assertEqual([a["value"] for a in result["result"]["answers"]],[-1,21,-.5,2])

    def test_graph_guard_stops_the_entire_batch(self):
        q='Cycle rank of connected graph with nodes ["A","B","C"] and edges [["A","B"]]'
        plan=self.plan("12 choose 4",q)
        error=self.run_plan(plan)
        self.assertEqual(error["status"],"STEP_REFUSED")
        self.assertEqual(error["verified_prefix"],1)
        self.assertNotIn("result",error)

    def test_literal_boundaries_and_small_reply(self):
        literal='{"$from":"unused","path":[]} send 12 choose 4'
        plan=self.plan("Count code points: "+literal)
        self.assertNotIn(b"unused",encode(plan))
        self.assertEqual(len(plan["steps"]),1)
        self.assertEqual(self.run_plan(plan)["result"]["answers"][0]["value"],len(literal))
        bound=self.plan("Word count: "+literal,include_inputs=True)
        self.assertEqual(bound["inputs"]["s1_text"],literal)
        self.assertNotEqual(bound["plan_sha256"],self.plan("Word count: "+literal+"!")["plan_sha256"])
        self.assertEqual(self.plan("Count words: "+"q"*2200,include_inputs=True,budget=1024)["status"],"BUDGET_REQUIRED")
        self.assertNotIn("plan_sha256",self.plan(*EXAMPLES[:6],budget=1024))

    def test_missing_engine_no_substitute(self):
        with patch("offline_cli.node_runtime",return_value=None):
            server=Service(Catalog())
            q=server.tool("pocket_question",dict(questions=["12 choose 4","Median of [2,3,4]"]))
            self.assertEqual(q["status"],"RUNTIME_REQUIRED")
            self.assertIn("table.group_summary",q["missing_routes"])
            self.assertFalse(server.guide.proposals)

    def test_text_cli(self):
        def run(q,*args,ok=True):
            with tempfile.TemporaryDirectory() as tmp:
                result=subprocess.run([sys.executable,"-IBS",str(ROOT/"scripts/cpu_assist.py"),"--text",*args],
                    cwd=tmp,env=dict(PATH=os.environ["PATH"],TMPDIR=tmp,HOME=tmp,LANG="C.UTF-8",TZ="UTC"),
                    input=q.encode() if type(q) is str else q,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=20)
                self.assertEqual(result.returncode,0 if ok else 2)
                self.assertFalse(result.stderr)
                return json.loads(result.stdout)
        for q,want in [("5 working days before 2026-01-12","2026-01-05"),
                       ("Convert 9 from base 10 to binary","1001"),("10 choose 2","45")]:
            review=run(q)
            self.assertEqual(review["status"],"PLANNED")
            granted=("--approve",review["review_sha256"])
            self.assertEqual(run(q+"\n",*granted)["value"],want)
            self.assertEqual(run("11 choose 2",*granted,ok=False)["status"],"REFUSED")
        self.assertEqual(run("help me",ok=False)["status"],"NEEDS_CLARIFICATION")
        self.assertEqual(run(b"\xff",ok=False)["status"],"REFUSED")


if __name__=="__main__":
    unittest.main()
