"""Local audits for portable Agent Skills and MCP toolset manifests."""
import hashlib
import json
import re

from pocket_executor import Refused, Route, canonical, strval

MAX_BUNDLE_BYTES = 262144
MAX_TOOLSET_BYTES = 262144
MAX_SKILL_FILES = 128
MAX_MCP_TOOLS = 256


def _sha(value):
    return hashlib.sha256(value if isinstance(value, bytes) else canonical(value)).hexdigest()


def skill_args(args):
    if not isinstance(args, dict) or set(args) != {"skill_markdown", "files"}:
        raise Refused("Skill input must contain skill_markdown and files only.")
    a = args
    try:
        encoded = canonical(a)
    except (TypeError, ValueError):
        raise Refused("Skill bundle must be finite JSON.") from None
    if len(encoded) > MAX_BUNDLE_BYTES:
        raise Refused("Skill bundle exceeds 256 KiB.")
    markdown, files = a["skill_markdown"], a["files"]
    if not isinstance(markdown, str) or not markdown or len(markdown.encode("utf-8")) > 131072:
        raise Refused("Skill Markdown must be nonempty and at most 128 KiB.")
    if not isinstance(files, list) or len(files) > MAX_SKILL_FILES:
        raise Refused("Skill file list exceeds its 128-file bound.")
    total = len(markdown.encode("utf-8")); seen = set(); cleaned = []
    for item in files:
        if not isinstance(item, dict) or set(item) != {"path", "content"}:
            raise Refused("Each skill file must contain only path and content.")
        path = strval(item["path"], 512)
        if path.startswith("/") or ":" in path or "\\" in path or any(part in ("", ".", "..") for part in path.split("/")):
            raise Refused("Skill paths must be safe and relative.")
        if path.lower() in seen:
            raise Refused("Skill file paths must be unique.")
        seen.add(path.lower())
        content = item["content"]
        if not isinstance(content, str):
            raise Refused("Skill file content must be text.")
        raw = content.encode("utf-8"); total += len(raw)
        if total > MAX_BUNDLE_BYTES:
            raise Refused("Skill bundle exceeds 256 KiB.")
        cleaned.append({"path": path, "content": content})
    return {"skill_markdown": markdown, "files": cleaned}


def _frontmatter(markdown):
    match = re.match(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|$)", markdown, re.S)
    if not match:
        return {}, False
    values = {}
    for line in match.group(1).splitlines():
        row = re.match(r"^([A-Za-z][A-Za-z0-9_-]*):[ \t]*(.*)$", line)
        if not row:
            continue
        key, value = row.group(1).lower(), row.group(2).strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
            value = value[1:-1]
        values[key] = value
    return values, True


def skill_audit(args):
    a = skill_args(args)
    markdown, files = a["skill_markdown"], a["files"]
    front, has_frontmatter = _frontmatter(markdown)
    name, description = front.get("name", ""), front.get("description", "")
    files_by_path = {item["path"]: item["content"] for item in files}
    unresolved, unsafe_refs = [], []
    for target in re.findall(r"\[[^\]]*\]\(([^)]+)\)", markdown):
        target = target.strip().split()[0].strip("<>") if target.strip() else ""
        if not target or re.match(r"^(?:[a-z][a-z0-9+.-]*:|//|#)", target, re.I):
            continue
        clean = target.split("#", 1)[0].split("?", 1)[0]
        if clean.startswith("/") or ":" in clean or "\\" in clean or any(part == ".." for part in clean.split("/")):
            unsafe_refs.append(target)
            continue
        clean = re.sub(r"^\./", "", clean)
        if clean and clean not in files_by_path:
            unresolved.append(clean)
    routes = set(re.findall(r"`((?:[a-z][a-z0-9_-]*\.){1,4}[a-z][a-z0-9_.-]*)`", markdown))
    routes.update(re.findall(r"\bmcp__[A-Za-z0-9_]{3,}\b", markdown))
    hosts = [name for name in ("Claude Code", "Codex", "Cursor", "Gemini CLI", "OpenCode", "Qwen Code") if name.casefold() in markdown.casefold()]
    secret_pattern = re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|\b(?:gh[pousr]|hf)_[A-Za-z0-9]{30,}\b|\bsk-(?:proj|live)-[A-Za-z0-9_-]{24,}\b")
    secret_like = bool(secret_pattern.search(markdown) or any(secret_pattern.search(item["content"]) for item in files))
    if secret_like:
        return {"valid": False, "secret_like_content_detected": True, "invocation_ready": False, "manifest": None}
    manifest_files = [{"path": item["path"], "bytes": len(item["content"].encode("utf-8")), "sha256": _sha(item["content"].encode("utf-8"))}
                      for item in sorted(files, key=lambda x: x["path"])]
    missing = [key for key in ("name", "description") if not front.get(key)]
    if name and not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
        missing.append("name_format")
    if len(description) > 1024:
        missing.append("description_too_long")
    if not has_frontmatter:
        missing.append("yaml_frontmatter")
    valid = not missing and not unresolved and not unsafe_refs and not secret_like
    manifest = {"schema_version": "pocket.skill.bundle.v1", "name": name or None,
                "description": description or None, "skill_markdown_sha256": _sha(markdown.encode("utf-8")),
                "files": manifest_files, "invocation_points": sorted(routes), "host_couplings": hosts,
                "unresolved_references": sorted(set(unresolved)), "unsafe_references": sorted(set(unsafe_refs)),
                "secret_like_content_detected": secret_like}
    return {"valid": valid, "missing_fields": sorted(set(missing)), "file_count": len(files),
            "invocation_ready": False, "declared_invocation_points_present": bool(routes), "invocation_points": sorted(routes), "host_couplings": hosts,
            "unresolved_references": sorted(set(unresolved)), "unsafe_references": sorted(set(unsafe_refs)),
            "secret_like_content_detected": secret_like, "manifest": manifest,
            "manifest_sha256": _sha(manifest)}


def _toolset_args(args):
    required = {"server_name", "transport", "tools"}
    optional = {"bindings"}
    if not isinstance(args, dict) or not required.issubset(args) or set(args) - required - optional:
        raise Refused("MCP manifest input fields are invalid.")
    a = args
    server = strval(a["server_name"], 64)
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_.-]*", server):
        raise Refused("Invalid MCP server name.")
    transport = a["transport"]
    if transport not in ("stdio", "unknown"):
        raise Refused("Invalid MCP transport.")
    if "endpoint" in a:
        raise Refused("Endpoint is not supported for a local metadata audit.")
    endpoint = None
    tools = a["tools"]
    if not isinstance(tools, list) or len(tools) > MAX_MCP_TOOLS:
        raise Refused("MCP tool list exceeds its 256-tool bound.")
    try:
        encoded = canonical(a)
    except (TypeError, ValueError):
        raise Refused("MCP toolset must be finite JSON.") from None
    if len(encoded) > MAX_TOOLSET_BYTES:
        raise Refused("MCP toolset exceeds 256 KiB.")
    bindings = a.get("bindings", [])
    if not isinstance(bindings, list) or len(bindings) > MAX_MCP_TOOLS:
        raise Refused("MCP binding list exceeds its bound.")
    return {"server_name": server, "transport": transport, "tools": tools, "bindings": bindings}


def toolset_manifest(args):
    a = _toolset_args(args)
    tool_names, bindings = set(), {}
    for binding in a["bindings"]:
        if not isinstance(binding, dict) or set(binding) != {"tool_name", "route"}:
            raise Refused("Bindings must contain tool_name and route.")
        tool_name = strval(binding["tool_name"], 128)
        route = strval(binding["route"], 80)
        if not re.fullmatch(r"[a-z][a-z0-9_.-]{2,80}", route) or tool_name in bindings:
            raise Refused("Invalid or duplicate tool binding.")
        bindings[tool_name] = route
    rows, duplicates, invalid = [], [], []
    seen = set()
    for item in a["tools"]:
        if not isinstance(item, dict) or set(item) - {"name", "description", "inputSchema", "annotations"} or "name" not in item:
            raise Refused("Each MCP tool must contain a name and only standard metadata fields.")
        name = strval(item["name"], 128)
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", name):
            raise Refused("Invalid MCP tool name.")
        if name in seen:
            duplicates.append(name)
        seen.add(name)
        description = item.get("description", "")
        if not isinstance(description, str) or len(description) > 4096:
            raise Refused("MCP tool description must be bounded text.")
        schema = item.get("inputSchema")
        valid_schema = isinstance(schema, dict) and schema.get("type") == "object" and isinstance(schema.get("properties", {}), dict)
        if valid_schema:
            required_keys = schema.get("required", [])
            valid_schema = isinstance(required_keys, list) and all(isinstance(k, str) and k in schema.get("properties", {}) for k in required_keys)
        annotations = item.get("annotations", {})
        if not isinstance(annotations, dict) or len(annotations) > 32:
            raise Refused("Invalid MCP annotation object.")
        safe_annotations = {}
        for key in ("readOnlyHint", "destructiveHint", "openWorldHint", "idempotentHint"):
            if key in annotations:
                if type(annotations[key]) is not bool:
                    raise Refused("MCP risk annotations must be booleans.")
                safe_annotations[key] = annotations[key]
        risk = []
        if safe_annotations.get("destructiveHint") is True:
            risk.append("destructive_hint")
        if safe_annotations.get("openWorldHint") is True:
            risk.append("open_world_hint")
        if safe_annotations.get("readOnlyHint") is True:
            risk.append("read_only_claim_requires_review")
        rows.append({"name": name, "description": description, "input_schema_sha256": _sha(schema) if isinstance(schema, dict) else None,
                     "input_schema_valid": valid_schema, "route": bindings.get(name), "annotations": safe_annotations,
                     "review_flags": risk, "execution_verified": False})
        if not valid_schema:
            invalid.append(name)
    unknown_bindings = sorted(set(bindings) - seen)
    manifest = {"schema_version": "pocket.mcp.toolset.v1", "server_name": a["server_name"],
                "transport": a["transport"], "endpoint": a.get("endpoint"), "tools": rows,
                "binding_names_not_in_tool_list": unknown_bindings}
    return {"manifest": manifest, "manifest_sha256": _sha(manifest),
            "counts": {"declared_tools": len(rows), "unique_tools": len(seen), "duplicate_names": len(duplicates),
                       "valid_schemas": sum(row["input_schema_valid"] for row in rows), "invalid_schema_names": sorted(set(invalid)),
                       "bound_tools": sum(row["route"] is not None for row in rows),
                       "unbound_tools": sum(row["route"] is None for row in rows), "unknown_bindings": len(unknown_bindings),
                       "review_flags": sum(bool(row["review_flags"]) for row in rows)},
            "duplicate_names": sorted(set(duplicates)), "binding_names_not_in_tool_list": unknown_bindings}


def checked_toolset(args):
    toolset_manifest(args)
    return args

def routes():
    skill_schema = {"type": "object", "properties": {"skill_markdown": {"type": "string", "maxLength": 131072},
                    "files": {"type": "array", "maxItems": 128, "items": {"type": "object"}}},
                    "required": ["skill_markdown", "files"], "additionalProperties": False}
    manifest_schema = {"type": "object", "properties": {"server_name": {"type": "string", "maxLength": 64},
                        "transport": {"type": "string", "enum": ["stdio", "unknown"]},
                        "tools": {"type": "array", "maxItems": 256},
                        "bindings": {"type": "array", "maxItems": 256}},
                        "required": ["server_name", "transport", "tools"], "additionalProperties": False}
    return {
        "skill.bundle_audit": Route("Audit a supplied Agent Skill bundle for frontmatter, missing files, portability, invocation points and secret-like content", "local Python standard library", "local_compute",
                                     lambda a, http: skill_audit(a), skill_args, input_schema=skill_schema),
        "mcp.toolset_manifest": Route("Audit and fingerprint an MCP tools/list response into a portable adapter manifest", "local Python standard library", "local_compute",
                                     lambda a, http: toolset_manifest(a), checked_toolset, input_schema=manifest_schema),
    }
