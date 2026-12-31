import itertools, json, math
from sparse_records import encode,decode

def typed(o):
    return json.dumps(o, ensure_ascii=True, sort_keys=True, allow_nan=False)

def run():
    positives=refusals=0
    columns=["名","e\u0301","é","empty"]
    sentinel=object()
    variants=[sentinel,None,False,0,0.0,-0.0,"","0","🧪"]
    for values in itertools.product(variants,repeat=4):
        record={c:v for c,v in zip(columns,values) if v is not sentinel}
        expected={"columns":columns,"records":[{"present":"".join(str(int(v is not sentinel)) for v in values),"values":[v for v in values if v is not sentinel]}]}
        raw={"columns":columns,"rows":[record]}
        packed=encode(raw)
        assert typed(packed)==typed(expected)
        assert typed(decode(json.loads(typed(packed))))==typed(raw)
        positives+=1
    for raw in ({"columns":["a"],"rows":[]},{"columns":["a"],"rows":[{}]*256},{"columns":[str(i) for i in range(64)],"rows":[{}]*128}):
        assert typed(decode(encode(raw)))==typed(raw)
        positives+=1
    bad=[
        (encode,{"columns":["a","a"],"rows":[]}),
        (encode,{"columns":["a"],"rows":[{"b":None}]}),
        (encode,{"columns":["a"],"rows":[{"a":math.nan}]}),
        (encode,{"columns":["a"],"rows":[{"a":2**53}]}),
        (encode,{"columns":["a"],"rows":[{"a":[]}]}),
        (encode,{"columns":["a"],"rows":[{"a":"\ud800"}]}),
        (encode,{"columns":["a"],"rows":[{}]*257}),
        (encode,{"columns":[str(i) for i in range(64)],"rows":[{}]*129}),
        (decode,{"columns":["a"],"records":[{"present":"2","values":[]}]}),
        (decode,{"columns":["a"],"records":[{"present":"1","values":[]}]}),
        (decode,{"columns":["a"],"records":[{"present":"0","values":[None]}]}),
        (decode,{"columns":["a"],"records":[{"present":"01","values":[0]}]}),
        (decode,{"columns":["a"],"records":[{"present":"1","values":[{}]}]}),
        (decode,{"columns":["a"],"records":[{"present":"1","values":[0],"extra":0}]}),
    ]
    for fn,arg in bad:
        try: fn(arg)
        except ValueError: refusals+=1
        else: raise AssertionError("Expected refusal")
    print(json.dumps({"positive_record_roundtrips":positives,"expected_refusals":refusals,"scope":"Reviewed local scalar data; no installed host or web binding."},sort_keys=True))
if __name__=="__main__":run()
