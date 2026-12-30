"""Reproducible offline workbench. Bundle only the named first-party modules."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parent
def read(path):
    return (ROOT/path).read_text(encoding='utf-8')

def bundle():
    parts=[]
    for name, expose in [
        ('../signal_lab/strict',None),('schema',None),('files',None),
        ('sketch','sketch'),('solid','solid'),('shop','shop'),
        ('reference','reference'),('letter','letter'),('symbols',None),
        ('glyphs','strokes'),('marks','marks'),('exchange','exchange'),('projects','projects'),('engine',None)]:
        body=read(name+'.mjs')
        body=re.sub(r"^import \{[\w, ]+\} from '[.\w/]+'\n",'',body,flags=re.M)
        body=re.sub(r'^export (?=(?:async )?(?:function|const) )','',body,flags=re.M)
        if re.search('^\\s*(import|export)\\b',body,re.M):
            raise ValueError('Unexpected module format in '+name)
        if expose:
            body='const '+expose+'=(()=>{\n'+body+'\nreturn '+expose+'})();'
        parts.append(body)
    worker="'use strict';\n"+'\n'.join(parts)+'\n'+read('worker.js')
    ui=read('ui.js')+'\n'+read('shelf.js')+'\n'+read('sheets.js')
    if '</script' in ui.lower():raise ValueError('Invalid closing tag')
    samples={p.stem:json.loads(p.read_bytes()) for p in sorted((ROOT/'examples').glob('*.json'))}
    encoded=json.dumps(samples,ensure_ascii=True,separators=(',',':')).replace('<',r'\u003c')
    return read('screen.html').replace('/*SAMPLES*/',encoded).replace('/*WORKER*/',json.dumps(worker).replace('<',r'\u003c')).replace('/*UI*/',ui)

def outputs():
    data=subprocess.check_output(['node',ROOT/'cli.mjs','list'],timeout=20)
    maker=bundle()
    entries=[]
    for t in json.loads(data):
        title,_,description=t['description'].partition(' — ')
        entries.append(dict(id=t['name'],pack='maker',title=title,description=description))
    for t in json.loads(read('../signal_lab/manifest.json'))['tools']:
        entries.append(dict(id=t['id'],pack='signal',title=t['title'],description=t['description']))
    assert len(set(t['id'] for t in entries))==len(entries)
    packs={'maker':maker,'signal':read('../signal_lab/Pocket-Signal.html')}
    def literal(value):
        return json.dumps(value,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    home=read('home.html').replace('/*PACKS*/',literal(packs)).replace('/*ENTRIES*/',literal(entries))
    digest=lambda b:hashlib.sha256(b).hexdigest()
    hashes={n:digest((ROOT/'launch'/n).read_bytes()) for n in ['manifest.webmanifest','icon.png','icon.svg']}
    hashes['index.html']=digest(home.encode())
    worker=read('offline.js').replace('/*FILES*/',literal(hashes))
    worker=worker.replace('/*VERSION*/',digest(worker.encode())[:24])
    index={'label':'Maker and Signal Lab','start':'launch/index.html','version':1,
           'home_sha256':hashes['index.html'],'tools':entries}
    return {'Pocket-Maker.html':maker.encode(),'manifest.json':data,'launch/index.html':home.encode(),
            'launch/sw.js':worker.encode(),'home-entry.json':(json.dumps(index,ensure_ascii=False,indent=2)+'\n').encode()}

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    for name,data in outputs().items():
        target=ROOT/name
        if args.check:
            if target.read_bytes()!=data:raise SystemExit('Rebuild '+name)
        else:target.write_bytes(data)
        print(name,len(data),'bytes')
