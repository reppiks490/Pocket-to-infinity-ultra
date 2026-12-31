"""Fixed reviewed S04→S05 exact weighted rate composition."""
import hashlib,json,subprocess,sys
from pathlib import Path
from fractions import Fraction
here=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
pins={"rate_duration.py":"eef3555cf7ad64fd7d5f4162f465be483c88e2d748926ea0cd6c7741cdd7e610","example.json":"c296c0d529c796dde4c64664d0b15dd1c7f96f812a74da9511d59fe5993880c1","influence.py":"b7f9c193a74eb99290777cb8b8fe5030c0b9d8e784fb8869b4e7ba6352adeea4"}
for f,h in pins.items():assert sha((here/f).read_bytes())==h
def call(script,raw):return subprocess.run([sys.executable,str(here/script)],input=raw,capture_output=True)
def encoded(obj):return json.dumps(obj,separators=(",",":"),sort_keys=True).encode()
a=call("rate_duration.py",(here/"example.json").read_bytes());assert a.returncode==0
x=json.loads(a.stdout)
obs={"observations":[{"id":str(i),"value":r["rate_per_second"],"weight":r["seconds"]} for i,r in enumerate(x["segments"])]}
b=call("influence.py",encoded(obs));assert b.returncode==0
y=json.loads(b.stdout)
assert x["mean_rate_per_second"]==y["weighted_mean"]==str(Fraction(305,31))
assert [r["leave_one_out_mean"] for r in y["observations"]]==["5","10"]
assert y["effective_sample_size"]=="961/901"
assert y["most_influential_ids"]==["0"]
frac=call("rate_duration.py",encoded({"segments":[{"rate":"1","rate_unit":"km/h","duration":"1","duration_unit":"s"}]}))
assert frac.returncode==0
v=json.loads(frac.stdout)["segments"][0]["rate_per_second"];assert v=="5/18"
bad=call("influence.py",encoded({"observations":[{"id":"fraction","value":v,"weight":"1"}]}))
assert bad.returncode==2 and "decimal string" in json.loads(bad.stdout)["error"]
print(json.dumps({"grade":"actual isolated reviewed direct CLI composition","source_hashes":pins,
 "rate_output_sha256":sha(a.stdout),"influence_input_sha256":sha(encoded(obs)),"influence_output_sha256":sha(b.stdout),
 "weighted_rate_per_second":y["weighted_mean"],"effective_sample_size":y["effective_sample_size"],
 "leave_one_out_means":[r["leave_one_out_mean"] for r in y["observations"]],"fractional_interface_boundary":v,
 "nonterminating_fraction_refused_not_rounded":True},indent=2,sort_keys=True))
