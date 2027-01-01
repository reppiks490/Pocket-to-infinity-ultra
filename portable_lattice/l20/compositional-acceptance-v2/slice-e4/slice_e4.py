"""Fixed known-panel to ordinary-data denominator handoff; no unknown-state imputation."""
import hashlib,json,os,re,subprocess,sys,tempfile
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
PINS=(
 ("portable_lattice/l12/attrition.py",4857,"036540b91bf501e853363fd10a128d40b427af7064208d80e003a787409b4427"),
 ("portable_lattice/l12/roster-retention-bounds/retention_bounds.py",6774,"9301093878f1ea62cc729e48123c8d1823df8a9d6bccc7643c7f9795f9333e48"),
 ("portable_lattice/l12/coupled-retention/coupled_retention.py",8367,"303f31b0b159228785216342304d3e50057290c3e4052fa27305418d26ac79df"),
 ("portable_lattice/l12/cross-horizon-joint/cross_horizon.py",9990,"b369d3f7b513fb8916eaf11b30e801788838c9473a353dccf853f839b8db98cc"),
 ("portable_lattice/l12/common-eligible-denominators/common_eligible.py",9917,"3c3d2c1e8da8193a54ae66477c2f292a5cd97566e88021dd7fdb63fd7b92fed2"),
 ("portable_lattice/l06/missingness.py",6459,"ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7"),
 ("portable_lattice/l06/observed-frontier/observed_frontier.py",8842,"dcbe2e69008415d6f51a960e7ff0dad069be6f469476d25d0ecb1aad717a68ce"),
 ("portable_lattice/l06/paired-outcome-denominators/denominators.py",9840,"24214f5ad3ade0d9e2bb47b94821972c8a998bc5e1c07af6722f44a6812c2497"),
)
G=PINS[4][0];H=PINS[7][0];MAX_INPUT=1024*1024+2048;MAX_OUTPUT=1024*1024
MODE="fully_reported_selected_panel_to_two_boolean_outcomes";LABELS=("left_outcome","right_outcome")
class PinError(ValueError):pass
def need(x):
 if not x:raise ValueError("INVALID_KNOWN_PANEL_HANDOFF")
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
 out={}
 for k,v in pairs:need(k not in out);out[k]=v
 return out
def integer(s):need(s!="-0" and len(s)<=17);v=int(s);need(abs(v)<=(1<<53)-1);return v
def no(_):raise ValueError("INVALID_KNOWN_PANEL_HANDOFF")
def pins():
 files=[]
 for rel,size,d in PINS:
  p=ROOT/rel
  try:
   if p.is_symlink():raise PinError("DEPENDENCY_MISMATCH")
   with p.open("rb") as f:b=f.read(size+1)
  except OSError:raise PinError("DEPENDENCY_MISMATCH") from None
  if len(b)!=size or sha(b)!=d:raise PinError("DEPENDENCY_MISMATCH")
  files.append((rel,b))
 return files
def run(root,entry,q,pin):
 need(entry in (G,H) and type(pin) is str and re.fullmatch("[0-9a-f]{64}",pin) is not None)
 p=subprocess.run([sys.executable,"-I","-B",str(root/entry)],input=canon(q),capture_output=True,cwd=root,
                  env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},timeout=120)
 need(p.returncode==0 and not p.stderr and len(p.stdout)<=4*1024*1024+1 and sha(p.stdout)==pin)
 r=json.loads(p.stdout);need(p.stdout==canon(r)+b"\n" and r["request_sha256"]==sha(canon(q)));return r

def panel_sets(q,g):
 c=q["joint_request"];p=c["coupled_request"]["panel"];ids=sorted(p["baseline_roster"]);waves=p["selected_waves"]
 known={(r["id"],r["wave"]):r for r in p["records"] if r["wave"] in waves}
 missing=sum((i,w) not in known for i in ids for w in waves)
 need(missing==g["unknown_cell_count"] and len(ids)==g["baseline_roster_count"] and len(ids)<=64 and len(waves)<=8)
 need(len(known)+missing==len(ids)*len(waves))
 if missing:return missing,None
 # Known supplied states only. No hypothetical completion or missing
 # observation filled. Each set uses the explicitly selected-wave prefix.
 obs=[{i for i in ids if known[i,w]["observed"]} for w in waves];elig=[{i for i in ids if known[i,w]["eligible"]} for w in waves]
 need(all(o<=e for o,e in zip(obs,elig)))
 result=[]
 for idx in q["target_indices"]:
  t=c["targets"][idx];j=waves.index(t["wave"])
  if t["mode"]=="repeat":o,e=obs[j],elig[j]
  elif t["mode"]=="by_horizon":o,e=set.union(*obs[:j+1]),set.union(*elig[:j+1])
  else:o,e=set.intersection(*obs[:j+1]),set.intersection(*elig[:j+1])
  need(o<=e);result.append((o,e))
 rows=[]
 for i in ids:
  row={}
  for label,(o,e) in zip(LABELS,result):
   if i in e:row[label]=i in o
  rows.append(row)
 return 0,(rows,result)

def expected_request(rows):
 return dict(required_columns=[],candidates=[dict(column=k,cost=0) for k in LABELS],
             strata=[dict(stratum_id="known_panel",minimum_complete=0,rows=rows)])
def expected_analyses():
 return [dict(analysis_id=k,outcome_column=k+"_outcome",optional_columns=[k+"_outcome"]) for k in ("left","right")]
def counts(o,e):return dict(denominator=len(e),true=len(o),false=len(e)-len(o),rate=str(Fraction(len(o),len(e))) if e else None)
def normalized(p):return dict(denominator=p["denominator"],true=p["observed"],false=p["denominator"]-p["observed"],rate=p["rate"])

def verify(g,h,projection,indices):
 rows,sets=projection;(o,x),(p,y)=sets;common=x&y
 need(g["independent_completion_count"]==g["coupled_completion_count"]==1 and len(g["profiles"])==1)
 profile=g["profiles"][0];need(profile["completion_count"]==1 and len(h["strata"])==1 and h["pooled"] is False)
 st=h["strata"][0];need(st["stratum_id"]=="known_panel" and st["row_count"]==len(rows) and st["required_complete"]==len(rows))
 membership=dict(both=len(common),left_only=len(x-y),right_only=len(y-x),neither=len(rows)-len(x|y))
 need(st["membership"]==membership and membership==dict(both=profile["common_eligible"],left_only=profile["left_only_eligible"],right_only=profile["right_only_eligible"],neither=profile["neither_eligible"]))
 need(len(st["analyses"])==len(profile["analyses"])==2)
 out=[]
 for pos,((observed,eligible),pa,ha,label) in enumerate(zip(sets,profile["analyses"],st["analyses"],LABELS)):
  need(pa["target_index"]==indices[pos] and ha["analysis_id"]==("left","right")[pos] and ha["outcome_column"]==label and ha["complete_fields"]==[label])
  want=dict(own=counts(observed,eligible),common=counts(observed&common,common),exclusive=counts(observed-common,eligible-common))
  need(all(want[k]==ha[k]==normalized(pa[k]) for k in want))
  need(ha["outcome_states"]==dict(absent=len(rows)-len(eligible),null=0,observed=len(eligible)) and ha["original_minimum_complete_met"] is True)
  out.append(dict(target_index=indices[pos],own=want["own"],common=want["common"],exclusive=want["exclusive"]))
 for key in ("own_rate_difference_right_minus_left","common_rate_difference_right_minus_left","own_direction","common_direction","direction_comparison"):
  need(st[key]==profile[key])
 return dict(membership=membership,analyses=out,own_rate_difference_right_minus_left=st["own_rate_difference_right_minus_left"],
             common_rate_difference_right_minus_left=st["common_rate_difference_right_minus_left"],direction_comparison=st["direction_comparison"],
             original_panel_conjunction_satisfied=profile["conjunction_satisfied"])

def audit(q):
 need(type(q) is dict and set(q)=={"panel_request","panel_stdout_sha256","compatibility","denominator_request","denominator_stdout_sha256"} and len(canon(q))<=MAX_INPUT)
 need(q["compatibility"]=={"mode":MODE})
 pq=q["panel_request"];need(type(pq) is dict and len(canon(pq))<=524288+1024)
 files=pins()
 with tempfile.TemporaryDirectory(prefix="l20-e4-") as td:
  root=Path(td)
  for rel,b in files:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  g=run(root,G,pq,q["panel_stdout_sha256"])
  need(g["schema"]=="pocket.lattice.l12.common_eligible_denominators.v1" and g["actual_eligibility_inferred"] is False and g["assignment_selected"] is False)
  missing,projected=panel_sets(pq,g)
  result=dict(schema="pocket.lattice.l20.known_panel_denominator_handoff.v1",request_sha256=sha(canon(q)),panel_stdout_sha256=q["panel_stdout_sha256"],
      compatibility_mode=MODE,scope="Explicit same supplied fully known selected panel projected to two Boolean outcome columns for exact descriptive denominators. Not actual eligibility, dropout, inferred status, population, probability or source truth.",
      baseline_roster_count=g["baseline_roster_count"],unknown_selected_cells=missing,nominated_target_indices=pq["target_indices"],actual_eligibility_inferred=False,
      assignment_selected=False,source_completeness_verified=False)
  if missing:
   need(q["denominator_request"] is None and q["denominator_stdout_sha256"] is None)
   return dict(result,classification="withheld_unknown_selected_cells",actual_families=["L12"],denominator=None,denominator_stdout_sha256=None,projection_sha256=None)
  rows,_=projected;dr=q["denominator_request"]
  need(type(dr) is dict and set(dr)=={"frontier_request","frontier_stdout_sha256","analyses"} and len(canon(dr))<=512*1024)
  # Exact canonical comparison distinguishes JSON Boolean from integer,
  # omitted from explicit null, and preserves full ordinal order.
  expected=expected_request(rows)
  need(canon(dr["frontier_request"])==canon(expected) and canon(dr["analyses"])==canon(expected_analyses()))
  h=run(root,H,dr,q["denominator_stdout_sha256"])
  need(h["schema"]=="pocket.lattice.l06.paired_outcome_denominators.v1" and h["snapshot_sha256"]==sha(canon(expected)) and h["frontier_stdout_sha256"]==dr["frontier_stdout_sha256"])
  denominator=verify(g,h,projected,pq["target_indices"])
  return dict(result,classification="matched_known_panel_denominators",actual_families=["L12","L06"],denominator=denominator,
              denominator_stdout_sha256=q["denominator_stdout_sha256"],projection_sha256=sha(canon(expected)))

def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);need(len(raw)<=MAX_INPUT)
  q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique,parse_int=integer,parse_float=no,parse_constant=no)
  out=canon(audit(q))+b"\n";need(len(out)<=MAX_OUTPUT);sys.stdout.buffer.write(out);return 0
 except PinError:
  print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.TimeoutExpired):
  print('{"error":"INVALID_KNOWN_PANEL_HANDOFF"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
