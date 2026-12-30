"""Reproducible offline workbench. Bundle only the named first-party modules."""
import argparse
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
        ('letter','letter'),('exchange','exchange'),('projects','projects'),('engine',None)]:
        body=read(name+'.mjs')
        body=re.sub(r"^import \{[\w, ]+\} from '[.\w/]+'\n",'',body,flags=re.M)
        body=re.sub(r'^export (?=(?:async )?(?:function|const) )','',body,flags=re.M)
        if re.search('^\\s*(import|export)\\b',body,re.M):
            raise ValueError('Unexpected module format in '+name)
        if expose:
            body='const '+expose+'=(()=>{\n'+body+'\nreturn '+expose+'})();'
        parts.append(body)
    worker="'use strict';\n"+'\n'.join(parts)+'\n'+read('worker.js')
    ui=read('ui.js')
    if '</script' in ui.lower():raise ValueError('Invalid closing tag')
    return read('screen.html').replace('/*WORKER*/',json.dumps(worker).replace('<',r'\u003c')).replace('/*UI*/',ui)

def outputs():
    data=subprocess.check_output(['node',ROOT/'cli.mjs','list'],timeout=20)
    return {'Pocket-Maker.html':bundle().encode(),'manifest.json':data}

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
