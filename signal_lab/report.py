"""Create and independently read back a local Pocket Signal HTML report."""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[1]
PINS={'portable_html/html_ops.py': 'ea1789ebf3988381be6b4e727becfbfa873dedcbae46998570363dbcb2480e06', 'portable_html/manifest.json': 'bafa367443174516c10dcdbfeef1a575c7070896ca80626550c3b3a27df90860', 'portable_html/native_html.py': 'd94d9ac6f593704ca7c0a3e5f4fc38814708b3fcdc7c0cfeba82473ccc0412f5', 'portable_html/source_pins.json': '543e7befb236bf07b923b644951cfe251a80faabf0daa03c4656c802dd198de1', 'portable_unified/manifest.json': '36a587ea9703c01687840df6740dd3e5aa9cce407331fb79c3b6d4c6d9e6b2c8', 'portable_unified/source_pins.json': '5fefa6671b84f404b6a909d4f637a7a5ec7a95f4871fc86b2ab47382660b91a2', 'portable_unified/unified.py': '5d34b83dd03ec012bea41d32e344f03b09adec652d394fe850dc7e9585919127', 'signal_lab/core.mjs': '6afc98e0941cf25d1388d1a48610d7c516c2f97f7d6618b582b0ffd3efc5c90c', 'signal_lab/document.mjs': '62d36b679605cd645a600dc70d3a85b653c24b2d2ce8f52d5e9aff74f5f992ed', 'signal_lab/manifest.json': '262e7985f34e351071077dc512a7585fb6efbbbcf3eeb1fee528ff65597a8b26', 'signal_lab/portable.mjs': 'ed6da88a4ae54bd7a124a3610b510c73773f81eea6d0a7573264a1d3fabb4e71', 'signal_lab/sensor.mjs': '24cd44957b1261734a44190e4416553b8aa187e10b3bd9629da409042cb44103', 'signal_lab/spectral.mjs': '38f9934c2293003c946c913b033423fdcb95f8f8d8dea11ee3f9ec00884ce809', 'signal_lab/strict.mjs': '726d5a4857ecec9f41f5380e85141e9029cd28e1a490af2dd33447178d8cdf9c', 'signal_lab/temporal.mjs': 'a5e0d12df3d347d2751f99542b25a2fbd444c395fa6f9ceaf9db4bd542ef8abb'}


def check(condition):
    if not condition:
        raise ValueError('Document verification failed')


def verify_pins(root=ROOT):
    for name,expected in PINS.items():
        path=root/name
        check(path.resolve()==path and sha256(path.read_bytes()).hexdigest()==expected)


def run(argv,data):
    node=shutil.which('node')
    check(node is not None)
    path=os.pathsep.join((str(Path(node).parent),str(Path(sys.executable).parent),os.defpath))
    with TemporaryDirectory(prefix='signal-report-') as tmp:
        env={'PATH':path,'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','HOME':tmp,'TMPDIR':tmp}
        reply=subprocess.run(argv,input=data,cwd=tmp,env=env,check=True,timeout=45,
            stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
    check(len(reply.stdout)<400_000)
    return json.loads(reply.stdout)


def call(name,args):
    check(name in ('lab.document','html.document_metadata','html.extract_tables'))
    argv=[sys.executable,'-I','-B',ROOT/'portable_unified/unified.py','call',name]
    return run(argv,json.dumps(args,allow_nan=False,separators=(',',':')).encode('utf8'))


def artifact(raw):
    check(0<len(raw)<=500_000)
    verify_pins()
    argv=[sys.executable,'-I','-B',ROOT/'portable_unified/unified.py','call','lab.document']
    return run(argv,raw)


def verify_artifact(value, expected=None):
    check(type(value) is dict and set(value)=={
        'html','sha256','bytes','section_count','table_body_row_count','scope'})
    page=value['html'].encode('utf8')
    check(len(page)==value['bytes'] and sha256(page).hexdigest()==value['sha256'])
    check(value['bytes']<=400_000 and '<script' not in value['html'].lower())
    doc={'html':value['html']}
    metadata=call('html.document_metadata',doc)
    parsed=call('html.extract_tables',doc)
    check(metadata['source_sha256']==parsed['source_sha256']==value['sha256'])
    check(metadata['title_values']==['Pocket to Infinity · Signal report'])
    check(metadata['h1_count']==1 and len(parsed['tables'])>=1)
    check(sum(len(t['rows']) for t in parsed['tables'])==value['table_body_row_count'])
    check(value['section_count']>=4)
    if expected is not None:
        sections=expected['sections']
        check(metadata['heading_levels']==[1]+[2]*len(sections))
        check(value['section_count']==len(sections))
        tables=[section['table'] for section in sections if 'table' in section]
        check(len(tables)==len(parsed['tables']))
        for want,got in zip(tables,parsed['tables']):
            check(want['caption']==got['caption'])
            check(want['headers']==got['header'])
            check(want['rows']==got['rows'])
    return page


def render(raw):
    value=artifact(raw)
    expected=run([shutil.which('node'),ROOT/'signal_lab/portable.mjs','call','lab.document'],raw)
    return verify_artifact(value,expected)


if __name__=='__main__':
    try:
        check(len(sys.argv)==1)
        sys.stdout.buffer.write(render(sys.stdin.buffer.read(500_001)))
    except (ValueError,OSError,TypeError,KeyError,subprocess.SubprocessError):
        raise SystemExit('No document emitted. Check the request, local runtimes and pinned Pocket revision.') from None
