import unittest
from pocket_executor import Executor

CROSS={"source_url":"https://api.crossref.org/works/10.1000%2Fabc","source_provider":"api.crossref.org","records":{"DOI":"10.1000/ABC","title":["A study"],"published":{"date-parts":[[2020,1,1]]},"container-title":["Journal A"],"is-referenced-by-count":12},"returned_count":1}
EPMC={"source_url":"https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=abc","source_provider":"www.ebi.ac.uk","records":[{"id":"42","source":"MED","doi":"10.1000/abc","title":"A study.","pubYear":"2020","journalTitle":"Journal B","citedByCount":7}],"returned_count":1}
class ResearchTests(unittest.TestCase):
 def setUp(self): self.e=Executor(lambda *a:self.fail("local research attempted network"))
 def call(self,route,a,status="EXECUTED"):
  r=self.e.run(route,a,"execute"); self.assertEqual(r["status"],status,r);return r.get("result")
 def test_reconcile_conflicts(self):
  r=self.call("research.reconcile",{"results":[CROSS,EPMC]});self.assertEqual(len(r["works"]),1)
  w=r["works"][0];self.assertEqual(w["doi"],"10.1000/abc");self.assertEqual(w["observation_count"],2);self.assertEqual(w["conflicts"],["journal"]);self.assertEqual(w["citation_counts"],[12,7])
 def test_doi_absent_not_merged_by_title(self):
  s={**EPMC,"records":[{**EPMC["records"][0],"doi":""}]}
  r=self.call("research.reconcile",{"results":[CROSS,s]});self.assertEqual(len(r["works"]),2)
  self.assertEqual(r["works"][1]["doi"],None)
 def test_origin_refusal(self):
  self.call("research.reconcile",{"results":[{**CROSS,"source_url":"https://api.crossref.org.evil.test/works/abc"}]},"REFUSED")
 def test_count_refusal(self):
  self.call("research.reconcile",{"results":[{**CROSS,"returned_count":0}]},"REFUSED")
 def test_query(self):
  r=self.call("research.query_plan",{"terms":["cell temperature","nanoscale"],"limit":2})
  self.assertEqual(r["steps"][0]["arguments"],{"query":"cell temperature nanoscale","limit":2})
  self.assertEqual(r["steps"][1]["arguments"]["query"],'TITLE_ABS:"cell temperature" AND TITLE_ABS:"nanoscale"')
  self.call("research.query_plan",{"terms":['test" OR *'],"limit":2},"REFUSED")
 def test_cutoff(self):
  r=self.call("research.cutoff",{"cutoff":"2020-01-02T00:00:00Z","observations":[{"published_at":"2020-01-01","observed_at":"2020-01-01T12:00:00Z"},{"published_at":"2020-01-01T10:00:00Z","observed_at":"2020-01-01T12:00:00Z"},{"published_at":"2020-01-01T10:00:00Z","observed_at":"2020-01-03T00:00:00Z"}]})
  self.assertEqual([x["status"] for x in r["assessments"]],["ambiguous_publication_precision","before_cutoff_observed","not_observed_before_cutoff"])
  self.call("research.cutoff",{"cutoff":"2020-02-30T00:00:00Z","observations":[]},"REFUSED")
 def test_revision(self):
  later={**CROSS,"records":{**CROSS["records"],"title":["B study"]}}
  r=self.call("research.revision_diff",{"previous":CROSS,"current":later});self.assertEqual(r["changed"],["title"])
  self.call("research.revision_diff",{"previous":CROSS,"current":EPMC},"REFUSED")
 def test_reference_direction(self):
  base={"source_provider":"www.ebi.ac.uk","records":[{"source":"MED","id":"2","title":"B"},{"source":"MED","id":"2","title":"B"},{"source":"MED","id":"1","title":"Self"},{"title":"missing"}],"returned_count":4}
  refs={**base,"source_url":"https://www.ebi.ac.uk/europepmc/webservices/rest/MED/1/references?format=json"}
  cite={**base,"source_url":"https://www.ebi.ac.uk/europepmc/webservices/rest/MED/1/citations?format=json"}
  r=self.call("research.citation_links",{"results":[refs,cite]})
  self.assertEqual([(e["citing"],e["cited"],e["observations"]) for e in r["edges"]],[("MED:1","MED:2",2),("MED:2","MED:1",2)])
  self.assertEqual(r["self_links"],2);self.assertEqual(r["missing_ids"],2)
  self.call("research.citation_links",{"results":[CROSS]},"REFUSED")
