import unittest,sys,subprocess,json,pathlib,copy,hashlib
if len(sys.argv)>2 and sys.argv[1].startswith('"""'):
 SOURCE=sys.argv.pop(1);ORACLE=sys.argv.pop(1)
else:
 root=pathlib.Path(__file__).parent;SOURCE=(root/"receipt.py").read_text();ORACLE=(root/"oracle-adapter.py").read_text()
def row(t="2024-01-01T00:00:00Z",v="7",**kw):
 p={"time_series_id":"SYNTHETIC-ONLY","monitoring_location_id":"USGS-01646500","parameter_code":"00060","statistic_id":"00000","unit_of_measure":"ft3/s","time":t,"value":v,"approval_status":"Approved","qualifier":None}
 p.update(kw);return {"type":"Feature","geometry":{"type":"Point","coordinates":[0,0]},"properties":p}
def page(rows):return {"type":"FeatureCollection","features":rows,"numberReturned":len(rows),"numberMatched":len(rows)}
def run(src,x,raw=False):
 data=x if raw else json.dumps(x).encode()
 p=subprocess.run([sys.executable,"-I","-B","-c",src],input=data,capture_output=True,timeout=5)
 assert not p.stderr,p.stderr
 return p.returncode,json.loads(p.stdout)
def cli(x,raw=False):return run(SOURCE,x,raw)
class Controls(unittest.TestCase):
 def test_quality_and_oracle(self):
  x=page([row(),row("2024-01-01T00:15:00Z",approval_status="Provisional"),row("2024-01-01T00:30:00Z",qualifier="ESTIMATED"),row("2024-01-01T00:45:00Z",None)])
  rc,r=cli(x);rc2,o=run(ORACLE,x)
  self.assertEqual((rc,rc2,r["adapter_accepted_rows"],r["adapter_rejected_rows"]),(0,0,1,3))
  self.assertEqual((r["adapter_accepted_rows"],r["adapter_rejected_rows"]),(o["accepted_rows"],o["rejected_rows"]))
  self.assertEqual(r["approval_counts"],{"Approved":3,"Provisional":1});self.assertEqual(r["qualifier_counts"],{"qualified_or_unknown":1,"unqualified":3})
 def test_minimization(self):
  x=page([row(v="501.12345",time_series_id="DO-NOT-EXPORT",unit_of_measure="UNRECOGNIZED-UNIT-DO-NOT-EXPORT")]);x["links"]=[{"href":"DO-NOT-EXPORT"}]
  raw=json.dumps(x).encode();rc,r=cli(raw,True);s=json.dumps(r)
  self.assertEqual(r["response_sha256"],hashlib.sha256(raw).hexdigest());self.assertEqual(r["response_bytes"],len(raw))
  for bad in ("501.12345","DO-NOT-EXPORT","coordinates","sample_statistics","observations"):self.assertNotIn(bad,s if bad!="coordinates" else json.dumps({k:v for k,v in r.items() if k!="scope"}))
  self.assertEqual(r["unit_counts"],{"other_or_missing_label_withheld":1})
 def test_scope(self):
  for k,v,c in [("monitoring_location_id","OTHER","scope_site_mismatch"),("parameter_code","00065","scope_parameter_mismatch"),("time","2024-01-01T01:00:01Z","scope_time_mismatch"),("time","2024-01-01","invalid_time")]:
   self.assertEqual(cli(page([row(**{k:v})])),(2,{"error":c}))
 def test_offset_and_duplicates(self):
  x=page([row(),row("2023-12-31T19:00:00-05:00"),row("2024-01-01T01:00:00Z")]);rc,r=cli(x)
  self.assertEqual(r["adapter_rejection_reasons"],{"duplicate_timestamp":2});self.assertEqual(r["adapter_accepted_rows"],1)
 def test_counts(self):
  for field,val in [("numberReturned",False),("numberReturned",2),("numberMatched",0),("numberMatched",True)]:
   x=page([row()]);x[field]=val;self.assertEqual(cli(x)[0],2)
  x=page([]);x["numberMatched"]=20;rc,r=cli(x);self.assertEqual(r["number_matched_reported"],20);self.assertEqual(r["adapter_accepted_rows"],0)
 def test_bounds_and_schema(self):
  self.assertEqual(cli(page([row()]*11)),(2,{"error":"response_row_limit"}))
  self.assertEqual(cli(b' '*65537,True),(2,{"error":"response_byte_limit"}))
  self.assertEqual(cli(page([None])),(2,{"error":"invalid_feature"}))
  self.assertEqual(cli(b'{"type":"FeatureCollection","features":[],"features":[]}',True),(2,{"error":"duplicate_json_key"}))
if __name__=="__main__":unittest.main()
