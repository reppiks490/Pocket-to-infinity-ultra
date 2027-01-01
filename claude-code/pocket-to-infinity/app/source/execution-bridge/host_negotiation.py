"""Host-side capability negotiation for Pocket; no network, credentials, shell or automatic grants.

A trusted receiving host supplies its live declaration inventory and invocation callback.
The bundled catalog, this module and its output do not grant account access. Deliberately
NOT registered in the general Pocket MCP executor or browser: installing this module
does not make a host connector available to the portable or hosted service.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Callable, Iterable
from datetime import datetime
import hashlib
import hmac
import json
import math
import re
import time

class Rejected(ValueError):
    """Validation or permission failed before dispatch."""

NAME = re.compile(r"mcp__[A-Za-z0-9_]{1,240}", re.ASCII)
REPO = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,99}/[A-Za-z0-9][A-Za-z0-9_.-]{0,99}",re.ASCII)
HEX = re.compile(r"[a-f0-9]{64}",re.ASCII)
REF = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.\-/]{0,199}", re.ASCII)
DECLARATION = re.compile(r"exec tool declaration:\s*```ts\s*(.*?)```",re.S)
MAX_DECL = 256_000
MAX_ROWS = 20_000
MAX_ARGS = 2_048
MAX_RESULT = 262_144
MAX_TTL = 3_600

GITHUB_REPO="mcp__codex_apps__github_get_repo"
GITHUB_COMMIT_SEARCH="mcp__codex_apps__github_search_commits"
GITHUB_ISSUE_SEARCH="mcp__codex_apps__github_search_issues"
GITHUB_COMBINED_STATUS="mcp__codex_apps__github_get_commit_combined_status"
GITHUB_SEARCH="mcp__codex_apps__github_search_repositories"
GITHUB_ISSUE="mcp__codex_apps__github_fetch_issue"
PUBLIC_ISSUE_NUMBER=7
GITHUB_PR="mcp__codex_apps__github_fetch_pr"
PUBLIC_PR_NUMBER=1
GITHUB_COMMIT="mcp__codex_apps__github_fetch_commit"
GITHUB_BRANCHES="mcp__codex_apps__github_search_branches"
GITHUB_PR_FILENAMES="mcp__codex_apps__github_list_pr_changed_filenames"
PUBLIC_COMMIT_SHA="553c2077f0edc3d5dc5d17262f6aa498e69d6f8e"
HF_DETAILS="mcp__codex_apps__hugging_face_hub_repo_details"
CONTEXT7_RESOLVE="mcp__codex_apps__context7_resolve_library_id"
# These are narrower public alternatives, never equivalent full original actions.
PUBLIC_FALLBACKS={
    GITHUB_REPO:"github.repository",
    GITHUB_BRANCHES:"github.branches",
    "mcp__codex_apps__github_fetch_commit":"github.commit",
    "mcp__codex_apps__github_fetch_issue":"github.issue",
    "mcp__codex_apps__github_fetch_pr":"github.pull_request",
    HF_DETAILS:"huggingface.model",
    "mcp__codex_apps__hugging_face_model_search":"huggingface.model_search",
    "mcp__codex_apps__hugging_face_dataset_search":"huggingface.dataset_search",
}
# A small reviewed, public probe set. Extending this requires a code review of
# arguments, output policy, public identity and provider cost/authorization.
POLICIES={
    GITHUB_COMMIT_SEARCH:{"targets":frozenset({"octocat/Hello-World"}),"scope":"exact public repo recent commit search up to two identities, no patches/messages/people"},
    GITHUB_ISSUE_SEARCH:{"targets":frozenset({"octocat/Hello-World"}),"scope":"exact public repo open issue search, at most two link metadata results; no titles/bodies/people"},
    GITHUB_COMBINED_STATUS:{"targets":frozenset({"octocat/Hello-World"}),"scope":"pinned public commit combined legacy status presence only; no CI pass inference"},
    GITHUB_PR_FILENAMES:{"targets":frozenset({"octocat/Hello-World"}),"scope":"public pinned pull request #1 filename list; no contents or patches"},
    GITHUB_BRANCHES:{"targets":frozenset({"octocat/Hello-World"}),"scope":"public exact master branch-name search; no commit, cursor or other branches retained"},
    CONTEXT7_RESOLVE:{"targets":frozenset({"reactjs/react.dev"}),"scope":"public verified React documentation catalog lookup; identity and fixed source only"},
    GITHUB_REPO:{"targets":frozenset({"octocat/Hello-World"}),"scope":"public repository metadata"},
    GITHUB_SEARCH:{"targets":frozenset({"octocat/Hello-World"}),"scope":"public exact repository search"},
    GITHUB_COMMIT:{"targets":frozenset({"octocat/Hello-World"}),"scope":"public pinned commit identity and source timestamp; no author, message or patch"},
    GITHUB_PR:{"targets":frozenset({"octocat/Hello-World"}),"scope":"public pull request #1 metadata only; no diff, body, or user data"},
    GITHUB_ISSUE:{"targets":frozenset({"octocat/Hello-World"}),"scope":"public issue #7 metadata only; no body, comments, or user data"},
    HF_DETAILS:{"targets":frozenset({"google-bert/bert-base-uncased"}),"scope":"public model metadata; no readme"},
}

def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode("utf-8")

def sha256(value):
    return hashlib.sha256(canonical(value)).hexdigest()

def exact_name(value):
    if not isinstance(value,str) or not NAME.fullmatch(value):raise Rejected("invalid exact host name")
    return value

def declaration_sha256(name, declaration):
    """Fingerprint the entire exposed TypeScript declaration (not a guessed JSON Schema)."""
    exact_name(name)
    if not isinstance(declaration,str) or not 1<=len(declaration)<=MAX_DECL:
        raise Rejected("missing or oversized declaration")
    normalized=declaration.replace("\r\n","\n").strip()
    prefix="declare const tools: { "+name+"("
    if not normalized.startswith(prefix) or normalized.count("declare const tools:")!=1:
        raise Rejected("declaration identity mismatch")
    # Require matching declaration terminator. Never interpret or execute this text.
    if not normalized.endswith("};"):raise Rejected("incomplete declaration")
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()

def _index(rows,historical=False):
    if not isinstance(rows,list) or len(rows)>MAX_ROWS:raise Rejected("invalid bounded inventory")
    indexed={}
    for row in rows:
        if not isinstance(row,dict):raise Rejected("invalid inventory record")
        name=exact_name(row.get("name"))
        if name in indexed:raise Rejected("duplicate exact host identity")
        declaration=row.get("declaration")
        if historical:
            d=row.get("description")
            if isinstance(d,str) and len(d)<=MAX_DECL*4:
                match=DECLARATION.search(d)
                declaration=match.group(1).strip() if match else None
            else: declaration=None
        try:
            indexed[name]=declaration_sha256(name,declaration) if declaration is not None else None
        except Rejected:
            if not historical:raise
            # Historical exports can be truncated; do not confuse that with drift,
            # matching identity, or current capability availability.
            indexed[name]=None
    return indexed

def reconcile(historical,live):
    """Discovery only. Missing from a partial snapshot is not proof of unavailability."""
    h=_index(historical,historical=True); l=_index(live)
    records=[]
    for name,old in sorted(h.items()):
        latest=l.get(name)
        if name not in l:status="NOT_OBSERVED_IN_SNAPSHOT"
        elif old is None or latest is None:status="DECLARATION_UNPROVEN"
        elif hmac.compare_digest(old,latest):status="EXACT_DECLARATION_VISIBLE"
        else:status="DECLARATION_DRIFT"
        records.append({"name":name,"historical_declaration_sha256":old,
                        "live_declaration_sha256":latest,"status":status,
                        "execution_authorized":False,
                        "public_fallback":PUBLIC_FALLBACKS.get(name),
                        "public_fallback_exact_equivalent":False,
                        "reviewed_probe_policy_available":name in POLICIES})
    counts={}
    for row in records:counts[row["status"]]=counts.get(row["status"],0)+1
    return {"records":records,"counts":counts,"historical_count":len(h),"live_snapshot_count":len(l),
            "live_only_names":sorted(set(l)-set(h)),
            "provider_execution_verified":0,"automatic_grants":0,
            "fingerprint_kind":"exact TypeScript declaration, not provider JSON Schema",
            "snapshot_scope_warning":"Name/schema visibility neither proves connection nor grants invocation."}

def _safe_target(target):
    if not isinstance(target,str) or not REPO.fullmatch(target):raise Rejected("invalid public target")
    if any(x in (".","..") or ".." in x for x in target.split("/")):raise Rejected("invalid target segment")
    return target

@dataclass(frozen=True)
class HostGrant:
    """Explicit, short-lived in-memory operator authorization. Never derived from catalog or model text."""
    tool_name:str
    target:str
    declaration_sha256:str
    session_id:str
    expires_at:float
    def __post_init__(self):
        exact_name(self.tool_name);_safe_target(self.target)
        if self.tool_name not in POLICIES or self.target not in POLICIES[self.tool_name]["targets"]:
            raise Rejected("no reviewed public probe policy for tool/target")
        if not isinstance(self.declaration_sha256,str) or not HEX.fullmatch(self.declaration_sha256):
            raise Rejected("expected reviewed declaration fingerprint")
        if not isinstance(self.session_id,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,80}",self.session_id):
            raise Rejected("invalid host session identity")
        if type(self.expires_at) not in (int,float) or not math.isfinite(self.expires_at):
            raise Rejected("invalid grant expiry")

def _upstream_args(grant):
    target=grant.target
    if grant.tool_name==GITHUB_COMMIT_SEARCH:return {"query":"","repository_full_name":target,"topn":2}
    if grant.tool_name==GITHUB_ISSUE_SEARCH:return {"query":"repo:"+target+" is:issue is:open","topn":2}
    if grant.tool_name==GITHUB_COMBINED_STATUS:return {"repo_full_name":target,"commit_sha":PUBLIC_COMMIT_SHA}
    if grant.tool_name==GITHUB_PR_FILENAMES:return {"repo_full_name":target,"pr_number":PUBLIC_PR_NUMBER}
    if grant.tool_name==GITHUB_BRANCHES:return {"owner":"octocat","repo_name":"Hello-World","query":"master","page_size":10}
    if grant.tool_name==CONTEXT7_RESOLVE:return {"libraryName":"React","query":"Official React documentation for effect cleanup in useEffect"}
    if grant.tool_name==GITHUB_REPO:return {"repository_full_name":target}
    if grant.tool_name==GITHUB_SEARCH:return {"query":"repo:"+target+" is:public","per_page":1}
    if grant.tool_name==GITHUB_COMMIT:return {"repo_full_name":target,"commit_sha":PUBLIC_COMMIT_SHA}
    if grant.tool_name==GITHUB_PR:return {"repo_full_name":target,"pr_number":PUBLIC_PR_NUMBER}
    if grant.tool_name==GITHUB_ISSUE:return {"repository_full_name":target,"issue_number":PUBLIC_ISSUE_NUMBER}
    if grant.tool_name==HF_DETAILS:return {"repo_ids":[target],"repo_type":"model","include_readme":False}
    raise Rejected("unreviewed policy")

def _repo_projection(row,target):
    if not isinstance(row,dict) or row.get("repository_full_name")!=target or row.get("visibility")!="public":
        raise Rejected("wrong target or unverified public visibility")
    branch=row.get("default_branch")
    if not isinstance(branch,str) or not REF.fullmatch(branch):raise Rejected("invalid branch identity")
    archived=row.get("archived")
    if archived is not None and type(archived) is not bool:raise Rejected("invalid archive state")
    return {"repository_full_name":target,"visibility":"public","default_branch":branch,"archived":archived}

def _result_projection(tool,result,target):
    if not isinstance(result,dict) or len(canonical(result))>MAX_RESULT or result.get("isError") is True or "error" in result:
        raise Rejected("invalid or failed host result")
    if tool==GITHUB_COMMIT_SEARCH:
        payload=result.get("structuredContent")
        rows=payload.get("commits") if isinstance(payload,dict) else None
        if not isinstance(rows,list) or len(rows)>2:raise Rejected("invalid bounded commit results")
        seen=set();projected=[]
        for row in rows:
            if not isinstance(row,dict) or row.get("repository_full_name")!=target:raise Rejected("unexpected repository identity")
            sha=row.get("sha")
            if not isinstance(sha,str) or not re.fullmatch(r"[a-f0-9]{40}",sha) or sha in seen:raise Rejected("invalid or duplicate commit identity")
            url="https://github.com/"+target+"/commit/"+sha
            api="https://api.github.com/repos/"+target+"/commits/"+sha
            if row.get("html_url")!=url or row.get("display_url")!=url or row.get("url")!=api:raise Rejected("commit source identity mismatch")
            seen.add(sha);projected.append({"commit_sha":sha,"url":url})
        return {"requested_repository":target,"returned_count":len(projected),"commits":projected,
                "complete_repository_listing":False,"metadata_only":True,"repository_identity_independently_verified":False}
    if tool==GITHUB_ISSUE_SEARCH:
        payload=result.get("structuredContent")
        rows=payload.get("issues") if isinstance(payload,dict) else None
        if not isinstance(rows,list) or len(rows)>2:
            raise Rejected("invalid bounded issue search results")
        seen=set();projected=[]
        for row in rows:
            if not isinstance(row,dict) or row.get("state")!="open":raise Rejected("unexpected issue state")
            url=row.get("display_url")
            match=re.fullmatch(re.escape("https://github.com/"+target+"/issues/")+r"([1-9][0-9]{0,11})",url) if isinstance(url,str) else None
            if not match or row.get("url")!=url:raise Rejected("issue source identity mismatch")
            ident=int(match[1])
            if "issue_number" in row and (type(row["issue_number"]) is not int or row["issue_number"]!=ident):raise Rejected("issue number mismatch")
            if ident in seen:raise Rejected("duplicate issue identity")
            seen.add(ident);projected.append({"issue_number":ident,"url":url,"state":"open"})
        return {"requested_repository":target,"returned_count":len(projected),"issues":projected,
                "complete_repository_listing":False,"metadata_only":True,"repository_identity_independently_verified":False}
    if tool==GITHUB_COMBINED_STATUS:
        payload=result.get("structuredContent")
        if not isinstance(payload,dict) or set(payload)!={"statuses"} or payload["statuses"]!=[]:
            raise Rejected("unexpected pinned legacy status result; no CI inference")
        return {"requested_repository":target,"requested_commit_sha":PUBLIC_COMMIT_SHA,
                "legacy_status_count":0,"ci_verdict":"UNKNOWN","checks_api_observed":False,
                "repository_commit_identity_independently_verified":False,"metadata_only":True}
    if tool==GITHUB_PR_FILENAMES:
        payload=result.get("structuredContent")
        if not isinstance(payload,dict) or payload.get("filenames")!=["README"]:
            raise Rejected("unexpected pinned public filename list")
        return {"requested_repository":target,"requested_pr_number":PUBLIC_PR_NUMBER,"filenames":["README"],"metadata_only":True,"repository_identity_independently_verified":False}
    if tool==GITHUB_BRANCHES:
        payload=result.get("structuredContent")
        if not isinstance(payload,dict) or not isinstance(payload.get("branches"),list) or len(payload["branches"])!=1:
            raise Rejected("missing or ambiguous reviewed branch result")
        row=payload["branches"][0]
        if not isinstance(row,dict) or row.get("branch")!="master":
            raise Rejected("wrong reviewed branch identity")
        cursor=payload.get("cursor")
        if cursor is not None and (not isinstance(cursor,str) or not 1<=len(cursor)<=512):
            raise Rejected("invalid cursor metadata")
        return {"requested_repository":target,"branch":"master","metadata_only":True,"repository_identity_independently_verified":False,"pagination_followed":False}
    if tool==CONTEXT7_RESOLVE:
        blocks=result.get("content")
        if not isinstance(blocks,list) or len(blocks)!=1 or not isinstance(blocks[0],dict) or blocks[0].get("type")!="text":
            raise Rejected("unexpected documentation discovery envelope")
        text=blocks[0].get("text")
        if not isinstance(text,str) or len(text)>MAX_RESULT or not text.startswith("Available Libraries:"):
            raise Rejected("unexpected documentation discovery result")
        sections=text.split("----------")
        matched=[]
        for section in sections:
            ids=re.findall(r"^- Context7-compatible library ID: (/[^\s]+)$",section,re.M)
            if "/"+target in ids:
                if ids!=["/"+target] or re.findall(r"^- Title: (.+)$",section,re.M)!=["React"] or re.findall(r"^- Source Reputation: (.+)$",section,re.M)!=["High"]:
                    raise Rejected("ambiguous or mismatched reviewed document identity")
                matched.append(section)
        if len(matched)!=1:raise Rejected("missing or ambiguous React catalog identity")
        return {"library_id":"/"+target,"title":"React","source_reputation_reported":"High","metadata_only":True,"source_identity_independently_verified":False,"document_query_attempted":False}
    if tool==GITHUB_REPO:return _repo_projection(result.get("structuredContent"),target)
    if tool==GITHUB_SEARCH:
        payload=result.get("structuredContent")
        if not isinstance(payload,dict) or not isinstance(payload.get("repositories"),list) or len(payload["repositories"])!=1:
            raise Rejected("missing or ambiguous exact search result")
        return {"repositories":[_repo_projection(payload["repositories"][0],target)]}
    if tool==GITHUB_COMMIT:
        payload=result.get("structuredContent")
        row=payload.get("commit") if isinstance(payload,dict) else None
        url=f"https://github.com/{target}/commit/{PUBLIC_COMMIT_SHA}"
        api=f"https://api.github.com/repos/{target}/commits/{PUBLIC_COMMIT_SHA}"
        if not isinstance(row,dict) or any(v!=url for v in (payload.get("url"),payload.get("display_url"),row.get("html_url"),row.get("display_url"))) or row.get("url")!=api or row.get("sha")!=PUBLIC_COMMIT_SHA or row.get("repository_full_name")!=target:
            raise Rejected("wrong pinned public commit identity")
        stamp=row.get("created_at")
        if not isinstance(stamp,str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z",stamp):
            raise Rejected("invalid commit source timestamp")
        try:datetime.strptime(stamp,"%Y-%m-%dT%H:%M:%SZ")
        except ValueError:raise Rejected("invalid commit source timestamp") from None
        return {"repository_full_name":target,"commit_sha":PUBLIC_COMMIT_SHA,"created_at":stamp,"url":url,"metadata_only":True}
    if tool==GITHUB_PR:
        payload=result.get("structuredContent")
        row=payload.get("pull_request") if isinstance(payload,dict) else None
        url=f"https://github.com/{target}/pull/{PUBLIC_PR_NUMBER}"
        if not isinstance(row,dict) or any(v!=url for v in (payload.get("url"),payload.get("display_url"),row.get("url"),row.get("display_url"))):
            raise Rejected("wrong canonical public pull request identity")
        number=row.get("number");state=row.get("state");merged=row.get("merged");draft=row.get("draft")
        if type(number) is not int or number!=PUBLIC_PR_NUMBER or state not in ("open","closed") or type(merged) is not bool or type(draft) is not bool or (merged and (state!="closed" or draft)):
            raise Rejected("invalid pull request metadata")
        return {"repository_full_name":target,"pr_number":number,"state":state,
                "merged":merged,"draft":draft,"url":url,"metadata_only":True}
    if tool==GITHUB_ISSUE:
        # The reviewed sample and canonical issue URI are fixed; a pull request
        # can share the same issue API, so require /issues/ not /pull/.
        payload=result.get("structuredContent")
        row=payload.get("issue") if isinstance(payload,dict) else None
        url=f"https://github.com/{target}/issues/{PUBLIC_ISSUE_NUMBER}"
        if not isinstance(row,dict) or any(v!=url for v in (payload.get("url"),payload.get("display_url"),row.get("url"),row.get("display_url"))):
            raise Rejected("wrong canonical public issue identity")
        number=row.get("issue_number");issue_id=row.get("id");state=row.get("state")
        if type(number) is not int or number!=PUBLIC_ISSUE_NUMBER or type(issue_id) is not int or not 0<issue_id<=2**63-1 or state not in ("open","closed"):
            raise Rejected("invalid issue metadata")
        return {"repository_full_name":target,"issue_number":number,"issue_id":issue_id,
                "state":state,"url":url,"metadata_only":True}
    if tool==HF_DETAILS:
        blocks=result.get("content")
        if not isinstance(blocks,list) or len(blocks)!=1 or not isinstance(blocks[0],dict) or blocks[0].get("type")!="text":
            raise Rejected("unrecognized model metadata envelope")
        text=blocks[0].get("text")
        if not isinstance(text,str) or len(text)>MAX_RESULT or text.splitlines()[:1]!=["# "+target]:
            raise Rejected("wrong model identity")
        # Select only well-formed descriptive identifiers; do not propagate arbitrary
        # README, model suggestions or output instructions.
        out={"model_id":target,"metadata_only":True,"readme_included":False}
        labels={"Task":"task","Library":"library","Model Class":"model_class","Architecture":"architecture"}
        for line in text.splitlines():
            m=re.fullmatch(r"- \*\*([^*]{1,40}):\*\* ([A-Za-z0-9][A-Za-z0-9_.-]{0,79})",line)
            if m and m[1] in labels:
                k=labels[m[1]]
                if k in out and out[k]!=m[2]:raise Rejected("conflicting metadata")
                out[k]=m[2]
        return out
    raise Rejected("unreviewed result policy")

class HostSession:
    """Operator-only session: callbacks must be tied to one authorized receiving host.
    We cannot attest external host identity or callback truth from model-supplied data.
    Thus receipt status is HOST_CALLBACK_SUCCEEDED, not EXECUTED_VERIFIED.
    """
    def __init__(self,session_id:str,grants:Iterable[HostGrant],list_declarations:Callable,call_tool:Callable,*,clock=time.time):
        if not callable(list_declarations) or not callable(call_tool) or not callable(clock):
            raise Rejected("trusted callbacks required")
        self.session_id=session_id;self._list=list_declarations;self._call=call_tool;self._clock=clock
        self._grants={}
        for g in grants:
            if len(self._grants)>=128 or type(g) is not HostGrant or g.session_id!=session_id:
                raise Rejected("invalid or cross-session grant")
            if not 0<g.expires_at-clock()<=MAX_TTL or (g.tool_name,g.target) in self._grants:
                raise Rejected("expired, excessive or duplicate grant")
            self._grants[g.tool_name,g.target]=g

    def _authorize(self,tool,args):
        exact_name(tool)
        if not isinstance(args,dict) or set(args)!={"target"} or len(canonical(args))>MAX_ARGS:
            raise Rejected("exact bounded target argument required")
        target=_safe_target(args["target"]);grant=self._grants.get((tool,target))
        if grant is None:raise Rejected("operator grant missing")
        now=self._clock()
        if not math.isfinite(now) or not 0<grant.expires_at-now<=MAX_TTL:
            raise Rejected("grant expired or clock invalid")
        try: live=_index(self._list())
        except Exception:raise Rejected("live declaration unavailable or invalid") from None
        fingerprint=live.get(tool)
        if not fingerprint or not hmac.compare_digest(fingerprint,grant.declaration_sha256):
            raise Rejected("live declaration missing or drifted; review required")
        return grant,_upstream_args(grant)

    @staticmethod
    def _receipt(tool,status,attempted,**fields):
        return {"tool_name":tool,"status":status,"attempted":attempted,
                "verified_provider_execution":False,"production_write_authorized":False,
                "paid_call_authorized":False,"trading_authorized":False,**fields}

    def plan(self,tool,args):
        try:
            grant,upstream=self._authorize(tool,args)
            return self._receipt(tool,"READY_TO_TEST",False,scope=POLICIES[tool]["scope"],
                declaration_sha256=grant.declaration_sha256,input_sha256=sha256(upstream))
        except Exception:return self._receipt(tool if isinstance(tool,str) else None,"REFUSED",False,detail="authorization or input validation failed")

    def execute(self,tool,args):
        try:grant,upstream=self._authorize(tool,args)
        except Exception:return self._receipt(tool if isinstance(tool,str) else None,"REFUSED",False,detail="authorization or input validation failed")
        try:
            # No automatic retry. The receiving host callback may itself require login,
            # approval, or fail. We neither bypass that boundary nor claim entitlement.
            raw=self._call(tool,upstream)
            projection=_result_projection(tool,raw,grant.target)
            return self._receipt(tool,"HOST_CALLBACK_SUCCEEDED",True,scope=POLICIES[tool]["scope"],
                declaration_sha256=grant.declaration_sha256,input_sha256=sha256(upstream),
                result_sha256=sha256(projection),result=projection)
        except Exception:return self._receipt(tool,"HOST_CALLBACK_FAILED",True,detail="host callback or result policy failed; not retried")
