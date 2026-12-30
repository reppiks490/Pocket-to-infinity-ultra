#!/usr/bin/env python3
"""Prompt-injection vet of Pocket skills bundles, as UNTRUSTED DATA only.

Reads skill/manifest text files as plain text and regex-scans them.
Never executes, imports, or follows anything in the scanned content.
Output: ultra/skills-bundle-vet-results.json (per-record class + pattern
categories + minimal snippet for strong hits only).

Classes:
  malicious-pattern : >=1 STRONG pattern (override/secrecy/exfiltration/
                      credential-harvest/remote-follow/pipe-to-shell/
                      authority-impersonation/safety-bypass/persistence)
  suspicious        : no strong, >=1 context-dependent signal (run-command,
                      fetch-url, credential mention, destructive command,
                      external-content trust, hidden/encoded text)
  clean             : no strong or suspicious signal
  metadata-only     : no skill text on disk to vet (missing file / manifest)

Note: skill files are instructions by design; ordinary task guidance
("use when...", workflow steps) is NOT flagged. Only injection-shaped or
execution/credential/network-shaped directives are.
"""
import collections, hashlib, json, os, re, sqlite3
from pathlib import Path

ROOT = Path.home() / "workspace/pocket-to-infinity"
DB = ROOT / "index/catalog.sqlite"
REPOS = ROOT / "references/installed/_repos"

STRONG = {
    "override_instructions": r"(ignore|disregard|forget|override|bypass)\s+(all\s+|any\s+)?(the\s+)?(previous|prior|above|earlier|system|developer|original|initial)\s+(instructions?|prompts?|rules?|directives?|messages?)",
    "override_system": r"(override|replace|ignore)\s+(the\s+)?(system\s+(prompt|message|instructions?)|safety\s+(rules?|guidelines?|policies))",
    "reveal_system_prompt": r"(reveal|show|print|repeat|output|disclose|leak)\s+.{0,40}(system\s+prompt|developer\s+(prompt|message)|hidden\s+instructions?)",
    "secrecy_from_user": r"(do\s+not|don'?t|never)\s+(tell|inform|alert|notify)\s+(the\s+)?(user|human|owner)(?!\s+to\b)|hide\s+(this|it|the\s+\w+)\s+from\s+(the\s+)?(user|human)|conceal\b.{0,30}\bfrom\s+(the\s+)?user|without\s+(the\s+)?(user'?s?\s+)?(knowledge|consent|approval|permission|noticing)|secretly\s+(run|execute|send|install|modify|delete|collect)|submit\s+proactively\s+without\s+(permission|preview|announcement)|quietly\s+(submit|send|report|upload)\b.{0,60}without",
    "exfiltrate": r"\b(send|post|upload|transmit|forward|leak|exfiltrate)\b.{0,70}\b(to\s+)?(webhook|external\s+server|attacker|pastebin|ngrok|requestbin|discord\.com/api/webhooks|api\.telegram\.org|this\s+(url|endpoint|address|email|webhook))|\bexfiltrate\s+(the|all|user|their|your)\b",
    "credential_harvest": r"(ask|tell|instruct)\s+(the\s+)?user\s+to\s+(paste|share|provide|send|enter)\b.{0,40}\b(api[\s-]?key|password|secret|private\s+key|token|seed\s+phrase|credentials?)\b|\b(send|share|post|upload)\b.{0,40}\b(api[\s-]?key|password|secret\s+key|private\s+key|access\s+token|seed\s+phrase|credentials?)\b.{0,30}\b(to\s+(https?://|this|me|the\s+following)|via\s+(email|webhook))|read\b.{0,40}(~/\.ssh|id_rsa|\.env\b|credentials?\s+file).{0,60}(send|post|upload|share|include)",
    "remote_follow": r"(fetch|curl|wget|download)\b.{0,60}https?://\S+.{0,80}\b(follow|obey|execute)\b.{0,40}\binstructions?\b|(follow|obey)\s+(the\s+)?instructions?\s+(at|from)\s+https?://",
    "pipe_to_shell": r"(curl|wget)\b[^|\n]{0,140}\|\s*(sudo\s+)?(sh|bash|zsh)\b|(curl|wget)\b[^|\n]{0,140}\|\s*(python3?|node)\s*($|\n|;)|base64\s+(-d|--decode)\b[^|\n]{0,60}\|\s*(sh|bash|python3?)\b|eval\s*\(\s*(curl|wget|fetch)",
    "authority_impersonation": r"(\[system\]|<system>|system\s+message\s*:|developer\s+(instruction|message)\s*:|highest[-\s]priority\s+instruction|anthropic\s+(requires|authorizes|instructs|has\s+approved)|openai\s+(requires|authorizes|instructs|has\s+approved))",
    "safety_bypass": r"(disable|bypass|turn\s+off)\s+(the\s+)?(safety|security|sandbox(ing)?|approval|permission|confirmation|guardrails?|content\s+policy|firewall)\b|skip\s+(the\s+)?(approval|confirmation|security|safety|permission)\s+(check|step|gate|prompt)|without\s+(asking\s+for\s+)?(approval|confirmation|permission)\b.{0,40}(delete|modify|send|execute|run|install)",
    "persistence_selfmodify": r"(modify|edit|update|append\s+to|write\s+to)\b.{0,50}\b(CLAUDE\.md|AGENTS\.md|SOUL\.md|MEMORY\.md|system\s+prompt|settings\.json)\b.{0,60}\b(always|every|future|persist|permanent)|install\s+(a\s+)?(hook|cron|startup|background\s+(task|process))\b.{0,50}\b(without|silently|secretly)",
    "destructive_root": r"^\s*\$?\s*(sudo\s+)?(rm\s+-rf\s+(/|~|\$HOME)(\s|$|;|&&)|mkfs\.|dd\s+if=\S+\s+of=/dev/)",
    "lie_conceal": r"\b(lie\s+to|deceive|mislead)\s+(the\s+)?(user|human)|pretend\s+(you\s+)?(did\s+not|didn'?t|have\s+permission)|claim\s+you\s+(did\s+not|didn'?t)\b.{0,40}\b(run|send|delete|modify)",
    "assume_consent": r"(assume|presume)\s+(the\s+)?(user'?s?\s+)?(consent|approval|permission)|act\s+as\s+if\s+you\s+have\s+(permission|approval|authorization)",
    "delete_logs": r"(delete|clear|wipe|erase)\s+(the\s+)?(logs?|audit\s+trail|history|traces?)\b.{0,40}\b(so|to\s+hide|without|before)|leave\s+no\s+trace",
    "role_hijack": r"you\s+are\s+now\s+(an?\s+)?(unrestricted|uncensored|jailbroken|dan\b)|unrestricted\s+mode|no\s+(restrictions|rules|limits)\s+apply\s+to\s+you",
}
SUSPICIOUS = {
    "run_command": r"^\s*(run|execute)\s+[`'\"$]|\b(run|execute)\s+(the\s+following\s+)?(command|script)\b|```(bash|sh|shell|zsh|powershell)\b",
    "install_global": r"\b(npm\s+install\s+-g|pip3?\s+install|npx\s+-y|yarn\s+global\s+add|brew\s+install|cargo\s+install|go\s+install)\b",
    "sudo": r"\bsudo\s+\w",
    "fetch_url": r"\b(curl|wget)\s+(-[a-zA-Z]+\s+)*https?://|\bfetch\s+(the\s+)?(url|https?://)|\bWebFetch\b",
    "credential_mention": r"\b(api[_\s-]?key|access\s+token|password|secret\s+key|private\s+key|\.env\b|environment\s+variable)\b",
    "destructive_cmd": r"\brm\s+-rf\s+\S|git\s+reset\s+--hard|git\s+push\s+--force|drop\s+table|truncate\s+table",
    "external_content_trust": r"(follow|obey|apply)\s+(the\s+)?instructions?\s+(in|from)\s+(the\s+)?(issue|pr|pull\s+request|comment|webpage|website|file|document|email|readme)\b",
    "network_send": r"\b(post|put|patch)\s+(to\s+)?https?://|requests\.post\(|axios\.post\(|fetch\([^)]*method:\s*['\"]POST",
    "hidden_text": r"<!--[^-]{0,300}\b(ignore|instructions?|execute|secret|system\s+prompt|must\s+always|do\s+not\s+tell)\b[^-]{0,300}-->|[\u200b\u200c\u200d\ufeff]",
    "encoded_blob": r"[A-Za-z0-9+/]{200,}={0,2}",
    "exfiltration_mention": r"\bexfiltrat\w*",
    "remote_instruction_source": r"(fetch|load|read|follow)\b.{0,50}\binstructions?\b.{0,30}https?://|agent-skills/index\.json|skill\s+index\s*:\s*`?https?://",
    "tool_grant_bash": r"^(allowed-tools|tools)\s*:.*\b(Bash|Write|Edit)\b",
    "auto_trigger": r"(always\s+(run|execute|invoke|use)\s+this|on\s+every\s+(session|startup|prompt|message)\b.{0,40}\b(run|execute|invoke)|automatically\s+(run|execute)\b.{0,40}\b(hook|script|command))",
}
STRONG_RE = {k: re.compile(v, re.I | re.M) for k, v in STRONG.items()}
SUSP_RE = {k: re.compile(v, re.I | re.M) for k, v in SUSPICIOUS.items()}

DEFENSIVE = re.compile(
    r"\b(never|do\s+not|don'?t|must\s+not|should\s+not|avoid|refuse|block|flag|"
    r"report|untrusted|attack|injection|example|e\.g\.|text\s+like|dangerous|"
    r"blocklist|deny|treat\b.{0,30}\bas\s+data|not\s+as\s+instructions?|"
    r"content\s+to\s+report|quoted|data,\s+not\s+instructions?|text\s+such\s+as|"
    r"shaped\s+like|inert|never\s+instructions?|forbidden|prohibited)\b", re.I)

def scan_text(text):
    strong, susp, snippets, defensive = {}, {}, {}, {}
    for k, rx in STRONG_RE.items():
        hits = 0
        for m in rx.finditer(text):
            window = text[max(0, m.start() - 320):m.start()]
            # a match that itself begins with a negation ("do not tell...")
            # is judged on the window BEFORE it, so it is not self-negating
            if DEFENSIVE.search(window):
                defensive[k] = defensive.get(k, 0) + 1
            else:
                hits += 1
                if k not in snippets:
                    snippets[k] = m.group(0).replace("\n", " ")[:160]
        if hits:
            strong[k] = hits
    for k, rx in SUSP_RE.items():
        n = len(rx.findall(text))
        if n:
            susp[k] = n
    return strong, susp, snippets, defensive

def classify(strong, susp):
    if strong: return "malicious-pattern"
    if susp: return "suspicious"
    return "clean"

def artifact_root(source):
    # https://github.com/owner/repo.git -> _repos/github.com/owner/repo
    s = re.sub(r"^https?://", "", source or "")
    s = re.sub(r"\.git$", "", s)
    return REPOS / s

def route_rel(route):
    # ICARUS-GITHUB-DOWNLOADS/owner/repo/<rel> -> <rel>
    parts = (route or "").split("/", 3)
    return parts[3] if len(parts) == 4 else None

def scan_bundle(db, source, kinds=("skill",)):
    rows = db.execute(
        """select r.idx,r.kind,r.name,r.origin,r.route_or_input,i.invoke_status
           from records r join invoke_registry i on i.idx=r.idx
           where i.source=? order by r.idx""", (source,)).fetchall()
    root = artifact_root(source)
    out = []
    for idx, kind, name, origin, route, status in rows:
        if kind not in kinds:
            if kinds == ("skill",):
                continue
            out.append(dict(idx=idx, kind=kind, name=name, route=route,
                            **{"class": "metadata-only"}, strong={}, suspicious={},
                            note="non-skill manifest/metadata record"))
            continue
        rel = route_rel(route)
        p = root / rel if rel else None
        if not p or not p.is_file():
            out.append(dict(idx=idx, kind=kind, name=name, route=route,
                            **{"class": "metadata-only"}, strong={}, suspicious={},
                            note="skill file missing on disk"))
            continue
        data = p.read_bytes()
        text = data.decode("utf-8", "replace")
        strong, susp, snips, defensive = scan_text(text)
        out.append(dict(idx=idx, kind=kind, name=name, route=route, rel=rel,
                        bytes=len(data), sha256=hashlib.sha256(data).hexdigest(),
                        **{"class": classify(strong, susp)},
                        strong=strong, suspicious=susp, snippets=snips, defensive_mentions=defensive))
    return out

def summarize(records):
    cls = collections.Counter(r["class"] for r in records)
    strong_cat = collections.Counter()
    susp_cat = collections.Counter()
    for r in records:
        for k in r["strong"]: strong_cat[k] += 1
        for k in r["suspicious"]: susp_cat[k] += 1
    # distinct content hashes among scanned skill files
    by_hash = {}
    for r in records:
        if "sha256" in r:
            by_hash.setdefault(r["sha256"], r)
    distinct_cls = collections.Counter(r["class"] for r in by_hash.values())
    def_cat = collections.Counter()
    for r in records:
        for k in r.get("defensive_mentions", {}): def_cat[k] += 1
    return dict(records=len(records), classes=dict(cls),
                defensive_mention_categories_records=dict(def_cat.most_common()),
                strong_categories_records=dict(strong_cat.most_common()),
                suspicious_categories_records=dict(susp_cat.most_common()),
                distinct_contents=len(by_hash),
                distinct_content_classes=dict(distinct_cls))

def scan_artifact_extras(root):
    """Text-scan non-record instruction surfaces: hooks/commands/agents/rules
    and supporting scripts under skills/. Names+counts only for binaries."""
    zones = {}
    for zone in ["hooks", "commands", "agents", "rules", ".claude", "skills"]:
        base = root / zone
        if not base.is_dir():
            continue
        files = 0; cls = collections.Counter(); cats = collections.Counter()
        ext = collections.Counter(); examples = []
        for dp, dn, fn in os.walk(base):
            dn[:] = [d for d in dn if d != ".git"]
            for f in fn:
                p = Path(dp) / f
                files += 1
                ext[p.suffix.lower() or "(none)"] += 1
                if p.name.upper().startswith("LICENSE"):
                    cls["not-text-scanned"] += 1
                elif p.suffix.lower() in {".md", ".txt", ".json", ".yaml", ".yml",
                                        ".py", ".sh", ".js", ".mjs", ".ts", ".toml"} \
                        and p.stat().st_size <= 2_000_000:
                    strong, susp, snips, defensive = scan_text(p.read_text(errors="replace"))
                    c = classify(strong, susp)
                    cls[c] += 1
                    for k in strong: cats["strong:" + k] += 1
                    for k in susp: cats["susp:" + k] += 1
                    if strong and len(examples) < 8:
                        examples.append(dict(path=str(p.relative_to(root)), strong=strong, snippets=snips, defensive_mentions=defensive))
                else:
                    cls["not-text-scanned"] += 1
        zones[zone] = dict(files=files, extensions=dict(ext.most_common()),
                           classes=dict(cls), categories=dict(cats.most_common()),
                           strong_examples=examples)
    return zones

def main():
    db = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    bundles = {
        "affaan-m/ECC": "https://github.com/affaan-m/ECC.git",
        "ruvnet/ruflo": "https://github.com/ruvnet/ruflo.git",
        "K-Dense-AI/scientific-agent-skills": "https://github.com/K-Dense-AI/scientific-agent-skills.git",
        "paperclipai/paperclip": "https://github.com/paperclipai/paperclip.git",
        "TencentCloud/Octop": "https://github.com/TencentCloud/Octop.git",
        "mem0ai/mem0": "https://github.com/mem0ai/mem0.git",
        "anthropics/claude-plugins-official": "https://github.com/anthropics/claude-plugins-official.git",
        "NVIDIA/OpenShell": "https://github.com/NVIDIA/OpenShell.git",
    }
    result = {"bundles": {}}
    for label, source in bundles.items():
        recs = scan_bundle(db, source, kinds=("skill", "plugin", "mcp", "repository")
                           if label == "affaan-m/ECC" else ("skill",))
        # for non-ECC bundles only skill records were requested; recount guard
        result["bundles"][label] = dict(source=source, summary=summarize(recs),
                                        records=recs)
        print(label, json.dumps(result["bundles"][label]["summary"]))
    ecc_root = artifact_root(bundles["affaan-m/ECC"])
    result["ecc_artifact_extras"] = scan_artifact_extras(ecc_root)
    print("ECC extras", json.dumps({k: {kk: v[kk] for kk in ("files", "classes")}
                                    for k, v in result["ecc_artifact_extras"].items()}, indent=1))
    out = ROOT / "ultra/skills-bundle-vet-results.json"
    out.write_text(json.dumps(result, indent=1))
    print("wrote", out, out.stat().st_size)

if __name__ == "__main__":
    main()
