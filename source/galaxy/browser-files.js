// In-memory, fixed-part OOXML and paged PDF generators for the offline workbench.
const localFiles = (() => {
  'use strict';
  const utf8 = new TextEncoder();
  const OO = 'application/vnd.openxmlformats-officedocument.';
  const OFFICE = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships';
  const WORD = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main';
  const XL = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main';
  const XML = '<?xml version="1.0" encoding="UTF-8"?>';
  const isText = x => typeof x === 'string' && x.trim().length > 0;
  function check(ok, reason) {
    if (!ok) throw new Error(reason);
  }
  function checkInput(input) {
    check(input && typeof input === 'object' && !Array.isArray(input), 'Supply an input object.');
    check(utf8.encode(JSON.stringify(input)).length <= 32768, 'Input exceeds 32 KiB.');
  }
  function join(parts) {
    const bytes = new Uint8Array(parts.reduce((n, p) => n + p.length, 0));
    let offset = 0;
    for (const p of parts) {
      bytes.set(p, offset);
      offset += p.length;
    }
    return bytes;
  }
  const hexByte = b => b.toString(16).padStart(2, '0');
  async function artifact(name, mime, data, metadata) {
    check(data.length > 0 && data.length <= 85 * 1024, 'File exceeds 85 KiB. Use fewer rows or shorter text.');
    check(globalThis.crypto?.subtle, 'Open this document locally or over HTTPS for file integrity checks.');
    const hash = new Uint8Array(await globalThis.crypto.subtle.digest('SHA-256', data));
    let binary = '';
    for (let pos = 0; pos < data.length; pos += 8192) {
      binary += String.fromCharCode(...data.subarray(pos, pos + 8192));
    }
    const result = {
      ...metadata, file: {name, mime, base64: btoa(binary)},
      bytes: data.length, sha256: Array.from(hash, hexByte).join('')
    };
    check(utf8.encode(JSON.stringify(result)).length <= 120 * 1024, 'Output exceeds 120 KiB.');
    return result;
  }

  // Classic ZIP, one local header per fixed ASCII path followed by the central index.
  const crcTable = Uint32Array.from({length: 256}, (_, n) => {
    for (let i = 0; i < 8; i++) n = (n >>> 1) ^ ((n & 1) ? 0xedb88320 : 0);
    return n >>> 0;
  });
  function crc32(data) {
    let crc = 0xffffffff;
    for (const b of data) crc = (crc >>> 8) ^ crcTable[(crc ^ b) & 255];
    return (crc ^ 0xffffffff) >>> 0;
  }
  const u16 = n => Uint8Array.of(n, n >>> 8);
  const u32 = n => Uint8Array.of(n, n >>> 8, n >>> 16, n >>> 24);
  async function compress(data) {
    if (typeof CompressionStream === 'undefined') return {body: data, method: 0};
    // A zlib stream wraps raw DEFLATE with a 2-byte header and Adler-32 suffix.
    const stream = new Blob([data]).stream().pipeThrough(new CompressionStream('deflate'));
    const wrapped = new Uint8Array(await new Response(stream).arrayBuffer());
    const raw = wrapped.subarray(2, wrapped.length - 4);
    return raw.length < data.length ? {body: raw, method: 8} : {body: data, method: 0};
  }
  async function zip(parts) {
    const files = [], index = [];
    let offset = 0;
    for (const [path, text] of parts) {
      const name = utf8.encode(path), bytes = utf8.encode(text);
      const {body, method} = await compress(bytes);
      const common = join([
        u16(20), u16(0), u16(method), u16(0), u16(0x2821), // 2000-01-01 00:00
        u32(crc32(bytes)), u32(body.length), u32(bytes.length), u16(name.length), u16(0)
      ]);
      const local = join([u32(0x04034b50), common, name]);
      files.push(local, body);
      index.push(join([
        u32(0x02014b50), u16(0x0314), common, u16(0), u16(0), u16(0),
        u32(0x01800000), u32(offset), name
      ]));
      offset += local.length + body.length;
    }
    const directory = join(index);
    return join([...files, directory, u32(0x06054b50), u16(0), u16(0),
      u16(index.length), u16(index.length), u32(directory.length), u32(offset), u16(0)]);
  }

  const entities = {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#x27;'};
  function escapeXML(value) {
    check(!/[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]/u.test(value),
      'Unsupported control character.');
    return value.replace(/[&<>"']/g, c => entities[c]);
  }
  function office(mime, path, content, worksheet) {
    const rel = (kind, target) => XML +
      '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' +
      '<Relationship Id="rId1" Type="' + OFFICE + '/' + kind + '" Target="' + target + '"/></Relationships>';
    const parts = [['_rels/.rels', rel('officeDocument', path)], [path, XML + content]];
    const overrides = [[path, mime + '.main+xml']];
    if (worksheet) {
      parts.push(['xl/_rels/workbook.xml.rels', rel('worksheet', 'worksheets/sheet1.xml')]);
      parts.push(['xl/worksheets/sheet1.xml', XML + worksheet]);
      overrides.push(['xl/worksheets/sheet1.xml', OO + 'spreadsheetml.worksheet+xml']);
    }
    parts.push(['[Content_Types].xml', XML +
      '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">' +
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>' +
      '<Default Extension="xml" ContentType="application/xml"/>' +
      overrides.map(([file, type]) => '<Override PartName="/' + file + '" ContentType="' + type + '"/>').join('') +
      '</Types>']);
    return zip(parts);
  }
  function checkReport(title, paragraphs) {
    check(isText(title) && Array.isArray(paragraphs) && paragraphs.length > 0 &&
      paragraphs.length <= 512 && paragraphs.every(isText), 'Provide a title and 1–512 nonempty paragraphs.');
  }
  async function docx(input) {
    checkInput(input);
    const {title, paragraphs, author = ''} = input;
    checkReport(title, paragraphs);
    check(typeof author === 'string', 'Provide author as text.');
    function paragraph(text, size, color, bold = false) {
      const value = escapeXML(text.replace(/\r\n?/g, '\n'))
        .replace(/\n/g, '</w:t><w:br/><w:t xml:space="preserve">')
        .replace(/\t/g, '</w:t><w:tab/><w:t xml:space="preserve">');
      return '<w:p><w:pPr><w:spacing w:after="180" w:line="310"/></w:pPr><w:r><w:rPr>' +
        (bold ? '<w:b/>' : '') + '<w:color w:val="' + color + '"/><w:sz w:val="' + size + '"/></w:rPr>' +
        '<w:t xml:space="preserve">' + value + '</w:t></w:r></w:p>';
    }
    const body = paragraph(title, 48, '123C55', true) + (author ? paragraph(author, 22, '106E66') : '') +
      paragraphs.map(text => paragraph(text, 23, '222F3C')).join('');
    const xml = '<w:document xmlns:w="' + WORD + '"><w:body>' + body + '</w:body></w:document>';
    const mime = OO + 'wordprocessingml.document';
    return artifact('report.docx', mime, await office(mime, 'word/document.xml', xml),
      {title, paragraphs: paragraphs.length});
  }

  function column(number) {
    let s = '';
    while (number > 0) {
      --number;
      s = String.fromCharCode(65 + number % 26) + s;
      number = Math.floor(number / 26);
    }
    return s;
  }
  function xlsxText(value) {
    return escapeXML(value.replace(/_(?=[xX][0-9a-fA-F]{4}_)/g, '_x005F_')).replace(/\r/g, '&#13;');
  }
  function cell(address, value) {
    const tag = '<c r="' + address + '"';
    if (value === null) return tag + '/>';
    if (typeof value === 'string') {
      // No formula path. Values beginning with =, +, - or @ remain literal text.
      return tag + ' t="inlineStr"><is><t xml:space="preserve">' + xlsxText(value) + '</t></is></c>';
    }
    if (typeof value === 'boolean') return tag + ' t="b"><v>' + Number(value) + '</v></c>';
    check(Number.isFinite(value) && Math.abs(value) <= 1e12, 'Use literal cells with finite numbers up to 1e12.');
    return tag + ' t="n"><v>' + value + '</v></c>';
  }
  async function xlsx(input) {
    checkInput(input);
    const {headers, rows, sheet = 'Data'} = input;
    check(Array.isArray(headers) && headers.every(isText) && headers.length >= 1 && headers.length <= 64 &&
      Array.isArray(rows) && rows.length >= 1 && rows.length <= 500 && rows.length * headers.length <= 4000,
      'Table requires 1–64 columns, 1–500 rows, at most 4000 data cells.');
    check(isText(sheet) && sheet.length <= 31 && !/[\\/?*:\[\]\x00-\x1f]/.test(sheet) &&
      !sheet.startsWith("'") && !sheet.endsWith("'") && sheet.toLowerCase() !== 'history',
      'Use a valid Excel worksheet name up to 31 characters.');
    const byName = !Array.isArray(rows[0]);
    if (byName) check(new Set(headers).size === headers.length, 'Record headers must be unique.');
    const grid = [headers];
    for (const row of rows) {
      if (byName) {
        check(row && typeof row === 'object' && !Array.isArray(row) &&
          Object.keys(row).length === headers.length && headers.every(key => Object.hasOwn(row, key)),
          'Record keys must match the headers.');
        grid.push(headers.map(key => row[key]));
      } else {
        check(Array.isArray(row) && row.length === headers.length, 'Use one literal value per header.');
        grid.push(row);
      }
    }
    const book = '<workbook xmlns="' + XL + '" xmlns:r="' + OFFICE + '"><sheets>' +
      '<sheet name="' + xlsxText(sheet) + '" sheetId="1" r:id="rId1"/></sheets></workbook>';
    const data = grid.map((row, i) => '<row r="' + (i + 1) + '">' +
      row.map((value, j) => cell(column(j + 1) + (i + 1), value)).join('') + '</row>').join('');
    const columns = headers.map((_, j) => {
      const width = Math.min(55, Math.max(12, ...grid.map(r => Array.from(String(r[j])).length + 4)));
      return '<col min="' + (j + 1) + '" max="' + (j + 1) + '" width="' + width + '" customWidth="1"/>';
    }).join('');
    const range = 'A1:' + column(headers.length) + grid.length;
    const page = '<worksheet xmlns="' + XL + '"><dimension ref="' + range + '"/>' +
      '<sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" ' +
      'state="frozen"/></sheetView></sheetViews><cols>' + columns + '</cols><sheetData>' + data +
      '</sheetData><autoFilter ref="' + range + '"/></worksheet>';
    const mime = OO + 'spreadsheetml.sheet';
    return artifact('data.xlsx', mime, await office(mime, 'xl/workbook.xml', book, page),
      {sheet, rows: rows.length, columns: headers.length, range});
  }

  // Hex strings keep input out of the PDF grammar. Fonts use WinAnsi.
  function literal(s) {
    const extended='€\0‚ƒ„…†‡ˆ‰Š‹Œ\0Ž\0\0‘’“”•–—˜™š›œ\0žŸ';
    return Array.from(s, c => {
      const cp=c.codePointAt(0);
      if ((cp>=32&&cp<=126)||(cp>=160&&cp<=255)) return hexByte(cp);
      const index=extended.indexOf(c);
      check(index>=0&&c!=='\0','PDF text must fit Windows-1252. Use DOCX for other scripts.');
      return hexByte(128+index);
    }).join('');
  }
  async function pdf(input) {
    checkInput(input);
    const {title,paragraphs}=input;
    checkReport(title,paragraphs);
    check(title.length<=42,'Use a PDF title up to 42 characters.');
    const lines=[];
    for (const p of paragraphs) {
      if (lines.length) lines.push('');
      const parts=p.replace(/\r\n?/g,'\n').replace(/\n$/,'').split('\n');
      for (const part of parts) {
        let s=part.replace(/\t/g,'    ');
        while (s.length>78) {
          let pos=s.lastIndexOf(' ',78);
          if (pos<1) pos=78;
          lines.push(s.slice(0,pos));
          s=s.slice(pos).replace(/^ +/,'');
        }
        lines.push(s);
      }
    }
    const count=Math.ceil(lines.length/43);
    check(count<=24,'Report exceeds 24 pages.');
    const kids=Array.from({length:count},(_,i)=>(4+2*i)+' 0 R').join(' ');
    const objs=['<< /Type /Catalog /Pages 2 0 R >>',
      '<< /Type /Pages /Kids ['+kids+'] /Count '+count+' >>',
      '<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>'];
    for (let i=0;i<count;i++) {
      objs.push('<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F 3 0 R >> >> /Contents '+(5+2*i)+' 0 R >>');
      const stream='BT /F 18 Tf 0.06 0.24 0.32 rg 46 735 Td <'+literal(title)+'> Tj\n0.12 g /F 11 Tf 0 -34 Td 15 TL\n'+
        lines.slice(i*43,i*43+43).map(line=>'<'+literal(line)+'> Tj T*\n').join('')+
        'ET BT /F 9 Tf 46 35 Td (Page '+(i+1)+' of '+count+') Tj ET\n';
      objs.push('<< /Length '+stream.length+' >>\nstream\n'+stream+'endstream');
    }
    let ascii='%PDF-1.4\n';
    const index=['0000000000 65535 f \n'];
    for (const obj of objs) {
      const id=index.length;
      index.push(String(ascii.length).padStart(10,'0')+' 00000 n \n');
      ascii+=id+' 0 obj\n'+obj+'\nendobj\n';
    }
    const offset=ascii.length;
    ascii+='xref\n0 '+index.length+'\n'+index.join('')+'trailer\n<< /Size '+index.length+' /Root 1 0 R >>\nstartxref\n'+offset+'\n%%EOF\n';
    return artifact('report.pdf','application/pdf',utf8.encode(ascii),{pages:count,lines:lines.length});
  }
  return Object.freeze({'doc.pdf_create':pdf,'doc.docx_create':docx,'doc.xlsx_create':xlsx});
})();
