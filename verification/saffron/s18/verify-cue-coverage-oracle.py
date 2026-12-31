"""Fixed independent discrete-frame oracle for exact S15 source."""
import hashlib,json,subprocess
from pathlib import Path
here=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha((here/"cue_coverage.py").read_bytes())=="bf8246809a7472cee0107f363e1eeab12fe3d269731e054d089000f0454825a2"
from cue_coverage import evaluate
cases=json.loads(subprocess.check_output(["node",str(here/"oracle.mjs")]))
checked=[];mutant_failures=0
for case in cases:
    raw=json.dumps(case["input"],sort_keys=True,separators=(",",":")).encode()
    actual=evaluate(raw)
    expected=case["expected"];assert actual["input_sha256"]==sha(raw)
    assert {k:actual[k] for k in expected}==expected
    assert type(actual["covered_frames"]) is int
    mutant=sum(x["end_frame"]-x["start_frame"] for x in case["input"]["cues"])
    mutant_failures+=mutant!=expected["covered_frames"]
    checked.append({"case":case["id"],"input_sha256":sha(raw),"expected_sha256":sha(json.dumps(expected,sort_keys=True,separators=(",",":")).encode())})
assert len(cases)==241 and mutant_failures>0
print(json.dumps({"grade":"actual isolated Python cue function plus independent Node discrete-frame arithmetic; not native host",
 "source_sha256":sha((here/"cue_coverage.py").read_bytes()),"cases":len(cases),"passed":len(checked),"wrong_naive_sum_cases":mutant_failures,
 "vector_index_sha256":sha(json.dumps(checked,sort_keys=True,separators=(",",":")).encode()),"first_case":checked[0],"last_case":checked[-1]},indent=2,sort_keys=True))
