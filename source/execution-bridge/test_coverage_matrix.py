import unittest

from coverage_matrix import build_coverage, load_original_actions
from host_negotiation import GITHUB_ISSUE, GITHUB_REPO, declaration_sha256


ACTION_A = GITHUB_REPO
ACTION_B = GITHUB_ISSUE


def declaration(name, version=1):
    return f"declare const tools: {{ {name}(args: {{ version: {version}; }}): Promise<CallToolResult>; }};"


def historical(name, namespace="fixture", version=1):
    return {
        "name": name,
        "namespace": namespace,
        "toolset": namespace.title(),
        "description": "Historical tool.\nexec tool declaration:\n```ts\n" + declaration(name, version) + "\n```",
    }


def snapshot(declarations=(), scope="partial", connection="OWNER_CONNECTED"):
    return {
        "schema_version": 1,
        "adapter_id": "native-A",
        "session_id": "session-A",
        "generation": "generation-1",
        "transport": "native_connector",
        "connection": connection,
        "inventory_scope": scope,
        "declarations": list(declarations),
    }


def live(name, version=1):
    return {"name": name, "declaration": declaration(name, version)}


def binding(name, version=1, session_id="session-A", expires_at=1100):
    return {
        "tool_name": name,
        "target": "octocat/Hello-World",
        "declaration_sha256": declaration_sha256(name, declaration(name, version)),
        "session_id": session_id,
        "expires_at": expires_at,
    }


class CoverageMatrixTests(unittest.TestCase):
    def run_matrix(self, actions=None, current=None, **kwargs):
        return build_coverage(
            actions if actions is not None else [historical(ACTION_A), historical(ACTION_B)],
            current if current is not None else snapshot([live(ACTION_A), live(ACTION_B)]),
            now=1000,
            executable_routes=[],
            **kwargs,
        )

    def test_exact_live_schema_is_native_and_active_exact_binding_is_host_authorized(self):
        result = self.run_matrix(host_bindings=[binding(ACTION_A)])
        rows = {x["name"]: x for x in result["original_actions"]["actions"]}

        self.assertEqual(rows[ACTION_A]["status"], "host_authorized")
        self.assertTrue(rows[ACTION_A]["native_visible"])
        self.assertTrue(rows[ACTION_A]["host_authorized"])
        self.assertFalse(rows[ACTION_A]["executed"])
        self.assertEqual(rows[ACTION_B]["status"], "native")
        self.assertTrue(rows[ACTION_B]["native_visible"])
        self.assertFalse(rows[ACTION_B]["host_authorized"])
        self.assertEqual(result["original_actions"]["counts"], {
            "native": 1, "host_authorized": 1, "unavailable": 0, "unverified": 0,
        })

    def test_missing_action_is_unverified_in_partial_snapshot_and_unavailable_only_if_complete(self):
        partial = self.run_matrix(current=snapshot([live(ACTION_A)], scope="partial"))
        complete = self.run_matrix(current=snapshot([live(ACTION_A)], scope="complete"))

        self.assertEqual({x["name"]: x["status"] for x in partial["original_actions"]["actions"]}[ACTION_B], "unverified")
        self.assertEqual({x["name"]: x["status"] for x in complete["original_actions"]["actions"]}[ACTION_B], "unavailable")

    def test_missing_or_drifted_schema_is_unverified_even_when_name_is_visible(self):
        for live_row in ({"name": ACTION_A, "declaration": None}, live(ACTION_A, 2)):
            with self.subTest(live_row=live_row):
                result = self.run_matrix(current=snapshot([live_row], scope="complete"))
                row = result["original_actions"]["actions"][0]
                self.assertEqual(row["status"], "unverified")
                self.assertTrue(row["native_visible"])
                self.assertFalse(row["schema_match"])

    def test_truncated_original_declaration_stays_unverified(self):
        action = historical(ACTION_A)
        action["description"] = "exec tool declaration:\n```ts\n" + declaration(ACTION_A)[:-2] + "\n```"
        result = self.run_matrix(actions=[action], current=snapshot([live(ACTION_A)]))
        row = result["original_actions"]["actions"][0]

        self.assertEqual(row["status"], "unverified")
        self.assertIsNone(row["original_schema_sha256"])
        self.assertTrue(row["native_visible"])

    def test_host_binding_must_be_active_same_session_and_exact_schema(self):
        cases = [
            binding(ACTION_A, version=2),
            binding(ACTION_A, session_id="other-session"),
            binding(ACTION_A, expires_at=1000),
        ]
        for grant in cases:
            with self.subTest(grant=grant):
                result = self.run_matrix(host_bindings=[grant])
                row = result["original_actions"]["actions"][0]
                self.assertEqual(row["status"], "native")
                self.assertFalse(row["host_authorized"])

    def test_nonconnected_snapshot_cannot_claim_native_or_unavailable(self):
        result = self.run_matrix(current=snapshot([], scope="complete", connection="UNKNOWN"))
        self.assertEqual(result["original_actions"]["counts"]["unavailable"], 0)
        self.assertEqual(result["original_actions"]["counts"]["unverified"], 2)

    def test_duplicate_names_and_malformed_hashes_fail_closed(self):
        with self.assertRaises(ValueError):
            self.run_matrix(actions=[historical(ACTION_A), historical(ACTION_A)])
        with self.assertRaises(ValueError):
            self.run_matrix(current=snapshot([live(ACTION_A), live(ACTION_A)]))
        invalid = binding(ACTION_A)
        invalid["declaration_sha256"] = "abc"
        with self.assertRaises(ValueError):
            self.run_matrix(host_bindings=[invalid])

    def test_public_and_local_routes_are_separate_from_original_actions(self):
        result = build_coverage(
            [historical(ACTION_A)],
            snapshot([live(ACTION_A)]),
            executable_routes=None,
        )

        from lab_core import TOOLS
        self.assertEqual(result["executable_routes"]["total"], 720 + len(TOOLS))
        self.assertEqual(result["executable_routes"]["counts"]["local_compute"], 481 + len(TOOLS))
        self.assertEqual(result["executable_routes"]["counts"]["public_read"], 239)
        self.assertEqual(result["executable_routes"]["inventory_semantics"], "registered_route_definitions_only")
        self.assertEqual(result["executable_routes"]["reachability"], "not_evaluated")
        self.assertEqual(result["executable_routes"]["state_counts"], {"BOUND_NOT_YET_EXECUTED": 720 + len(TOOLS)})
        self.assertNotIn("original_action", result["executable_routes"])
        self.assertNotIn("alias", result["executable_routes"])
        self.assertEqual(result["original_actions"]["actions"][0]["status"], "native")

    def test_original_archive_loader_reads_all_3484_actions(self):
        actions = load_original_actions()
        self.assertEqual(len(actions), 3484)
        self.assertEqual(len({x["name"] for x in actions}), 3484)
        matrix = self.run_matrix(actions=actions, current=snapshot([], scope="partial"))
        self.assertEqual(matrix["original_actions"]["counts"]["unverified"], 3484)
        self.assertEqual(
            sum(row["total"] for row in matrix["original_actions"]["per_origin"].values()),
            3484,
        )


if __name__ == "__main__":
    unittest.main()
