import hashlib,json
from pathlib import Path
from collections import Counter
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()
m=json.loads(Path("cycle4-sources.json").read_text())
previous=Path("receipts/prior.json").read_bytes();assert sha(previous)==m["prior"]["sha256"];prior=json.loads(previous)
prior_ids={c.get("id") for e in prior["entries"] for c in e.get("cases",[])}
seen=set();dups=[];unknown=0;entries=[];pins=0
for e in m["receipts"]:
 pr=e["pr"];raw=Path(f"receipts/{pr}.json").read_bytes();assert sha(raw)==e["sha256"],pr
 r=json.loads(raw)
 for s in e["source_pins"]:
  assert sha(Path(f"targets/{pr}-{s['i']}.txt").read_bytes())==s["sha256"],(pr,s)
  pins+=1
 x={**e,"host":{"python":r.get("python"),"node":r.get("node"),"iana_version":r.get("iana_version")},"cases":[]}
 if pr==219:
  assert len(r["tables"])==8 and len(r["svg_geometry"])==2 and sum(len(t["rows"]) for t in r["tables"])==34
  assert all(t["matched_text_block"] for t in r["tables"])
  x["grade"]="static artifact extraction";x["static_table_matrices"]=8;x["rows_including_headers"]=34;x["static_svgs"]=2;x["rendered"]="NOT_RUN";entries.append(x);continue
 if pr==224:
  assert len(r["pairs"])==8 and len(r["conditional_layout"])==6
  assert all(p["expected_meets_numeric_threshold"]==p["actual"] for p in r["pairs"])
  x["grade"]="static conditional color/scale";x["contrast_meets_comparison"]=sum(p["actual"] for p in r["pairs"]);x["expected_below_threshold"]=sum(not p["actual"] for p in r["pairs"]);x["conditional_estimates"]=6;x["rendered"]="NOT_RUN";entries.append(x);continue
 if e.get("kind")=="package":
  import base64
  package=base64.b64decode(Path("receipts/package.b64").read_bytes().strip(),validate=True)
  assert sha(package)==r["zip_sha256"]==m["package"]["sha256"]
  assert r["replay_sha256"]==next(v["sha256"] for v in m["receipts"] if v["pr"]==225) and r["comparisons_replayed"]==10 and r["member_count"]==7
  x["grade"]="package replay, no new cases";x["package_replays"]=10;entries.append(x);continue
 x["grade"]="actual isolated receipt" if pr!=225 else "actual isolated same-host differential receipt"
 for c in r["cases"]:
  cid=c["id"];exp=c["expected"];a=c["args"]
  refusal=isinstance(exp,str) and exp in {"refused","invalid_input","invalid_graph","nonterminating exact decimal"}
  if pr==225:
   assert c["pass_"] and c["python"]==c["node"]==exp
   if c["prior_input_reused"]:
    old=next(x for x in json.loads(Path("receipts/216.json").read_bytes())["cases"] if x["id"]==cid)
    assert old["args"]==a and old["expected"]==exp
   status="DIFFERENTIAL_REFUSAL" if refusal else "DIFFERENTIAL_REPLAY"
  else:
   assert c["pass_"] and c["actual"]==exp
   status="REFERENCE_BRIDGE_REFUSAL" if pr==206 and refusal else "REFUSED_AS_EXPECTED" if refusal else "PASS"
  digest=sha(canon(a)) if a is not None else None
  if digest is None:unknown+=1
  key=(e["target"],digest,cid) if pr!=225 and digest else None
  if key:
   if key in seen:dups.append([pr,cid,digest])
   seen.add(key)
  x["cases"].append({"id":cid,"outcome":status,"embedded_input_sha256":digest,"prior_case_id_seen":cid in prior_ids,"prior_input_reused":c.get("prior_input_reused",c.get("reuses_parity_pattern",False))})
 assert r["passed"]==len(x["cases"]);x["counts"]=dict(Counter(c["outcome"] for c in x["cases"]));entries.append(x)
assert len(entries)==len(m["receipts"]) and not dups
assert sha(Path("receipts/205.json").read_bytes()+b" ")!=m["receipts"][0]["sha256"]
print(json.dumps({"base":m["base"],"prior_index_sha256":m["prior"]["sha256"],"verified_receipts":len(entries),"verified_source_artifact_pin_entries":pins,"duplicate_exact_direct_delta_identity":dups,"unknown_embedded_input_digests":unknown,"unchanged":m["unchanged"],"pending":m["pending"],"reuse":m["reuse"],"limitations":"Receipt integrity check only; no target execution by index; same-host replays and static comparisons not new unique cases. Exact embedded vectors may not identify entire invocation. Native registry, live deployment, rendered mobile accessibility unverified.","next":["S19 sealed rational replay available; only package new distinct results","S05 weighted variance/quantile target still not identified","S17 real device render remains NOT RUN; no workaround","Review joined header carry and unit-bound interface contracts; no automatic integration","Check new merged native data ordinary safe fixed operations only within separate scopes"],"entries":entries},indent=2))
