from pathlib import Path
import json
import unittest
from pocket_executor import Executor,Refused,ProviderError
import upstream_public as mcp
import universe_rest as rest
CASES={"deepwiki.structure":{"repoName":"pallets/flask"},"deepwiki.contents":{"repoName":"pallets/flask"},"deepwiki.ask":{"repoName":"pallets/flask","question":"How are routes registered?"},"aws.list_regions":{},"aws.search_docs":{"search_phrase":"Lambda","limit":2},"aws.read_docs":{"requests":[{"url":"https://docs.aws.amazon.com/lambda/latest/dg/python-handler.html"}]},"aws.regional_availability":{"regions":["us-east-1"],"resource_type":"product","filters":["AWS Lambda"]},"aws.retrieve_skill":{"skill_name":"aws-lambda-web-functions"},"microsoft.roadmap_search":{"search":"Copilot"},"microsoft.azure_updates":{"search":"Azure Functions"},"microsoft.roadmap_get":{"id":"325948"},"microsoft.azure_update_get":{"id":"467290"},"cloudflare.agent_docs":{"query":"agent state"},"huggingface.mcp_repo_details":{"repo_ids":["Qwen/Qwen3-0.6B"],"repo_type":"model"},"huggingface.mcp_files":{"operations":[{"cmd":"ls","args":["hf://models/Qwen/Qwen3-0.6B"]}]}}
class FakeMCP:
 def __init__(self,route):self.p=mcp.PINS[route];self.calls=[]
 def initialize(self):pass
 def list_tools(self):return [{"name":self.p["name"],"inputSchema":self.p["schema"],"annotations":{} if self.p.get("reviewedMissingHint") else {"readOnlyHint":True}}]
 def call_tool(self,name,args):self.calls.append(name);return {"content":[{"type":"text","text":"fixture"}]}
class UniverseTests(unittest.TestCase):
 def test_mcp_routes(self):
  e=Executor()
  for route,a in CASES.items():
   with self.subTest(route=route):
    self.assertEqual(e.run(route,a,"plan")["status"],"READY_TO_TEST")
    f=FakeMCP(route);r=mcp.execute(route,mcp.validate(route,a),lambda p:f);self.assertEqual(r["upstream_tool"],f.p["name"]);self.assertEqual(f.calls,[f.p["name"]])
    with self.assertRaises(Refused):mcp.validate(route,{**a,"token":"x"})
 def test_rest_routes(self):
  e=Executor()
  for route,p in rest.PINS.items():
   with self.subTest(route=route):
    a=p["sample"];self.assertEqual(e.run(route,a,"plan")["status"],"READY_TO_TEST")
    obj={}
    for field in p["pick"]:
     v=obj;parts=field.split(".")
     for k in parts[:-1]:v=v.setdefault(k,{})
     v[parts[-1]]="fixture"
    if not p["pick"]:obj={"latest":"1"}
    if route in ("rubygems.package","rubygems.version","rubygems.latest"):obj.update(version=a.get("version","13.2.1"),**({"name":a["name"]} if route!="rubygems.latest" else {}))
    if route=="npm.release_index":obj={"name":a["package"],"dist-tags":{"latest":"1.0.0"},"versions":{"1.0.0":{}}}
    if route in ("crossref.work","crossref.agency"):obj["DOI"]=a["doi"]
    if route=="clinicaltrials.study":obj["protocolSection"]["identificationModule"]["nctId"]=a["nct_id"]
    if route=="crossref.agency":obj["agency"]={"id":"crossref","label":"Crossref"}
    if route=="datacite.doi":obj["doi"]=a["doi"]
    if route=="crossref.member":obj.update(id=int(a["id"]),**{"primary-name":"Fixture member"})
    if route=="worldbank.country":obj.update(id="USA",iso2Code="US",name="United States")
    if route=="crossref.funder":obj.update(id=a["id"],uri="https://doi.org/10.13039/"+a["id"])
    if route=="crossref.journal":obj["ISSN"]=[a["issn"]]
    if route=="crossref.prefix":obj["prefix"]=a["prefix"]
    if route=="worldbank.indicator":obj.update(id=a["indicator"],name="Fixture indicator")
    if route=="worldbank.series":obj.update(indicator={"id":a["indicator"]},country={"id":a["country"]},countryiso3code="USA",date="2024",value=None)
    if route=="crossref.funder_works":obj.update(DOI="10.1000/fixture",funder=[{"DOI":"10.13039/"+a["id"]}])
    if route.startswith("ror."):obj.update(id="https://ror.org/03yrm5c26",status="active",names=[{"value":"California Digital Library"}])
    if route=="openlibrary.work":obj.update(key="/works/"+a["id"],title="Catalog fixture")
    if route=="openlibrary.edition":obj.update(key="/books/"+a["id"],title="Catalog fixture",works=[{"key":"/works/OL2W"}])
    if route=="govuk.content_metadata":obj.update(base_path="/"+a["slug"],title="Fixture page",document_type="guide")
    if route.startswith(("nhtsa.","nhtsa_vpic.")):
     fixtures=json.loads((Path(__file__).with_name("p02w11-observed-projections.json")).read_text());obj=next(x["records"][0] for x in fixtures if x["route"]==route)
    if route=="nws.zone_metadata":obj.update(id=a["zone"],name="Fixture zone",type="forecast")
    if route=="nws.zone_forecast":obj.update(number=1,name="Today",detailedForecast="Fixture forecast")
    if route=="gbif.dataset_metadata":obj.update(key=a["key"],title="Catalog fixture",type="OCCURRENCE",publishingOrganizationKey="00000000-0000-0000-0000-000000000001")
    if route=="openlibrary.work_editions":obj.update(key="/books/OL2M",title="Catalog fixture",works=[{"key":"/works/"+a["id"]}])
    if route=="openlibrary.author":obj.update(key="/authors/"+a["id"],name="Catalog fixture")
    if route=="zenodo.record":obj.update(id=a["id"],metadata={"title":"Fixture record"})
    if route=="gitlab.project":obj.update(id=42,name="Fixture project",path_with_namespace=a["id"])
    if route=="gitlab.branch":obj.update(name=a["branch"],commit={"id":"a"*40,"title":"Fixture"})
    leaf=[obj] if p["kind"]=="list" else obj
    for part in reversed(p["pointer"].split("/")[1:]):leaf=[{},leaf] if part=="1" else {part:leaf}
    if route=="hackernews.feed_ids":leaf=[123]
    if route=="hackernews.story_metadata":leaf={"id":a["id"],"type":"story","title":"Fixture title","time":1200000000,"score":1}
    if route=="statcan.changed_tables":leaf={"status":"SUCCESS","object":[{"responseStatusCode":0,"productId":14100287,"releaseTime":a["date"]+"T08:30"}]}
    if route=="statcan.table_csv_locator":leaf={"status":"SUCCESS","object":"https://www150.statcan.gc.ca/n1/tbl/csv/"+str(a["product_id"])+"-"+("eng" if a["language"]=="en" else "fra")+".zip"}
    if route=="bankcanada.series_metadata":leaf={"seriesDetails":{"name":a["series"],"label":"Source label","description":"Source description"}}
    if route=="bankcanada.series_historical":leaf={"seriesDetail":{a["series"]:{"label":"Source label","description":"Source description"}},"observations":[{"d":a["start"],a["series"]:{"v":"1.25"}}]}
    seen=[]
    r=rest.execute(route,rest.validate(route,a),lambda url,accept:(seen.append(url) or leaf))
    self.assertEqual(len(seen),1);self.assertTrue(seen[0].startswith(p["origin"]+"/"));self.assertEqual(r["returned_count"],1)
    with self.assertRaises(Refused):rest.validate(route,{**a,"token":"x"})
 def test_denials(self):
  for route,a in [("aws.read_docs",{"requests":[{"url":"https://evil.example"}]}),("huggingface.mcp_files",{"operations":[{"cmd":"cat","args":["hf://models/a/b/file"]}]})]:
   with self.assertRaises(Refused):mcp.validate(route,a)
  for route,a in [("pypi.project",{"package":"../secret"}),("registry.latest_server",{"name":"https://evil.example"})]:
   with self.assertRaises(Refused):rest.validate(route,a)
 def test_route_count(self):
  from lab_core import TOOLS
  routes=Executor().routes
  self.assertEqual(len(routes.keys()-TOOLS.keys()),720)
  self.assertTrue(TOOLS.keys()<=routes.keys())
