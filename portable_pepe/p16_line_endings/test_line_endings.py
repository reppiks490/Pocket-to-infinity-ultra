import itertools,json,pathlib,subprocess,sys
p=pathlib.Path(__file__).with_name("line_endings.py")
def call(obj):
    return subprocess.run([sys.executable,"-I","-B",str(p)],input=json.dumps(obj),encoding="utf-8",capture_output=True,timeout=5)
ends={"CRLF":"\r\n","CR":"\r","LF":"\n","NEL":"\u0085","LS":"\u2028","PS":"\u2029"}
n=0
for a,b in itertools.product(ends,repeat=2):
    raw="😀e\u0301"+ends[a]+"é"+ends[b]
    expected=[{"text":"😀e\u0301","ending":a},{"text":"é","ending":b},{"text":"","ending":"NONE"}]
    r=call({"text":raw});assert r.returncode==0
    result=json.loads(r.stdout);assert result=={"rows":expected,"normalized_lf":"😀e\u0301\né\n","changed":a!="LF" or b!="LF"}
    rebuilt=call({"rows":expected});assert rebuilt.returncode==0 and json.loads(rebuilt.stdout)=={"text":raw}
    n+=2
for raw in ["","abc","\r\n","\n\n","x\v\fy","e\u0301é"]:
    r=call({"text":raw});assert r.returncode==0
    assert json.loads(call({"rows":json.loads(r.stdout)["rows"]}).stdout)=={"text":raw};n+=2
bad=[{"rows":[]},{"rows":[{"text":"a","ending":"LF"}]},{"rows":[{"text":"a\n","ending":"NONE"}]},{"rows":[{"text":"","ending":"CR"},{"text":"","ending":"LF"},{"text":"","ending":"NONE"}]},{"text":"\ud800"},{"text":"x"*65537},{"text":"\n"*4096},{"text":None}]
for x in bad:assert call(x).returncode==2
print(json.dumps({"positive":n,"refused":len(bad)}))
