#!/usr/bin/env python3
"""Run the included synthetic workflows and save real result receipts."""
from pathlib import Path
import argparse
import sys
import json
import subprocess
import tempfile
import time
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from adapter import BASE_COMMIT, ORIGINAL_OUTER_SHA256, OUTER_SHA256, PUBLIC_READ_GRANTS, PocketAdapter
from workflow import load_workflow, run_workflow

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="New directory for this run")
    parser.add_argument("--offline", action="store_true", help="Run local cases, workflows and MCP smoke only")
    options = parser.parse_args()
    if options.output is None:
        receipt_dir = Path(tempfile.mkdtemp(prefix="atlas-evidence-", dir=Path.cwd()))
    else:
        receipt_dir = options.output.resolve()
        try:
            receipt_dir.mkdir(parents=True)
        except FileExistsError:
            parser.error(f"choose a new output directory: {receipt_dir}")
    print(f"Evidence directory: {receipt_dir}", flush=True)
    runtime = PocketAdapter(authorized_public_routes=() if options.offline else PUBLIC_READ_GRANTS)
    cases = json.loads((runtime.source_root / "execution-bridge" / "galaxy-cases.json").read_text())
    successes = refused = 0
    sample_receipts = []
    refusal_receipts = []
    for case in cases:
        route = runtime.routes.get(case.get("route"))
        if route is None or route.kind != "local_compute":
            continue
        good = runtime.invoke_by_name(case["route"], case["args"], persist_to=receipt_dir)
        if good["status"] != "EXECUTED":
            raise SystemExit(f"valid case failed: {case['route']} {good.get('detail', '')}")
        successes += 1
        if "invalid" in case:
            bad = runtime.invoke_by_name(case["route"], case["invalid"], persist_to=receipt_dir)
            if bad["status"] != "REFUSED":
                raise SystemExit(f"invalid case was not refused: {case['route']}")
            refused += 1
            refusal_receipts.append(bad)
        sample_receipts.append(good)
    workflows = []
    skipped_workflows = []
    for path in sorted((ROOT / "workflows").glob("*.json")):
        workflow = load_workflow(path)
        if options.offline and any(runtime.route_kinds.get(step["route"]) == "public_read" for step in workflow["steps"]):
            skipped_workflows.append(workflow["id"])
            continue
        result = run_workflow(runtime, workflow, persist_to=receipt_dir)
        if result["status"] != "EXECUTED":
            raise SystemExit(f"workflow failed: {path.name}")
        workflows.append(result)
    frames = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-11-25"}},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "atlas_execute", "arguments": {"route": "math.summary", "arguments": {"values": [3, 6, 9]}}}},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "atlas_execute", "arguments": {"route": "github.commit", "arguments": {"repo": "langchain-ai/langgraph", "ref": "b792412387b682fae4e5468f39e197d6bafccd52"}}}},
    ]
    if options.offline:
        frames.pop()
    mcp = subprocess.run([sys.executable, "-I", "-B", str(ROOT / "mcp_server.py")],
                         input="\n".join(json.dumps(x) for x in frames) + "\n", text=True,
                         capture_output=True, timeout=15, cwd=ROOT)
    if mcp.returncode:
        raise SystemExit("MCP stdio invocation failed: " + mcp.stderr[:300])
    responses = [json.loads(line) for line in mcp.stdout.splitlines()]
    mcp_result = json.loads(responses[1]["result"]["content"][0]["text"])
    if mcp_result.get("status") != "EXECUTED":
        raise SystemExit("MCP name invocation did not execute")
    public_evidence = None if options.offline else verify_connected_response(responses[2])
    mcp_evidence = {"transport": "stdio JSON-RPC MCP", "tool": "atlas_execute",
                    "route": "math.summary", "source_commit": BASE_COMMIT,
                    "source_archive_sha256": OUTER_SHA256,
                    "captured_at_epoch_seconds": int(time.time()), "response": mcp_result,
                    "authorized_public_read": public_evidence}
    (receipt_dir / "mcp-invocation.json").write_text(json.dumps(mcp_evidence, indent=2, allow_nan=False) + "\n")
    summary = {
        "source_commit": BASE_COMMIT,
        "source_archive_sha256": OUTER_SHA256,
        "original_source_archive_sha256": ORIGINAL_OUTER_SHA256,
        "result": "PASS",
        "offline": options.offline,
        "route_case_successes": successes,
        "invalid_input_refusals": refused,
        "workflow_count": len(workflows),
        "workflow_ids": [x["workflow_id"] for x in workflows],
        "skipped_workflows": skipped_workflows,
        "mcp_name_invocation": mcp_evidence,
        "route_sample_receipts": sample_receipts,
        "invalid_refusal_receipts": refusal_receipts,
        "workflows": workflows,
    }
    (receipt_dir / "verification-summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
    print(f"PASS: {successes} local execution cases, {refused} invalid-input refusals, {len(workflows)} end-to-end workflows")


def verify_connected_response(response):
    public_result = json.loads(response["result"]["content"][0]["text"])
    pinned_sha = "b792412387b682fae4e5468f39e197d6bafccd52"
    if public_result.get("status") != "EXECUTED" or public_result.get("execution_status") != "authorized_connected" or public_result.get("result", {}).get("sha") != pinned_sha:
        raise SystemExit("authorized GitHub public-read route did not verify the pinned commit")
    public_projection = {"sha": public_result["result"]["sha"], "html_url": public_result["result"].get("html_url")}
    return {"route": public_result["route"], "execution_status": public_result["execution_status"],
                       "evidence_grade": public_result["evidence_grade"], "input_sha256": public_result["input_sha256"],
                       "raw_result_sha256": public_result["result_sha256"],
                       "projection": public_projection,
                       "projection_sha256": __import__("hashlib").sha256(json.dumps(public_projection, sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
                       "production_write_authorized": False, "paid_call_authorized": False,
                       "trading_authorized": False}

if __name__ == "__main__":
    main()
