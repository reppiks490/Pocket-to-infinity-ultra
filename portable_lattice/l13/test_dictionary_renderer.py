"""Offline tests: actual renderer entrypoint and independent semantic parsing."""
import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path
import subprocess
import sys
import unittest
import dictionary_renderer as subject

HERE = Path(__file__).resolve().parent

def cli(raw):
    return subprocess.run([sys.executable,"-I","-B",str(HERE/"dictionary_renderer.py")],
                          input=raw,capture_output=True,check=False)

def field(name="x", required=True, **kw):
    return dict(name=name,type="string",description="desc",required=required,**kw)

def count(column="x",absent=0,null=0,observed=1,**kw):
    return dict(column=column,denominator=absent+null+observed,
                absent=absent,null=null,observed=observed,**kw)

class Parse(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.start=[];self.content=[];self.end=[];self.decl=[]
        self.feed(source);self.close()
    def handle_starttag(self,tag,attrs):
        self.start.append((tag,dict(attrs)))
    def handle_endtag(self,tag):
        self.end.append(tag)
    def handle_data(self,data):
        self.content.append(data)
    def handle_decl(self,decl):
        self.decl.append(decl)

class DictionaryTest(unittest.TestCase):
    def test_cli_and_hashes(self):
        raw=(HERE/"example.json").read_bytes()
        cp=cli(raw)
        self.assertEqual(cp.returncode,0,cp.stderr)
        self.assertEqual(cp.stdout,cli(raw).stdout)
        r=json.loads(cp.stdout)
        self.assertEqual(r["request_sha256"],hashlib.sha256(raw).hexdigest())
        self.assertEqual(r["field_count"],3)
        for name in ("html","text"):
            self.assertEqual(r[name+"_sha256"],hashlib.sha256(r[name].encode()).hexdigest())
        for val in ("Contract required","Observed required","Observed non-null"):
            self.assertIn(val,r["html"])
            self.assertIn(val,r["text"])

    def test_escaping_and_accessibility(self):
        malicious='</th><script>alert(1)</script><a href="javascript:bad">click</a>'
        r=subject.render([{"name":malicious,"type":"<iframe>","description":malicious,
                           "required":False,"unit":'<img src=x onerror=bad>'}],
                         [count(malicious,null=1,observed=0)])
        tree=Parse(r["html"])
        allowed={"html","head","meta","title","body","main","h1","p","table","caption",
                 "thead","tbody","tr","th","td"}
        self.assertEqual(tree.decl,["DOCTYPE html"])
        self.assertEqual(set(t for t,_ in tree.start)-allowed,set())
        self.assertIn(("html",{"lang":"en"}),tree.start)
        self.assertEqual(sum(t=="caption" for t,_ in tree.start),1)
        self.assertTrue(any(t=="th" and a.get("scope")=="row" for t,a in tree.start))
        self.assertEqual(sum(t=="th" and a.get("scope")=="col" for t,a in tree.start),10)
        self.assertIn(malicious,tree.content)
        self.assertIn("<iframe>",tree.content)
        self.assertIn('<img src=x onerror=bad>',tree.content)
        for _,attrs in tree.start:
            self.assertFalse(set(attrs)&{"href","src","style","onclick","onerror"})
        self.assertIn("&lt;script&gt;",r["html"])
        self.assertIn(malicious,r["text"])

    def test_required_null_and_empty_semantics(self):
        r=subject.render([field("x",False)],[count("x",null=1,observed=1)])
        self.assertEqual(r["rows"][0]["contract_required"],False)
        self.assertEqual(r["rows"][0]["observed_required"],True)
        self.assertEqual(r["rows"][0]["observed_nonnull"],False)
        r=subject.render([field("x",True)],[count("x",absent=1,observed=0)])
        self.assertEqual(r["rows"][0]["observed_required"],False)
        r=subject.render([field()],[count(observed=0)])
        self.assertIsNone(r["rows"][0]["observed_required"])
        self.assertIsNone(r["rows"][0]["observed_nonnull"])
        self.assertIn("Not observed (no rows)",r["html"])

    def test_validation(self):
        f=[field()]; c=[count()]
        bad=[
            (f+f,c),(f,c+c),(f,[count("extra")]),(f,[]),([],[]),
            ([field(required=1)],c),
            ([dict(field(),name="")],c),
            ([dict(field(),description="unsafe\x1b")],c),
            ([dict(field(),description="x"*4097)],c),
            ([dict(field(),type=1)],c),([dict(field(),script="extra")],c),
            (f,[dict(c[0],denominator=3)]),
            (f,[dict(c[0],observed=True)]),
            (f,[dict(c[0],absent=-1)]),
            (f,[dict(c[0],unobserved=1)]),
            (f,[dict(c[0],extra=1)]),
            ([field(),field("y")],[count(),count("y",observed=2)]),
        ]
        requests=[json.dumps({"fields":a,"column_counts":b}).encode() for a,b in bad]
        requests += [b'{"fields":[],"fields":[],"column_counts":[]}',b'\xff',
                     b'{"fields":[],"column_counts":NaN}',b' '*(subject.MAX_BYTES+1)]
        for raw in requests:
            with self.subTest(raw=raw[:60]):
                cp=cli(raw)
                self.assertEqual((cp.returncode,cp.stdout),(2,b""))
                self.assertEqual(json.loads(cp.stderr)["error"]["code"],"INVALID_INPUT")

    def test_ordering_and_count_conservation(self):
        f=[field("b"),field("a")]
        c=[count("a",1,1,2,unobserved=2),count("b",0,2,2,unobserved=2)]
        r=subject.render(f,c)
        self.assertEqual([x["name"] for x in r["rows"]],["b","a"])
        self.assertEqual(r["html"],subject.render(f,list(reversed(c)))["html"])
        for row in r["rows"]:
            self.assertEqual(row["denominator"],sum(row[k] for k in ("absent","null","observed")))

if __name__=="__main__":
    unittest.main()
