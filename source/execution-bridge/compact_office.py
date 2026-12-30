"""Read-only local admission for small OOXML files with bulky stock templates.

This module is deliberately outside the route registry and portable tool
capsules. It never writes files, follows links, renders media or runs formulas.
The compact package is an input for Pocket's existing content readers only.
"""
import base64
import hashlib
import re
import xml.etree.ElementTree as ET

from lab_core import MAX_RESULT, Refused, canonical, require
from lab_files import _pack
import lab_readers as reader
from local_office import MAX_PACKAGE

MAX_SOURCE = 45 * 1024
_MAIN = {
    "docx": ("wordprocessingml.document", reader._W + "document"),
    "pptx": ("presentationml.presentation", reader._P + "presentation"),
    "xlsx": ("spreadsheetml.sheet", reader._X + "workbook"),
}
_STYLE_PARTS = {"word/styles.xml": 512*1024, "word/stylesWithEffects.xml": 512*1024}
_PRINTER = "ppt/printerSettings/printerSettings1.bin"
# Only these unmodified, opaque defaults from the python-docx and python-pptx
# templates can be discarded. No general binary or embedded archive handler.
_STOCK = {
    ("pptx", _PRINTER): "d7768f87e07d29634782e448ece1cddd05a52b9499254222b1190bc8f6dc579e",
    ("pptx", "docProps/thumbnail.jpeg"): "116f9aa8ea038e39ef47ee99a23592ab569cf77feafecd0a30e222369e931d25",
    ("docx", "docProps/thumbnail.jpeg"): "96367138dc44ce09bf2c8f0f8e49348a1478d2c5c0af69bbc2bbc38b63cdcead",
}
_OFFICE = reader._OFFICE + "/"
_MIME = reader._OFFICE_MIME
_PACKAGE = "application/vnd.openxmlformats-package."
_DEFAULTS = {
    "xml": "application/xml",
    "rels": _PACKAGE + "relationships+xml",
    "jpeg": "image/jpeg",
    "bin": _MIME + "presentationml.printerSettings",
    # The Pocket writer declares this default even on decks with no charts.
    # Actual embedded packages are refused.
    "xlsx": _MIME + "spreadsheetml.sheet",
}
_SPECIAL = {
    reader._PACKAGE + "relationships/metadata/core-properties": "core",
    reader._PACKAGE + "relationships/metadata/thumbnail": "thumbnail",
    "http://schemas.microsoft.com/office/2007/relationships/stylesWithEffects": "stylesWithEffects",
}
# Relationship role -> expected content type and root element. The relationship
# tree authorizes each template part, even one omitted from the compact package.
_COMMON = {
    "core": (_PACKAGE+"core-properties+xml", "{"+reader._PACKAGE+"metadata/core-properties}coreProperties"),
    "extended-properties": (_MIME+"extended-properties+xml",
                            "{http://schemas.openxmlformats.org/officeDocument/2006/extended-properties}Properties"),
    "thumbnail": ("image/jpeg", None),
    "theme": (_MIME+"theme+xml", reader._A+"theme"),
}
_WORD = {key: (_MIME+"wordprocessingml."+key+"+xml", reader._W+tag) for key, tag in (
    ("styles", "styles"), ("settings", "settings"), ("webSettings", "webSettings"),
    ("numbering", "numbering"), ("fontTable", "fonts"))}
_WORD.update({
    "stylesWithEffects": ("application/vnd.ms-word.stylesWithEffects+xml", reader._W+"styles"),
    "customXml": ("application/xml", "{http://schemas.openxmlformats.org/officeDocument/2006/bibliography}Sources"),
    "customXmlProps": (_MIME+"customXmlProperties+xml",
                       "{http://schemas.openxmlformats.org/officeDocument/2006/customXml}datastoreItem"),
})
_SLIDES = {key: (_MIME+"presentationml."+key+"+xml", reader._P+tag) for key, tag in (
    ("slide", "sld"), ("notesSlide", "notes"), ("notesMaster", "notesMaster"), ("slideMaster", "sldMaster"),
    ("slideLayout", "sldLayout"), ("presProps", "presentationPr"), ("viewProps", "viewPr"))}
_SLIDES.update({"tableStyles": (_MIME+"presentationml.tableStyles+xml", reader._A+"tblStyleLst"),
                "printerSettings": (_DEFAULTS["bin"], None)})
_BOOK = {key: (_MIME+"spreadsheetml."+key+"+xml", reader._X+tag) for key, tag in (
    ("worksheet", "worksheet"), ("sharedStrings", "sst"), ("styles", "styleSheet"))}
_PARTS = {"docx": _WORD, "pptx": _SLIDES, "xlsx": _BOOK}
_LINKS = {
    "root": {"officeDocument", "core", "extended-properties", "thumbnail"},
    "docx": {"styles", "stylesWithEffects", "theme", "settings", "webSettings", "numbering", "fontTable", "customXml"},
    "customXml": {"customXmlProps"},
    "pptx": {"slide", "slideMaster", "notesMaster", "theme", "tableStyles", "printerSettings", "presProps", "viewProps"},
    "slide": {"slideLayout", "notesSlide"},
    "notesSlide": {"slide", "notesMaster"},
    "slideMaster": {"theme", "slideLayout"},
    "slideLayout": {"slideMaster"},
    "notesMaster": {"theme"},
    "xlsx": {"worksheet", "sharedStrings", "styles", "theme"},
}
_CONTENT = {"officeDocument", "slide", "notesSlide", "worksheet", "sharedStrings"}


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _entries(root):
    require(not root.attrib and not (root.text or "").strip(), "Invalid package control XML")
    for entry in root:
        require(not len(entry) and not (entry.text or "").strip() and not (entry.tail or "").strip(),
                "Invalid nested package control record")
        yield entry


def _manifest(package):
    defaults, overrides = {}, {}
    for entry in _entries(package.xml["[Content_Types].xml"]):
        if entry.tag == reader._TYPE+"Default":
            ext = entry.get("Extension", "")
            require(set(entry.attrib) == {"Extension", "ContentType"} and ext not in defaults
                    and entry.get("ContentType") == _DEFAULTS.get(ext), "Invalid Office default content type")
            defaults[ext] = entry.get("ContentType")
        else:
            require(set(entry.attrib) == {"PartName", "ContentType"}
                    and entry.get("PartName") != "/[Content_Types].xml", "Invalid Office content declaration")
            overrides[entry.get("PartName")[1:]] = entry.get("ContentType")
    types = {}
    for name in package.parts:
        if name != "[Content_Types].xml":
            types[name] = overrides.get(name, defaults.get(name.rsplit(".", 1)[-1]))
    return types


def _role(uri):
    if uri in _SPECIAL:
        return _SPECIAL[uri]
    role = uri.removeprefix(_OFFICE)
    require(uri.startswith(_OFFICE) and role not in _SPECIAL.values(), "Unsupported Office relationship type")
    return role


def _links(package, kind, types):
    expected = {**_COMMON, **_PARTS[kind], "officeDocument": (_MIME+_MAIN[kind][0]+".main+xml", _MAIN[kind][1])}
    # First check all sidecars, including those on unused template components.
    for name, root in package.xml.items():
        if not name.endswith(".rels"):
            continue
        require(types[name] == _DEFAULTS["rels"] and len(root), "Invalid relationships part")
        for entry in _entries(root):
            require(set(entry.attrib) <= {"Type", "Id", "Target", "TargetMode"}
                    and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.-]{0,127}", entry.get("Id", "")),
                    "Invalid relationship entry")
    roles = {"": "root"}
    pending = [""]
    while pending:
        owner = pending.pop()
        parent = roles[owner]
        for uri, part in package.links.get(owner, {}).values():
            role = _role(uri)
            require(role in _LINKS.get(kind if parent == "officeDocument" else parent, ())
                    and role in expected, "Unsupported Office component or relationship owner")
            if part in roles:
                require(roles[part] == role, "Conflicting component roles")
                continue
            mime, tag = expected[role]
            if part in _STYLE_PARTS:
                require(kind == "docx" and part == "word/"+role+".xml", "Unexpected style component")
            require(types.get(part) == mime, "Component does not match its declared content type")
            if tag:
                require(part.endswith(".xml"), "Office XML part expected")
                package.root(part, tag)
            else:
                require(_STOCK.get((kind, part)) == _sha(package.parts[part])
                        and (part == _PRINTER) == (role == "printerSettings"),
                        "Use a document without custom binary attachments or media")
            roles[part] = role
            pending.append(part)
    require(set(package.links) <= roles.keys() and all(
        name == "[Content_Types].xml" or name.endswith(".rels") or name in roles
        for name in package.parts), "Unreferenced or unsupported Office part")
    return roles


_FORBIDDEN = set("""
activeX altChunk attachedTemplate control controls ddeLink ddeLinks externalLink externalReferences
fldSimple fldChar hyperlink hlinkClick hlinkHover instrText delInstrText macro object oleObj oleObject
queryTable script webExtension webPublishItems
""".lower().split())
_EXTERNAL = re.compile(r"\[|\]|[|\\]|(?:https?|file|ftp|mailto|javascript):|"
                       r"\b(?:CALL|DDE|EXEC|HYPERLINK|REGISTER(?:\.ID)?|RTD|WEBSERVICE)\s*\(", re.I)


def _inspect_xml(package, roles):
    """Check potentially active and external content before any parts are removed."""
    for path, root in package.xml.items():
        if path not in roles:
            continue
        links = package.links.get(path, {})
        for node in root.iter():
            local = node.tag.rsplit("}", 1)[-1].lower()
            require(local not in _FORBIDDEN, "Fields, active markup and links are unsupported")
            if local in ("f", "formula", "formula1", "formula2", "definedname"):
                require(not len(node) and not _EXTERNAL.search(node.text or ""),
                        "External or unsupported spreadsheet references")
            for attr, value in node.attrib.items():
                key = attr.rsplit("}", 1)[-1].lower()
                require(key not in ("action", "macro", "href", "src", "link", "sourcefile", "url"),
                        "Active content or linked data is unsupported")
                if attr.startswith(reader._R):
                    require(attr == reader._R+"id" and value in links, "Invalid Office relationship reference")
                schema_uri = key == "uri" and value in (
                    "http://schemas.microsoft.com/office/word",
                    "http://schemas.openxmlformats.org/officeDocument/2006/bibliography",
                    "http://schemas.openxmlformats.org/drawingml/2006/table")
                if not schema_uri:
                    require(not re.match(r"(?:[a-z][\w+.-]*:/{1,2}|file:|mailto:|javascript:|\\\\|//)",
                                         value.strip(), re.I), "External Office link")


def _ordered_parts(package, kind, main, roles):
    """Check the full ordered sheet/slide lists, including every notes part."""
    if kind == "docx":
        return
    book = package.xml[main]
    sheet = kind == "xlsx"
    tag = reader._X+"sheet" if sheet else reader._P+"sldId"
    role = "worksheet" if sheet else "slide"
    entries = reader._one(book, tag+("s" if sheet else "Lst"))
    ids = [item.get("sheetId" if sheet else "id", "") for item in entries.findall(tag)]
    require(len(ids) == len(entries) and all(re.fullmatch("[1-9][0-9]{0,9}", i) for i in ids)
            and len(set(ids)) == len(ids), "Invalid or duplicate sheet or slide ID")
    listed = [package.link(main, role, item.get(reader._R+"id", "")) for item in entries.findall(tag)]
    require(listed and len(listed) == len(set(listed))
            and set(listed) == {name for name in roles if roles[name] == role},
            "Incomplete or duplicate sheet or slide list")
    if not sheet:
        notes = set()
        for slide in listed:
            note = package.link(slide, "notesSlide", optional=True)
            if note:
                require(note not in notes and package.link(note, "slide", optional=True) in (None, slide),
                        "Inconsistent speaker notes")
                notes.add(note)
        require(notes == {name for name in roles if roles[name] == "notesSlide"}, "Orphan speaker notes")


def _strip(package, main, kind, roles):
    """Keep reader content byte-for-byte, omitting non-content relationships."""
    keep = {name for name in roles if roles[name] in _CONTENT}
    parts = {name: package.parts[name] for name in sorted(keep)}
    if kind == "pptx":
        deck = package.xml[main]
        for child in list(deck):
            if child.tag in (reader._P+"sldMasterIdLst", reader._P+"notesMasterIdLst", reader._P+"handoutMasterIdLst"):
                deck.remove(child)
        parts[main] = ET.tostring(deck, encoding="utf-8")
    for owner in keep:
        for node in package.xml[owner].iter():
            rid = node.get(reader._R+"id")
            require(not rid or package.links[owner][rid][1] in keep, "Content depends on a removed component")
    manifest = package.xml["[Content_Types].xml"]
    for item in list(manifest):
        if item.tag == reader._TYPE+"Override":
            drop = item.get("PartName")[1:] not in keep
        else:
            drop = item.get("Extension") not in ("xml", "rels")
        if drop:
            manifest.remove(item)
    parts["[Content_Types].xml"] = ET.tostring(manifest, encoding="utf-8")
    for name, root in package.xml.items():
        if not name.endswith(".rels"):
            continue
        folder, _, leaf = name.rpartition("_rels/")
        owner = folder + leaf[:-5]
        if owner and owner not in keep:
            continue
        for rel in list(root):
            if package.links[owner][rel.get("Id")][1] not in keep:
                root.remove(rel)
        if len(root):
            parts[name] = ET.tostring(root, encoding="utf-8")
    return parts


def _readback(kind, data):
    # Use the unchanged public reader bounds on the final package. Every Excel
    # sheet must fit the supported grid and content budgets, including hidden ones.
    read = {"xlsx": reader.xlsx_read, "pptx": reader.pptx_read, "docx": reader.docx_read}[kind]
    result = read(data)
    require(len(canonical(result)) <= MAX_RESULT, "Office reader output exceeds its content limit")
    if kind == "xlsx":
        for sheet in result["sheets"]:
            full = read(data, sheet=sheet, formulas=True)
            require(len(canonical(full)) <= MAX_RESULT, "A worksheet exceeds the reader content limit")


def compact(kind: str, raw: bytes) -> dict:
    """Validate one original package and return compact reader input plus provenance."""
    require(type(kind) is str and kind in _MAIN and type(raw) is bytes and 0 < len(raw) <= MAX_SOURCE,
            "Supply a DOCX, PPTX or XLSX package up to 45 KiB")
    limits = _STYLE_PARTS if kind == "docx" else {_PRINTER: 9395} if kind == "pptx" else {}
    expanded = 1024*1024 if kind == "docx" else reader._MAX_EXPANDED
    try:
        package = reader._Package(base64.b64encode(raw).decode("ascii"), encoded_limit=4*((MAX_SOURCE+2)//3),
                                  expanded_limit=expanded, part_limits=limits)
        main = package.office(_MAIN[kind][0])
        types = _manifest(package)
        roles = _links(package, kind, types)
        require(sum(len(value) for name, value in package.parts.items()
                    if name not in limits) <= reader._MAX_EXPANDED, "Office content exceeds the expansion limit")
        _inspect_xml(package, roles)
        _ordered_parts(package, kind, main, roles)
        parts = _strip(package, main, kind, roles)
        removed = len(set(package.parts) - parts.keys())
        output = raw if not removed and len(raw) <= MAX_PACKAGE else _pack(parts)
        require(len(output) <= MAX_PACKAGE, "Reader content exceeds 23 KiB. Use a smaller document.")
        data = base64.b64encode(output).decode("ascii")
        _readback(kind, data)
    except Refused:
        raise
    except (ValueError, TypeError, UnicodeError, KeyError, IndexError, OverflowError, RecursionError):
        raise Refused("Unsupported or malformed Office package") from None
    notices = ["Content-only import. Keep the original file for layout, formatting and editing."]
    if removed:
        notices.append("Template and metadata parts were omitted after checking the source package.")
    if kind == "xlsx":
        notices.append("Stored spreadsheet values may be stale. No formulas were evaluated.")
    return dict(data=data, source_sha256=_sha(raw), source_bytes=len(raw),
                compact_sha256=_sha(output), compact_bytes=len(output), removed_parts=removed, notices=notices)
