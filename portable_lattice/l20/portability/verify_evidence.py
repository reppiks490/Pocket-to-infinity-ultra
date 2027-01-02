"""Read-only structural verification of the recorded L20-D portability evidence."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent
A_SHA="ff31299a401ee8ca867353b73065a0e7290f31081525f908ff15c9d3d53799f6"
B_SHA="99d9d96e5d4cf82ff072817172b9161c965c7d1fb0aacb1c6218d725b7b682c6"
PACK_COUNTS={"E02":11,"E03":9,"E04":9,"E05":6,"E06":14,"L15-B":9}

def need(ok):
    if not ok:raise ValueError("matrix evidence mismatch")

def sha(raw):return hashlib.sha256(raw).hexdigest()

def verify():
    root=ROOT/"matrix"
    r=json.loads((root/"matrix.json").read_text())
    expected={f"{runtime}-{locale}-{zone}" for runtime in ("py312","py313")
              for locale in ("c","utf8") for zone in ("utc","chicago")}
    cells=r["cells"]
    need(len(cells)==8 and {c["cell"] for c in cells}==expected)
    total_methods=total_fixtures=0
    for c in cells:
        ident=c["cell"]
        runtime,loc,zone=ident.split("-")
        versions={"py312":"3.12.16","py313":"3.13.5"}
        for probe in ("runtime_outer_probe","runtime_inherited_child_probe"):
            d=c[probe]
            need(d["version"].split()[0]==versions[runtime] and d["system"]=="Linux")
            need(d["ctype_initial"]==("C" if loc=="c" else "C.UTF-8"))
            need(d["utf8_mode"]==(1 if loc=="c" else 0))
            need(d["tzname"]==(["UTC","UTC"] if zone=="utc" else ["CST","CDT"]))
            need(d["environment"]["TZ"]==("UTC" if zone=="utc" else "America/Chicago"))
        # Do not equate original B's stripped child default with the requested matrix.
        fallback=c["supplement_stripped_child_probe"]
        need(fallback["environment"]["LANG"] is None and fallback["environment"]["LC_ALL"] is None
             and fallback["environment"]["TZ"] is None)
        for label,want,methods,fixture_count,mk,fk in (
            ("original",A_SHA,230,21,"tests","fixtures"),
            ("supplement",B_SHA,58,6,"test_methods","exact_cli_matches")):
            out=(root/f"{ident}-{label}.stdout.json").read_bytes()
            d=c[label]
            need(sha(out)==want==d["stdout_sha256"]==d["expected_stdout_sha256"])
            need(d["exit_code"]==0 and d["exact_receipt"] and d["semantic_receipt_equal"] and not d["stderr"])
            receipt=json.loads(out)
            need(receipt==d["parsed_receipt"] and receipt[mk]==methods and receipt[fk]==fixture_count)
            total_methods+=methods;total_fixtures+=fixture_count
        g=c["supplement_regression"]
        need(g["exit_code"]==0 and g["passed"] and g["observed_methods"]==4)
        total_methods+=4
        direct=c["supplement_direct_matrix_replay"]
        need(len(direct)==6 and {p["pack"] for p in direct}==set(PACK_COUNTS))
        for p in direct:
            test,cli=p["tests"],p["cli"]
            need(test["exit_code"]==0 and test["passed"] and test["observed_methods"]==PACK_COUNTS[p["pack"]])
            need(cli["exit_code"]==0 and cli["exact_match"] and not cli["stderr"] and
                 cli["actual_sha256"]==cli["expected_sha256"]==
                 c["supplement"]["parsed_receipt"]["packs"][p["pack"]]["cli_output_sha256"])
            total_methods+=test["observed_methods"];total_fixtures+=1
    need(total_methods==2800 and total_fixtures==264)
    return {"cells_verified":len(cells),"original_exact_receipts":8,"supplement_exact_receipts":8,
            "supplement_direct_suite_passes":48,"supplement_direct_fixture_matches":48,
            "successful_repeated_method_executions":total_methods,
            "successful_repeated_fixture_executions":total_fixtures,
            "scope":"recorded evidence integrity only; not a new execution of source archives"}

if __name__=="__main__":print(json.dumps(verify(),sort_keys=True,separators=(",",":")))
