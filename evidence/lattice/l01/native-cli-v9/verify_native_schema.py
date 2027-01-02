"""Independently compare a literal reviewed native schema CLI to original L01 and an oracle."""
from collections import Counter
from fractions import Fraction
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile

PINS={'business_day_plan.py': ('7ae53b0ae490f05b843deb6023115f988a7e3138eac60c57d2eaf3163eae1940', 'f8f76247186a68b2934b2b2d8ec9ed5b5898d72a', 3712), 'citation_order.py': ('fb58e0197b76a52400425103018ed6f4f5a7d9b16274d6aa1d529128461441b6', '392453cfe9390d3f13afd9762f84f3ec12d6d13c', 2190), 'column_order.py': ('2c0f0b943398fe84d2c56123bae88be3df39efab2dfdc8db8b965b2e7d0783e0', '3cffde1d9134fb95bcac841d7896211198d938e5', 1870), 'coverage_report.py': ('7bdf83d6b2791b66cba602c417b8636384bf003c0ecfb3c5dcd7edd4d794cced', '4c9455f01b6b318b437468a22b04ca4360f8dcea', 12326), 'crosswalk.py': ('c59e0b6c08d0a091e56973577ba83f6c73815799a64ab385aa1d91d557259bee', 'a056da58b33ca8ba78f856244b30877be5b51a52', 6323), 'date_claim_compare.py': ('d656f4d5c1cc3443adeced5f284f962520140868bf01f053d60f6d96fc7120f1', 'ea12a817250d32854daea41bef4878e736ac428e', 2341), 'definition_variants.py': ('d3bf30a1b7e38439be9caed4ada988e1831607ca5d34f1e2a593fefa6289d918', '15c2230836dcbcf789fb6c4261c02dee3a1c5d18', 1691), 'degree_days.py': ('705e5a97e9581c885d9ba2f44b35ed8f142151c89d1a0723adeeb2ee4d2b16cb', '4de4ad3fe40d140d2c918229b904608a7bf2b155', 1808), 'foreign_key_audit.py': ('38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17', 'fc6fa769b88e99ec56abb55683e0e599ffc0813f', 5004), 'gauge_intervals.py': ('260af19fc6e95e03296eed5a808b299b1c2261604b54449bec026386402d7ce5', 'c24f096f720b4c7a5f28c21ed4f9a69ec41030cc', 1961), 'glossary_index.py': ('b2eaae8f0a17ec5579f503c392a3ba4ba58d18ec7820ac908dd6e406b1f8b879', '5afb817dc2fd353a6d6d67a0a9fbcbba0159806d', 2195), 'grid_coverage.py': ('eaabd97615949c59808ada2d2c5e8a46a05a9d7432e96376df65b6c9d4696868', '4c1f1d1ab22752cfadf81a7676f7c11cc3334362', 5739), 'header_paths.py': ('3d8a9b182db840bece2240f8c8b07a8a83847724746d896d8d59bd4dab0d9e3f', '85c7376ab665c3f6ec0a203f5b5c8f01ab9c5183', 2213), 'histogram_svg.py': ('1d43fbe463cc641654314b577df8d54e5cded875ecd5ea3a1c1dd841019e4599', 'f10fac56f19d5a4c8e95d0b98d1f56bdb49054a4', 3175), 'integer_apportion.py': ('0ad2072b83270b16a2ae2fa481dcccf7b18cbd8dbd53cab4fa5c68da3626c9d4', '67a59425f3858b326fdfa51612dff3ab82536db5', 1261), 'interval_ledger.py': ('8df39a633a64d242854058cd0f004b2c0f708e3bd6f6c40b4a55ea3da1b98309', 'a7d0f73e66c06206987357a5f4493b047e4a4299', 6380), 'iso_week_dates.py': ('63d0a37abad85273892a3a1bbb9c24abe28a0f65561818a7711857b0eb6d0d5b', '461010cb68224a199926f706042cabd79e78f3c7', 1552), 'line_endings.py': ('47816096b328703383d405cb406b8b85daffc8f379aabe5056165d21ed3645e0', '7838ab461cdddd5d40be4d412333ff289f10bfdd', 2236), 'literal_paste_preview.py': ('fc8ee2ec525b1f6cd744a5701b8735536af39463fa60b808a1fc53345679dc22', '469e49b9825f58f1d2267c0d73be63fdd5e5f0f9', 2438), 'literal_range.py': ('a3cc4cc0adbd7862184668c05b0d63539aed2248b3a8e08a7a1166a78074b5e6', 'a4c7508caf9b877f8b9b11af035f25d40064fa4c', 2089), 'logical_pages_html.py': ('ed41464827aba45e2e26fcd6fa929f705c29ec80e7e2ca5cc3568a810d67c7e0', '5b1f8b3817fd0a5c99f7958873a687a549b70455', 2926), 'milestone_variance.py': ('3a62a3cec1f6092e6516c878a6820803adc842dde5fc1d4bfdbaae60dd34380f', 'ecba4dd54d95efbc3bc477f69c4dbab1824e2311', 1981), 'multiset_delta.py': ('b63a26f8160254dd55408d6fcf61610be94532687bedf1f7d99405d670a4c347', '8fc334e8ed0b1234b2b9be71c4f99bee16744e58', 7866), 'native_data.py': ('728b47296b7a3702f687ca73b113f0444392d98c3a37fbb458c7dd4e77d67abe', 'be5e9ecabf66bd17cb79a64ff37ee995d3bd85f6', 26439), 'plain_pages.py': ('26a6d7d8cc439fb61af884e40de259979eaaff0e88020770d06407c52ae8d94d', '10d09fdfacbf92d6fdab288bb1d2cdce73a5ad18', 1971), 'rate_integral.py': ('f254a0a57584f2bbd41163b50653b1e94e794b731e4b73b2c4d7ea5fcf823ff2', '6ec81b508fe8e36a490a24a68ef3320fe28ddb08', 1928), 'rational_determinant.py': ('900adf5f0c7c363876ecdd037cdf63e9650c18632bb5603631d25d46b4b19404', 'c0ca7f5e526b745e92f1d9b9319ebb65ed8e6e1a', 1780), 'rational_dot.py': ('b305c0806021a2cdd4475d291d9ed995fb951d62b6ec14a6ffd93dc3b689b58b', '3929ec06dc744ca9f97c7f5c1ed3127f7d61d187', 1078), 'rational_polynomial_gcd.py': ('62f9c2a9c0d42ce58b15306191a1f4280c45d60c7fad625cdbe7cfc6a13835ae', 'dd13628f0d40fe261d81ee829cfe8f04279d27a1', 1769), 'reconcile.py': ('d8cf3106af25f4ac0679811b8f1dc6e27e1823c78f5030e81cb1f6d5439886c8', '993fb32a81eb24ce5671811774df0b292cf19227', 5846), 'rename_fields.py': ('f2ec22b330df16280b7e5209d97401e46155a6e2f77eaf69425d754d52f2178a', 'f9f49e856a14b5cb88aa3614222b0cb5c1463fe8', 1631), 'revision_anchors.py': ('a684b51cafc36fe3625da2f04214640d6d8216c7ae7e18e51c6275d98324acc4', '3d7800fa5c8ba7f85fa48de081541a4f96bd681b', 2267), 'revision_audit.py': ('d5816edccc7fc71006387f957174c8565157c07d0adf86ade8ae879f996711e5', '4eac213dc3d6184688b74c96226310ffaf300994', 6903), 'scalar_runs.py': ('a65eb07d82e7e8e1968ace1788d7df4254f51417772f0d217aa403caa8ad33ff', '3895f9d1906446dbb3ace14d9164ed69d9b3aec2', 2391), 'schema_drift.py': ('ca63076b3b09a6a0e0fe85d10c600b98fdab8ab2a2e96d3d9003de3be02bd4a9', '637cd53be2955e5653a6d3f0901ca27e882a9da5', 6188), 'shared_workdays.py': ('f9f470fb119b205738c8d88010888cc6e2c121597f614eba892b41fffb7f2966', '16033915a5022af585249a6109f51f9a10878280', 2915), 'shot_cues.py': ('72fce49ba328bf9b477de98b39ef724485dfc80dcf1863a16ee7e7e37af10510', '596d62bebae2dc21102c4cf7dc7da15abb31330b', 2401), 'silent_edit_cues.py': ('8e0c1221522b62e8d092d556620c3e040088f593d910910ceca8855548890ea6', '874f9e26ad85c65eb90d52224d0de8aa6a97564f', 2234), 'sparse_records.py': ('d2b6e130313ec05847423904a4595159134ccc8fe39a913afd55aeb73763a11d', 'e0eb9b7023a578ebde2cf0be43fa34db8a1c3137', 2558), 'typed_transpose.py': ('99ed9ab7bee9beec425af2255446cfb109b2d8c7527b6bd2c9ae6ba4d450708b', '4481aab2e7dc2ad49761ca669639bcfdfb1249ca', 1438), 'unicode_offsets.py': ('65434675839fe72f3440e6151465a44bc48ece3ef735444ba5d6f871169d969c', '77180c0dda6d83a2442b8cbc3821a96ae22026b4', 1606)}
MAX=1_048_576
UNAVAILABLE='uncomparable_empty_snapshot'
sha=lambda raw:hashlib.sha256(raw).hexdigest()
def git(raw):return hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()
def canonical(obj):return json.dumps(obj,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':')).encode()

def validated_file(path,pin):
    if path.is_symlink() or not path.is_file() or path.stat().st_size!=pin[2]:
        raise ValueError('Input source refused.')
    with path.open('rb') as f:raw=f.read(pin[2]+1)
    if (sha(raw),git(raw),len(raw))!=pin:raise ValueError('Pinned source mismatch.')
    return raw

def prepare(native,original,dest):
    if native.is_symlink() or not native.is_dir():raise ValueError('Invalid native source root.')
    sources={name:validated_file(native/name,pin) for name,pin in PINS.items()}
    original_bytes=validated_file(original,PINS['schema_drift.py'])
    if sources['schema_drift.py']!=original_bytes:raise ValueError('Original source bytes mismatch.')
    for name,data in sources.items():
        with (dest/name).open('xb') as f:f.write(data)
    # Fixed exact source under separately verified original path, not the native import.
    original_file=dest.parent/'original_schema.py'
    with original_file.open('xb') as f:f.write(original_bytes)
    spec=importlib.util.spec_from_file_location('reviewed_original_schema',original_file)
    module=importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode=True
    spec.loader.exec_module(module)
    return module

def observed_type(v):
    return {bool:'boolean',int:'integer',float:'real',str:'string'}[type(v)]

def snapshot(rows,key):
    values=[r[key] for r in rows if key in r]
    counts=Counter(observed_type(v) for v in values if v is not None)
    return {'present':len(values),'absent':len(rows)-len(values),'null':sum(v is None for v in values),
            'types':dict(counts),'required_observed':all(key in r for r in rows) if rows else None}

def rate_change(l,r,n,m):
    if not n or not m:return UNAVAILABLE
    a,b=Fraction(l,n),Fraction(r,m)
    return 'increased' if b>a else 'decreased' if b<a else 'unchanged'

def oracle(before,after):
    keys=sorted({k for r in before+after for k in r})
    n,m=len(before),len(after)
    both=bool(n and m)
    fields=[]
    for key in keys:
        l,r=snapshot(before,key),snapshot(after,key)
        labels={ (False,True):'introduced',(True,False):'removed',(True,True):'observed_on_both_sides'}
        fields.append({'field':key,'before':l,'after':r,
                       'presence_change':labels[(bool(l['present']),bool(r['present']))] if both else UNAVAILABLE,
                       'types_added':sorted(set(r['types']).difference(l['types'])) if both else [],
                       'types_removed':sorted(set(l['types']).difference(r['types'])) if both else [],
                       'absent_rate_change':rate_change(l['absent'],r['absent'],n,m),
                       'null_rate_change':rate_change(l['null'],r['null'],n,m)})
    return {'schema':'pocket.lattice.l01.observed_schema_drift.v1','observation_only':True,
            'rows_before':n,'rows_after':m,'comparison_available':both,'fields':fields}

def raw(before,after):
    return json.dumps({'before':before,'after':after},ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()

def positive_cases():
    fixed=[
      ('both-empty',[],[]),('empty-before',[],[{'x':None}]),('empty-after',[{'x':True}],[]),
      ('empty-records',[{}],[{},{}]),('unequal-denominators',[{'x':None},{}],[{'x':None},{},{}]),
      ('typed-zero',[{'x':False},{'x':0},{'x':0.0},{'x':''},{'x':None},{}],[{'x':True},{'x':1},{'x':1.0}]),
      ('type-turnover',[{'x':True},{'y':'gone'}],[{'x':1},{'z':None}]),
      ('rate-equivalent',[{'x':None},{}],[{'x':None},{},{'x':None},{}]),
      ('unicode-fields',[{'é':None,'e\u0301':'値','😀':False,'':1,'literal./[]':0.0}],[{'é':False,'😀':1,'':None,'literal./[]':''}]),
      ('unicode-value',[{'x':'雪𐐀∑'}],[{'x':'other'}]),
      ('integer-bound',[{'x':2**53-1},{'x':-(2**53-1)}],[{'x':1.0e308},{'x':-1.0e308}]),
      ('utf8-bound',[{'雪'*42+'ab':'é'*2048}],[{'雪'*42+'ab':None}]),
      ('records-bound',[{'x':i} for i in range(1000)],[{} for _ in range(1000)]),
      ('fields-bound',[{f'f{i}':i for i in range(128)}],[{}]),
      ('typed-reordering',[{'x':None},{'x':True},{'x':1},{'x':1.0},{}],[{'x':1.0},{},{'x':True},{'x':1},{'x':None}]),
    ]
    for name,b,a in fixed:yield name,'fixed',raw(b,a)
    base=raw([{'x':None}],[{}])
    yield 'exact-byte-bound','fixed',base+b' '*(MAX-len(base))
    # Deterministic schema-specific grid: row counts, field subsets, typed and missing values.
    rng=random.Random(15019801)
    fields=('id','measure','flag','é','e\u0301','😀','','path./[]','nulled','zero')
    values=(None,False,True,0,1,-7,0.0,1.0,-0.0,1.25,'','日本語','sentinel-value')
    def side(n):
        return [{k:rng.choice(values) for k in fields if rng.randrange(5)<3} for _ in range(n)]
    for i in range(128):
        b=side(rng.randrange(0,10));a=side(rng.randrange(0,12))
        yield f'generated-{i:03d}','generated',raw(b,a)

def negative_cases():
    simple=raw([],[])
    cases=[
       ('duplicate-row',b'{"before":[{"x":1,"x":2}],"after":[]}'),
       ('duplicate-envelope',b'{"before":[],"before":[],"after":[]}'),
       ('duplicate-escaped-key',b'{"before":[{"x":1,"\\u0078":2}],"after":[]}'),
       ('nan',b'{"before":[{"x":NaN}],"after":[]}'),
       ('infinity',b'{"before":[{"x":Infinity}],"after":[]}'),
       ('negative-infinity',b'{"before":[{"x":-Infinity}],"after":[]}'),
       ('overflow-real',b'{"before":[{"x":1e999}],"after":[]}'),
       ('integer-positive-overflow',raw([{'x':2**53}],[])),
       ('integer-negative-overflow',raw([{'x':-(2**53)}],[])),
       ('invalid-utf8',b'{"before":[{"x":"\xff"}],"after":[]}'),
       ('surrogate-key',b'{"before":[{"\\ud800":1}],"after":[]}'),
       ('surrogate-value',b'{"before":[{"x":"\\udfff"}],"after":[]}'),
       ('nested-object',raw([{'x':{'nested':1}}],[])),
       ('nested-array',raw([{'x':[1]}],[])),
       ('wrong-row-type',raw([1],[])),
       ('wrong-snapshot-type',raw({},[])),
       ('extra-envelope',b'{"before":[],"after":[],"extra":true}'),
       ('missing-envelope',b'{"before":[]}'),
       ('invalid-json',b'{"before":[],}'),
       ('oversize',simple+b' '*(MAX+1-len(simple))),
       ('rows-overflow',raw([{} for _ in range(1001)],[])),
       ('fields-overflow',raw([{f'k{i}':i for i in range(129)}],[])),
       ('union-fields-overflow',raw([{f'k{i}':i for i in range(65)}],[{f'k{i}':i for i in range(65,130)}])),
       ('key-utf8-overflow',raw([{'雪'*43:1}],[])),
       ('text-utf8-overflow',raw([{'x':'é'*2049}],[])),
       ('deep-nesting',b'{"before":'+b'['*1200+b'0'+b']'*1200+b',"after":[]}'),
    ]
    yield from cases

def invoke(dest,data):
    # Only this fixed documented native call, never list/serve/MCP/other methods.
    p=subprocess.run([sys.executable,'-I','-B','native_data.py','call','data.observed_schema_drift'],
       cwd=dest,input=data,capture_output=True,env={'PATH':os.defpath,'LC_ALL':'C.UTF-8','TZ':'UTC'},timeout=15)
    return p.returncode,p.stdout,p.stderr

def run(native,original):
    cases=[]
    with tempfile.TemporaryDirectory(prefix='l01-c-') as t:
        root=Path(t); dest=root/'native';dest.mkdir()
        original_mod=prepare(native,original,dest)
        for name,group,data in positive_cases():
            independent=json.loads(data)
            b,a=original_mod.decode(data)
            decode_match=canonical({'before':b,'after':a})==canonical(independent)
            gold=oracle(independent['before'],independent['after'])
            orig=original_mod.compare(b,a)
            rc,out,err=invoke(dest,data)
            try:observed=json.loads(out)
            except (ValueError,UnicodeError):observed=None
            # Canonical JSON bytes avoid Python equality coercing bool and integer.
            native_match=observed is not None and canonical(observed)==canonical(gold)
            original_match=canonical(orig)==canonical(gold)
            cases.append({'id':name,'group':group,'input_sha256':sha(data),'input_bytes':len(data),
                'original_semantic_sha256':sha(canonical(orig)),'oracle_semantic_sha256':sha(canonical(gold)),
                'native_semantic_sha256':sha(canonical(observed)) if observed is not None else None,
                'native_stdout_sha256':sha(out),'native_exit_code':rc,
                'stderr_sha256':sha(err),'native_matches_oracle':native_match,'original_matches_oracle':original_match,
                'original_decode_matches_independent':decode_match,
                'passed':rc==0 and not err and native_match and original_match and decode_match})
        for name,data in negative_cases():
            rejected=False
            try:
                b,a=original_mod.decode(data);original_mod.compare(b,a)
            except original_mod.InputError:rejected=True
            rc,out,err=invoke(dest,data)
            cases.append({'id':name,'group':'negative','input_sha256':sha(data),'input_bytes':len(data),
                  'original_refused':rejected,'native_exit_code':rc,'native_stdout_bytes':len(out),
                  'native_stderr_sha256':sha(err),'generic_native_refusal':err==b'Local data operation refused\n',
                  'passed':rejected and rc!=0 and not out and err==b'Local data operation refused\n'})
    counts={g:sum(c['group']==g for c in cases) for g in ('fixed','generated','negative')}
    counts['native_cli_invocations']=len(cases)
    counts['passed']=sum(c['passed'] for c in cases)
    counts['failed']=sum(not c['passed'] for c in cases)
    return {'schema':'lattice-l01-l-native-observed-schema-witness-v9','claim_comment':8251636352,
         'native_commit':'64cee0bbf864a68bc83098841e2e5c7b6b606d55','original_l01_commit':'ac1e6ed46b446bd348b9f5e2b487b874c7767b9c',
         'seeds':{'generator':15019801},'counts':counts,
         'source_pins':{n:{'sha256':p[0],'git_blob_sha1':p[1],'bytes':p[2]} for n,p in PINS.items()},'cases':cases}

def main():
    if len(sys.argv)!=3:raise SystemExit('usage: verify_native_schema.py EXACT_NATIVE_SOURCE_DIR EXACT_ORIGINAL_L01_SCHEMA_PY')
    result=run(Path(sys.argv[1]),Path(sys.argv[2]))
    print(json.dumps(result,sort_keys=True,indent=2))
    return 0 if result['counts']['failed']==0 else 2

if __name__=='__main__':raise SystemExit(main())
