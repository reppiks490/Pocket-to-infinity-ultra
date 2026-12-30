import json, unittest
from pathlib import Path
from pocket_executor import Executor
from routing import recommendation
from workflow import run_workflow
EXAMPLES=json.loads((Path(__file__).parent.parent/"galaxy/examples.json").read_text())
# Human-selected phrases contrast nearby routes and avoid route names.
PHRASES={
"graph.all_pairs_distance":"Compute Floyd Warshall distance across signed edges",
"graph.dag_path_counts":"Get exact DAG path counts for every vertex",
"optimize.coin_change":"Find the fewest coins for target amount",
"linear.slogdet":"Get the signed log determinant",
"linear.tridiagonal_solve":"Please perform a tridiagonal linear solve",
"linear.conjugate_gradient":"Use conjugate gradient solve in this system",
"numerics.barycentric":"Estimate with barycentric interpolation",
"numerics.richardson":"Apply Richardson extrapolation",
"signal.cross_correlation":"Measure lagged cross correlation between two samples",
"research.bibliography_collision":"Detect bibliography identity collision",
"research.attestation_history":"Inspect attestation revision history",
"data.composite_unique":"Check composite key uniqueness",
"data.functional_dependency":"Run functional dependency audit",
"data.foreign_key_check":"Verify foreign key integrity",
"data.decolumnarize":"Transform columnar table to rows",
"data.interval_overlap_audit":"Inspect interval overlap audit",
"data.schema_compatibility":"Run schema compatibility audit",
"stats.mann_whitney":"Perform Mann Whitney U test",
"stats.welch_t":"Use Welch unequal variance t test",
"stats.paired_t":"Use paired samples t test",
"stats.fisher_exact":"Run Fisher exact test",
"stats.ljung_box":"Run Ljung Box portmanteau test",
"forecast.pinball":"Calculate quantile pinball loss",
"forecast.ensemble_crps":"Compute ensemble CRPS score",
"forecast.rolling_seasonal":"Estimate rolling seasonal baseline",
"dev.patch_lines":"Measure patch line count",
"dev.declaration_diff":"Compute declaration change diff",
"dev.api_contract_diff":"Compute API contract change diff",
"datacite.doi":"Fetch DataCite DOI metadata",
"federalregister.search":"Please search Federal Register",
}
def cases():
    for route,q in PHRASES.items():
        yield q,{"route_arguments":EXAMPLES[route],"allow_public":True},"MATCH_READY",route
    yield "Please use graph.all_pairs_distance.",{"route_arguments":EXAMPLES["graph.all_pairs_distance"]},"MATCH_READY","graph.all_pairs_distance"
    yield "Please use math.summary with these inputs",{"route_arguments":{"values":[2,4]}},"MATCH_READY","math.summary"
    yield "Use math.summary and hash text",{"route_arguments":{"values":[2,4]}},"AMBIGUOUS",None
    yield "Use graph.scc then graph.toposort",{},"AMBIGUOUS",None
    yield "Please use graph.fake_route",{},"NO_MATCH",None
    yield "graph.shortest_path.extra",{},"NO_MATCH",None
    yield "Please use github.push",{},"NO_MATCH",None
    yield "Please use github.repository",{"route_arguments":{"repo":"owner/repo"}},"PUBLIC_READ_NOT_SELECTED",None
    yield "Please use github.repository",{"allow_public":True,"route_arguments":{"repo":"owner/repo"}},"MATCH_READY","github.repository"
    yield "Please use github.repository and delete a repo",{"allow_public":True},"OUT_OF_SCOPE",None
    yield "Please do not use graph.scc",{},"AMBIGUOUS",None
    yield "Use optimize.coin_change",{"route_arguments":{"target":6}},"NEEDS_INPUT",None
    yield "Use optimize.coin_change",{"route_arguments":{"coins":[1,3],"target":6,"api_key":"inert"}},"REFUSED",None
    yield "Use graph.all_pairs_distance",{"route_arguments":{"nodes":2,"edges":[[0,1,-2],[1,0,1]]}},"NEEDS_INPUT",None
    yield "Search github.com repository metadata",{},"AMBIGUOUS",None
    yield "Please use math.summary and math.summary",{"route_arguments":{"values":[1,3]}},"MATCH_READY","math.summary"
    yield "Unclear object foobar",{},"NO_MATCH",None
MATRIX=list(cases())
def signature(r):
    return {k:r.get(k) for k in ("status","attempted","selected")} | {"top":r.get("candidates",[{}])[0].get("route") if r.get("candidates") else None}
WORKFLOW={"workflow_intents":[{"id":"a","intent":"minimum coin change","arguments":{"coins":[1,3,4],"target":6}},{"id":"b","intent":"Please use math.summary","arguments":{"values":{"$ref":"a","path":"/coins"}}}]}
class V3Routing(unittest.TestCase):
    def setUp(self):self.e=Executor(lambda *a: self.fail("Unexpected network"))
    def test_matrix(self):
        for q,o,want,route in MATRIX:
            with self.subTest(query=q):
                got=recommendation(self.e,q,o)
                self.assertEqual((got["status"],got.get("selected")),(want,route),got)
                self.assertFalse(got["attempted"])
    def test_workflow(self):
        p=recommendation(self.e,"Local coin analysis",WORKFLOW)
        self.assertEqual(p["status"],"INTENT_WORKFLOW_PLANNED",p);self.assertFalse(p["attempted"])
        v=run_workflow(self.e,p["steps"],"execute")
        self.assertEqual(v["status"],"WORKFLOW_EXECUTED");self.assertEqual(v["steps"][1]["receipt"]["result"]["mean"],3)
