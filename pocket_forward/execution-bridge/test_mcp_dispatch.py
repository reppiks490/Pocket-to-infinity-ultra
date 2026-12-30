import copy
import unittest

from mcp_dispatch import ApprovedMCPAdapter, Grant
from pocket_executor import Executor, digest


INPUT_SCHEMA = {
    "type": "object",
    "properties": {"query": {"type": "string", "minLength": 1}},
    "required": ["query"],
    "additionalProperties": False,
}
OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {"answer": {"type": "string", "minLength": 1}},
    "required": ["answer"],
    "additionalProperties": False,
}


class OutputSchemaPinTests(unittest.TestCase):
    def grant(self, output_schema=OUTPUT_SCHEMA):
        return Grant(
            "fixture.lookup",
            "fixture",
            "lookup",
            digest(INPUT_SCHEMA),
            True,
            digest(output_schema),
        )

    def adapter(self, tools, call):
        return ApprovedMCPAdapter("fixture", lambda: copy.deepcopy(tools), call)

    def test_output_schema_pin_is_optional_for_existing_grants(self):
        calls = []
        adapter = self.adapter(
            [{"name": "lookup", "inputSchema": INPUT_SCHEMA}],
            lambda name, args: calls.append((name, args)) or {"content": []},
        )
        grant = Grant("fixture.lookup", "fixture", "lookup", digest(INPUT_SCHEMA), True)
        executor = Executor(approved_bindings=adapter.bind([grant]))

        receipt = executor.run("fixture.lookup", {"query": "x"}, "execute")

        self.assertEqual(receipt["status"], "EXECUTED")
        self.assertEqual(calls, [("lookup", {"query": "x"})])

    def test_bind_requires_matching_output_schema_when_pinned(self):
        for tools in (
            [{"name": "lookup", "inputSchema": INPUT_SCHEMA}],
            [{"name": "lookup", "inputSchema": INPUT_SCHEMA, "outputSchema": {"type": "string"}}],
        ):
            with self.subTest(tools=tools):
                adapter = self.adapter(tools, lambda *_: {"structuredContent": {"answer": "ok"}})
                with self.assertRaises(ValueError):
                    adapter.bind([self.grant()])

    def test_valid_pinned_structured_content_is_returned(self):
        tools = [{"name": "lookup", "inputSchema": INPUT_SCHEMA, "outputSchema": OUTPUT_SCHEMA}]
        adapter = self.adapter(
            tools,
            lambda name, args: {"content": [], "structuredContent": {"answer": "ok"}},
        )
        executor = Executor(approved_bindings=adapter.bind([self.grant()]))

        receipt = executor.run("fixture.lookup", {"query": "x"}, "execute")

        self.assertEqual(receipt["status"], "EXECUTED")
        self.assertEqual(receipt["result"]["structuredContent"], {"answer": "ok"})

    def test_invalid_or_missing_pinned_structured_content_fails_provider_call(self):
        tools = [{"name": "lookup", "inputSchema": INPUT_SCHEMA, "outputSchema": OUTPUT_SCHEMA}]
        responses = (
            {"content": []},
            {"content": [], "structuredContent": {"answer": "ok", "extra": True}},
            {"content": [], "structuredContent": {"answer": 7}},
        )
        for response in responses:
            with self.subTest(response=response):
                adapter = self.adapter(tools, lambda *_args, result=response: result)
                executor = Executor(approved_bindings=adapter.bind([self.grant()]))

                receipt = executor.run("fixture.lookup", {"query": "x"}, "execute")

                self.assertEqual(receipt["status"], "PROVIDER_FAILED")
                self.assertTrue(receipt["attempted"])

    def test_output_schema_drift_is_refused_before_provider_call(self):
        changed = {"type": "object", "properties": {"answer": {"type": "number"}}, "required": ["answer"]}
        snapshots = [
            [{"name": "lookup", "inputSchema": INPUT_SCHEMA, "outputSchema": OUTPUT_SCHEMA}],
            [{"name": "lookup", "inputSchema": INPUT_SCHEMA, "outputSchema": changed}],
        ]
        calls = []
        adapter = ApprovedMCPAdapter("fixture", lambda: copy.deepcopy(snapshots.pop(0)),
                                     lambda *args: calls.append(args) or {"structuredContent": {"answer": "ok"}})
        executor = Executor(approved_bindings=adapter.bind([self.grant()]))

        receipt = executor.run("fixture.lookup", {"query": "x"}, "execute")

        self.assertEqual(receipt["status"], "REFUSED")
        self.assertEqual(calls, [])


if __name__ == "__main__":
    unittest.main()
