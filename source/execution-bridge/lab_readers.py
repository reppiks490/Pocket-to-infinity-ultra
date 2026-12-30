"""Read small, unencrypted Office packages from standard base64 in memory.

Only stored or deflated ZIP entries are accepted. The 32 KiB request envelope
leaves just under 24 KiB for the compressed file. No member is extracted to
disk or executed. Internal relationships are resolved only against validated
members, media and embedded chart workbooks stay opaque, and XML is UTF-8
with DTDs and processing instructions disabled. This is a content reader,
not a renderer, macro interpreter, spreadsheet evaluator or file sanitizer.
"""
import base64
import binascii
import io
import math
import re
import struct
import xml.etree.ElementTree as ET
import zipfile
import zlib

from lab_core import MAX_INPUT, MAX_RESULT, require, tool
from lab_files import docx_create, odt_create, ods_create, xlsx_create
from lab_presentation import pptx_create


_OFFICE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_PACKAGE = "http://schemas.openxmlformats.org/package/2006/"
_REL = "{"+_PACKAGE+"relationships}"
_TYPE = "{"+_PACKAGE+"content-types}"
_R = "{"+_OFFICE+"}"
_X = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
_A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
_ODNS = "urn:oasis:names:tc:opendocument:xmlns:"
_O, _T, _B, _M = ("{"+_ODNS+key+":1.0}" for key in ("office", "text", "table", "manifest"))
_OFFICE_MIME = "application/vnd.openxmlformats-officedocument."
_OD_MIME = "application/vnd.oasis.opendocument."
_MEMBER = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,99}")
_MAX_PART = 256*1024
_MAX_EXPANDED = 768*1024


def _member_name(name):
    parts = name.split("/")
    require(len(name) <= 180 and len(parts) <= 10 and
            (name in ("[Content_Types].xml", "_rels/.rels") or
             all(_MEMBER.fullmatch(p) and not p.endswith(".") for p in parts)),
            "Invalid or unsupported package member name")
    lower = name.lower()
    require(not any(s in lower for s in ("vbaproject", "activex", "externallinks/", "macrosheets/",
                                         "scripts/", "basic/", "oleobject", "customui/")),
            "Active or externally linked package parts are unsupported")
    return name


def _unpack_member(raw, info):
    """Check the local header against the directory, then cap actual inflation
    independently of the claimed sizes. Return bytes and next record offset.
    """
    start = info.header_offset
    signature, _, flags, method, _, _, crc, packed, size, namesize, extra = struct.unpack_from(
        "<4s5H3I2H", raw, start)
    require(signature == b"PK\x03\x04" and flags == info.flag_bits and method == info.compress_type
            and not flags & ~0x80e and method in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED),
            "Use a plain stored or DEFLATE ZIP without encryption")
    require(extra <= 2048 and raw[start+30:start+30+namesize] == info.filename.encode("ascii"),
            "Inconsistent ZIP member name or header")
    expected = (info.CRC, info.compress_size, info.file_size)
    require((crc, packed, size) == expected or (flags & 8 and (crc, packed, size) == (0, 0, 0)),
            "Inconsistent ZIP member sizes")
    offset = start+30+namesize+extra
    end = offset+info.compress_size
    require(end <= len(raw), "Incomplete ZIP member")
    content = raw[offset:end]
    if method == zipfile.ZIP_DEFLATED:
        stream = zlib.decompressobj(-15)
        content = stream.decompress(content, info.file_size+1)
        require(stream.eof and not stream.unused_data and not stream.unconsumed_tail,
                "Invalid or excessive DEFLATE stream")
    require(len(content) == info.file_size and zlib.crc32(content) == info.CRC, "Corrupt ZIP entry")
    if flags & 8:
        end += 4 if raw[end:end+4] == b"PK\x07\x08" else 0
        require(struct.unpack_from("<3I", raw, end) == expected, "Inconsistent ZIP descriptor")
        end += 12
    return content, end


def _unpack(data, *, encoded_limit=MAX_INPUT, expanded_limit=_MAX_EXPANDED, part_limits=None):
    # Optional bounds are for a separate, local preprocessor. The registered
    # readers and standalone tools always use the original limits.
    part_limits = part_limits or {}
    try:
        require(type(data) is str and 0 < len(data) <= encoded_limit, "Supply raw standard base64 in data")
        raw = base64.b64decode(data, validate=True)
        require(len(raw) >= 22 and base64.b64encode(raw).decode("ascii") == data, "Use canonical base64 ZIP data")
        sig, disk, origin, n, count, length, directory, comment = struct.unpack_from("<4s4H2IH", raw, len(raw)-22)
        require(sig == b"PK\x05\x06" and disk == origin == comment == 0 and n == count and 1 <= count <= 96
                and directory+length+22 == len(raw), "Use a single plain ZIP with 1–96 entries and no comment")
        parts = {}
        seen = set()
        total = offset = 0
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            infos = archive.infolist()
            require(len(infos) == count, "Inconsistent ZIP directory count")
            for info in sorted(infos, key=lambda i: i.header_offset):
                require(info.header_offset == offset and info.filename == info.orig_filename,
                        "Unexpected local records or ZIP name")
                directory_entry = info.is_dir()
                name = _member_name(info.filename[:-1] if directory_entry else info.filename)
                require(name.casefold() not in seen, "Duplicate package member")
                seen.add(name.casefold())
                mode = (info.external_attr >> 16) & 0o170000
                require(mode in (0, 0o040000 if directory_entry else 0o100000),
                        "Only regular ZIP entries are supported")
                total += info.file_size
                require(info.file_size <= part_limits.get(name, _MAX_PART) and total <= expanded_limit and
                        info.file_size <= 120*max(info.compress_size, 1),
                        "ZIP exceeds local package size or compression limits" if part_limits else
                        "ZIP exceeds the 256 KiB entry, 768 KiB total or 120:1 compression limit")
                payload, offset = _unpack_member(raw, info)
                if directory_entry:
                    require(not payload, "Unexpected data in ZIP directory")
                    continue
                require(name in part_limits or name == "mimetype" or name.endswith((".xml", ".rels", ".rdf")) or
                        name.lower().endswith((".jpeg", ".jpg", ".png", ".gif", ".emf", ".wmf", ".bmp")) or
                        name.startswith("ppt/embeddings/") and name.endswith(".xlsx"),
                        "Unsupported package part. Use a plain document without executable attachments.")
                if name == "mimetype":
                    require(info.header_offset == 0 and info.compress_type == zipfile.ZIP_STORED,
                            "OpenDocument mimetype must be the first stored entry")
                parts[name] = payload
        require(offset == directory and parts, "Inconsistent ZIP layout")
        return parts
    except (zipfile.BadZipFile, zipfile.LargeZipFile, struct.error, binascii.Error, UnicodeError,
            zlib.error, OSError, NotImplementedError, OverflowError):
        require(False, "Supply a complete, unencrypted Office document as standard base64")


def _xml(payload, remaining):
    """Limit XML tree depth, node count and namespace expansion while parsing."""
    try:
        text = payload.decode("utf-8-sig")
        declaration = re.match(r"<\?xml\s+[^?]*\?>", text)
        if declaration:
            encoding = re.search(r"""\bencoding\s*=\s*['"]([^'"]+)['"]""", declaration.group(), re.I)
            require(not encoding or encoding[1].lower() in ("utf-8", "utf8"), "Only UTF-8 XML is supported")
        body = text[declaration.end():] if declaration else text
        require("\x00" not in text and "<?" not in body and not re.search(r"<!\s*(DOCTYPE|ENTITY)", text, re.I),
                "XML DTDs, entity declarations and processing instructions are disabled")
        parser = ET.XMLPullParser(events=("start", "end", "start-ns"))
        depth, root = 0, None
        for pos in range(0, len(text), 1024):
            parser.feed(text[pos:pos+1024])
            for event, node in parser.read_events():
                if event == "start-ns":
                    require(len(node[1]) <= 256, "XML namespace is too long")
                elif event == "start":
                    if root is None:
                        root = node
                    depth += 1
                    remaining[0] -= 1
                    require(depth <= 56 and remaining[0] >= 0 and len(node.tag) <= 384 and len(node.attrib) <= 96
                            and all(len(k) <= 384 and len(v) <= 8192 for k, v in node.attrib.items()),
                            "XML exceeds the package element, depth or attribute limits")
                    require(not node.tag.startswith("{http://www.w3.org/2001/XInclude}"),
                            "XInclude is unsupported")
                    require(not node.get("macro") and not node.get("action", "").lower().startswith("ppaction://macro")
                            and node.tag not in (_X+"externalReferences", _W+"altChunk", _P+"oleObj"),
                            "Macros, embedded objects and external references are unsupported")
                else:
                    depth -= 1
        parser.close()
        require(root is not None and depth == 0, "Incomplete XML")
        return root
    except (UnicodeError, ET.ParseError, LookupError):
        require(False, "Malformed UTF-8 XML in the document")


def _one(parent, tag, optional=False):
    nodes = parent.findall(tag)
    require(len(nodes) == 1 or optional and not nodes, "A required XML section is missing or duplicated")
    return nodes[0] if nodes else None


def _target(owner, path):
    """Normalize an internal OPC reference without using filesystem paths."""
    require(type(path) is str and len(path) <= 200 and not path.startswith("//"), "Invalid package relationship")
    parts = [] if path.startswith("/") else owner.split("/")[:-1]
    for segment in path.removeprefix("/").split("/"):
        if segment == "..":
            require(parts, "Relationship escapes package root")
            parts.pop()
        elif segment != ".":
            require(_MEMBER.fullmatch(segment), "Only internal package targets are supported")
            parts.append(segment)
    return _member_name("/".join(parts))


class _Package:
    def __init__(self, data, **limits):
        self.parts = _unpack(data, **limits)
        remaining = [24000]
        # Check even unused XML parts. Never follow nested archives or links.
        self.xml = {name: _xml(body, remaining) for name, body in self.parts.items()
                    if name.endswith((".xml", ".rels", ".rdf"))}
        self.links = {}

    def root(self, part, tag):
        require(part in self.xml and self.xml[part].tag == tag, "Missing or unsupported Office document part")
        return self.xml[part]

    def office(self, kind):
        require("mimetype" not in self.parts and "META-INF/manifest.xml" not in self.parts,
                "Mixed Office package formats are unsupported")
        types = self.root("[Content_Types].xml", _TYPE+"Types")
        overrides = {}
        for item in types:
            mime = item.get("ContentType", "")
            require(mime and not any(x in mime.lower() for x in ("macro", "vba", "activex", "oleobject")),
                    "Active content types are unsupported")
            if item.tag == _TYPE+"Override":
                part = item.get("PartName", "")
                require(part.startswith("/") and part[1:] in self.parts and part[1:] not in overrides,
                        "Invalid content type override")
                overrides[part[1:]] = mime
            else:
                require(item.tag == _TYPE+"Default", "Unsupported content types manifest")
        for name in self.xml:
            if not name.endswith(".rels"):
                continue
            folder, marker, tail = name.rpartition("_rels/")
            require(marker and (not folder or folder.endswith("/")) and "/" not in tail,
                    "Invalid package relationships part")
            owner = folder+tail[:-5]
            require((not owner or owner in self.parts) and owner not in self.links, "Unknown relationship owner")
            links = self.links[owner] = {}
            for rel in self.root(name, _REL+"Relationships"):
                label = rel.get("Id")
                relation = rel.get("Type", "")
                require(rel.tag == _REL+"Relationship" and label and label not in links and relation
                        and rel.get("TargetMode", "Internal") == "Internal"
                        and not any(t in relation.lower() for t in ("externallink", "vbaproject", "oleobject",
                                                                   "activex", "attachedtemplate", "macro")),
                        "Unsupported, external or duplicate relationship")
                part = _target(owner, rel.get("Target"))
                require(part in self.parts, "Broken package relationship")
                links[label] = (relation, part)
        main = self.link("", "officeDocument")
        require(overrides.get(main) == _OFFICE_MIME+kind+".main+xml", "Document is of a different or unsupported type")
        return main

    def link(self, owner, kind, label=None, optional=False):
        links = self.links.get(owner, {})
        paths = [part for key, (relation, part) in links.items()
                 if (label is None or key == label) and relation == _OFFICE+"/"+kind]
        require(len(paths) == 1 or optional and not paths, "Missing or ambiguous "+kind+" relationship")
        return paths[0] if paths else None

    def opendocument(self, kind):
        require("[Content_Types].xml" not in self.parts and not any(k.endswith(".rels") for k in self.parts),
                "Mixed Office package formats are unsupported")
        mime = _OD_MIME+kind
        require(self.parts.get("mimetype") == mime.encode(), "OpenDocument type mismatch")
        manifest = self.root("META-INF/manifest.xml", _M+"manifest")
        entries = {x.get(_M+"full-path"): x.get(_M+"media-type") for x in manifest.findall(_M+"file-entry")}
        require(len(entries) == len(manifest.findall(_M+"file-entry")) and
                entries.get("/") == mime and entries.get("content.xml") == "text/xml",
                "Incomplete OpenDocument manifest")
        for root in self.xml.values():
            for node in root.iter():
                require(node.tag not in (_M+"encryption-data", _O+"script") and
                        not node.tag.startswith("{"+_ODNS+"script:") and
                        not (node.tag == _O+"scripts" and len(node)), "Encryption and scripts are unsupported")
                href = node.get("{http://www.w3.org/1999/xlink}href")
                require(href is None or href.startswith("#") or href.removeprefix("./") in self.parts,
                        "External OpenDocument links are unsupported")
        root = self.root("content.xml", _O+"document-content")
        return _one(_one(root, _O+"body"), _O+kind)


# Fixed writer inputs produce real packages with stable timestamps. They also
# exercise compatibility between the portable writers and readers in capsules.
_SAMPLE = dict(headers=["Site", "Count"], rows=[["Bay", 12], ["Hill", 0]])
_EXPECT = dict(sheet="Data", sheets=["Data"], headers=_SAMPLE["headers"], rows=_SAMPLE["rows"],
               cells={"A1": "Site", "B1": "Count", "A2": "Bay", "B2": 12, "A3": "Hill", "B3": 0})


def _example(writer, **kwargs):
    return {"data": writer(**kwargs)["file"]["base64"]}


def _integer(text, limit, minimum=1):
    require(text and re.fullmatch("[0-9]{1,8}", text) and minimum <= int(text) <= limit,
            "Invalid or excessive index or repetition count")
    return int(text)


def _number(text):
    require(text and len(text) <= 64 and
            re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[Ee][+-]?[0-9]+)?", text),
            "Invalid numeric cell")
    value = float(text)
    require(math.isfinite(value) and abs(value) <= 10**12, "Use finite numeric cells up to 1e12")
    return int(value) if value.is_integer() else value


def _boolean(text):
    require(text in ("true", "false", "1", "0"), "Invalid Boolean cell")
    return text in ("true", "1")


def _select(names, sheet):
    require(1 <= len(names) <= 96 and all(n and len(n) <= 128 for n in names)
            and len(set(names)) == len(names), "Missing, invalid or duplicate worksheet names")
    require(not sheet or sheet in names, "No worksheet with that name")
    return names.index(sheet) if sheet else 0


def _address(row, col):
    label = ""
    while col:
        col, letter = divmod(col-1, 26)
        label = chr(65+letter)+label
    return label+str(row)


class _Grid:
    """Keep the rectangular cache separate from the sheet.calculate inputs."""
    def __init__(self):
        self.height = self.width = self.formula_count = self.uncached = 0
        self.values = {}
        self.cells = {}
        self.budget = MAX_RESULT

    def size(self, row, col):
        self.height = max(self.height, row)
        self.width = max(self.width, col)
        require(max(self.height, self.width) <= 512 and self.height*self.width <= 4096,
                "Use a sheet within 512 rows, 512 columns and 4096 cells including gaps")

    def put(self, row, col, value, is_formula, expression=None):
        self.size(row, col)
        if is_formula:
            self.formula_count += 1
            self.uncached += value is None
        if type(value) is str:
            self.budget -= len(value)
        if expression:
            self.budget -= len(expression)
        require(self.budget >= 0, "Too much expanded cell text")
        self.values[row, col] = value
        # Escape both formula markers and the escape character itself. The
        # raw headers and rows always contain unmodified stored values.
        if expression:
            value = "="+expression
        elif type(value) is str and value.startswith(("=", "'")):
            value = "'"+value
        self.cells[_address(row, col)] = value

    def result(self, names, index, header):
        rows = [[self.values.get((r, c)) for c in range(1, self.width+1)]
                for r in range(1, self.height+1)]
        headers = rows.pop(0) if header and rows else []
        return dict(sheet=names[index], sheets=names, headers=headers, rows=rows, cells=self.cells,
                    row_count=len(rows), columns=self.width, formula_count=self.formula_count,
                    uncached_count=self.uncached)


def _xlsx_string(text):
    # SpreadsheetML escapes UTF-16 units, including a literal escape prefix.
    # Substitute once so that "_x005F_x000A_" remains the literal "_x000A_".
    result = re.sub(r"_[xX]([0-9A-Fa-f]{4})_", lambda m: chr(int(m[1], 16)), text)
    return result.encode("utf-16-le", "surrogatepass").decode("utf-16-le")


def _rich(node):
    # Omit phonetic annotations and concatenate formatted runs in source order.
    chunks = []
    for item in node:
        if item.tag == _X+"t":
            chunks.append(_xlsx_string(item.text or ""))
        elif item.tag == _X+"r":
            chunks.extend(_xlsx_string(t.text or "") for t in item.findall(_X+"t"))
    return "".join(chunks)


def _xlsx_value(cell, strings):
    kind = cell.get("t", "n")
    raw = _one(cell, _X+"v", True)
    inline = _one(cell, _X+"is", True)
    require(kind in ("n", "b", "s", "str", "inlineStr", "d", "e") and
            (inline is None or kind == "inlineStr") and (raw is None or kind != "inlineStr"),
            "Unsupported spreadsheet cell type")
    if inline is not None:
        return _rich(inline)
    if raw is None or raw.text is None:
        return "" if kind == "str" and raw is not None else None
    if kind == "s":
        return strings[_integer(raw.text, len(strings)-1, 0)]
    if kind == "b":
        return _boolean(raw.text)
    if kind == "n":
        return _number(raw.text)
    return _xlsx_string(raw.text)


@tool("doc.xlsx_read",
      "Read a small Excel XLSX from raw base64 data. Choose sheet by name, default first. "
      "Return typed headers and rows from stored values. Set formulas=true for stored formula text in cells only. "
      "No calculation. The 32 KiB JSON limit allows just under 24 KiB of file data.",
      _example(xlsx_create, **_SAMPLE), _EXPECT)
def xlsx_read(data: str, sheet: str = "", header: bool = True, formulas: bool = False):
    package = _Package(data)
    book = package.office("spreadsheetml.sheet")
    workbook = package.root(book, _X+"workbook")
    sheets = _one(workbook, _X+"sheets").findall(_X+"sheet")
    names = [_xlsx_string(node.get("name", "")) for node in sheets]
    require(len(set(n.casefold() for n in names)) == len(names), "Duplicate Excel worksheet names")
    index = _select(names, sheet)
    paths = [package.link(book, "worksheet", node.get(_R+"id", "")) for node in sheets]
    require(len(set(paths)) == len(paths), "Duplicate worksheet reference")
    tab = package.root(paths[index], _X+"worksheet")
    string_part = package.link(book, "sharedStrings", optional=True)
    strings = [] if not string_part else [_rich(si) for si in package.root(string_part, _X+"sst").findall(_X+"si")]
    grid = _Grid()
    row = 0
    for line in _one(tab, _X+"sheetData").findall(_X+"row"):
        row = _integer(line.get("r", str(row+1)), 512, row+1)
        grid.size(row, 0)
        col = 0
        for cell in line.findall(_X+"c"):
            ref = cell.get("r")
            if ref is None:
                col += 1
            else:
                coord = re.fullmatch(r"([A-Za-z]{1,3})([1-9][0-9]{0,6})", ref)
                require(coord and int(coord[2]) == row, "Cell address does not match row")
                pos = 0
                for ch in coord[1].upper():
                    pos = pos*26+ord(ch)-64
                require(pos > col, "Duplicate or unordered cell address")
                col = pos
            formula = _one(cell, _X+"f", True)
            expression = formula.text if formulas and formula is not None else None
            grid.put(row, col, _xlsx_value(cell, strings), formula is not None, expression)
    return grid.result(names, index, header)


def _od_text(node, budget):
    """Decode ODF inline whitespace without expanding unbounded text:s runs."""
    chunks = []
    def walk(item):
        chunks.append(item.text or "")
        for child in item:
            if child.tag == _T+"s":
                count = _integer(child.get(_T+"c", "1"), budget[0])
                budget[0] -= count
                chunks.append(" "*count)
            elif child.tag in (_T+"tab", _T+"line-break"):
                chunks.append("\t" if child.tag == _T+"tab" else "\n")
            elif child.tag not in (_O+"annotation", _T+"note"):
                walk(child)
            chunks.append(child.tail or "")
    walk(node)
    return "".join(chunks)


def _ods_value(cell, budget):
    kind = cell.get(_O+"value-type")
    if cell.tag == _B+"covered-table-cell" or kind == "void":
        return None
    if kind in ("float", "currency", "percentage"):
        return _number(cell.get(_O+"value"))
    if kind == "boolean":
        return _boolean(cell.get(_O+"boolean-value"))
    if kind in ("date", "time"):
        value = cell.get(_O+kind+"-value")
        require(value, "Missing stored date or time")
        return value
    require(kind in ("string", None), "Unsupported OpenDocument cell type")
    if _O+"string-value" in cell.attrib:
        return cell.get(_O+"string-value")
    paras = cell.findall(_T+"p")
    return "\n".join(_od_text(p, budget) for p in paras) if kind or paras else None


def _ods_lines(table):
    for item in table:
        if item.tag == _B+"table-row":
            yield item
        elif item.tag in (_B+"table-header-rows", _B+"table-row-group", _B+"table-rows"):
            yield from _ods_lines(item)


@tool("doc.ods_read",
      "Read a small OpenDocument ODS from raw base64 data. Choose sheet by name, default first. "
      "Return typed headers, rows and A1 cells from stored values only. No calculation.",
      _example(ods_create, **_SAMPLE), _EXPECT)
def ods_read(data: str, sheet: str = "", header: bool = True):
    tables = _Package(data).opendocument("spreadsheet").findall(_B+"table")
    names = [node.get(_B+"name") for node in tables]
    index = _select(names, sheet)
    grid = _Grid()
    budget = [MAX_RESULT]
    row = 0
    for line in _ods_lines(tables[index]):
        height = _integer(line.get(_B+"number-rows-repeated", "1"), 512-row)
        grid.size(row+height, 0)
        col = 0
        for cell in line:
            if cell.tag not in (_B+"table-cell", _B+"covered-table-cell"):
                continue
            width = _integer(cell.get(_B+"number-columns-repeated", "1"), 512-col)
            grid.size(row+height, col+width)
            value = _ods_value(cell, budget)
            for r in range(row+1, row+height+1):
                for c in range(col+1, col+width+1):
                    grid.put(r, c, value, _B+"formula" in cell.attrib)
            col += width
        row += height
    return grid.result(names, index, header)


def _paragraphs(root, tags, skip=()):
    for node in root:
        if node.tag in tags:
            yield node
        elif node.tag not in skip:
            yield from _paragraphs(node, tags, skip)


def _document(paragraphs, headings):
    return dict(text="\n".join(paragraphs), paragraphs=paragraphs, paragraph_count=len(paragraphs),
                headings=headings)


@tool("doc.odt_read",
      "Extract OpenDocument ODT body text, paragraphs and headings from raw base64 data. "
      "Preserve inline spacing, tabs and line breaks.",
      _example(odt_create, sections={"Survey": "Site A.\nSite B."}),
      {"headings": ["Survey"], "paragraphs": ["Survey", "Site A.", "Site B."], "text": "Survey\nSite A.\nSite B."})
def odt_read(data: str):
    body = _Package(data).opendocument("text")
    paragraphs, headings, budget = [], [], [MAX_RESULT]
    for p in _paragraphs(body, (_T+"h", _T+"p"), (_O+"annotation", _T+"tracked-changes")):
        value = _od_text(p, budget)
        paragraphs.append(value)
        if p.tag == _T+"h":
            headings.append(value)
    return _document(paragraphs, headings)


def _runs(paragraph, namespace):
    pieces = []
    for node in paragraph.iter():
        if node.tag == namespace+"t":
            pieces.append(node.text or "")
        elif node.tag in (namespace+"br", namespace+"cr"):
            pieces.append("\n")
        elif node.tag == namespace+"tab":
            pieces.append("\t")
        elif node.tag == _W+"noBreakHyphen":
            pieces.append("\u2011")
    return "".join(pieces)


@tool("doc.docx_read",
      "Extract Word DOCX body paragraphs, styled headings and plain text from raw base64 data. "
      "Includes paragraphs in tables, preserving tabs and line breaks.",
      _example(docx_create, title="Field notes", paragraphs=["Site A", "High tide."]),
      {"paragraphs": ["Field notes", "Site A", "High tide."], "text": "Field notes\nSite A\nHigh tide."})
def docx_read(data: str):
    package = _Package(data)
    main = package.office("wordprocessingml.document")
    body = _one(package.root(main, _W+"document"), _W+"body")
    paragraphs, headings = [], []
    for p in _paragraphs(body, (_W+"p",), (_W+"del", _W+"moveFrom")):
        value = _runs(p, _W)
        paragraphs.append(value)
        style = p.find(_W+"pPr/"+_W+"pStyle")
        if style is not None and re.fullmatch(r"heading\s*[1-9]", style.get(_W+"val", ""), re.I):
            headings.append(value)
    return _document(paragraphs, headings)


def _slide_text(root, notes=False):
    tree = _one(_one(root, _P+"cSld"), _P+"spTree")
    title, paragraphs = "", []
    for shape in _paragraphs(tree, (_P+"sp", _P+"graphicFrame", _P+"cxnSp")):
        placeholder = shape.find(".//"+_P+"ph")
        kind = placeholder.get("type") if placeholder is not None else None
        if notes and kind in ("sldNum", "dt", "ftr", "hdr", "sldImg"):
            continue
        lines = [_runs(p, _A) for p in shape.iter(_A+"p")]
        if kind in ("title", "ctrTitle") and not title:
            title = "\n".join(lines)
        paragraphs.extend(lines)
    return title, paragraphs


@tool("doc.pptx_read",
      "Read a small PowerPoint PPTX from raw base64 data in presentation order. "
      "Extract titles, shape and table text and separate speaker notes. No media or chart rendering.",
      _example(pptx_create, title="Harbour", slides=[["Weather", "Calm"]]),
      {"slide_count": 2, "slides": [{"title": "Harbour", "text": "Harbour"},
                                    {"title": "Weather", "paragraphs": ["Weather", "02  /  02", "01", "Calm"]}]})
def pptx_read(data: str):
    package = _Package(data)
    main = package.office("presentationml.presentation")
    deck = package.root(main, _P+"presentation")
    ids = _one(deck, _P+"sldIdLst").findall(_P+"sldId")
    require(len(ids) <= 96, "Too many slides")
    slides, seen = [], set()
    for node in ids:
        part = package.link(main, "slide", node.get(_R+"id", ""))
        require(part not in seen, "Duplicate slide")
        seen.add(part)
        title, paragraphs = _slide_text(package.root(part, _P+"sld"))
        note = package.link(part, "notesSlide", optional=True)
        notes = ""
        if note:
            require(note not in seen, "Duplicate notes")
            seen.add(note)
            notes = "\n".join(_slide_text(package.root(note, _P+"notes"), True)[1])
        slides.append(dict(number=len(slides)+1, title=title, text="\n".join(paragraphs),
                           paragraphs=paragraphs, notes=notes))
    return dict(slides=slides, slide_count=len(slides), text="\n\n".join(s["text"] for s in slides))
