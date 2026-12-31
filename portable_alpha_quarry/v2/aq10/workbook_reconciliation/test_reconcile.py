import base64,copy,io,json,pathlib,subprocess,sys,unittest,zipfile
HERE=pathlib.Path(__file__).resolve().parent
def example():return json.loads((HERE/"example-request.json").read_text())
def cli(q=None,raw=None):
    p=subprocess.run([sys.executable,"-I","-B",str(HERE/"reconcile.py")],input=raw if raw is not None else json.dumps(q).encode(),capture_output=True,timeout=15)
    return p.returncode,json.loads(p.stdout)
def mutate(q,part=None,replace=None,extra=None,reverse=False):
    b=base64.b64decode(q["workbook_base64"]);out=io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(b)) as z,zipfile.ZipFile(out,"w",zipfile.ZIP_STORED) as w:
        names=z.namelist();names=names[::-1] if reverse else names
        for n in names:
            data=z.read(n)
            if n==part:
                old,new=replace;assert old in data
                data=data.replace(old,new,1)
            w.writestr(n,data)
        if extra:w.writestr(*extra)
    copyq=copy.deepcopy(q);copyq["workbook_base64"]=base64.b64encode(out.getvalue()).decode();return copyq
class Tests(unittest.TestCase):
    def test_remote_example_and_boundary(self):
        for name,n in (("example-request.json",8),("boundary-request.json",500)):
            q=json.loads((HERE/name).read_text());rc,r=cli(q);self.assertEqual(rc,0)
            self.assertEqual(r["scenario_count"],n);self.assertEqual(r["formula_cells_checked"],7*n)
            self.assertEqual(r["cached_cells_checked"],7*n)
            self.assertFalse(r["recalculation_executed"])
        self.assertEqual(base64.b64decode(example()["workbook_base64"]),(HERE/"example.xlsx").read_bytes())
    def test_repack_structural_not_container_hash(self):
        q=example();r0=cli(q)[1];r1=cli(mutate(q,reverse=True))[1]
        self.assertEqual(r1["status"],"matched_generated_template")
        self.assertNotEqual(r0["workbook_sha256"],r1["workbook_sha256"])
    def test_formula_and_cache_mutation(self):
        q=example();sheet="xl/worksheets/sheet2.xml"
        for pair,kind in (((b"B2*D2",b"B2+D2"),"formula_mismatch"),
                          ((b"<v>220</v>",b"<v>221</v>"),"value_mismatch"),
                          ((b"Assumptions!"+b"$A$2",b"Assumptions!$A$3"),"formula_mismatch"),
                          ((b"Assumptions!$A$2",b"[other.xlsx]Assumptions!$A$2"),"formula_mismatch")):
            rc,r=cli(mutate(q,sheet,pair));self.assertEqual(rc,1);self.assertEqual(r["kind"],kind)
    def test_assumptions_and_structure(self):
        q=example();q["assumptions"]["fixed_cost_cents"]=101
        rc,r=cli(q);self.assertEqual(rc,1);self.assertEqual(r["part"],"xl/worksheets/sheet1.xml")
        q=example();rc,r=cli(mutate(q,"xl/workbook.xml",(b'calcMode="auto"',b'calcMode="manual"')))
        self.assertEqual(rc,1);self.assertEqual(r["kind"],"structure_mismatch")
        rc,r=cli(mutate(q,"xl/_rels/workbook.xml.rels",(b'Target="worksheets/sheet1.xml"',b'Target="https://invalid.example/"')))
        self.assertEqual(rc,1);self.assertEqual(r["kind"],"structure_mismatch")
    def test_unsupported_zip_xml_and_input(self):
        q=example()
        self.assertEqual(cli(mutate(q,extra=("xl/vbaProject.bin",b"fake"))),(2,{"error":"zip_member_set"}))
        # Replace XML declaration with DTD and comment; no entity or PI parsing is permitted.
        for marker in (b'<!DOCTYPE x>',b'<!--unknown-->',b'<?xml-stylesheet href="https://invalid.example/"?>'):
            x=mutate(q,"xl/workbook.xml",(b"<?xml version='1.0' encoding='utf-8'?>",marker))
            self.assertEqual(cli(x),(2,{"error":"xml_forbidden_markup"}))
        q["workbook_base64"]="%%%";self.assertEqual(cli(q),(2,{"error":"base64_invalid"}))
        q=example();q["assumptions"]["batches"]=[0];self.assertEqual(cli(q),(2,{"error":"axis_invalid"}))
        q=json.loads((HERE/"boundary-request.json").read_text());q["assumptions"]["batches"].append(6)
        self.assertEqual(cli(q),(2,{"error":"scenario_limit"}))
        self.assertEqual(cli(raw=b" "*(3*1024*1024+1)),(2,{"error":"input_limit"}))
if __name__=="__main__":unittest.main()
