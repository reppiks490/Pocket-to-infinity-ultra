import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'execution-bridge'))
from pocket_executor import Executor
from test_p08_research import CROSS,EPMC
p=Path(__file__).resolve().parent
d=json.loads((p/'live-provider-receipts.json').read_text())
assert all(r["status"]=="EXECUTED" and r["evidence_grade"]=="observed_public_rest" for r in d.values())
r=lambda k:d[k]["result"]
ca=[("research.reconcile",{"results":[r("crossref"),r("europepmc")]}),("research.citation_links",{"results":[r("references"),r("citations")]}),
 ("research.revision_diff",{"previous":r("crossref"),"current":r("crossref")}),("research.query_plan",{"terms":["nanometre-scale","thermometry"],"limit":3}),
 ("research.cutoff",{"cutoff":"2026-12-28T17:30:00Z","observations":[{"published_at":"2013-07-31","observed_at":"2026-12-28T17:27:00Z"},{"published_at":"2027","observed_at":"2026-12-28T17:30:00Z"},{"published_at":"2026-12-28T17:20:00Z","observed_at":"2026-12-28T17:40:00Z"}]})]
# Real retrieved metadata is used without authenticating embedded claims.
e=Executor(lambda *a: (_ for _ in ()).throw(AssertionError("unexpected network")))
records=[]
for route,args in ca:
 o=e.run(route,args,"execute");assert o["status"]=="EXECUTED",o
 records.append({"route":route,"arguments":args,"expected":o["result"]})
assert records[0]["expected"]["works"][0]["doi"]=="10.1038/nature12373"
assert records[0]["expected"]["works"][0]["conflicts"]==[]
assert records[0]["expected"]["works"][0]["observation_count"]==2
assert len(records[1]["expected"]["edges"])==6
assert records[1]["expected"]["edges"][0]["citing"]=="MED:23903748"
assert records[1]["expected"]["edges"][3]["cited"]=="MED:23903748"
assert records[2]["expected"]["changed"]==[]
bad=[
 ("research.reconcile",{"results":[{**CROSS,"source_url":"https://api.crossref.org@evil.test/works"}]}),
 ("research.reconcile",{"results":[{**CROSS,"source_url":"http://api.crossref.org/works"}]}),
 ("research.reconcile",{"results":[{**CROSS,"returned_count":99}]}),
 ("research.reconcile",{"results":[{**CROSS,"records":{**CROSS["records"],"DOI":"doi:bad"}}]}),
 ("research.query_plan",{"terms":["x OR *"],"limit":2}),
 ("research.query_plan",{"terms":["a"],"limit":21}),
 ("research.query_plan",{"terms":["a"],"limit":True}),
 ("research.cutoff",{"cutoff":"2026-12-28T17:30:00+00:00","observations":[{"published_at":"2026","observed_at":"2026-12-28T17:20:00Z"}]}),
 ("research.cutoff",{"cutoff":"2026-02-29T17:30:00Z","observations":[{"published_at":"2026","observed_at":"2026-12-28T17:20:00Z"}]}),
 ("research.cutoff",{"cutoff":"2026-12-28T17:30:00Z","observations":[{"published_at":"2026-04-31","observed_at":"2026-12-28T17:20:00Z"}]}),
 ("research.revision_diff",{"previous":CROSS,"current":EPMC}),
 ("research.citation_links",{"results":[{**r("references"),"source_url":"https://www.ebi.ac.uk/europepmc/webservices/rest/MED/1/search"}]}),
 ("research.citation_links",{"results":[{**r("references"),"records":[{"id":"../2","source":"MED"}],"returned_count":1}]})
]
for route,args in bad:
 o=e.run(route,args,"execute");assert o["status"]=="REFUSED",o
 records.append({"route":route,"arguments":args,"expected_status":"REFUSED"})
(p/'parity-cases.json').write_text(json.dumps(records,ensure_ascii=False,indent=2))
print("Portable: 5 positive observed-input replays; 13 negative controls; exact citation direction verified")
