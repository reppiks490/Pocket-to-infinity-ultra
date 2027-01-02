"""Cross-language schema receipt canonicalization, synthetic values only."""
import hashlib,json,shutil,subprocess,unittest
import route_wire_contract as wire

# JS object serialization enumerates integer-like keys before other keys,
# even after insertion in sorted order. Its default sort is UTF-16, not the
# Unicode codepoint order used by Python. Emit sorted JSON members directly.
JS=r"""
const fs=require('node:fs'), crypto=require('node:crypto');
const input=JSON.parse(fs.readFileSync(0,'utf8'));
const hash=s=>crypto.createHash('sha256').update(s,'utf8').digest('hex');
const cmp=(a,b)=>Buffer.compare(Buffer.from(a,'utf8'),Buffer.from(b,'utf8'));
function canonical(v){
  if(v===null||typeof v!=='object') return JSON.stringify(v);
  return '{'+Object.keys(v).sort(cmp).map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}';
}
function naive(v){
  if(v===null||typeof v!=='object') return v;
  return Object.fromEntries(Object.keys(v).sort().map(k=>[k,naive(v[k])]));
}
process.stdout.write(JSON.stringify({exact:hash(canonical(input)),naive:hash(JSON.stringify(naive(input)))}));
"""
RULE={"kind":"string","required":False,"nullable":True}
class SchemaCanonical(unittest.TestCase):
    def probe(self,keys):
        schema={k:dict(RULE) for k in keys}
        py=wire.check_wire("{}",schema)
        self.assertEqual(py["status"],"SHAPE_CHECKED")
        result=json.loads(subprocess.check_output([shutil.which("node"),"-e",JS],input=json.dumps(schema,ensure_ascii=False).encode(),timeout=5,env={"PATH":"/usr/bin:/bin"}))
        self.assertEqual(result["exact"],py["schema_sha256"])
        self.assertFalse(py["execution_authorized"])
        return result
    def test_numeric_keys_have_distinct_lexicographic_and_js_object_order(self):
        r=self.probe(["2","10","1","a"])
        self.assertNotEqual(r["naive"],r["exact"])
    def test_supplementary_vs_bmp_keys_change_utf16_sort_order(self):
        r=self.probe(["😀","\ue000","é",'quote"slash\\'])
        self.assertNotEqual(r["naive"],r["exact"])
    def test_ordinary_schema_and_reversed_insertion(self):
        a=self.probe(["count","label","weight"])
        b=self.probe(["weight","label","count"])
        self.assertEqual(a,b)
        self.assertEqual(a["naive"],a["exact"])
