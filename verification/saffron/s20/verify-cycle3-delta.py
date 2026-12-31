import json,hashlib,base64
from pathlib import Path
from collections import Counter
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()
m=json.loads(Path("cycle3-sources.json").read_text())
prev=Path("receipts/prior.json").read_bytes();assert sha(prev)==m["prior"]["sha256"]
prior=json.loads(prev)
package=base64.b64decode(Path("receipts/package.b64").read_bytes().strip(),validate=True);assert sha(package)==m["package"]["sha256"]
prior_ids={c.get("id") for e in prior["entries"] for c in e.get("cases",[])}
entries=[];seen=set();duplicates=[];unknown=0
for e in m["receipts"]:
 pr=e["pr"];raw=Path(f"receipts/{pr}.json").read_bytes();assert sha(raw)==e["sha256"],pr
 r=json.loads(raw);x={**e,"recorded_host":{"python":r.get("python"),"node":r.get("node"),"iana_version":r.get("iana_version")},"cases":[]}
 if e["source_path"]:
  source=Path(f"targets/{pr}.txt").read_bytes()
  assert sha(source)==e["source_sha256"],("source hash",pr)
  x["source_bytes_verified"]=True
 if pr==203:
  assert r["zip_sha256"]==m["package"]["sha256"] and r["member_count"]==7 and r["comparisons_replayed"]==16 and r["prior_input_reuses"]==12 and r["expected_refusals"]==4
  assert r["replay_sha256"]==next(a["sha256"] for a in m["receipts"] if a["pr"]==202)
  x["package_replay_count"]=16;x["grade"]="package replay receipt";entries.append(x);continue
 if pr==202:
  for f in m["s18_sources"]:
   assert sha(Path("targets",f["name"]).read_bytes())==f["sha256"]==r["source_sha256"][f["name"]]
  x["source_bytes_verified"]=True
 if pr in (199,200):
  x["grade"]="static source, conditional model not runtime"
  if pr==199:
   assert len(r["checks"])==14 and len(r["conditional_layout"])==6
   x["static_assertions"]=14;x["conditional_estimates"]=6
  else:
   assert len(r["pairs"])==5 and len(r["conditional_scaling"])==6 and all(p["ratio"]>=p["threshold"] for p in r["pairs"])
   x["static_color_pairs"]=5;x["conditional_estimates"]=6
  x["rendering"]="NOT_RUN"
  entries.append(x);continue
 x["grade"]="actual isolated receipt" if pr!=202 else "actual isolated same-host differential replay receipt"
 for c in r["cases"]:
  cid=c["id"];exp=c["expected"]
  refusal=exp in ("refused","text_too_large") if isinstance(exp,str) else isinstance(exp,dict) and ("refused" in exp or "error" in exp)
  if pr==202:
   ok=c["pass_"] and c["python"]==c["node"] and c["projection"]==exp
   status="DIFFERENTIAL_REFUSAL" if refusal else "DIFFERENTIAL_REPLAY"
   inp=c["routes"]
  else:
   ok=c.get("pass_",True) and c["actual"]==exp
   status="REFUSED_AS_EXPECTED" if refusal else ("EXPECTED_INVALID_AUDIT" if pr==194 and isinstance(exp,dict) and exp.get("valid") is False else "PASS")
   if pr==201 and isinstance(exp,dict) and exp.get("status")=="review_required":status="EXPECTED_REVIEW_REQUIRED"
   inp=c.get("args",c.get("input"))
  assert ok,(pr,cid,c.get("actual"),exp)
  digest=sha(canonical(inp)) if inp is not None else None
  reused=bool(c.get("prior_input_reused")) or cid in m["prior_reuse"].get(str(pr),[])
  if digest is None:unknown+=1
  key=(e["target"],digest,cid) if e["target"] and digest and pr!=202 else None
  if key is not None:
   if key in seen:duplicates.append([pr,cid,digest])
   seen.add(key)
  x["cases"].append({"id":cid,"outcome":status,"embedded_input_sha256":digest,"prior_input_or_subset_reused":reused,"earlier_case_id_seen":cid in prior_ids})
 if "passed" in r:assert r["passed"]==len(x["cases"])
 x["counts"]=dict(Counter(c["outcome"] for c in x["cases"]))
 entries.append(x)
assert len(entries)==18 and not duplicates
assert sha(Path("receipts/184.json").read_bytes()+b" ")!=m["receipts"][0]["sha256"]
print(json.dumps({"base":m["base"],"prior_index_sha256":m["prior"]["sha256"],"verified_receipt_files":len(entries),"exact_direct_source_pins_verified":sum(bool(x.get("source_bytes_verified")) for x in entries),"package_zip_hash_verified":True,"duplicate_exact_embedded_target_input_case_in_delta":duplicates,"unknown_embedded_input_digest_cases":unknown,"unchanged":m["unchanged"],"limitations":"Index validation only; prior receipts not rerun by this script. Recorded host values via receipts. Exact embedded argument/vector digest may represent subset of invocation; no unique-test total or deployment proof. S18 and S19 repeated inputs not counted as new cases.","next":["S17 real device/browser rendering still NOT RUN; do not bypass unavailable authorized renderer","S16 chart label scale risk on mobile; validate real text zoom","S05 weighted variance and quantile target not identified","S18 review remaining approved JS alternates for S03/S09/S12; S07 timezone native registration unverified","S01 precision source unchanged; do not duplicate checks"],"entries":entries},indent=2))
