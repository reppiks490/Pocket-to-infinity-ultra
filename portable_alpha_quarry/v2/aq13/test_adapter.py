import unittest, subprocess, sys, json, pathlib
SOURCE=sys.argv.pop(1) if len(sys.argv)>1 and sys.argv[1].startswith('"""') else pathlib.Path(__file__).with_name("adapter.py").read_text()
def row(t="2026-01-01T01:00:00Z",v="1",**kw):
 p={"time_series_id":"SYNTHETIC-1","monitoring_location_id":"USGS-SYNTHETIC","parameter_code":"00060","statistic_id":"00000","unit_of_measure":"ft3/s","time":t,"value":v,"approval_status":"Approved","qualifier":None}
 p.update(kw);return {"type":"Feature","geometry":None,"properties":p}
def request(rows):return {"type":"FeatureCollection","features":rows}
def cli(obj,raw=False):
 p=subprocess.run([sys.executable,"-I","-B","-c",SOURCE],input=obj if raw else json.dumps(obj).encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=5)
 assert not p.stderr,p.stderr
 return p.returncode,json.loads(p.stdout)
class Controls(unittest.TestCase):
 def test_stats(self):
  rc,r=cli(request([row(v="1.25"),row("2026-01-01T01:02:00Z","2.75")]))
  self.assertEqual((rc,r["input_rows"],r["accepted_rows"],r["rejected_rows"]),(0,2,2,0));self.assertEqual(r["series"][0]["sample_statistics"],{"count":2,"min":"1.25","max":"2.75","arithmetic_mean_12dp":"2.000000000000"})
 def test_offsets_and_duplicate(self):
  rc,r=cli(request([row(),row("2025-12-31T20:00:00-05:00"),row("2026-01-01T01:00:00.001Z","3")]))
  self.assertEqual(r["accepted_rows"],1);self.assertEqual([x["reason"] for x in r["rejections"]],["duplicate_timestamp"]*2)
 def test_quality(self):
  items=[row("2026-01-01T01:00:0"+str(i)+"Z",**kw) for i,kw in enumerate([{"approval_status":"Provisional"},{"qualifier":"ESTIMATED"},{"v":None},{"v":"NaN"},{"v":0},{"v":""},{"approval_status":"unknown"}])]
  rc,r=cli(request(items));self.assertEqual(r["accepted_rows"],0);self.assertEqual([x["reason"] for x in r["rejections"]],["not_approved","qualified_or_unknown","missing_value","invalid_value","invalid_value","missing_value","not_approved"])
 def test_conflict(self):
  rc,r=cli(request([row(),row("2026-01-01T01:01:00Z",unit_of_measure="m3/s"),row("2026-01-01T01:02:00Z",time_series_id="SYNTHETIC-2",unit_of_measure="m3/s")]))
  self.assertEqual(r["accepted_rows"],1);self.assertEqual([x["reason"] for x in r["rejections"]],["conflicting_series_metadata"]*2)
 def test_malformed(self):
  rc,r=cli(request([row("2026-01-01"),row("2026-02-30T00:00:00Z"),row(parameter_code="60"),row(statistic_id=None),row(unit_of_measure=" "),None]))
  self.assertEqual(r["rejected_rows"],6)
 def test_order_and_precision(self):
  rc,r=cli(request([row("2026-01-01T01:00:00.001Z","0.000000000001"),row(v="0")]))
  self.assertEqual([x["value"] for x in r["series"][0]["observations"]],["0","1E-12"]);self.assertEqual(r["series"][0]["sample_statistics"]["arithmetic_mean_12dp"],"0E-12")
 def test_bounds(self):
  self.assertEqual(cli(request([{}]*1001)),(2,{"error":"row_limit"}))
  self.assertEqual(cli(b' '*262145,True),(2,{"error":"input_limit"}))
  self.assertEqual(cli(b'{"type":"FeatureCollection","features":[],"features":[]}',True),(2,{"error":"duplicate_json_key"}))
  self.assertEqual(cli({})[0],2);self.assertEqual(cli(request([]))[1]["accepted_rows"],0)
if __name__=="__main__":unittest.main()
