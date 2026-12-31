import hashlib,json,platform,copy
from pathlib import Path
from portable_lattice.l17.impact.lineage_impact import impact,InvalidGraph
p=Path(__file__).parent
def sha(b):return hashlib.sha256(b).hexdigest()
old=sha(b"synthetic shared bytes\n");new=sha(b"synthetic revised bytes\n")
ds=[{"dataset_id":x,"kind":"external" if x in ("source-a","source-b") else "generated","sha256":old} for x in ("source-a","source-b","report-a","report-b","combined")]
steps=[{"step_id":"make-a","inputs":["source-a"],"outputs":["report-a"]},{"step_id":"make-b","inputs":["source-b"],"outputs":["report-b"]},{"step_id":"combine","inputs":["report-a","report-b"],"outputs":["combined"]}]
def change(id,prior=old):return {"dataset_id":id,"before_sha256":prior,"after_sha256":new}
def project(o):
 return {"affected":o["affected_dataset_ids"],"not_reached":o["not_reached_nonseed_dataset_ids"],"weak_only":o["weakly_related_not_reached_dataset_ids"],"combined_ancestors":next((x["changed_ancestor_dataset_ids"] for x in o["combined_affected"] if x["dataset_id"]=="combined"),[]),"execution":o["execution_performed"],"actual_invalidated":o["actual_invalidation_verified"]}
rows=[]
for id,changes,expected in [
 ("same-content-distinct-source-a",[change("source-a")],{"affected":["combined","report-a"],"not_reached":["report-b","source-b"],"weak_only":["report-b","source-b"],"combined_ancestors":["source-a"],"execution":False,"actual_invalidated":False}),
 ("both-content-equal-distinct-ids",[change("source-a"),change("source-b")],{"affected":["combined","report-a","report-b"],"not_reached":[],"weak_only":[],"combined_ancestors":["source-a","source-b"],"execution":False,"actual_invalidated":False})]:
 args={"datasets":ds,"steps":steps,"changes":changes}
 got=project(impact(**args));assert got==expected,(got,expected)
 rows.append({"id":id,"args":args,"expected":expected,"actual":got,"pass_":True})
for id,args,expected in [
 ("stale-prior-content-digest",{"datasets":ds,"steps":steps,"changes":[change("source-a",sha(b"stale"))]},"invalid_input"),
 ("missing-source-declaration",{"datasets":ds,"steps":[*steps,{"step_id":"phantom","inputs":["undeclared"],"outputs":[]}],"changes":[change("source-a")]},"invalid_graph")]:
 try:impact(**args);got="accepted"
 except InvalidGraph:got="invalid_graph"
 except ValueError:got="invalid_input"
 assert got==expected;rows.append({"id":id,"args":args,"expected":expected,"actual":got,"pass_":True})
assert rows[0]["actual"]["affected"]!=rows[1]["actual"]["affected"]
print(json.dumps({"target_commit":"378fc74e173993bc54c6d17351f5d4e5d4f8d065","target_sha256":sha((p/"portable_lattice/l17/impact/lineage_impact.py").read_bytes()),"dependency_sha256":sha((p/"portable_lattice/l17/provenance_dag.py").read_bytes()),"python":platform.python_version(),"cases":rows,"passed":len(rows),"scope":"Actual isolated declared metadata only. Equal content bytes do not establish source identity or invalidate all same-digest nodes. No files changed, external sources read, workflow executed or authenticity inferred."},indent=2))
