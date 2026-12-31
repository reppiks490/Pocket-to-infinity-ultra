import hashlib
import json
import pathlib
import subprocess
import sys
import unittest

def source():
    return pathlib.Path(__file__).with_name("byte_custody.py").read_text()

def sha(b):
    return hashlib.sha256(b).hexdigest()

def call(data,*args,script=None):
    p=subprocess.run([sys.executable,"-I","-B","-c",source() if script is None else script,*args],
                     input=data,capture_output=True,timeout=15)
    rows=[json.loads(x) for x in p.stdout.splitlines()]
    return p.returncode,rows,p.stderr

def oracle(rows):
    enc=[json.dumps(x,ensure_ascii=True,separators=(",",":")).encode() for x in rows]
    return sha(b"".join(len(x).to_bytes(8,"big")+x for x in enc))

class CustodyTests(unittest.TestCase):
    def full(self,data,*args):
        code,rows,_=call(data,*args)
        self.assertEqual(code,0)
        c=rows[-1]; self.assertEqual(c["scope"],"whole_input")
        self.assertTrue(c["parser_eof_observed"])
        self.assertEqual((c["hashed_bytes"],c["hashed_sha256"],c["parser_sha256"]),(len(data),sha(data),sha(data)))
        return rows
    def test_encoding_lf_crlf_bom_quoting(self):
        data=[b"x,y\n1,2\n3,4\n",b"\xef\xbb\xbfx,y\r\n1,2\r\n3,4\r\n",b'"x","y"\n"1","2"\n"3","4"']
        rows=[self.full(v,"--numeric","x","--chunk-rows","1") for v in data]
        self.assertEqual(len({r[-1]["hashed_sha256"] for r in rows}),3)
        self.assertEqual(len({r[-2]["header_sha256"] for r in rows}),1)
        self.assertEqual([r[0]["sha256"] for r in rows],[oracle([["1","2"]])]*3)
        self.assertEqual([r[1]["sha256"] for r in rows],[oracle([["3","4"]])]*3)
    def test_multiline_newline_inside_cell_is_logical_change(self):
        a=self.full(b'x\n"a\nb"\n')
        b=self.full(b'x\r\n"a\r\nb"\r\n')
        self.assertNotEqual(a[0]["sha256"],b[0]["sha256"])
        self.assertEqual(a[0]["sha256"],oracle([["a\nb"]]))
        self.assertEqual(b[0]["sha256"],oracle([["a\r\nb"]]))
    def test_parser_refusal_prefix_vs_drain(self):
        prefix=b"x,x\n";tail=b"1,2\n"*30000;data=prefix+tail
        rc,r,_=call(data)
        self.assertEqual(rc,2)
        c=r[-1];self.assertEqual(c["scope"],"delivered_prefix")
        self.assertEqual((c["hashed_bytes"],c["hashed_sha256"],c["parser_sha256"]),(len(prefix),sha(prefix),sha(prefix)))
        rc,r,_=call(data,"--drain-tail")
        self.assertEqual(rc,2)
        c=r[-1];self.assertEqual(c["scope"],"whole_input")
        self.assertFalse(c["parser_eof_observed"]);self.assertFalse(c["logical_complete"])
        self.assertEqual((c["parser_sha256"],c["hashed_sha256"],c["tail_bytes_hashed"]),(sha(prefix),sha(data),len(tail)))
    def test_encoding_and_limit(self):
        for prefix,tail,reason in [(b"x\n1\n\xff\n",b"2\n","utf8"),(b"x\n"+b"a"*65537,b"z\n","record_limit")]:
            data=prefix+tail
            rc,r,_=call(data,"--drain-tail")
            self.assertEqual(rc,2);c=r[-1]
            self.assertEqual((c["logical_reason"],c["parser_bytes"],c["parser_sha256"]),(reason,len(prefix),sha(prefix)))
            self.assertEqual(c["hashed_sha256"],sha(data))
            self.assertFalse(c["logical_complete"])
    def test_eof_observed_even_partial_parse(self):
        b=b'x\n"unterminated\n'
        rc,r,_=call(b)
        self.assertEqual(rc,2);c=r[-1]
        self.assertTrue(c["parser_eof_observed"])
        self.assertEqual((c["scope"],c["hashed_sha256"],c["logical_reason"]),("whole_input",sha(b),"csv_parse"))
        self.assertFalse(c["logical_complete"])
    def test_empty_and_header_only(self):
        rc,r,_=call(b"")
        self.assertEqual(rc,2);self.assertEqual(r[-1]["hashed_sha256"],sha(b""))
        self.assertTrue(r[-1]["eof_observed"])
        rows=self.full(b"x\n")
        self.assertEqual(rows[-2]["rows"],0)
    def test_config_hash_and_source_tamper(self):
        data=b"x,y\n1,2\n"
        rows=[self.full(data,*a) for a in (["--numeric","x"],["--numeric","y"],["--numeric","x","--chunk-rows","1"])]
        self.assertEqual(len({r[-1]["config_sha256"] for r in rows}),3)
        self.assertEqual(len({r[-1]["hashed_sha256"] for r in rows}),1)
        s=source().replace('SOURCE_SHA = "220169','SOURCE_SHA = "000000',1)
        rc,r,err=call(data,script=s)
        self.assertEqual(rc,2);self.assertEqual(r,[]);self.assertIn(b"integrity",err)
        rc,r,_=call(data,"--chunk-rows","0")
        self.assertEqual(rc,2);self.assertEqual(r,[])

if __name__=="__main__":
    unittest.main()
