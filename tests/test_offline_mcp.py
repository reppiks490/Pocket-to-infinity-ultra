"""Black-box JSON-RPC tests of the shipped stdio server. Python stdlib and Node."""
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import select
import shutil
import subprocess
import tempfile
import time
import unittest


ROOT = Path(__file__).resolve().parents[1]
POINT = "ultra.validation.point"


def encode(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def digest(data):
    # Fixtures use ordinary finite numbers with the same spelling in JS and Python.
    return hashlib.sha256(encode(data)).hexdigest()


def frame(method, params, request_id=None):
    msg = {"jsonrpc": "2.0", "method": method, "params": params}
    if request_id is not None:
        msg["id"] = request_id
    return encode(msg) + b"\n"


def forecast(key):
    return {"idempotencyKey": key, "steps": [
        {"name": "window", "tool": "ultra.validation.rolling",
         "args": {"values": [2, 3, 5, 8, 13], "initial": 2, "gap": 0, "stride": 1,
                  "horizon": 1, "model": "last"}},
        {"name": "score", "tool": POINT,
         "args": {name: {"$ref": "window", "pointer": "/result/" + name}
                  for name in ("actual", "predicted")},
         "expect": [{"pointer": "/result/errors", "op": "equals", "value": [2, 3, 5]}]},
    ]}


class OfflineMCP(unittest.TestCase):
    def setUp(self):
        node = shutil.which("node")
        self.assertIsNotNone(node, "The offline server needs Node")
        tmp = tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR") or Path.home())
        self.addCleanup(tmp.cleanup)
        self.server = subprocess.Popen(
            [node, str(ROOT / "offline/host.mjs"), "mcp"], cwd=tmp.name,
            env={"HOME": tmp.name, "TMPDIR": tmp.name, "LANG": "C.UTF-8", "PATH": "/usr/bin:/bin"},
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.addCleanup(self.close)
        self.pending = b""
        self.next_id = 0
        init = self.request("initialize", {"protocolVersion": "2025-06-18",
                                          "clientInfo": {"name": "qa", "version": "1"},
                                          "capabilities": {}})
        self.assertEqual(init["protocolVersion"], "2025-06-18")
        self.assertIn("tools", init["capabilities"])
        self.send(frame("notifications/initialized", {}))

    def close(self):
        try:
            _, err = self.server.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            self.server.kill()
            self.server.communicate()
            self.fail("Server failed to stop on EOF")
        self.assertEqual(self.server.returncode, 0)
        self.assertFalse(err, "Unexpected host stderr")

    def send(self, data):
        self.server.stdin.write(data)
        self.server.stdin.flush()

    def read(self):
        deadline = time.monotonic() + 10
        while b"\n" not in self.pending:
            ready, _, _ = select.select([self.server.stdout], [], [], max(0, deadline - time.monotonic()))
            self.assertTrue(ready, "No MCP reply before the deadline")
            chunk = os.read(self.server.stdout.fileno(), 65536)
            self.assertTrue(chunk, "Unexpected EOF")
            self.pending += chunk
        line, self.pending = self.pending.split(b"\n", 1)
        msg = json.loads(line)
        self.assertEqual(msg["jsonrpc"], "2.0")
        return msg

    def request(self, method, params, error=None):
        self.next_id += 1
        self.send(frame(method, params, self.next_id))
        reply = self.read()
        self.assertEqual(reply["id"], self.next_id)
        if error is not None:
            self.assertEqual(reply["error"]["code"], error)
            self.assertNotIn("result", reply)
            return
        self.assertNotIn("error", reply)
        return reply["result"]

    def call(self, gateway, args, refused=False):
        result = self.request("tools/call", {"name": "offline." + gateway, "arguments": args})
        self.assertIs(result["isError"], refused)
        text, = result["content"]
        self.assertEqual(text["type"], "text")
        self.assertEqual(json.loads(text["text"]), result["structuredContent"])
        return result["structuredContent"]

    def test_discovery_and_real_examples_from_each_pack(self):
        gateways = self.request("tools/list", {})["tools"]
        self.assertTrue({"offline.find", "offline.call", "offline.describe", "offline.workflow",
                         "offline.verify_workflow", "offline.batch"} <= {t["name"] for t in gateways})
        manifest = json.loads((ROOT / "offline/manifest.json").read_bytes())
        self.assertEqual(manifest["digest"], digest(manifest["files"]))
        for name, pin in manifest["files"].items():
            path = ROOT / "offline" / name
            self.assertEqual(path, path.resolve())
            self.assertTrue(path.is_relative_to(ROOT / "offline") and path.suffix == ".mjs")
            data = path.read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(), pin, name)
        examples = {
            "calculus.root": ("x", 0.567143290409784),
            "logistics.newsvendor": ("expectedProfit", 1007.5),
            "reconcile.batches": ("subtotal", 675),
            "stroke.inspect": ("segments", 2),
            "synthesis.correlations": ("r", math.tanh((52 * math.atanh(.2) + 77 * math.atanh(.42)) / 129)),
            "validation.point": ("rmse", 1.5),
        }
        for suffix, (field, reference) in examples.items():
            with self.subTest(tool=suffix):
                tool = "ultra." + suffix
                pack = suffix.split(".")[0]
                found = self.call("find", {"query": tool})
                self.assertEqual(found["dispatches"], 0)
                self.assertEqual(found["candidates"][0]["id"], tool)
                contract = self.call("describe", {"id": tool})
                self.assertEqual(contract["permission"], "local_compute")
                self.assertIn(field, contract["output"]["properties"])
                args = {"id": tool, "args": contract["example"]}
                planned = self.call("call", dict(args, mode="plan"))
                self.assertEqual(planned["status"], "SHAPE_CHECKED")
                self.assertEqual(planned["attempt_count"], 0)
                self.assertNotIn("result", planned)
                done = self.call("call", dict(args, mode="execute"))
                self.assertEqual(done["status"], "EXECUTED")
                self.assertEqual(done["route"], tool)
                self.assertEqual(done["pack"], pack)
                self.assertTrue(done["validated_output"] and done["offline"])
                self.assertEqual(done["attempt_count"], 1)
                self.assertEqual(done["bundle_sha256"], digest({"pack": pack, "digest": manifest["digest"]}))
                self.assertEqual(done["input_sha256"], digest(contract["example"]))
                self.assertEqual(done["result_sha256"], digest(done["result"]))
                self.assertAlmostEqual(done["result"][field], reference, places=9)

    def test_protocol_errors_recover_in_same_session(self):
        for raw, code in ((b"{\n", -32700), (b'"\xff"\n', -32700), (b"null\n", -32600),
                          (frame("ping", {}, True), -32600)):
            self.send(raw)
            reply = self.read()
            self.assertIsNone(reply["id"])
            self.assertEqual(reply["error"]["code"], code)
        self.request("unsupported", {}, error=-32601)
        self.request("tools/call", {"name": "missing"}, error=-32602)
        self.assertEqual(self.request("ping", {}), {})

    def test_duplicate_pending_id_cancellation_and_recovery(self):
        params = {"name": "offline.workflow",
                  "arguments": {"mode": "execute", "workflow": forecast("cancel")}}
        request = frame("tools/call", params, "running")
        self.send(request + request + frame("notifications/cancelled", {"requestId": "running"}))
        replies = [self.read(), self.read()]
        self.assertEqual([r["id"] for r in replies], ["running", "running"])
        duplicate, = [r for r in replies if "error" in r]
        self.assertEqual(duplicate["error"]["code"], -32600)
        result, = [r["result"] for r in replies if "result" in r]
        self.assertTrue(result["isError"])
        self.assertEqual(result["structuredContent"]["error_code"], "CANCELLED")
        self.assertEqual(self.request("ping", {}), {})

    def test_cancelled_replay_does_not_cancel_original(self):
        params = {"name": "offline.workflow",
                  "arguments": {"mode": "execute", "workflow": forecast("shared")}}
        # Different RPC IDs, same idempotency key. Request 42 stops waiting
        # without cancelling the work owned by request 41.
        self.send(frame("tools/call", params, 41) + frame("tools/call", params, 42)
                  + frame("notifications/cancelled", {"requestId": 42}))
        replies = {msg["id"]: msg["result"] for msg in (self.read(), self.read())}
        self.assertEqual(set(replies), {41, 42})
        self.assertFalse(replies[41]["isError"])
        original = replies[41]["structuredContent"]
        self.assertEqual(original["status"], "EXECUTED")
        self.assertTrue(replies[42]["isError"])
        self.assertEqual(replies[42]["structuredContent"]["error_code"], "CANCELLED")
        replay = self.call("workflow", params["arguments"])
        self.assertEqual(replay, dict(original, replayed=True))

    def test_refusals_and_recovery(self):
        args = {"id": POINT, "mode": "execute", "args": {"actual": [5], "predicted": [3]}}
        for change in ({"id": "external.unknown"}, {"mode": "other"}, {"extra": 0},
                       {"args": None}, {"args": {"__proto__": {}}}, {"args": {}},
                       {"args": {"actual": [5], "predicted": [3, 2]}}):
            with self.subTest(change=change):
                out = self.call("call", dict(args, **change), refused=True)
                self.assertEqual(out["status"], "REFUSED")
                self.assertNotIn("result", out)
        self.assertEqual(self.call("call", args)["result"]["mae"], 2)

    def test_replay_dependency_chain_and_tamper(self):
        job = forecast("replay")
        plan = self.call("workflow", {"mode": "plan", "workflow": job})
        self.assertEqual(plan["dispatches"], 0)
        self.assertEqual(plan["steps"][1]["depends_on"], ["window"])
        task = {"mode": "execute", "workflow": job}
        done = self.call("workflow", task)
        self.assertEqual(done["status"], "EXECUTED")
        self.assertEqual(done["steps"][1]["receipt"]["result"]["errors"], [2, 3, 5])
        self.assertEqual(done["request_sha256"], digest(job))
        previous = digest(job)
        for item in done["steps"]:
            metadata = {k: v for k, v in item.items() if k not in ("receipt", "chain_sha256")}
            receipt = {k: v for k, v in item["receipt"].items() if k != "result"}
            previous = digest({"previous": previous, "meta": metadata, "receipt": receipt})
            self.assertEqual(previous, item["chain_sha256"])
        self.assertEqual(previous, done["chain_sha256"])
        replay = self.call("workflow", task)
        self.assertEqual(replay, dict(done, replayed=True))
        checked = self.call("verify_workflow", {"workflow": job, "response": replay})
        self.assertEqual(checked, {"dispatches": 0, "status": "VERIFIED", "chain_sha256": previous})
        changed = copy.deepcopy(done)
        changed["steps"][0]["receipt"]["result"]["actual"][0] += 1
        for bad in (changed, dict(done, chain_sha256="0" * 64), dict(done, steps=done["steps"][:-1])):
            refused = self.call("verify_workflow", {"workflow": job, "response": bad}, refused=True)
            self.assertEqual(refused["error_code"], "RECEIPT_INVALID")
        job["steps"][0]["args"]["initial"] = 3
        self.assertEqual(self.call("workflow", task, refused=True)["error_code"], "KEY_CONFLICT")

    def test_dependency_and_outcome_refusals(self):
        job = forecast("bad-binding")
        job["steps"][1]["args"]["actual"]["pointer"] = "/result/missing"
        self.assertEqual(self.call("workflow", {"mode": "plan", "workflow": job},
                                   refused=True)["status"], "REFUSED")
        job = forecast("bad-expectation")
        job["steps"][1]["expect"][0]["value"] = []
        error = self.call("workflow", {"mode": "execute", "workflow": job}, refused=True)
        self.assertEqual(error["status"], "STOPPED")
        self.assertEqual(error["failed_step"], "score")
        self.assertEqual(error["error_code"], "EXPECTATION_FAILED")

    def test_batch_duplicate_and_checkpoint(self):
        job = {"steps": [{"name": "measure", "tool": POINT,
                          "args": {"actual": {"$row": "/values"}, "predicted": [2, 3]}}],
               "rows": [{"values": [2, 4]}, {"values": [2, 4]}, {"values": [4, 6]}]}
        done = self.call("batch", {"mode": "execute", "job": job})
        self.assertEqual(done["successful"], 3)
        self.assertEqual(done["results"][1]["reused"], 0)
        check = {"mode": "verify", "job": job, "checkpoint": done}
        self.assertEqual(self.call("batch", check)["verifiedExecutions"], 2)
        self.assertEqual(self.call("batch", dict(check, mode="execute")), done)
        done["results"][1]["reused"] = 2
        self.assertEqual(self.call("batch", check, refused=True)["status"], "REFUSED")


if __name__ == "__main__":
    unittest.main()
