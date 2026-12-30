"""Recreate geometry and verify provenance from the pinned, inert source ZIP.
No extraction or external code. The offline build uses the checked-in output.
"""
import hashlib, json, re, sys, zipfile
from pathlib import Path
from xml.etree.ElementTree import fromstring

folder=Path(__file__).resolve().parent
revision='1b002399e8758fb2bccea4d07312dc9e0f43dcb8'
prefix=f'feather-{revision}/'
omit=set('airplay bluetooth cast chrome codepen codesandbox dribbble facebook feather figma framer github gitlab instagram linkedin pocket slack trello twitch twitter youtube'.split())
allowed={'line':'x1 y1 x2 y2','circle':'cx cy r','rect':'x y width height rx ry',
         'polygon':'points','polyline':'points','ellipse':'cx cy rx ry','path':'d'}
svg='{http://www.w3.org/2000/svg}'
def sha(b):return hashlib.sha256(b).hexdigest()
def oid(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def validate(raw):
    if len(raw)>4096 or any(x in raw for x in (b'<!',b'<?',b'&')):raise ValueError('Unexpected XML')
    root=fromstring(raw)
    if root.tag!=svg+'svg' or root.get('viewBox')!='0 0 24 24':raise ValueError('Unexpected root')
    shapes=[]
    for n in root:
        kind=n.tag.removeprefix(svg)
        if kind not in allowed or len(n) or not set(n.attrib)<=set(allowed[kind].split()):
            raise ValueError('Unknown shape')
        if not all(re.fullmatch(r'[0-9 ,MLVHSCAZmlvhscaz.\-]+',v) for v in n.attrib.values()):
            raise ValueError('Invalid geometry')
        shapes.append([kind,n.attrib])
    if not shapes:raise ValueError('Empty drawing')
    return shapes

def generate(path):
    if path.stat().st_size>1_000_000:raise ValueError('Unexpected ZIP size')
    archive=sha(path.read_bytes())
    if archive!='ef8218dfe9a946805254aaddfc0bd8af470bf77e15214958efe94b860323ad75':
        raise ValueError('Source archive digest changed')
    entries={}
    shapes={}
    with zipfile.ZipFile(path) as z:
        license=z.read(prefix+'LICENSE')
        if oid(license)!='1f4f4336baff1185dc78ae9e78cac46628dcc869':raise ValueError('License changed')
        for x in sorted(z.namelist()):
            name=x.removeprefix(prefix)
            if not re.fullmatch('icons/[a-z0-9-]+[.]svg',name):continue
            key=Path(name).stem
            if key in omit:continue
            b=z.read(x)
            shapes[key]=validate(b)
            entries[key]=sha(b)
        if oid(z.read(prefix+'icons/cpu.svg'))!='b73f0a497b0f353f16fd4cb7f89c2cf681b109ce':
            raise ValueError('Drawing mismatch')
    if len(entries)!=287-len(omit):raise ValueError('Icon set mismatch')
    source={'repo':'feathericons/feather','revision':revision,'version':'v4.29.2','license':'MIT',
            'download':f'https://github.com/feathericons/feather/archive/{revision}.zip',
            'zipSha256':archive,'svgCount':287,'excluded':sorted(omit),'included':len(shapes),
            'usage':'Geometry attributes only. No external scripts, markup, CSS, references or executable files.',
            'licenseSha256':sha(license),'originalSvgSha256':entries}
    mod='/*\n'+license.decode().strip()+'\n*/\nexport const symbols='+json.dumps(shapes,separators=(',',':'))+'\n'
    for target,content in [(folder/'LICENSE.txt',license),(folder/'source.json',(json.dumps(source,indent=2)+'\n').encode()),
                           (folder.parent/'symbols.mjs',mod.encode())]:
        if target.exists():
            if target.read_bytes()!=content:raise ValueError('Mismatch '+target.name)
        elif sys.argv[2:]==['--create']:target.write_bytes(content)
        else:raise ValueError('Missing '+target.name)
    print(len(entries),'licensed vector symbols checked')

if __name__=='__main__':generate(Path(sys.argv[1]))
