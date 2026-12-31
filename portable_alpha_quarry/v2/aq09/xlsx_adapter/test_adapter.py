import io,itertools,json,subprocess,sys,unittest,zipfile,xml.etree.ElementTree as E
if len(sys.argv)==4: S,W,A=sys.argv[1:];sys.argv=sys.argv[:1]
else:
 from pathlib import Path
 p=Path(__file__).parent;S=(p/"adapter.py").read_text();W=(p/"formula_workbook_pinned.py").read_text();A=(p/"audit_pinned.py").read_text()
def run(src,raw):
 p=subprocess.run([sys.executable,"-I","-B","-c",src],input=raw,capture_output=True,timeout=8)
 assert not p.stderr,p.stderr
 return p.returncode,p.stdout
def book(q=[2,3],c=[10,15],b=[1,2]):
 rc,x=run(W,json.dumps({"title":"Original <synthetic>","quantities":q,"unit_cost_cents":c,"batches":b,"fixed_cost_cents":5}).encode());assert rc==0;return x
def adapter(x):
 rc,y=run(S,x);return rc,json.loads(y)
def mutate(b,fn,extra=None):
 out=io.BytesIO()
 with zipfile.ZipFile(io.BytesIO(b)) as old,zipfile.ZipFile(out,"w",zipfile.ZIP_DEFLATED) as new:
  for n in old.namelist():new.writestr(n,fn(n,old.read(n)))
  if extra:new.writestr(*extra)
 return out.getvalue()
class Test(unittest.TestCase):
 def test_pinned_graph(self):
  rc,o=adapter(book());self.assertEqual(rc,0);self.assertEqual(set(o),{"sheets"})
  self.assertEqual(len(o["sheets"]["Scenarios"]),72)
  rc,b=run(A,json.dumps(o).encode());self.assertEqual(rc,0);d=json.loads(b)
  self.assertEqual(d["verdict"],"clear");self.assertEqual(d["formulas"],56);self.assertEqual(d["edges"],80)
  for k,(i,j,l) in enumerate(itertools.product(range(2),range(2),range(2)),2):
   want={f"scenarios!B{k}":[f"assumptions!A{i+2}"],f"scenarios!C{k}":[f"assumptions!B{j+2}"],f"scenarios!D{k}":[f"assumptions!C{l+2}"],f"scenarios!E{k}":["assumptions!D2"],f"scenarios!F{k}":[f"scenarios!B{k}",f"scenarios!D{k}"],f"scenarios!G{k}":[f"scenarios!C{k}",f"scenarios!F{k}"],f"scenarios!H{k}":[f"scenarios!E{k}",f"scenarios!G{k}"]}
   for x,y in want.items():self.assertEqual(d["dependencies"][x],y)
 def test_no_cached_values_or_title(self):
  b=book();base=adapter(b)
  changed=mutate(b,lambda n,x:x.replace(b"<v>5</v>",b"<v>999999</v>").replace(b"Original &lt;synthetic&gt;",b"Other label") if n.endswith("sheet1.xml") else x)
  self.assertEqual(adapter(changed),base)
  self.assertEqual(base[1]["sheets"]["Assumptions"]["E2"],{"value":None})
 def test_bound(self):
  rc,o=adapter(book([1],[1,2],list(range(1,15))));self.assertEqual(rc,0);self.assertEqual(sum(map(len,o["sheets"].values())),256)
  rc,o=adapter(book([1],[1,2],list(range(1,16))));self.assertEqual((rc,o),(2,{"error":"aq09_cell_limit"}))
 def test_extra_and_external(self):
  b=book()
  self.assertEqual(adapter(mutate(b,lambda n,x:x,("xl/vbaProject.bin",b"x")))[0],2)
  self.assertEqual(adapter(mutate(b,lambda n,x:x.replace(b"worksheets/sheet1.xml",b"https://example.test/x") if n.endswith("workbook.xml.rels") else x))[0],2)
 def test_formula_and_dtd(self):
  b=book()
  for replacement in [b"INDIRECT(A1)",b"[Other]Sheet!A1",b"Assumptions!$A$99"]:
   x=mutate(b,lambda n,c:c.replace(b"Assumptions!$A$2",replacement) if n.endswith("sheet2.xml") else c)
   self.assertEqual(adapter(x)[0],2)
  x=mutate(b,lambda n,c:c.replace(b"<worksheet",b'<!DOCTYPE worksheet [<!ENTITY e "x">]><worksheet',1) if n.endswith("sheet2.xml") else c)
  self.assertEqual(adapter(x)[0],2)
 def test_bad_container(self):
  for b in [b"not zip",b"x"*262145,book()[:-10]]:
   self.assertEqual(adapter(b)[0],2)
 def test_unexpected_element(self):
  b=mutate(book(),lambda n,x:x.replace(b"</sheetData>",b"<extra/></sheetData>") if n.endswith("sheet2.xml") else x)
  self.assertEqual(adapter(b)[0],2)
if __name__=="__main__":unittest.main()
