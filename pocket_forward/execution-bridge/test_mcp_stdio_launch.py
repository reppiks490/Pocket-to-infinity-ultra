"""The documented isolated source-root MCP command can execute locally."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
BRIDGE = Path(__file__).resolve().parent


class IsolatedStdioLaunch(unittest.TestCase):
    def test_isolated_source_root_route_invocation(self):
        requests = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
                "protocolVersion": "2025-11-25", "capabilities": {},
                "clientInfo": {"name": "PocketLaunchSmoke", "version": "1"}}},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {
                "name": "pocket_execute", "arguments": {
                    "route": "math.summary", "arguments": {"values": [2, 4, 6]},
                    "mode": "execute"}}},
        ]
        command = [sys.executable, "-I", "-B", str(BRIDGE / "mcp_stdio.py"),
                   "--bundled-catalog", str(ROOT / "remote-registry.json.gz")]
        process = subprocess.run(command, cwd=ROOT, input="\n".join(map(json.dumps, requests)) + "\n",
                                 text=True, capture_output=True, timeout=15, check=True)
        responses = [json.loads(line) for line in process.stdout.splitlines()]
        self.assertEqual([row["id"] for row in responses], [1, 2, 3])
        self.assertEqual(responses[0]["result"]["protocolVersion"], "2025-11-25")
        names = {row["name"] for row in responses[1]["result"]["tools"]}
        self.assertIn("pocket_execute", names)
        result = json.loads(responses[2]["result"]["content"][0]["text"])
        self.assertEqual(result["status"], "EXECUTED")
        self.assertEqual(result["result"]["mean"], 4)
        self.assertTrue(result["attempted"])


if __name__ == "__main__":
    unittest.main()
