import json,pathlib,subprocess,sys
p=pathlib.Path(__file__).with_name("unicode_offsets.py")
def call(a):return subprocess.run([sys.executable,"-I","-B",str(p)],input=json.dumps(a),encoding="utf-8",capture_output=True,timeout=5)
n=0
for text in ["","ascii","é","e\u0301","😀","漢字","👩\u200d💻","aé😀e\u0301\r\n","\x00\u2028\U0010ffff"]:
    ref=[{"codepoint":i,"utf8_byte":len(text[:i].encode("utf-8")),"utf16_unit":len(text[:i].encode("utf-16-le"))//2} for i in range(len(text)+1)]
    for unit in ["codepoint","utf8_byte","utf16_unit"]:
        r=call({"text":text,"unit":unit,"offsets":[p[unit] for p in ref]})
        assert r.returncode==0 and json.loads(r.stdout)["boundaries"]==ref;n+=1
bad=[{"text":"😀","unit":"utf8_byte","offsets":[1]},{"text":"😀","unit":"utf16_unit","offsets":[1]},{"text":"é","unit":"codepoint","offsets":[2]},{"text":"x","unit":"codepoint","offsets":[True]},{"text":"\ud800","unit":"codepoint","offsets":[]},{"text":"x","unit":"grapheme","offsets":[0]},{"text":"x","unit":"utf8_byte","offsets":[-1]}]
for a in bad:assert call(a).returncode==2
print(json.dumps({"positive":n,"refusals":len(bad)}))
