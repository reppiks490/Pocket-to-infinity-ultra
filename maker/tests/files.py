"""Read actual exported bytes using independent stdlib parsers and Poppler."""
import base64, io, json, math, pathlib, struct, subprocess, zipfile
from xml.etree.ElementTree import fromstring as xml

ROOT = pathlib.Path(__file__).resolve().parents[1]
def invoke(name, data):
    p = subprocess.run(['node', ROOT/'cli.mjs', 'call', name],
        input=json.dumps(data).encode(), capture_output=True, timeout=12)
    assert p.returncode == 0, (name, p.stderr)
    return json.loads(p.stdout)

def export(name, data):
    r = invoke(name, data)
    b = base64.b64decode(r['base64'], validate=True)
    assert len(b) == r['bytes']
    return b

box = dict(outlines=[[[0, 0], [315, 0], [315, 220], [0, 220]]], folds=[[[120, 0], [120, 220]]])
dxf = export('cad.dxf', box).decode('ascii')
assert dxf.count('POLYLINE') == 2 and dxf.count('VERTEX') == 6
assert invoke('cad.read_dxf', {'text':dxf}) == box
svg = xml(export('cad.svg', box))
assert svg.attrib['width'] == '323mm' and svg.attrib['height'] == '228mm'
assert svg[1].attrib['d'] == 'M124 224 L124 4'
assert svg[0].attrib['d'].endswith(' Z') and 'stroke-dasharray' in svg[1].attrib
pdf = export('cad.pdf', dict(box, paper='A4'))
pages = subprocess.check_output(['pdftotext','-','-'], input=pdf, timeout=10).decode()
assert pages.count('50 mm') == 2 and 'Column 2 of 2' in pages
assert b' 0 0 ' not in pdf[:8] and b'595.275591 841.889764' in pdf
model = invoke('solid.extrude', {'profile':box['outlines'][0], 'height':2})
stl = export('cad.binary_stl', {'mesh':model})
assert len(stl)==84+50*12 and struct.unpack_from('<I', stl, 80)==(12,)
def cross(a,b):
    return [a[i-2]*b[i-1]-a[i-1]*b[i-2] for i in range(3)]
def dot(a,b):return sum(x*y for x,y in zip(a,b))
vol = 0
for n in range(12):
    d = struct.unpack_from('<12fH', stl, 84+n*50)
    normal,a,b,c = d[:3],d[3:6],d[6:9],d[9:12]
    assert abs(math.hypot(*normal)-1)<1e-6 and d[-1]==0
    assert dot(normal, cross([x-y for x,y in zip(b,a)], [x-y for x,y in zip(c,a)]))>0
    vol += dot(a,cross(b,c))/6
assert abs(vol-315*220*2)<1e-6
restored=invoke('cad.read_stl', {'base64':base64.b64encode(stl).decode()})
assert invoke('solid.audit',{'mesh':restored})['closed']
z=zipfile.ZipFile(io.BytesIO(export('cad.three_mf', {'mesh':model})))
assert not z.testzip() and len(z.infolist())==3
assert xml(z.read('_rels/.rels'))[0].attrib['Target']=='/3D/3dmodel.model'
root=xml(z.read('3D/3dmodel.model'))
assert root.attrib['unit']=='millimeter'
m=root[0][0][0]
assert [[float(v.attrib[k]) for k in 'xyz'] for v in m[0]]==model['vertices']
assert [[int(t.attrib[k]) for k in ('v1','v2','v3')] for t in m[1]]==model['faces']
assert root[1][0].attrib['objectid']==root[0][0].attrib['id']
print(json.dumps({'stlVolume':vol,'triangles':12,'pdfPages':2,'dxfVertices':6,'svgPaths':2,
    'verified3mfMembers':3,'binaryStlReadbackClosed':True}))
