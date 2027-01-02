"""Synthetic reference identity/provenance receipts. Never fetch or grant reuse."""
import hashlib
import json
import re
import string
from urllib.parse import urlsplit

MAX_ROWS=10000
MAX_BYTES=4*1024*1024
HASH=re.compile(r"[0-9a-f]{64}\Z")
COMMIT=re.compile(r"[0-9a-f]{40}\Z")
ID=re.compile(r"[A-Za-z0-9_.-]{1,128}\Z")
HOST=re.compile(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+invalid\Z")
STATES=("declared","missing","unknown","expired","restricted")
UNRESERVED=set(string.ascii_letters+string.digits+"-._~")

def _need(ok,reason):
    if not ok:raise ValueError(reason)
def _match(regex,value):return type(value) is str and regex.fullmatch(value) is not None
def _digest(data):return hashlib.sha256(json.dumps(data,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()

def _text(value):
    _need(type(value) is str and 0<len(value)<=4096 and value.strip(),"bounded text required")
    try:data=value.encode("utf-8")
    except UnicodeError:raise ValueError("invalid text") from None
    _need(len(data)<=4096 and all(ord(c)>=32 and not 127<=ord(c)<=159 for c in value),"invalid text")
    return len(data)

def normalize_fixture_url(value):
    _need(type(value) is str and 0<len(value)<=4096 and all(33<=ord(c)<127 for c in value)
          and not any(c in value for c in ("?","#","@","\\")),"unsupported fixture locator")
    try:
        u=urlsplit(value)
        host=u.hostname
        port=u.port
        scheme=u.scheme.lower()
    except ValueError:raise ValueError("invalid fixture locator") from None
    _need(scheme in ("http","https") and _match(HOST,host) and len(host)<=253 and not u.username and not u.password,
          "only reserved .invalid fixture hosts supported")
    _need(u.netloc.lower()==host+(f":{port}" if port is not None else ""), "ambiguous locator authority")
    _need(port is None or 1<=port<=65535,"invalid fixture port")
    raw=u.path or "/"
    _need(not re.search(r"%(?![0-9a-fA-F]{2})|%(?:[01][0-9a-fA-F]|7[fF])",raw),"invalid or control locator escape")
    def replacement(m):
        ch=chr(int(m.group(0)[1:],16))
        return ch if ch in UNRESERVED else m.group(0).upper()
    path=re.sub(r"%[0-9a-fA-F]{2}",replacement,raw)
    _need(all(segment not in (".","..") for segment in path.split("/")),"ambiguous path segments")
    include_port=port is not None and (scheme,port) not in (("https",443),("http",80))
    return scheme+"://"+host+(f":{port}" if include_port else "")+path

def _rows(rows):
    _need(type(rows) in (tuple,list) and len(rows)<=MAX_ROWS,"bounded fixture rows required")
    out={};size=0
    for row in rows:
        fields={"id","url","family","version","license_state","evidence_sha256"}
        _need(type(row) is dict and len(row)==len(fields) and all(type(k) is str and k in fields for k in row),
              "invalid fixture row")
        idx=row["id"]
        _need(_match(ID,idx) and idx not in out,"invalid or duplicate fixture ID")
        size+=_text(row["family"])+_text(row["url"])
        if row["version"] is not None:size+=_text(row["version"])
        _need(size<=MAX_BYTES and type(row["license_state"]) is str and row["license_state"] in STATES and
              (row["evidence_sha256"] is None or _match(HASH,row["evidence_sha256"])),"invalid reference evidence label")
        url=normalize_fixture_url(row["url"])
        out[idx]={**row,"normalized_url":url}
    return out

def _evidence_groups(rows):
    groups={}
    for row in rows.values():
        label=row["evidence_sha256"]
        if label is not None:groups.setdefault(label,[]).append(row)
    return groups


def _evidence_report(rows):
    groups=_evidence_groups(rows)
    return {"known_distinct_labels":len(groups),
            "multi_endpoint_labels":sum(len({r["normalized_url"] for r in rows})>1 for rows in groups.values()),
            "cross_family_labels":sum(len({r["family"] for r in rows})>1 for rows in groups.values()),
            "mixed_license_state_labels":sum(len({r["license_state"] for r in rows})>1 for rows in groups.values()),
            "rows_missing_evidence_label":sum(r["evidence_sha256"] is None for r in rows.values()),
            "content_identity_verified":False}


def _evidence_delta(a,b):
    ag,bg=_evidence_groups(a),_evidence_groups(b);common=ag.keys()&bg.keys()
    out={"retained_labels":len(common),"introduced_labels":len(bg.keys()-ag.keys()),"removed_labels":len(ag.keys()-bg.keys()),
         "unique_both_labels":0,"retained_ambiguous_either":0,"unique_endpoint_changed_labels":0,
         "unique_storage_id_changed_labels":0,"unique_family_changed_labels":0,"unique_license_state_changed_labels":0,
         "unique_version_label_transitions":{k:0 for k in ("changed_known","became_known","became_missing","unchanged_known","unchanged_missing")},
         "content_identity_verified":False}
    for label in common:
        if len(ag[label])!=1 or len(bg[label])!=1:
            out["retained_ambiguous_either"]+=1;continue
        x,y=ag[label][0],bg[label][0];out["unique_both_labels"]+=1
        a_version,b_version=x["version"],y["version"]
        transition=("unchanged_missing" if a_version is None and b_version is None else
                    "became_known" if a_version is None else
                    "became_missing" if b_version is None else
                    "unchanged_known" if a_version==b_version else "changed_known")
        out["unique_version_label_transitions"][transition]+=1
        for k,n in (("normalized_url","endpoint"),("id","storage_id"),("family","family"),("license_state","license_state")):
            out["unique_"+n+"_changed_labels"]+=x[k]!=y[k]
    return out


def _report(rows,source):
    _need(_match(COMMIT,source),"source commit claim required")
    groups={};families={}
    values=list(rows.values())
    states={state:0 for state in STATES}
    for row in values:
        groups.setdefault(row["normalized_url"],[]).append(row)
        families[row["family"]]=families.get(row["family"],0)+1
        states[row["license_state"]]+=1
    crosswalk={"duplicate_groups":0,"different_known_version_labels":0,"different_known_evidence_labels":0,
               "different_license_state_labels":0,"groups_with_missing_version":0,"groups_with_missing_evidence":0,
               "mixed_present_missing_version":0,"mixed_present_missing_evidence":0}
    for members in groups.values():
        if len(members)<2:continue
        crosswalk["duplicate_groups"]+=1
        version={x["version"] for x in members};evidence={x["evidence_sha256"] for x in members}
        crosswalk["different_known_version_labels"]+=len(version-{None})>1
        crosswalk["different_known_evidence_labels"]+=len(evidence-{None})>1
        crosswalk["different_license_state_labels"]+=len({x["license_state"] for x in members})>1
        crosswalk["groups_with_missing_version"]+=None in version
        crosswalk["groups_with_missing_evidence"]+=None in evidence
        crosswalk["mixed_present_missing_version"]+=None in version and len(version)>1
        crosswalk["mixed_present_missing_evidence"]+=None in evidence and len(evidence)>1
    # Differences are supplied-label observations, not authenticated
    # conflicts or a rationale to merge/suppress any reference.
    raw=[{k:v for k,v in rows[i].items() if k!="normalized_url"} for i in sorted(rows)]
    normalized=[{k:v for k,v in rows[i].items() if k!="url"} for i in sorted(rows)]
    return {"scope":"supplied_synthetic_reference_metadata_only","rows":len(rows),"source_commit_claim":source,
            "raw_row_content_sha256":_digest(raw),"normalized_row_content_sha256":_digest(normalized),
            "source_bound_sha256":_digest({"source_commit_claim":source,"rows":[rows[k] for k in sorted(rows)]}),
            "normalized_url_collision_groups":sum(len(v)>1 for v in groups.values()),
            "cross_family_url_collision_groups":sum(len({row["family"] for row in v})>1 for v in groups.values()),
            "normalized_url_group_crosswalk":crosswalk,
            "evidence_label_crosswalk":_evidence_report(rows),
            "duplicate_family_groups":sum(n>1 for n in families.values()),"license_states":states,
            "missing_evidence_rows":sum(v["evidence_sha256"] is None for v in values),
            "missing_version_rows":sum(v["version"] is None for v in values),
            "source_authenticity_verified":False,"license_verified":False,
            "reuse_authorized":False,"fetch_authorized":False}

def report(rows,source_commit):
    _need(_match(COMMIT,source_commit),"source commit claim required")
    return _report(_rows(rows),source_commit)

def _joint_crosswalk(a,b):
    # Unique labels are independent observations, not independent proof.
    # Contradictory targets explicitly prevent a consensus classification.
    def groups(rows,field):
        out={}
        for idx,row in rows.items():
            label=row[field]
            if label is not None:out.setdefault(label,[]).append(idx)
        return out
    endpoints_a,endpoints_b=groups(a,"normalized_url"),groups(b,"normalized_url")
    evidence_a,evidence_b=groups(a,"evidence_sha256"),groups(b,"evidence_sha256")
    out={k:0 for k in ("no_unique_target","single_unique_target","two_agree","all_three_agree",
                        "conflicting_unique_targets","missing_storage_target","ambiguous_endpoint_label",
                        "missing_endpoint_target","missing_evidence_input","missing_evidence_target",
                        "ambiguous_evidence_label")}
    def vote(label,old,new,kind,targets):
        before,after=old.get(label,()),new.get(label,())
        if len(before)>1 or len(after)>1:out["ambiguous_"+kind+"_label"]+=1
        elif len(after)==0:out["missing_"+kind+"_target"]+=1
        elif len(before)==1:targets.append(after[0])
    destination_claims={}
    for idx,row in a.items():
        targets=[]
        if idx in b:targets.append(idx)
        else:out["missing_storage_target"]+=1
        vote(row["normalized_url"],endpoints_a,endpoints_b,"endpoint",targets)
        if row["evidence_sha256"] is None:out["missing_evidence_input"]+=1
        else:vote(row["evidence_sha256"],evidence_a,evidence_b,"evidence",targets)
        category=("conflicting_unique_targets" if len(set(targets))>1 else
                  ("no_unique_target","single_unique_target","two_agree","all_three_agree")[len(targets)])
        out[category]+=1
        # A row-local consensus (one or more votes) can still compete with
        # another row's compatible votes at the same destination. Do not
        # imply a globally injective crosswalk from per-row agreement.
        if targets and len(set(targets))==1:
            destination_claims.setdefault(targets[0],[]).append(len(targets))
    conflicts=[counts for counts in destination_claims.values() if len(counts)>1]
    topology={"scope":"nonempty_nonconflicting_row_votes_only",
              "consistent_claim_rows":sum(map(len,destination_claims.values())),
              "distinct_targets":len(destination_claims),
              "collision_target_groups":len(conflicts),
              "rows_in_collision_groups":sum(map(len,conflicts)),
              "max_claimants":max((len(x) for x in destination_claims.values()),default=0),
              "excluded_conflicting_rows":out["conflicting_unique_targets"],
              "excluded_no_target_rows":out["no_unique_target"],
              "collision_support_counts":{label:sum(n==k for group in conflicts for n in group)
                                          for k,label in enumerate(("one","two","three"),1)},
              "identity_verified":False,"automatic_mapping_authorized":False}
    return {**out,"scope":"before_rows_supplied_labels_only","before_rows":len(a),
            "destination_claim_topology":topology,
            "identity_verified":False,"automatic_mapping_authorized":False}

def compare(before,after,before_source,after_source):
    _need(_match(COMMIT,before_source) and _match(COMMIT,after_source),"source commit claims required")
    a,b=_rows(before),_rows(after)
    delta={"added_ids":len(b.keys()-a.keys()),"removed_ids":len(a.keys()-b.keys()),
           "family_changed":0,"normalized_url_changed":0,"url_spelling_only_changed":0,
           "version_changed":0,"license_state_changed":0,"evidence_changed":0}
    for idx in a.keys()&b.keys():
        old,new=a[idx],b[idx]
        delta["family_changed"]+=old["family"]!=new["family"]
        changed=old["normalized_url"]!=new["normalized_url"]
        delta["normalized_url_changed"]+=changed
        delta["url_spelling_only_changed"]+=not changed and old["url"]!=new["url"]
        delta["version_changed"]+=old["version"]!=new["version"]
        delta["license_state_changed"]+=old["license_state"]!=new["license_state"]
        delta["evidence_changed"]+=old["evidence_sha256"]!=new["evidence_sha256"]
    # Crosswalk normalized URL endpoint groups separately from storage IDs.
    # A one-to-one supplied label is not verification of reference identity.
    def groups(rows):
        result={}
        for row in rows.values():result.setdefault(row["normalized_url"],[]).append(row)
        return result
    ag,bg=groups(a),groups(b);common=ag.keys()&bg.keys()
    cross={"retained_urls":len(common),"introduced_urls":len(bg.keys()-ag.keys()),"removed_urls":len(ag.keys()-bg.keys()),
           "retained_unique_both":0,"retained_ambiguous_either":0,"unique_same_id":0,"unique_id_changed":0,
           "unique_family_label_changed":0,"unique_version_label_changed":0,"unique_license_state_label_changed":0,
           "unique_evidence_label_changed":0,"identity_verified":False}
    for url in common:
        if len(ag[url])!=1 or len(bg[url])!=1:
            cross["retained_ambiguous_either"]+=1;continue
        old,new=ag[url][0],bg[url][0];cross["retained_unique_both"]+=1
        cross["unique_same_id"]+=old["id"]==new["id"];cross["unique_id_changed"]+=old["id"]!=new["id"]
        for key,label in (("family","family"),("version","version"),("license_state","license_state"),("evidence_sha256","evidence")):
            cross["unique_"+label+"_label_changed"]+=old[key]!=new[key]
    before_report=_report(a,before_source);after_report=_report(b,after_source)
    source_changed=before_source!=after_source
    raw_changed=before_report["raw_row_content_sha256"]!=after_report["raw_row_content_sha256"]
    normalized_changed=before_report["normalized_row_content_sha256"]!=after_report["normalized_row_content_sha256"]
    return {"scope":"supplied_synthetic_reference_delta_only","before":before_report,"after":after_report,
            "snapshot_binding":{"source_claim_changed":source_changed,"raw_content_changed":raw_changed,"normalized_content_changed":normalized_changed,"same_source_claim_different_observations":not source_changed and raw_changed},
            "delta":delta,"normalized_url_endpoint_crosswalk":cross,
            "evidence_label_delta":_evidence_delta(a,b),
            "joint_label_crosswalk":_joint_crosswalk(a,b),
            "counts_may_overlap":True,"reuse_authorized":False,"fetch_authorized":False}
