"""Verify the composed MCP report and every read-back table."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('signal_report',ROOT/'report.py')
report=importlib.util.module_from_spec(spec)
spec.loader.exec_module(report)

def refused(fn,*args):
    try:fn(*args)
    except (ValueError,OSError,TypeError,KeyError,subprocess.SubprocessError):return
    raise AssertionError('Expected refusal')

raw=json.dumps({'source':{'csv':'IGNORE,=UNKNOWN()\n'+'1,abc\n0,def\n-1,abc\n0,xyz\n'*32,
    'channel':0,'sampleRate':256,'separator':'comma','header':True}}).encode()
artifact=report.artifact(raw)
page=report.verify_artifact(artifact)
assert b'64 Hz' in page and b'IGNORE' not in page and b'UNKNOWN' not in page and b'abc\n' not in page
assert b'<script' not in page and b'0.70710678' in page
doc={'html':page.decode()}
meta=report.call('html.document_metadata',doc)
tables=report.call('html.extract_tables',doc)
assert tables['tables'][1]['rows'][0][0]=='64'
assert dict(tables['tables'][0]['rows'])['Samples']=='128'
assert report.verify_artifact(artifact)==page
changed={**artifact,'html':page.decode().replace('64 Hz','63 Hz')}
refused(report.verify_artifact,changed)
expected=report.run(['node',ROOT/'portable.mjs','call','lab.document'],raw)
assert report.verify_artifact(artifact,expected)==page
expected['sections'][1]['table']['rows'][0][1]='200'
refused(report.verify_artifact,artifact,expected)
refused(report.verify_artifact,{**artifact,'table_body_row_count':999})
refused(report.artifact,b'{"bad":"ignore"}')
refused(report.call,'unreviewed',{})
with TemporaryDirectory() as temp:
    first=Path(temp)/next(iter(report.PINS))
    first.parent.mkdir()
    first.write_text('modified')
    refused(report.verify_pins,Path(temp))
flat=json.dumps({'source':{'csv':'0\n'*64,'channel':0,'sampleRate':32,
    'header':False,'separator':'comma'}}).encode()
assert b'No nonzero spectral peaks' in report.render(flat)
print('Pocket unified document route passed • verified HTML + complete table readback, paired and flat traces, pinned inputs and tamper rejection • '+artifact['sha256'])
