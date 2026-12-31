import json,hashlib,platform
from pathlib import Path
from portable_lattice.l12.balanced.balanced_panel import balanced
p=Path(__file__).parent
def sha(name):return hashlib.sha256((p/name).read_bytes()).hexdigest()
waves=["a","b","c"];roster=["p0","p1","p2","p3"]
cohorts={"even":[(0,0,0),(0,1,1),(1,0,1),(1,1,0)],"odd":[(0,0,1),(0,1,0),(1,0,0),(1,1,1)]}
def make(vectors,explicit):
 return [{"id":pid,"wave":wave,"eligible":True,"observed":bool(bit)} for pid,v in zip(roster,vectors) for wave,bit in zip(waves,v) if bit or explicit]
def projection(o):
 return {"balanced":o["counts"]["all_observed"],"eligible":o["counts"]["all_eligible"],"wave_observed":[x["observed_fraction"]["numerator"] for x in o["selected_wave_audits"]],"wave_denominators":[x["eligible_denominator"] for x in o["selected_wave_audits"]],"pair_observed":[x["observed_both_count"] for x in o["pairs"]],"pair_eligible":[x["eligible_both_count"] for x in o["pairs"]],"never":o["counts"]["never_reported_ids"],"balanced_over_known_eligible":o["fractions"]["balanced_of_all_eligible"]["ratio"],"balanced_over_roster":o["fractions"]["balanced_of_roster"]["ratio"]}
rows=[]
for parity,v in cohorts.items():
 for explicit in (False,True):
  case=f"{parity}-"+("explicit-missing" if explicit else "absent-record")
  observed=int(parity=="odd")
  e={"balanced":observed,"eligible":4 if explicit else observed,"wave_observed":[2]*3,"wave_denominators":[4 if explicit else 2]*3,"pair_observed":[1]*3,"pair_eligible":[4 if explicit else 1]*3,"never":0 if explicit or observed else 1,"balanced_over_known_eligible":("1/4" if observed else "0") if explicit else ("1" if observed else None),"balanced_over_roster":"1/4" if observed else "0"}
  args={"roster":roster,"waves":waves,"selected_waves":waves,"records":make(v,explicit)}
  a=projection(balanced(**args));assert a==e,(case,a,e)
  rows.append({"id":case,"args":args,"expected":e,"actual":a,"pass_":True,"reuses_parity_pattern":"S03 PR185, new panel records and target"})
# Observation without declared eligibility is refused; unknown is absence, not a null/false boolean.
args={"roster":roster,"waves":waves,"selected_waves":waves,"records":[{"id":"p0","wave":"a","eligible":None,"observed":True}]}
try: balanced(**args);a="accepted"
except ValueError:a="refused"
assert a=="refused";rows.append({"id":"null-eligibility-refused","args":args,"expected":"refused","actual":a,"pass_":True})
assert rows[0]["actual"]["pair_observed"]==rows[2]["actual"]["pair_observed"] and rows[0]["actual"]["balanced"]!=rows[2]["actual"]["balanced"]
assert rows[0]["actual"]["balanced_over_known_eligible"] is None and rows[1]["actual"]["balanced_over_known_eligible"]=="0"
print(json.dumps({"target_commit":"9b149743f23c4f3b5a78b646783e7e6950af853c","target_sha256":sha("portable_lattice/l12/balanced/balanced_panel.py"),"dependency_sha256":sha("portable_lattice/l12/attrition.py"),"python":platform.python_version(),"cases":rows,"passed":len(rows),"scope":"Synthetic parity patterns reused; distinct balanced-panel transformations. No inference of dropout or missingness mechanism.","negative_control":"Identical per-wave and pair counts do not imply same all-wave cohort; absent eligibility cannot be inserted into known-eligible denominator."},indent=2))
