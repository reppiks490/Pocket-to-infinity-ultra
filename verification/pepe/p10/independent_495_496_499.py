"""Independent literal-only checks; no external workbook, service, or file input."""
import base64, hashlib, io, itertools, zipfile
from decimal import Decimal, ROUND_HALF_UP
from xml.dom.minidom import parseString
from literal_typed_xlsx import build
from paired_comparison_svg import render
from literal_indent_preview import preview

def fail(call,arg):
    try: call(arg)
    except ValueError: return
    raise AssertionError("accepted invalid input")

def workbook():
    pool=[("null",None),("boolean",True),("boolean",False),("integer",-999999999999999),("integer",0),("decimal","-0.00000"),("decimal","9999999999999999999999999999999.00001"),("text",""),("text","=SUM(A1:A2)"),("text","<>&\r\n\t🐸"),("text","\u00a0 x"),("text","\n\r")]
    rows=[[dict(type=k,value=v) for k,v in (pool[(i+j*3)%len(pool)] for j in range(32))] for i in range(16)]
    r=build({"rows":rows})
    raw=base64.b64decode(r["xlsx_base64"],validate=True)
    assert hashlib.sha256(raw).hexdigest()==r["sha256"]
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        assert z.testzip() is None
        docs=[parseString(z.read("xl/worksheets/sheet%d.xml"%i)) for i in (1,2)]
        maps=[{c.getAttribute("r"):c for c in d.getElementsByTagName("c")} for d in docs]
        def val(c,tag):
            nodes=c.getElementsByTagName(tag)
            assert len(nodes)==1
            return "".join(node.data for node in nodes[0].childNodes if node.nodeType==node.TEXT_NODE)
        letters=["".join(x) for x in itertools.product("ABCDEFGHIJKLMNOPQRSTUVWXYZ",repeat=1)]+["A"+x for x in "ABCDEF"]
        for i,row in enumerate(rows,1):
            for j,x in enumerate(row):
                ref=letters[j]+str(i); k=x["type"];v=x["value"]
                assert val(maps[1][ref],"t")==k
                if k=="null": assert ref not in maps[0];continue
                c=maps[0][ref]
                if k=="boolean": assert c.getAttribute("t")=="b" and val(c,"v")==str(int(v))
                elif k=="integer": assert c.getAttribute("t")=="n" and int(val(c,"v"))==v
                else: assert c.getAttribute("t")=="inlineStr" and val(c,"t")==v
        assert not any(d.getElementsByTagName("f") for d in docs)
    for v in ("_x0041_","\ufffe","\x0b"):
        fail(build,{"rows":[[{"type":"text","value":v}]]})
    return 512,3

def chart():
    count=0
    for n in range(1,21):
        rows=[dict(label="Row "+str(i),before=(i*19-n*23)%71-35,after=(n*11-i*7)%61-30) for i in range(n)]
        r=render({"title":"Paired & exact","before_label":"Old","after_label":"New","rows":rows})
        lo=min(v for row in rows for v in (row["before"],row["after"]));hi=max(v for row in rows for v in (row["before"],row["after"]))
        if lo==hi:lo-=1;hi+=1
        assert r["axis"]==[lo,hi]
        doc=parseString(r["svg"]); groups=[g for g in doc.getElementsByTagName("g") if g.hasAttribute("data-row")]
        assert len(groups)==n
        for i,(group,row) in enumerate(zip(groups,rows)):
            expected=lambda v:220+int((Decimal(400)*(v-lo)/Decimal(hi-lo)).quantize(Decimal(1),rounding=ROUND_HALF_UP))
            assert int(group.getElementsByTagName("circle")[0].getAttribute("cx"))==expected(row["before"])
            assert int(group.getElementsByTagName("rect")[0].getAttribute("x"))+5==expected(row["after"])
            assert r["rows"][i]["difference"]==row["after"]-row["before"]
            count+=3
    for row in (dict(label="A",before=0.0,after=1),dict(label="A",before=-1000001,after=1)):
        fail(render,{"title":"Test","before_label":"Old","after_label":"New","rows":[row]})
    return count,2

def indent():
    count=0
    for w in range(1,17):
        for p in ("","\t"," \t","\t ","\t\t","  \t  ","\t \t"):
            for sep in ("\r\n","\r","\n","\u0085","\u2028","\u2029"):
                s=p+"🐸\ttext"+sep+p+"\u00a0"+"\tend"
                positions=[0]
                for c in p:
                    positions.append(positions[-1]+(w-positions[-1]%w if c=="\t" else 1))
                replacement=" "*positions[-1]
                result=preview({"text":s,"tab_width":w})
                assert result["preview"]==replacement+"🐸\ttext"+sep+replacement+"\u00a0\tend"
                rebuilt=result["preview"]
                for e in reversed(result["edits"]):
                    assert rebuilt[e["new_start"]:e["new_end"]]==e["replacement_prefix"]
                    assert s[e["original_start"]:e["original_end"]]==e["original_prefix"]
                    rebuilt=rebuilt[:e["new_start"]]+e["original_prefix"]+rebuilt[e["new_end"]:]
                assert rebuilt==s
                count+=1
    fail(preview,{"text":"\t","tab_width":False})
    return count,1

if __name__=="__main__":
    for name,fn in [("xlsx",workbook),("chart",chart),("indent",indent)]:
        print(name,*fn())
