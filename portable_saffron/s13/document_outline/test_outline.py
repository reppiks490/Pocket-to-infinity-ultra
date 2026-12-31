import json, subprocess, sys, unittest
from pathlib import Path
SCRIPT=Path(__file__).with_name("outline.py")
def run(data):
    r=subprocess.run([sys.executable,str(SCRIPT)],input=data,capture_output=True)
    return r.returncode,json.loads(r.stdout)
class Outline(unittest.TestCase):
    def test_hierarchy(self):
        status,out=run("# Report\n## Café\nText\n### Results\n## Next\n".encode())
        self.assertEqual(status,0)
        self.assertEqual([(x["line"],x["level"],x["title"],x["parent_line"]) for x in out["headings"]],[(1,1,"Report",None),(2,2,"Café",1),(4,3,"Results",2),(5,2,"Next",1)])
        self.assertEqual(out["findings"],[])
    def test_jump_and_duplicate(self):
        _,out=run("# Root\n### Café\n### Cafe\u0301\n".encode())
        self.assertEqual([(x["line"],x["kind"]) for x in out["findings"]],[(2,"level_jump"),(3,"level_jump"),(3,"duplicate_sibling")])
    def test_code_fence_and_closing_marks(self):
        _,out=run(b"# Report ###\n~~~txt\n## ignored\n~~~\n## Real #\n")
        self.assertEqual([(x["line"],x["title"]) for x in out["headings"]],[(1,"Report"),(5,"Real")])
    def test_unclosed_fence(self):
        self.assertEqual(run(b"# Report\n```\n")[0],2)
    def test_invalid_utf8(self):
        self.assertEqual(run(b"\xff")[0],2)
    def test_empty(self):
        _,out=run(b"Hello\n")
        self.assertEqual(out["headings"],[])
        self.assertEqual(out["findings"],[{"kind":"no_headings","line":None}])
    def test_crlf(self):
        _,out=run(b"# Report\r\n## Child\r\n")
        self.assertEqual(out["headings"][1]["line"],2)
    def test_overlimit(self):
        self.assertEqual(run(b"x"*262145)[0],2)
    def test_empty_atx_forms(self):
        status,out=run(b"# Root\n##\n# ###\n## #\n# \t\n")
        self.assertEqual(status,0)
        self.assertEqual([(h["line"],h["title"]) for h in out["headings"]],[(1,"Root"),(2,""),(3,""),(4,""),(5,"")])
        self.assertEqual([x["line"] for x in out["findings"] if x["kind"]=="empty_title"],[2,3,4,5])
    def test_atx_boundary_controls(self):
        _,out=run(b"# Report ###\n## A#\n# # #\n#tag\n####### seven\n    # indent\n")
        self.assertEqual([(h["line"],h["title"]) for h in out["headings"]],[(1,"Report"),(2,"A#"),(3,"#")])
if __name__=="__main__": unittest.main()
