"""Bounded file ports from Astral T216: lab_files.py and lab_files_time.py.
PDF uses a documented narrower literal wrapping contract; no external fonts or links.
"""
import base64,calendar,hashlib,html,re
def require(ok):
    if not ok: raise ValueError('Invalid bounded print artifact input')
def artifact(name,mime,raw,**meta):
    if isinstance(raw,str): raw=raw.encode('utf-8')
    require(0<len(raw)<=85000)
    return {**meta,'file':{'name':name,'mime':mime,'base64':base64.b64encode(raw).decode('ascii')},'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def checked_month(a):
    require(type(a) is dict and set(a)=={'year','month','events'})
    y,m,e=a['year'],a['month'],a['events']
    require(type(y) is int and 1<=y<=9999 and type(m) is int and 1<=m<=12 and type(e) is dict)
    days=calendar.monthrange(y,m)[1]
    require(e.keys()<={str(i) for i in range(1,days+1)})
    require(all(type(v) is str and len(v)<=60 and not re.search(r'[\x00-\x1f\x7f\ud800-\udfff\ufffe\uffff]',v) for v in e.values()))
    rows=calendar.Calendar().monthdayscalendar(y,m)
    title='January February March April May June July August September October November December'.split()[m-1]+f' {y:04}'
    head=''.join(f'<th scope="col">{d}</th>' for d in 'Mon Tue Wed Thu Fri Sat Sun'.split())
    body=''.join('<tr>'+''.join(f'<td><b>{i}</b><div>{html.escape(e.get(str(i),""))}</div></td>' if i else '<td></td>' for i in row)+'</tr>' for row in rows)
    data='<!doctype html><html lang="en"><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'"><title>'+title+'</title><style>@page{size:landscape}body{font:16px system-ui;color:#173b46}table{width:100%;table-layout:fixed;border-collapse:collapse}td,th{border:1px solid #acc2c5;vertical-align:top;padding:8px;overflow-wrap:anywhere}td{height:5.8em}td div{font-size:12px}th{background:#e9f1f0}</style><h1>'+title+'</h1><table><thead><tr>'+head+'</tr></thead><tbody>'+body+'</tbody></table></html>'
    return artifact('calendar.html','text/html;charset=utf-8',data,days=days,weeks=len(rows))
def checked_pdf(a):
    require(type(a) is dict and set(a)=={'title','paragraphs'})
    t,p=a['title'],a['paragraphs']
    def literal(s,cap,multiline=False):
        require(type(s) is str and 1<=len(s)<=cap and s.strip(' \n') and not re.search(r'[\x00-\x09\x0b-\x1f\x7f-\x9f]',s) and (multiline or '\n' not in s))
        return s.encode('cp1252').hex()
    literal(t,42);require(type(p) is list and 1<=len(p)<=128)
    require(all(type(v) is str for v in p) and sum(map(len,p))<=16000)
    lines=[]
    for v in p:
        literal(v,2000,True)
        if lines: lines.append('')
        for raw in v.split('\n'):
            line=''
            for word in re.split(' +',raw.strip(' ')):
                if not word: continue
                if line and len(line)+1+len(word)>78:lines.append(line);line=''
                while len(word)>78:
                    lines.append(word[:78]);word=word[78:]
                if word: line+=((' ' if line else '')+word)
            lines.append(line)
    pages=[lines[i:i+43] for i in range(0,len(lines),43)];require(1<=len(pages)<=24)
    kids=' '.join(f'{4+i*2} 0 R' for i in range(len(pages)))
    objs=['<< /Type /Catalog /Pages 2 0 R >>',f'<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>','<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>']
    for i,page in enumerate(pages):
        objs.append(f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F 3 0 R >> >> /Contents {5+i*2} 0 R >>')
        data=f'BT /F 18 Tf 0.06 0.24 0.32 rg 46 735 Td <{t.encode("cp1252").hex()}> Tj\n0.12 g /F 11 Tf 0 -34 Td 15 TL\n'
        data+=''.join(f'<{line.encode("cp1252").hex()}> Tj T*\n' for line in page)
        data+=f'ET BT /F 9 Tf 46 35 Td (Page {i+1} of {len(pages)}) Tj ET\n'
        objs.append(f'<< /Length {len(data)} >>\nstream\n{data}endstream')
    out=bytearray(b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n');xref=['0000000000 65535 f \n']
    for i,obj in enumerate(objs,1):
        xref.append(f'{len(out):010d} 00000 n \n');out.extend(f'{i} 0 obj\n{obj}\nendobj\n'.encode('ascii'))
    start=len(out);out.extend((f'xref\n0 {len(xref)}\n'+''.join(xref)+f'trailer\n<< /Size {len(xref)} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n').encode('ascii'))
    return artifact('report.pdf','application/pdf',bytes(out),pages=len(pages),lines=len(lines))
OPERATIONS={'print.month':checked_month,'doc.pdf_create':checked_pdf}
