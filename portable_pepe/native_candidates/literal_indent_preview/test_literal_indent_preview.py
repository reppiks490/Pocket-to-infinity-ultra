import hashlib, random, unittest
from literal_indent_preview import preview
class Tests(unittest.TestCase):
    def test_independent(self):
        rng=random.Random(323)
        delimiters=["\r\n","\r","\n","\u0085","\u2028","\u2029"]
        for width in range(1,17):
            chunks=[];expected=[]
            for i in range(32):
                prefix="".join(rng.choice(" \t") for _ in range(rng.randrange(24)))
                suffix=rng.choice(["frog 🐸", "é\t細", "\u0301x", "日本語", "\u00a0indent", ""])
                sep=rng.choice(delimiters) if suffix or prefix else "\n"
                chunks.append(prefix+suffix+sep);expected.append(prefix.expandtabs(width)+suffix+sep)
            # Avoid CR+LF across empty lines being accidentally segmented differently:
            text="".join(chunks);r=preview({"text":text,"tab_width":width})
            self.assertEqual(r["preview"],"".join(expected));self.assertEqual(r["original"],text)
            inverse=r["preview"]
            for e in reversed(r["edits"]):
                self.assertEqual(inverse[e["new_start"]:e["new_end"]],e["replacement_prefix"])
                inverse=inverse[:e["new_start"]]+e["original_prefix"]+inverse[e["new_end"]:]
            self.assertEqual(inverse,text)
            self.assertEqual(r["original_sha256"],hashlib.sha256(text.encode()).hexdigest())
        print("Independent line comparisons: 512")
    def test_controls(self):
        for width in (1,4,16):
            for text in ("","a","\t"," \ttext\tinner","\r\n\t🍄\rtext\u2028","\u00a0\ttext"):
                r=preview({"text":text,"tab_width":width})
                self.assertEqual(r["original"],text)
                if text.startswith("\u00a0"):self.assertEqual(r["preview"],text)
        self.assertEqual(preview({"text":"\tfoo\tbar","tab_width":4})["preview"],"    foo\tbar")
    def test_refusals(self):
        cases=[None,{},{"text":"x","tab_width":True},{"text":"x","tab_width":0},{"text":"x","tab_width":17},{"text":"x"*16385,"tab_width":4},{"text":"\ud800","tab_width":4},{"text":"\n"*1025,"tab_width":4},{"text":1,"tab_width":4}]
        for x in cases:
            with self.assertRaises(ValueError):preview(x)
        print("Refusals:",len(cases))
if __name__=="__main__":unittest.main()
