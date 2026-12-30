"""Offline tests. No model data, NumPy, downloads or provider access required."""
from decimal import Decimal
from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from orbit_cpu import assets,host
from orbit_cpu.grammar import allowed
from scripts import fetch_cpu_data
from ultra.common import encode


class Safety(unittest.TestCase):
    def test_numeric_grammar_always_finishes_with_one_decimal(self):
        for cap in range(1,5):
            todo=[""]
            completed=set()
            while todo:
                prefix=todo.pop()
                if len(prefix)==cap:
                    completed.add(prefix)
                    continue
                choices=allowed(prefix,cap-len(prefix))
                self.assertEqual(len(set(choices)),len(choices))
                for ch in choices:
                    if ch:
                        todo.append(prefix+ch)
                    else:
                        completed.add(prefix)
            self.assertIn("0",completed)
            if cap==4:
                self.assertIn("-0.1",completed)
                self.assertIn("3.00",completed)
            for value in completed:
                self.assertRegex(value,r"^-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?$")
                self.assertEqual(host.answer(value),Decimal(value))
        for bad,left in [("..",1),("3..",1),("01",1),("x",5),("",True),("1",96),("1",0)]:
            with self.assertRaises(ValueError):
                allowed(bad,left)

    def test_numbers_never_become_instructions(self):
        for bad in (1.0e300*1.0e300,"bad","3 + 9","1) Do it","12\nsend","NaN","-inf",
                    True,None,["1"],"1"*100,"1e"+"9"*60):
            with self.assertRaises((ValueError,ArithmeticError)):
                host.scalar(bad)
        for value in (12,-5,"0.100",2.4e-9):
            self.assertEqual(host.scalar(value),str(value))
        self.assertEqual(host.answer("I get 1,000."),1000)
        self.assertEqual(host.answer("-1.01e3"),-1010)
        self.assertEqual(host.answer("Final result is -0.0100"),Decimal("-.01"))
        for text in ["","None available.","3.2 and 4.5","Trial 1: 12","3/4"]:
            self.assertIsNone(host.answer(text))

    def test_absent_runtime_and_wrong_explanation_do_not_hide_value(self):
        task={"value":"70"}
        with patch("importlib.util.find_spec",return_value=None):
            self.assertIsNone(host.model_or_none(Path.cwd()))
        result=host.reply(None,"test",task)
        self.assertEqual(result["value"],"70")
        self.assertFalse(result["model_used"])
        class Wrong:
            def answer(self,question,limit):
                return dict(text="700")
        wrong=host.reply(Wrong(),"test",task)
        self.assertFalse(wrong["model_agreed"])
        self.assertEqual(wrong["value"],"70")
        class Full:
            def answer(self,question,limit):
                raise ValueError("not enough room")
        limited=host.reply(Full(),"test",task)
        self.assertEqual(limited["model_status"],"UNAVAILABLE")
        self.assertEqual(limited["value"],"70")

    def test_input_paths_and_unexpected_files(self):
        for fake in (ROOT,Path("."),Path("weights"),ROOT/"../elsewhere"):
            with self.assertRaises(ValueError):
                assets.checked_path(fake)
        with tempfile.TemporaryDirectory() as d:
            base=Path(d).resolve()
            data=base/"config.json"
            data.write_bytes(b"a"*assets.PINS["config.json"][0])
            for name in ("config.json","model.safetensors","../anything",".","tokenizer.json"):
                with self.assertRaises(ValueError):
                    assets.read(base,name)
            (base/"tokenizer.json").symlink_to(data)
            with self.assertRaises(ValueError):
                assets.read(base,"tokenizer.json")
            self.assertEqual(data.read_bytes(),b"a"*assets.PINS["config.json"][0])

    def test_download_stop_and_staging_cleanup(self):
        # Test doubles exercise only the failure path. No request leaves this process.
        for code,kind in ((429,SystemExit),(403,ValueError),(200,ValueError)):
            with self.subTest(code=code),tempfile.TemporaryDirectory() as d:
                base=Path(d).resolve()
                saved=base/".config.json.pending"
                saved.write_bytes(b"preserve")
                fake=subprocess.CompletedProcess([],0,stderr=str(code).encode("ascii"))
                with patch("shutil.which",return_value="/usr/bin/curl"), \
                     patch("subprocess.run",return_value=fake) as call, \
                     patch.dict(os.environ,{"MODEL_PRIVATE_VALUE":"dummy-without-credentials"}):
                    with self.assertRaises(kind):
                        fetch_cpu_data.fetch(base)
                self.assertEqual(call.call_count,1)
                self.assertNotIn("MODEL_PRIVATE_VALUE",call.call_args.kwargs["env"])
                self.assertEqual(list(base.iterdir()),[saved])
                self.assertEqual(saved.read_bytes(),b"preserve")

    def test_no_overwrite_on_preexisting_content(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d).resolve()
            saved=base/"config.json"
            saved.write_bytes(b"existing")
            with patch("shutil.which",return_value="/usr/bin/curl"), \
                 patch("subprocess.run",side_effect=AssertionError("Called network")):
                with self.assertRaises(ValueError):
                    fetch_cpu_data.fetch(base)
                self.assertEqual(saved.read_bytes(),b"existing")


class Client(unittest.TestCase):
    def run_cli(self,body,*args):
        with tempfile.TemporaryDirectory() as d:
            env=dict(PATH=os.environ["PATH"],LANG="C.UTF-8",TZ="UTC",HOME=d,TMPDIR=d)
            out=subprocess.run([sys.executable,"-IBS",str(ROOT/"scripts/cpu_assist.py"),*args],
                    input=body,env=env,cwd=d,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30)
        self.assertIn(out.returncode,(0,2))
        self.assertFalse(out.stderr)
        return json.loads(out.stdout)

    def test_plan_review_and_value(self):
        task=json.loads((ROOT/"examples/orbit-cpu-benchmark.json").read_bytes())[0]["request"]
        plan=self.run_cli(encode(task))
        self.assertEqual(plan["status"],"PLANNED")
        self.assertEqual(plan["executed"],0)
        approval=("--approve",plan["review_sha256"])
        approved=self.run_cli(encode(task),*approval,"--model-directory","/unavailable")
        self.assertEqual(approved["status"],"LOCAL_RESULT")
        self.assertEqual(approved["model_status"],"UNAVAILABLE")
        self.assertFalse(approved["model_used"])
        self.assertEqual(approved["value"],"10")
        for change in [dict(path=["permutations_exact"]),dict(inputs=dict(n=8,k=3)),
                       dict(task="math.combinatorics_counts")]:
            altered=self.run_cli(encode(dict(task,**change)),*approval)
            self.assertEqual(altered["status"],"REFUSED")

    def test_cli_failure_messages_do_not_echo_inputs(self):
        for data in (b"{",b'{"task":"private","task":"private"}',b'"private"',b"x"*420010):
            result=self.run_cli(data)
            self.assertEqual(result["status"],"REFUSED")
            self.assertNotIn("private",str(result))


if __name__=="__main__":
    unittest.main()
