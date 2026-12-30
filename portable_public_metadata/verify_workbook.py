"""Read only the fixed live receipt and build a local editable metadata workbook."""
import base64,hashlib,io,json,pathlib,subprocess,sys
from openpyxl import load_workbook
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parent
receipt=json.loads((HERE/'LIVE_VERIFICATION.json').read_text())
r={x['route']:x['result'] for x in receipt['mcp_receipts']}
assert set(r)=={'culture.prize_year_metadata','culture.met_object_metadata','culture.met_departments','culture.met_title_ids'}
assert all(x['http_status']==200 for x in r.values())
p=r['culture.prize_year_metadata']['data'];o=r['culture.met_object_metadata']['data']['record'];s=r['culture.met_title_ids']['data']
prizes=[['Award year','Category','Award date','Laureate count','Source']]+[[x['awardYear'],x['category_en'],x['dateAwarded'],x['laureate_count'],'Nobel Prize Outreach'] for x in p['entries']]
object_rows=[['Metadata field','Value'],['Object ID',o['objectID']],['Title',o['title']],['Department',o['department']],['Object date',o['objectDate']],['Provider public-domain flag',o['isPublicDomain']],['Title search returned',s['returned']],['Provider total',s['provider_total']],['Truncated page',s['may_be_truncated']],['Source','The Metropolitan Museum of Art']]
assert len(prizes)==7 and {x[1] for x in prizes[1:]}=={'Chemistry','Economic Sciences','Literature','Peace','Physics','Physiology or Medicine'}
assert o['objectID']==437133 and s['returned']==3 and s['may_be_truncated']==True
sheets=[{'name':'Award year','rows':prizes},{'name':'Museum metadata','rows':object_rows}]
result=subprocess.run([sys.executable,'-I','-B',str(ROOT/'portable_unified/unified.py'),'call','pocket_native_workbook'],input=json.dumps({'sheets':sheets}),text=True,capture_output=True,timeout=20,check=True)
j=json.loads(result.stdout);data=base64.b64decode(j['data_base64'],validate=True);assert hashlib.sha256(data).hexdigest()==j['sha256'] and len(data)==j['bytes']
w=load_workbook(io.BytesIO(data));assert w.sheetnames==['Award year','Museum metadata'];assert [list(x) for x in w['Award year'].values]==prizes and [list(x) for x in w['Museum metadata'].values]==object_rows;w.close()
print(json.dumps({'verified_workbook_sheets':2,'prize_rows':len(prizes)-1,'museum_rows':len(object_rows)-1,'provider_receipts_used':4,'scope':'Actual live projected metadata to existing offline editable workbook, independently opened; no additional provider calls.'},indent=2))
