import json,unittest,copy
from pathlib import Path
from pocket_executor import Executor
from test_p08_research import CROSS,EPMC
def I(k,v):return {"kind":k,"value":v}
D=I("doi","10.1000/abc")
P=I("pmid","42")
Q=I("pmcid","PMC42")
def obs(day,d,source="Crossref"):
 return {"identifier":D,"source":source,"observed_at":f"2020-02-{day:02}T00:00:00Z","sha256":d*64}
live=json.loads((Path(__file__).parent.parent/"p08-wave2-evidence/live-crossref.json").read_text())
cases=[
 ("research.identifiers",{"identifiers":[I("doi","https://doi.org/10.1000/ABC"),P,Q,I("orcid","0000-0002-1825-0097"),I("issn","1234-5679"),I("isbn13","9780306406157")]},
  {"canonical_ids":["doi:10.1000/abc","pmid:42","pmcid:PMC42","orcid:0000-0002-1825-0097","issn:1234-5679","isbn13:9780306406157"],"evidence_scope":"syntax_and_checksum_only"}),
 ("research.bibliography_collision",{"results":[live["result"]]},None),
 ("research.publication_interval",{"cutoff":"2020-02-15T00:00:00Z","publications":["2019","2020-02","2020-02-29","2020-02-15T00:00:00Z"]},None),
 ("research.attestation_history",{"observations":[obs(3,"a"),obs(1,"a"),obs(2,"b"),obs(4,"a"),obs(4,"b"),obs(5,"a"),obs(3,"c","EPMC")]},None),
 ("research.citation_coverage",{"bibliography":[D,P,D,Q],"known":[D,P,P]},None),
]
bad=[]
for k,v in [("orcid","0000-0002-1825-0098"),("issn","1234-5670"),("isbn13","9780306406158"),("pmid","042"),("pmcid","PMC0"),("doi","10.1000/bad%XX"),("doi","10.1000/abc\n"),("bogus","foo")]:
 bad.append(("research.identifiers",{"identifiers":[I(k,v)]}))
for x in ["2019-02-29","2020-02-30","2020-00","2020-13","999","2020-01-01T24:00:00Z","2020-02\n"]:
 bad.append(("research.publication_interval",{"cutoff":"2020-02-15T00:00:00Z","publications":[x]}))
bad.extend([("research.identifiers",{"identifiers":[D]*101}),("research.identifiers",{"identifiers":[D],"extra":1}),
 ("research.attestation_history",{"observations":[{**obs(1,"a"),"sha256":"A"*64}]}),
 ("research.attestation_history",{"observations":[{**obs(1,"a"),"source":"https://evil.test"}]}),
 ("research.bibliography_collision",{"results":[{**CROSS,"source_url":"https://api.crossref.org.evil.test/works"}]}),
 ("research.citation_coverage",{"bibliography":[],"known":[]}),("research.citation_coverage",{"bibliography":[D],"known":[D]*101})])
class ResearchWave2(unittest.TestCase):
 def setUp(self): self.e=Executor(lambda *a:self.fail("unexpected network"))
 def test_cases(self):
  for route,a,expected in cases:
   with self.subTest(route=route):
    r=self.e.run(route,a,"execute");self.assertEqual(r["status"],"EXECUTED",r);o=r["result"]
    if expected:self.assertEqual(o,expected)
    if route.endswith("collision"):
     self.assertEqual(o["records_examined"],2);self.assertEqual(len(o["collisions"]),1)
     c=o["collisions"][0];self.assertEqual(c["distinct_dois"],["10.65215/r5bs2d54","10.65215/ysbyhc05"])
     self.assertEqual(len(c["observations"]),2)
    if route.endswith("interval"):
     self.assertEqual([i["status"] for i in o["intervals"]],["at_or_before_cutoff","straddles_cutoff","after_cutoff","at_or_before_cutoff"])
     self.assertEqual(o["intervals"][1]["latest"],"2020-02-29T23:59:59Z")
    if route.endswith("history"):
     h=o["histories"][0];self.assertEqual([t["status"] for t in h["ticks"]],["first_or_after_conflict","changed","reappearance","conflict","reappearance"]);self.assertEqual(h["conflicts"],1);self.assertEqual(h["reappearances"],2);self.assertEqual(len(o["histories"]),2)
    if route.endswith("coverage"):
     self.assertEqual(o["unique_total"],3);self.assertEqual(o["unique_resolved"],2);self.assertEqual(o["mentions_resolved"],3);self.assertEqual(o["resolved"][0]["indices"],[0,2]);self.assertEqual(o["unresolved"][0]["identifier"],"pmcid:PMC42")
 def test_negatives(self):
  for route,a in bad:
   with self.subTest(route=route,a=a):self.assertEqual(self.e.run(route,a,"execute")["status"],"REFUSED")
 def test_date_oracle(self):
  import calendar
  for y in (1900,1999,2000,2004,2100,2400,9999):
   pub=[f"{y:04d}-{m:02d}" for m in range(1,13)]
   o=self.e.run("research.publication_interval",{"cutoff":"9999-12-31T23:59:59Z","publications":pub},"execute")["result"]
   self.assertEqual([int(x["latest"][8:10]) for x in o["intervals"]],[calendar.monthrange(y,m)[1] for m in range(1,13)])
 def test_no_false_merge(self):
  o=self.e.run("research.bibliography_collision",{"results":[CROSS,EPMC]},"execute")["result"]
  self.assertEqual(o["collisions"],[])
