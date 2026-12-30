"""Exercise the same adapter in a full, reduced or absent optional runtime."""
from pathlib import Path
import json
import shutil
import subprocess
import argparse
import tempfile

field=Path(__file__).resolve().parents[1]
node=shutil.which("node")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind",choices=("full","reduced","absent","probe"),default="probe",nargs="?")
    kind=parser.parse_args().kind
    assert __debug__ and node
    with tempfile.TemporaryDirectory(prefix="atlas-check-") as folder:
        def run(args,data=b"",status=0):
            p=subprocess.run([node,str(field/"field.mjs"),"--pocket",*args],
                input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=folder,timeout=60)
            assert p.returncode==status and not p.stderr,(args[0],p.returncode)
            return json.loads(p.stdout)
        record=run(["doctor"])
        inventory=run(["list"])
        names={t["name"] for t in inventory}
        assert len(names)==len(inventory)==record["field"]+record["portableAvailable"]
        available=record["portableAvailable"]
        if kind=="full":
            assert available==207
        if kind=="reduced":
            assert 0<available<207
        if kind=="absent":
            assert available==0 and record["portableError"]
        p=record["portablePrerequisites"]
        if p:
            assert len(p["setupRequired"])==207-available
            for each in p["setupRequired"]:
                assert each["name"] not in names
                denied=run(["call",each["name"]],b"{}",2)
                assert denied["error"]["code"]=="SETUP_REQUIRED" and denied["error"]["requires"]==each["requires"]
        if available:
            assert "measure.convert" in names
            answer=run(["call","measure.convert"],b'{"value":"10","from_unit":"km","to_unit":"m","places":0}')
            assert answer["ok"] and answer["result"]["converted"]["display"]=="10000"
        result=run(["flow"],(field/"examples"/"trail-to-sky.json").read_bytes())
        assert result["ok"] and len(result["receipts"])==5 and "guide" in result["results"]
        record.update(fieldFlowSteps=len(result["receipts"]),withheldChecked=len(p["setupRequired"]) if p else 0)
        print(json.dumps(record,indent=2))


if __name__=="__main__":
    main()
