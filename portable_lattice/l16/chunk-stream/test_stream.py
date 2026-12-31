"""Independent physical-line oracle, actual CLI and bounded failure controls."""
import base64
import hashlib
import importlib
import json
import random
import subprocess
import sys
import unittest

from portable_lattice.l16 import quarantine as root
s = importlib.import_module("portable_lattice.l16.chunk-stream.stream_quarantine")

def h(data):
    return hashlib.sha256(data).hexdigest()

def envelope(raw, pieces):
    offset = 0
    chunks = []
    for p in pieces:
        chunks.append({"offset": offset, "length": len(p), "sha256": h(p),
                       "base64": base64.b64encode(p).decode("ascii")})
        offset += len(p)
    assert offset == len(raw)
    return {"total_bytes": len(raw), "source_sha256": h(raw), "chunks": chunks}

def oracle(raw):
    # Independent bytes.split segmentation, then exact reviewed classifier.
    pieces = raw.split(b"\n")
    lines = [x+b"\n" for x in pieces[:-1]]
    if pieces[-1]:
        lines.append(pieces[-1])
    entries = []
    start = accepted = 0
    for n, line in enumerate(lines, 1):
        item = {"line": n, "offset": start, "length": len(line), "sha256": h(line)}
        try:
            root._parse(line)
        except root.Rejected as e:
            item.update(status="rejected", reason=str(e))
        else:
            item.update(status="accepted")
            accepted += 1
        entries.append(item)
        start += len(line)
    return {"source_sha256": h(raw), "total_bytes": len(raw),
            "counts": {"lines": len(lines), "accepted": accepted,
                       "rejected": len(lines)-accepted},
            "line_receipts": entries}

def cli(value, *, raw=False):
    wire = value if raw else json.dumps(value).encode()
    return subprocess.run([sys.executable, "-B", "-m",
                           "portable_lattice.l16.chunk-stream.stream_quarantine"],
                          input=wire, capture_output=True, check=False)

class StreamTests(unittest.TestCase):
    def check(self, raw, chunks, *, monolithic=True):
        observed = s.audit(envelope(raw, chunks))
        expected = oracle(raw)
        self.assertEqual(observed, expected)
        if monolithic:
            original = root.quarantine(raw)
            self.assertEqual(observed["source_sha256"], original["input_sha256"])
            self.assertEqual(observed["counts"], original["counts"])
            aa = [{k: i[k] for k in ("line", "sha256")} for i in observed["line_receipts"] if i["status"]=="accepted"]
            rr = [{k: i[k] for k in ("line", "sha256", "reason")} for i in observed["line_receipts"] if i["status"]=="rejected"]
            self.assertEqual(aa, [{k: i[k] for k in ("line", "sha256")} for i in original["accepted"]])
            self.assertEqual(rr, original["rejected"])
        self.assertEqual(sum(i["length"] for i in observed["line_receipts"]), len(raw))
        return observed

    def test_every_split_and_single_byte_chunks(self):
        raw = ('{"name":"𝄞é", "n":1.0}\r\n\n{"a":1,"a":2}\n'.encode()
               + b'{"x":"\xff"}\r\n{"x":null}')
        for seam in range(len(raw)+1):
            with self.subTest(seam=seam):
                pieces = [x for x in (raw[:seam],raw[seam:]) if x]
                self.check(raw, pieces)
                p = cli(envelope(raw, pieces))
                self.assertEqual(p.returncode, 0, p.stderr)
                self.assertEqual(json.loads(p.stdout), oracle(raw))
        receipt=self.check(raw, [bytes([v]) for v in raw])
        self.assertEqual([i.get('reason') for i in receipt['line_receipts']],
                         [None,'blank_line','duplicate_key','invalid_utf8',None])

    def test_seeded_partitions(self):
        r = random.Random(161603)
        choices = [b'{}\n',b'[]\n',b'\r\n',b'{"x":true}\r\n',
                   b'{"x":1e999}\n',b'{"x":[1]}\n',b'\xff\n',b'{"x":1}\r']
        for i in range(120):
            raw = b"".join(r.choice(choices) for _ in range(r.randrange(25)))
            cuts = sorted({0,len(raw),*(r.randrange(len(raw)+1) for _ in range(20))})
            self.check(raw,[raw[a:b] for a,b in zip(cuts,cuts[1:])])

    def test_boundaries_and_large_unterminated(self):
        for raw in (b'', b'\n',b'\r',b'\r\n',b'{}\n',
                    b' '*(root.MAX_RECORD_BYTES-1)+b'\n',
                    b' '*(root.MAX_LINE_BYTES-1)+b'\n',
                    b' '*root.MAX_LINE_BYTES+b'\n'):
            self.check(raw,[raw[i:i+137] for i in range(0,len(raw),137)])
        raw = b'x'*(3*1024*1024)+b'\n{}\n'+b' '*100000
        report = self.check(raw,[raw[i:i+600001] for i in range(0,len(raw),600001)],monolithic=False)
        self.assertEqual([i.get("reason") for i in report["line_receipts"]],
                         ["line_too_long",None,"line_too_long"])

    def test_exact_caps_and_line_buffer(self):
        # At maximum source size, source is 16 distinct chunks and one long line.
        block = b"x"*s.MAX_CHUNK_BYTES
        raw = block*(s.MAX_TOTAL_BYTES//s.MAX_CHUNK_BYTES)
        report = self.check(raw,[block]*(s.MAX_TOTAL_BYTES//s.MAX_CHUNK_BYTES),monolithic=False)
        self.assertEqual(report["counts"],{"lines":1,"accepted":0,"rejected":1})
        scanner=s._Scanner()
        scanner.consume(b"x"*root.MAX_LINE_BYTES)
        self.assertEqual(len(scanner.line_prefix),root.MAX_LINE_BYTES)
        scanner.consume(b"x")
        self.assertEqual(len(scanner.line_prefix),0)
        scanner.consume(block)
        self.assertEqual(len(scanner.line_prefix),0)
        scanner.consume(b"\n{}")
        self.assertEqual(len(scanner.line_prefix),2)
        scanner.finish()
        self.assertEqual([x["status"] for x in scanner.lines],["rejected","accepted"])
        raw=b"\n"*s.MAX_LINES
        report=self.check(raw,[raw],monolithic=False)
        self.assertEqual(report["counts"]["lines"],s.MAX_LINES)
        self.assertLess(len(s._encode(report)),s.MAX_RESULT_BYTES)
        raw=b"x"*s.MAX_CHUNKS
        self.check(raw,[b"x"]*s.MAX_CHUNKS)

    def test_tampered_inventory(self):
        raw=b'{}\n[]\n'
        mutations = [
            lambda e:e["chunks"].reverse(),
            lambda e:e["chunks"].insert(1,e["chunks"][0].copy()),
            lambda e:e["chunks"].pop(),
            lambda e:e["chunks"][1].update(offset=4),
            lambda e:e["chunks"][0].update(offset=False),
            lambda e:e["chunks"][0].update(length=2),
            lambda e:e["chunks"][0].update(sha256="0"*64),
            lambda e:e["chunks"][0].update(base64="!!!!"),
            lambda e:e["chunks"][0].update(base64="e30K\n"),
            lambda e:e["chunks"][0].update(extra="private"),
            lambda e:e.update(source_sha256="0"*64),
            lambda e:e.update(total_bytes=0),
            lambda e:e.update(total_bytes=True),
            lambda e:e.update(extra="private"),
            lambda e:e["chunks"].append({"offset":len(raw),"length":0,"sha256":h(b""),"base64":""}),
        ]
        for mutate in mutations:
            e=envelope(raw,[raw[:3],raw[3:]])
            mutate(e)
            with self.subTest(e=e):
                with self.assertRaises(s.Refused):
                    s.audit(e)

    def test_explicit_caps(self):
        for e in ({"total_bytes":s.MAX_TOTAL_BYTES+1,"source_sha256":h(b""),"chunks":[]},
                  {"total_bytes":0,"source_sha256":h(b""),"chunks":[{}]*(s.MAX_CHUNKS+1)},
                  {"total_bytes":1,"source_sha256":h(b""),"chunks":[{"offset":0,"length":s.MAX_CHUNK_BYTES+1,"sha256":h(b""),"base64":""}]},
                  envelope(b'\n'*(s.MAX_LINES+1),[b'\n'*(s.MAX_LINES+1)])):
            with self.assertRaises(s.Refused):
                s.audit(e)

    def test_actual_cli_success_refusal_and_privacy(self):
        raw=b'{"private":"secret-value-synthetic"}\r\n\xff\n{}'
        e=envelope(raw,[raw[:3],raw[3:]])
        p=cli(e)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(json.loads(p.stdout),oracle(raw))
        self.assertNotIn(b'secret-value-synthetic',p.stdout)
        self.assertNotIn(b'base64',p.stdout)
        for invalid in (b'{"total_bytes":0,"total_bytes":0}',b'\xff',b'{"x":NaN}',b'[]',b'{"total_bytes":1e0}',b'{"x":'+b'['*100+b']'*100+b'}'):
            p=cli(invalid,raw=True)
            self.assertEqual(p.returncode,2,p.stderr)
            self.assertEqual(set(json.loads(p.stdout)),{"error"})
            self.assertEqual(p.stderr,b"")
        e["source_sha256"]="0"*64
        p=cli(e)
        self.assertEqual(p.returncode,2)
        self.assertEqual(set(json.loads(p.stdout)),{"error"})
        self.assertNotIn(b'secret-value-synthetic',p.stdout)

if __name__=="__main__":
    unittest.main()
