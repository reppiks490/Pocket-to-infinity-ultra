"""Offline cross-engine requests. Open resulting XLSX, GeoJSON, SVG, ZIP and JSON contents."""
import argparse
import base64
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import statistics
import xml.etree.ElementTree as ET
from zipfile import ZipFile
from playwright.sync_api import sync_playwright

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def unpack(data):
    with ZipFile(io.BytesIO(data)) as z:
        assert not z.testzip()
        files={n:z.read(n) for n in z.namelist()}
        assert len(files)==len(z.namelist())
        entries=files.pop('SHA256SUMS.txt').decode().splitlines()
        assert len(entries)==len(files)
        assert {n:h for h,n in (k.split('  ',1)for k in entries)}=={k:digest(b) for k,b in files.items()}
        return files

def table(data):
    with ZipFile(io.BytesIO(data)) as wb:
        assert not wb.testzip()
        sheet=ET.fromstring(wb.read('xl/worksheets/sheet1.xml'))
    assert not list(sheet.iterfind('.//{*}f'))
    return [[''.join(c.itertext())for c in row]for row in sheet.iterfind('.//{*}sheetData/{*}row')]

def verify(id,data,review):
    files=unpack(data)
    info=json.loads(files.pop('delivery.json'))
    assert info['review']==review and not info['externalCalls']
    assert {r['name']:r['sha256']for r in info['outputs']}=={n:digest(v)for n,v in files.items()}
    assert all(r['externalCalls']==0 for r in info['steps'])
    for k,v in files.items():
        if k.endswith('.svg'):
            assert ET.fromstring(v).tag=='{http://www.w3.org/2000/svg}svg' and b'<script' not in v
    rows=table(files['workbook.xlsx'])
    if id=='night':
        visible=json.loads(files['objects.json'])
        assert len(rows)==1+len(visible['objects']) and len(rows)>5
        assert 'OpenNGC' in ' '.join(info['sources'])
        for actual,row in zip(rows[1:],visible['objects']):
            assert actual[0]==row['name'] and abs(float(actual[5])-row['altitudeDeg'])<.001
        assert b'M42' in files['frame.svg'] and b'M42' in files['sky.svg']
    elif id=='days':
        source=list(csv.reader(io.StringIO(files['calendar.csv'].decode('utf-8-sig'))))
        assert source==rows and len(rows)==31
        summary=json.loads(files['daylight.json'])
        times=[float(r[rows[0].index('daylightMinutes')])for r in rows[1:]]
        assert len(times)==summary['count'] and abs(statistics.mean(times)-summary['mean'])<.011
        assert times[-1]>times[0]
    elif id=='trip':
        movement=json.loads(files['journey.json'])
        assert 7500<movement['totalKm']<7900
        geo=json.loads(files['geometry.geojson'])['features'][0]['geometry']
        assert geo['type']=='MultiLineString' and b'Tokyo' in files['map.svg']
        assert len(rows)==3 and rows[2][3]==movement['stops'][-1]['arrive']['local']
        assert 'Seattle' in rows[2][0] and 'Tokyo' in rows[1][0]
    else:raise AssertionError(id)
    return {"id":id,"bytes":len(data),"sha256":digest(data),"rows":len(rows)-1,"steps":len(info["steps"]),
            "review":review,"outputs":info["outputs"]}

def suite(page,folder):
    deliveries=[]
    for preset in page.evaluate("PocketHome.recipes()"):
        label=preset['id']
        value=page.evaluate("""async ({id,sample})=>{
          const a=PocketHome,s=a.recipe(id,sample),plan=await a.flow(s);
          const reply=await a.flow(s,plan.review),bundle=await a.bundle(reply);
          const altered=structuredClone(s);
          altered.keep=[s.keep[0]];
          let changed;
          try{await a.flow(altered,plan.review);}catch(e){changed=e.code;}
          const bad=structuredClone(reply);bad.results[s.keep[0]].tampered=true;
          let damaged;
          try{await a.bundle(bad);}catch(e){damaged=e.code;}
          return {bytes:bundle.raw.toBase64(),sha:bundle.sha256,review:plan.review,changed,damaged};
        }""",preset)
        assert value['changed']=='REVIEW' and value['damaged']=='INTEGRITY'
        data=base64.b64decode(value['bytes'],validate=True)
        assert digest(data)==value['sha']
        with (folder/(label+'.zip')).open('xb') as f:f.write(data)
        deliveries.append(verify(label,data,value['review']))
        print(label,len(data),deliveries[-1]['rows'],flush=True)
    r=page.evaluate("""async()=>{
      const a=PocketHome,items=[];
      for(const [name,format,output] of [['manuscript.read','md','book_zip'],['timeline.read','project','project_zip'],['cashbook.read','cashbook','cashbook_zip'],['caption.srt_read','srt','captions_zip']]){
        const given={text:(await a.describe(name)).args.text,format,output};
        if(format==='project')given.start='2026-04-06';
        items.push(given);
      }
      items.push({...items[0]});
      const plan=await a.studio(items);
      const [r,r2]=await Promise.all([a.studio(items,plan.review_sha256),a.studio(items,plan.review_sha256)]);
      const same=r.artifact.file.sha256===r2.artifact.file.sha256;
      items[0].text+='\\nA change.';let changed;
      try{await a.studio(items,plan.review_sha256);}catch(e){changed=e.code;}
      return {plan:plan.status,status:r.status,jobs:r.jobs.length,duplicates:r.duplicates,artifact:r.artifact.file,same,changed};
    }""")
    assert r['plan']=='TASK_PLANNED' and r['status']=='TASK_EXECUTED' and r['same'] and r['changed']=='REVIEW'
    assert r['jobs']==4 and r['duplicates']==[{'item':5,'same_as':1}]
    data=base64.b64decode(r['artifact']['file']['base64'],validate=True)
    assert r['artifact']['sha256']==digest(data)
    files=unpack(data);record=json.loads(files["collection.json"])
    for job in record['jobs']:
        assert job['status']=='VERIFIED'
        for it in job['files']:
            content=files[job['folder']+'/'+it['name']]
            assert len(content)==it['bytes'] and digest(content)==it['sha256']
    with (folder/'studio.zip').open('xb') as f:f.write(data)
    return {'deliveries':deliveries,'studio':dict(jobs=r['jobs'],duplicates=r['duplicates'],sha256=digest(data),
            bytes=len(data),payloads=len(files),changed_review_rejected=True,parallel_requests_matched=True)}

def main():
    assert __debug__
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('file',type=Path)
    ap.add_argument('out',type=Path)
    args=ap.parse_args()
    folder=args.out
    folder.mkdir(mode=0o700)
    url=args.file.resolve().as_uri()
    with sync_playwright() as p:
        browser=p.chromium.launch(chromium_sandbox=True,executable_path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium'))
        page=browser.new_page(offline=True)
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)[:120]))
        page.on('request',lambda r:errors.append('nonlocal load')if r.url!=url and not r.url.startswith(('blob:','data:','about:')) else None)
        page.goto(url)
        result=suite(page,folder)
        assert not errors,errors[:2]
        result.update(browser=browser.version,external_calls=0,index_sha256=digest(args.file.read_bytes()))
        browser.close()
    with (folder/'composition.json').open('x') as f:json.dump(result,f,indent=2);f.write('\n')
    print(result['studio'])
if __name__=='__main__':main()
