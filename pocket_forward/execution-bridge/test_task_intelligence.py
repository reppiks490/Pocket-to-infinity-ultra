"""End-to-end tests use real workflow validation and stub only network transports."""
import hashlib
import unittest
from unittest.mock import patch

from pocket_executor import Executor, ProviderError, Route, canonical, digest
from task_intelligence import run_task

CROSS = {"source_url": "https://api.crossref.org/works/10.1234%2Fa",
         "source_provider": "api.crossref.org", "returned_count": 1,
         "records": {"DOI": "10.1234/a", "title": ["Solar cells"],
                     "published": {"date-parts": [[2022]]}}}
EPMC = {"source_url": "https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=cells",
        "source_provider": "www.ebi.ac.uk", "returned_count": 1,
        "records": [{"id": "84", "source": "MED", "title": "Solar cells",
                     "doi": "10.1234/A", "pubYear": "2023"}]}
PATCH = {"source": ["a", "old"], "diff": ["@@ -1,2 +1,2 @@", " a", "-old", "+new"],
         "expected": ["a", "new"]}


class TaskTests(unittest.TestCase):
    def setUp(self):
        self.network = []
        self.executor = Executor(lambda *args: self.network.append(args))

    def execute(self, goal, inputs, **kwargs):
        return run_task(self.executor, {"goal": goal, "inputs": inputs,
                                        "execute_authorized": True, **kwargs}, "execute")

    def approved_public(self,goal,inputs):
        request={"goal":goal,"inputs":inputs,"permissions":{"allow_public_reads":True}}
        plan=run_task(self.executor,request,"plan")
        self.assertEqual(plan["status"],"TASK_PLANNED",plan)
        self.assertFalse(plan["attempted"])
        request["permissions"]["approved_routes"]=[s["route"] for s in plan["steps"]]
        request["reviewed_workflow_sha256"]=plan["workflow_sha256"]
        request["execute_authorized"]=True
        return run_task(self.executor,request,"execute")

    def test_public_review_hash_binding(self):
        request={"goal":"Check a GitHub repo","inputs":{"repo":"a/b"},"permissions":{"allow_public_reads":True},"execute_authorized":True}
        plan=run_task(self.executor,request,"plan")
        self.assertEqual(plan["status"],"TASK_PLANNED",plan)
        self.assertFalse(plan["attempted"])
        for extra in ({},{"reviewed_workflow_sha256":"0"*64},{"reviewed_workflow_sha256":plan["workflow_sha256"]}):
            out=run_task(self.executor,{**request,**extra},"execute")
            self.assertEqual(out["status"],"TASK_BLOCKED",out)
            self.assertFalse(out["attempted"])
        request["permissions"]["approved_routes"]=[s["route"] for s in plan["steps"]]
        request["reviewed_workflow_sha256"]=plan["workflow_sha256"]
        changed={**request,"inputs":{"repo":"a/c"}}
        self.assertEqual(run_task(self.executor,changed,"execute")["status"],"TASK_BLOCKED")
        self.assertFalse(self.network)

    def test_default_plan_no_dispatch_no_arguments_echo(self):
        out = run_task(self.executor, {"goal": "Debug the failed release using CI logs",
                                       "inputs": {"log": "ERROR unusual-log-content"},
                                       "execute_authorized": True})
        self.assertEqual(out["status"], "TASK_PLANNED", out)
        self.assertFalse(out["attempted"])
        self.assertNotIn(b"unusual-log-content", canonical(out))
        self.assertFalse(self.network or out["receipts"])

    def test_all_or_none(self):
        for perms in ({}, {"allow_public_reads": True, "allow_local_compute": False},
                      {"allow_public_reads": True, "approved_routes": ["github.repository"]}):
            out = self.execute("Debug GitHub build", {"repo": "a/b", "log": "failed"},
                               permissions=perms)
            self.assertEqual(out["status"], "TASK_BLOCKED", out)
            self.assertTrue(out["permission_gates"])
            self.assertFalse(out["attempted"] or self.network or out["receipts"])
        out = run_task(self.executor, {"goal": "Summarize data", "inputs": {"values": [2]}}, "execute")
        self.assertEqual(out["status"], "TASK_BLOCKED")
        self.assertIn("execute_authorized", out["permission_gates"])

    def test_unsafe_or_malformed(self):
        for bad in ({"inputs": {"rows": [{"password": "123"}]}},
                    {"inputs": {"text": "Authorization: Bearer abcdef"}},
                    {"inputs": {"values": [{"$ref": "future", "path": "/x"}]}},
                    {"permissions": {"allow_public_reads": 1}},
                    {"permissions": {"approved_routes": "math.summary"}},
                    {"skills": [{"name": "run", "description": "x", "execute": True}]},
                    {"execute_authorized": "yes"}, {"goal": "x" * 513},
                    {"inputs": {"values": [float("nan")]}}, {"inputs": {"x": b"bad"}},
                    {"inputs": {"checks": [{"step": "summary", "equals": {}}]}}):
            out = run_task(self.executor, {"goal": "Analyze data", **bad}, "execute")
            self.assertEqual(out["status"], "REFUSED", out)
            self.assertFalse(out["attempted"])
        self.assertFalse(self.network)

    def test_catalog_and_unsafe_goals(self):
        for goal, status in (("catalog:skill:debugging", "REFERENCE_ONLY"),
                             ("route:dev.something_unknown", "REFERENCE_ONLY"),
                             ("Send an email after the analysis", "OUT_OF_SCOPE"),
                             ("Push the branch and deploy to production", "OUT_OF_SCOPE"),
                             ("Compute mean without median", "TASK_BLOCKED")):
            out = self.execute(goal, {"values": [1]}, permissions={"allow_public_reads": True})
            self.assertEqual(out["status"], status, out)
            self.assertFalse(out["attempted"] or self.network)

    def test_missing_route_and_invalid_inputs(self):
        del self.executor.routes["math.summary"]
        r = self.execute("Analyze data", {"values": [1, 2]})
        self.assertEqual(r["status"], "TASK_BLOCKED")
        self.assertFalse(r["steps"] or r["receipts"])
        for goal, inputs in [("Create a software app", {}),
                             ("Compute a regression", {"x": [1]}),
                             ("Apply a patch", {"source": ["line"]}),
                             ("Create a document", {"text": []}),
                             ("Research this question", {})]:
            r = self.execute(goal, inputs)
            self.assertEqual(r["status"], "TASK_BLOCKED", r)
            self.assertTrue(r["missing_inputs"] or r["recovery"])
            self.assertFalse(r["attempted"])

    def test_advisory_skill_selection(self):
        out = self.execute("Debug a Python crash", {"log": "ValueError: invalid name"},
                           skills=[{"name": "pdf", "description": "convert documents"},
                                   {"name": "python-debugger", "description": "debug stack traces"}])
        self.assertEqual([s["name"] for s in out["skills"]], ["python-debugger"])
        self.assertEqual(out["status"], "TASK_EXECUTED", out)
        self.assertIn("ValueError", out["artifact"]["draft"])

    def test_patch_and_validation(self):
        r = self.execute("Apply and verify a software patch", PATCH)
        self.assertEqual(r["status"], "TASK_EXECUTED", r)
        self.assertEqual(r["artifact"]["patched_lines"], PATCH["expected"])
        consumer = next(x for x in r["steps"] if x["id"] == "patch_lines")
        self.assertEqual(consumer["depends_on"], ["unified_hunk_parse"])
        bad = self.execute("Debug my patch", {**PATCH, "expected": ["bad"]})
        self.assertEqual(bad["status"], "TASK_PARTIAL", bad)
        self.assertTrue(bad["contradictions"])
        self.assertNotIn("patched_lines", bad["artifact"])

    def test_dependency_findings_and_paths(self):
        out = self.execute("Audit software dependencies and paths",
                           {"installed": [["app", "1.0.0"]], "paths": ["main.py"],
                            "requirements": [["app", "dep", ">=1.0.0"]]})
        self.assertEqual(out["status"], "TASK_EXECUTED", out)
        self.assertEqual(len(out["receipts"]), 2)
        self.assertTrue(out["findings"])

    def test_discovery_vs_clean_state_assertion(self):
        a = {"paths": ["Code/File.js", "Code/file.js", "con.txt"]}
        report = self.execute("Identify path collisions", a)
        self.assertEqual(report["status"], "TASK_EXECUTED", report)
        self.assertIn("con.txt", report["artifact"]["draft"])
        self.assertIn("Code/File.js", report["artifact"]["draft"])
        self.assertTrue(report["findings"])
        verify = self.execute("Verify all paths are portable", a)
        self.assertEqual(verify["status"], "TASK_PARTIAL")
        self.assertTrue(verify["contradictions"])
        a["checks"] = [{"step": "path_portability_audit", "path": "/portable", "equals": True}]
        self.assertEqual(self.execute("Find collisions", a)["status"], "TASK_PARTIAL")


    def test_typed_csv_chain_and_export(self):
        out = self.execute("Analyze and clean a CSV then export CSV",
                           {"csv": "n,group\n1,a\n3,b\n1,a\n",
                            "deduplicate": True, "types": {"n": "integer"},
                            "group": "group", "value": "n"})
        self.assertEqual(out["status"], "TASK_EXECUTED", out)
        self.assertEqual(out["artifact"]["csv"], "n,group\n1,a\n3,b\n")
        self.assertEqual(next(r for r in out["receipts"] if r["id"] == "aggregate")
                         ["result"]["groups"][1]["sum"], 3)
        self.assertTrue(all(s["inputs"] and s["outputs"] for s in out["steps"]))

    def test_mixed_domains_and_checks(self):
        request = {"data": {"values": [1, 2, 3, 90]}, "document": {"text": "Findings"},
                   "project": {"durations": [4, 1], "edges": [[0, 1]]},
                   "checks": [{"step": "summary", "path": "/count", "equals": 4},
                              {"step": "critical_path", "path": "/duration", "equals": 5}]}
        out = self.execute("Analyze data outliers, document results, and schedule project", request)
        self.assertEqual(out["status"], "TASK_EXECUTED", out)
        self.assertIn("24", out["artifact"]["draft"])
        self.assertEqual(set(out["domains"]), {"data", "document", "project"})
        for step in out["receipts"]:
            self.assertEqual(step["result_sha256"], digest(step["result"]))
        request["checks"][0]["equals"] = True
        bad = self.execute("Prepare project report with data", request)
        self.assertEqual(bad["status"], "TASK_PARTIAL", bad)
        self.assertTrue(bad["contradictions"])

    def test_document_assembly_and_revision(self):
        out = self.execute("Prepare a Markdown report", {"title": "Progress",
                            "sections": [{"heading": "Plan", "body": "Ship Monday."}],
                            "old": "Monday", "new": "Tuesday"})
        self.assertEqual(out["status"], "TASK_EXECUTED", out)
        doc = out["artifact"]
        self.assertIn("## Plan", doc["draft"])
        self.assertIn("Ship Tuesday.", doc["draft"])
        self.assertEqual(doc["sha256"], hashlib.sha256(doc["draft"].encode()).hexdigest())
        self.assertEqual(next(r for r in out["receipts"] if r["id"] == "sha256")
                         ["result"]["sha256"], doc["sha256"])

    def test_citation_conflict_stays_visible(self):
        out = self.execute("Research and compare sources", {"results": [CROSS, EPMC]})
        self.assertEqual(out["status"], "TASK_PARTIAL", out)
        self.assertIn("year", str(out["contradictions"]))
        self.assertIn("10.1234/a", out["artifact"]["draft"])
        self.assertIn("Solar cells", out["artifact"]["draft"])
        self.assertIn("supplied", out["artifact"]["draft"].lower())
        self.assertFalse(self.network)

    def test_research_across_named_documents(self):
        data = {"field":"Opening date", "sources":[{"name":"Notice", "text":"Memo\nOpening date: June 5"},
                                                {"name":"Schedule", "text":"Opening date: June 5"}]}
        result = self.execute("Find the opening date and write a report", data)
        self.assertEqual(result["status"], "TASK_EXECUTED", result)
        self.assertIn("Notice, line 2", result["artifact"]["draft"])
        self.assertIn("June 5", result["artifact"]["draft"])
        data["sources"][0]["text"] += "\nOpening date: June 9"
        result = self.execute("Compare dates", data)
        self.assertEqual(result["status"], "TASK_PARTIAL")
        self.assertIn("June 9", result["artifact"]["draft"])
        self.assertTrue(result["contradictions"])
        data["field"] = "Unlisted field"
        result = self.execute("Check the sources", data)
        self.assertEqual(result["status"], "TASK_PARTIAL")
        self.assertFalse(self.network)

    def test_public_dependency_and_no_retry(self):
        calls = []
        def mock(route, args):
            calls.append((route, args))
            if route == "crossref.search":
                raise ProviderError("sensitive internal detail")
            return EPMC
        with patch("universe_rest.execute", mock):
            out = self.approved_public("Research solar cells", {"query": "solar cells"})
        self.assertEqual(out["status"], "TASK_PARTIAL", out)
        self.assertEqual(len(calls), 2)
        self.assertEqual({r["status"] for r in out["receipts"]},
                         {"EXECUTED", "PROVIDER_FAILED", "DEPENDENCY_FAILED"})
        self.assertNotIn(b"sensitive internal detail", canonical(out))
        self.assertIn("retry", str(out["recovery"]).lower())
        self.assertIn("Solar cells", out["artifact"]["draft"])
        self.assertIn("Unreconciled", out["artifact"]["draft"])

    def test_runnable_offline_apps(self):
        for goal, data, expected in (
                ("Build me a task tracker app", {}, '"tracker":true'),
                ("Make a searchable dashboard", {"csv": "aa,b\n2,test\n3,ok\n2,test", "deduplicate": True}, '"aa":"2"')):
            title = "</script><img src=x>"
            out = self.execute(goal, dict(data, title=title))
            self.assertEqual(out["status"], "TASK_EXECUTED", out)
            app = out["artifact"]["html"]
            self.assertNotIn(title, app)
            self.assertEqual(app.count(expected), 1)
            self.assertEqual(hashlib.sha256(app.encode()).hexdigest(), out["artifact"]["html_sha256"])
            self.assertFalse(self.network)
        self.assertEqual(self.execute("Build a dashboard", {})["status"], "TASK_BLOCKED")
        self.assertEqual(self.execute("Build a task tracker with a database", {})["status"], "TASK_PARTIAL")
        self.assertFalse(self.execute("Build a task tracker", {}, permissions={"allow_local_compute": False})["attempted"])

    def test_intent_implied_grouping_and_log_window(self):
        r = self.execute("Total sales by region", {"csv": "Region,Sales\nNE,10\nSE,20\nNE,5"})
        self.assertIn("total 15", r["artifact"]["draft"])
        self.assertEqual(r["steps"][-1]["depends_on"], ["cast_columns"])
        r = self.execute("Debug this", {"log": "line\n"*90 + "TypeError: bad index"})
        self.assertIn("TypeError", r["artifact"]["draft"])

    def test_valid_receipt_for_another_input_cannot_be_reused(self):
        execute = self.executor.run
        def swap(route, arguments, mode="plan"):
            if route == "data.schema_infer" and mode == "execute":
                arguments = {"rows": [{"units": "999"}]}
            return execute(route, arguments, mode)
        with patch.object(self.executor, "run", swap):
            out = self.execute("Build a dashboard", {"csv": "units\n12"})
        self.assertEqual(out["status"], "TASK_PARTIAL")
        self.assertNotIn("html", out["artifact"])
        self.assertEqual([e["step"] for e in out["evidence"]], ["csv_parse"])
        self.assertTrue(out["contradictions"])

    def test_untrusted_receipt_taints_dependent_artifact(self):
        execute = self.executor.run
        def tamper(route, arguments, mode="plan"):
            row = execute(route, arguments, mode)
            if mode == "execute" and route == "text.replace":
                row["result"]["text"] = "forged"
            return row
        with patch.object(self.executor, "run", tamper):
            out = self.execute("Edit a document", {"text": "June", "old": "June", "new": "July"})
        self.assertEqual(out["status"], "TASK_PARTIAL")
        self.assertEqual({r["result_omitted"] for r in out["receipts"]},
                         {"receipt_mismatch", "unverified_dependency"})
        self.assertTrue(out["contradictions"])
        self.assertFalse(out["evidence"])
        self.assertNotIn("draft", out["artifact"])
        self.assertNotIn(b"forged", canonical(out))

    def test_independent_comparison_and_unknown_step(self):
        inputs = {"values": [1, 3, 8], "q": .5, "checks": [
            {"step": "summary", "path": "/median", "other_step": "quantile", "other_path": "/quantile"}]}
        r = self.execute("Check median against quantile", inputs)
        self.assertEqual(r["checks"][0]["status"], "PASS", r)
        self.assertTrue(all(receipt["hash_verified"] for receipt in r["receipts"]))
        inputs["q"] = 1
        r = self.execute("Check median against quantile", inputs)
        self.assertEqual(r["status"], "TASK_PARTIAL")
        self.assertEqual(r["checks"][0]["status"], "MISMATCH")
        inputs["checks"][0]["other_step"] = "unknown"
        r = self.execute("Check median against quantile", inputs)
        self.assertEqual(r["status"], "TASK_BLOCKED")
        self.assertFalse(r["attempted"])

    def test_named_prerequisites_vs_numbered_graph(self):
        r = self.execute("Order the build prerequisites",
                         {"nodes": ["publish", "compile"], "edges": [["compile", "publish"]]})
        self.assertEqual(r["status"], "TASK_EXECUTED", r)
        self.assertEqual(r["receipts"][0]["result"]["order"], ["compile", "publish"])
        r = self.execute("Find shortest path", {"nodes": 2, "edges": [[0, 1, 3]], "start": 0, "end": 1})
        self.assertEqual(r["receipts"][0]["route"], "graph.shortest_path")

    def test_named_durations_and_branched_schedule(self):
        a = {"durations":{"move":5, "close":1, "train":4, "setup":2},
             "edges":[["setup","move"],["setup","train"],["move","close"],["train","close"]]}
        r = self.execute("Schedule this project", a)
        self.assertEqual(r["status"], "TASK_EXECUTED", r)
        self.assertIn("setup → move → close",r["artifact"]["draft"])
        self.assertEqual(r["artifact"]["schedule"]["train"], {"start":2,"finish":6})
        a["edges"].append(["bad","move"])
        self.assertEqual(self.execute("Schedule this project", a)["status"], "TASK_BLOCKED")

    def test_multiline_document_bytes(self):
        r = self.execute("Write a Markdown handover note for the evening shift.", {
            "title":"Gallery closing", "sections":[{"heading":"Keys", "body":"Return both sets to Mel."},
                                                   {"heading":"Alarm", "body":"Arm the west entrance."}]})
        self.assertEqual(r["artifact"]["draft"],
                         "# Gallery closing\n\n## Keys\n\nReturn both sets to Mel.\n\n## Alarm\n\nArm the west entrance.")

    def test_reference_skill_is_never_host_skill(self):
        self.executor.skill_inventory = [{"name": "research-assistant", "description": "Find papers"}]
        r = self.execute("Research papers", {"results": [CROSS]})
        self.assertEqual(r["skills"], [])
        self.assertEqual(r["skill_references"][0]["availability"], "REFERENCE_ONLY")
        self.assertEqual([s["route"] for s in r["steps"]], ["research.reconcile"])

    def test_sensitive_provider_result_withheld(self):
        def read(*args):
            return {"full_name": "a/b", "private": False, "description": "password=hidden"}
        self.executor = Executor(read)
        r = self.approved_public("Check a GitHub repo", {"repo": "a/b"})
        self.assertEqual(r["status"], "TASK_PARTIAL", r)
        self.assertFalse(r["evidence"])
        self.assertNotIn(b"hidden", canonical(r))

    def test_failed_authorized_read_never_replayed(self):
        def failure(*args):
            self.network.append(args)
            raise TimeoutError("private detail")
        self.executor = Executor(failure)
        r = self.approved_public("Check a GitHub repo", {"repo": "a/b"})
        self.assertEqual(r["status"], "TASK_PARTIAL", r)
        self.assertTrue(r["attempted"])
        self.assertEqual(len(self.network), 1)
        self.assertNotIn(b"private detail", canonical(r))
        self.assertIn("retry", r["next_action"])

    def test_substeps_do_not_claim_host_completion(self):
        for goal, args in (("Create a PDF report", {"text": "Ship Wednesday."}),
                           ("Build an application", {"paths": ["main.py"]}),
                           ("Apply patch and run tests", PATCH)):
            with self.subTest(goal=goal):
                result = self.execute(goal, args)
                self.assertEqual(result["status"], "TASK_PARTIAL", result)
                self.assertTrue(result["host_actions"])
                self.assertEqual(result["artifact"]["state"], "DRAFT")
                self.assertEqual(result["next_action"], result["host_actions"][0])

    def test_canonical_bound_selection_and_large_receipt(self):
        called = []
        def perform(args, http):
            called.append(args)
            return {"blob": "A" * 100_000}
        route = Route("Example local operation", "reviewed", "local_compute",
                      perform, lambda a: a)
        self.executor = Executor(approved_bindings={"test.large": route})
        out = self.execute("route:test.large", {"x": 3})
        self.assertEqual(out["status"], "TASK_EXECUTED", out)
        self.assertEqual(called, [{"x": 3}])
        self.assertLess(len(canonical(out)), 32_768)
        self.assertIn("result_sha256", out["receipts"][0])
        self.assertNotIn("result", out["receipts"][0])


if __name__ == "__main__":
    unittest.main()
