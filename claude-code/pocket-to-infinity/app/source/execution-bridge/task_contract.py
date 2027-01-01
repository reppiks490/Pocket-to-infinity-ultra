"""One discovery contract for the stdio server and the embedded Worker."""
import json

REQUEST = {
    "goal": {"type": "string", "minLength": 1, "maxLength": 512,
             "description": "One positive task, e.g. Total sales by region or Build a task tracker."},
    "inputs": {
        "type": "object",
        "description": (
            "Supply relevant fields only. Use csv or rows for dashboard and totals, values or x and y for statistics, "
            "tasks for a tracker, log for debugging, source lines plus diff lines and optional expected lines for patches, "
            "title and sections [{heading,body}] for Markdown, durations and edges for scheduling, "
            "field and sources [{name,text}] for labelled facts, or query or doi for public paper metadata. "
            "Optional checks [{step,path,equals}] use step IDs from the plan and JSON pointers. No credentials."
        )
    },
    "permissions": {
        "type": "object", "additionalProperties": False,
        "properties": {
            "allow_local_compute": {"type": "boolean", "default": True},
            "allow_public_reads": {"type": "boolean", "default": False,
                                   "description": "Enable only for authorized public lookups."},
            "approved_routes": {"type": "array", "items": {"type": "string"}, "maxItems": 128,
                                "description": "Optional strict allowlist for every step, including local ones."}
        }
    },
    "skills": {
        "type": "array", "maxItems": 64,
        "description": "Host-declared available skills. Recommendations grant no access.",
        "items": {"type": "object", "additionalProperties": False, "required": ["name", "description"],
                  "properties": {"name": {"type": "string", "minLength": 1, "maxLength": 120},
                                 "description": {"type": "string", "maxLength": 1024}}}
    },
    "reviewed_workflow_sha256": {"type":"string","pattern":"^[0-9a-f]{64}$","description":"Required for a public-read task execute, exact same runtime plan hash."},
    "execute_authorized": {"type": "boolean", "default": False,
                           "description": "Set true only with authority to execute this plan."}
}
TASK_TOOL = {
    "name": "pocket_task",
    "description": (
        "Plan a task using bound tools. Start with request.goal and request.inputs. Inspect missing_inputs, "
        "steps and permission_gates. To run authorized steps, repeat with mode execute and request.execute_authorized true. "
        "Use artifact, evidence and contradictions. TASK_PARTIAL preserves incomplete work. Never repeat a dispatched read automatically."
    ),
    "inputSchema": {
        "type": "object", "required": ["request"], "additionalProperties": False,
        "properties": {
            "request": {"type": "object", "required": ["goal"], "additionalProperties": False, "properties": REQUEST},
            "mode": {"type": "string", "enum": ["plan", "execute"], "default": "plan"}
        }
    }
}
if __name__ == "__main__":
    print(json.dumps(TASK_TOOL, separators=(",", ":")))
