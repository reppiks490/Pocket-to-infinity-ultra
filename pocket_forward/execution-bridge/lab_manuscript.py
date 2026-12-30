"""Pocket manuscripts. Deterministic small-document publishing, with no resource fetches.

Supported Markdown subset: ATX headings, paragraphs, simple unordered lists,
one-line block quotes, triple-backtick fences, single-level *emphasis*,
**bold** and inline code. Links, images, raw HTML and unknown markup stay
literal. No resource references or user code are activated. Sections are a
list of {title, level, blocks}, each block a [kind, text] pair. Section and
block numbers in editorial reports are one-based.
"""
import base64
from collections import Counter
import hashlib
import math
import re
from textwrap import wrap

from lab_core import tool, artifact, require, canonical, MAX_INPUT
from lab_files import _esc, _pack, _OO, _OFFICE, _XML, _WORD

_EXAMPLE = """# A field guide to night
Keep a **night journal** to notice how the sky changes.

## A dark horizon
> Let your eyes adjust.

- Face away from streetlights.
- Draw the horizon before adding stars.

## A second visit
Return to the *same place* in a week. Record the date in your journal.

```text
Date | Time | Sky
```
"""
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")
_HEAD = re.compile(r"^(#{1,6})[ \t]+(.+)$")
_INLINE = re.compile(r"`([^`\n]+)`|\*\*([^*\n]+)\*\*|\*([^*\n]+)\*")
_WORDS = re.compile(r"[^\W_]+(?:[’'-][^\W_]+)*")
_STOP = set("the and then while with into from that these this have like your you its their his her for our are but had".split())


def _validate(sections):
    require(type(sections) is list and 1 <= len(sections) <= 64,
            "Choose 1–64 sections")
    count = 0
    for s in sections:
        require(type(s) is dict and s.keys() == {"title", "level", "blocks"}
                and type(s["level"]) is int and 1 <= s["level"] <= 6
                and type(s["title"]) is str and s["title"].strip()
                and len(s["title"]) <= 160 and not re.search(r"[\r\n]", s["title"])
                and not _CONTROL.search(s["title"]) and type(s["blocks"]) is list,
                "Use level 1–6 and a one-line title of up to 160 characters")
        count += len(s["blocks"])
        require(count <= 360, "Keep the manuscript under 361 blocks")
        for block in s["blocks"]:
            require(type(block) is list and len(block) == 2 and
                    block[0] in ("p", "li", "quote", "code") and type(block[1]) is str
                    and (block[0] == "code" or block[1].strip()) and not _CONTROL.search(block[1]),
                    "Use [kind, text] pairs for p, li, quote or code")
    require(len(canonical({"sections": sections})) <= MAX_INPUT-192,
            "Split the text into shorter chapters for the 32 KiB workflow input limit")


@tool("manuscript.read", "Parse Markdown into structured sections with headings, paragraphs, bullets, "
      "quotes and fenced code. Unsupported markup stays literal. Up to 64 sections and 360 blocks.",
      {"text": _EXAMPLE}, {"title": "A field guide to night", "section_count": 3, "block_count": 6})
def read(text: str):
    require(text.strip() and not _CONTROL.search(text) and len(text.encode()) <= MAX_INPUT,
            "Choose a short UTF-8 Markdown text without control characters")
    sections, para = [], []
    code = None

    def add(kind, value):
        if not sections:
            sections.append({"title": "Untitled", "level": 1, "blocks": []})
        sections[-1]["blocks"].append([kind, value])

    def flush():
        if para:
            add("p", " ".join(para))
            para.clear()

    source = text.removeprefix("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    for line in source.split("\n"):
        if code is not None:
            if line.strip() == "```":
                add("code", "\n".join(code))
                code = None
            else:
                code.append(line)
            continue
        stripped = line.strip()
        h = _HEAD.fullmatch(stripped)
        marker = re.fullmatch(r"([-+*>])\s+(.+)", stripped)
        if not stripped or marker or h or re.fullmatch(r"```[^`]*", stripped):
            flush()
            if h:
                sections.append({"title": h[2], "level": len(h[1]), "blocks": []})
            elif marker:
                add("quote" if marker[1] == ">" else "li", marker[2])
            elif stripped:
                code = []
        else:
            para.append(stripped)
    require(code is None, "Close your Markdown code fence")
    flush()
    _validate(sections)
    return dict(title=sections[0]["title"], section_count=len(sections), sections=sections,
                block_count=sum(len(s["blocks"]) for s in sections),
                source_sha256=hashlib.sha256(text.encode()).hexdigest())


_SECTIONS = read(_EXAMPLE)["sections"]
_ARGS = {"sections": _SECTIONS}


def _runs(text):
    end = 0
    for m in _INLINE.finditer(text):
        if m.start() > end:
            yield "", text[end:m.start()]
        yield ("code", "strong", "em")[m.lastindex-1], m[m.lastindex]
        end = m.end()
    if end < len(text):
        yield "", text[end:]


def _plain(text):
    return "".join(t for _, t in _runs(text))


def _prose(s):
    return [_plain(t) for kind, t in s["blocks"] if kind != "code"]


def _counts(sections):
    return [sum(len(_WORDS.findall(t)) for t in _prose(s)) for s in sections]


@tool("manuscript.review", "Check Markdown chapters for heading skips, duplicate headings, missing text, "
      "unresolved draft markers, repeated words and long passages. Reports one-based locations.",
      _ARGS, {"issues": 0, "section_count": 3})
def review(sections: list[dict]):
    _validate(sections)
    flags, seen = [], set()
    previous = 0
    for i, s in enumerate(sections, 1):
        title = s["title"].casefold().strip()
        for condition, issue in [(title in seen, "duplicate heading"), (title == "untitled", "check title"),
                                 (s["level"] > previous+1, "skipped heading level"),
                                 (not s["blocks"] and (i == len(sections) or sections[i]["level"] <= s["level"]),
                                  "empty section")]:
            if condition:
                flags.append(dict(section=i, issue=issue))
        previous = s["level"]
        seen.add(title)
        for j, (kind, text) in enumerate(s["blocks"], 1):
            if kind == "code":
                continue
            prose = _plain(text)
            words = _WORDS.findall(prose)
            for condition, issue in [(len(words)>120, "long paragraph"),
                                      (any(len(_WORDS.findall(sent)) > 35 for sent in re.split(r"[.!?]+", prose)),
                                       "long sentence"),
                                      (re.search(r"\b(TODO|TBD|FIXME|XXX)\b", prose), "draft marker"),
                                      (re.search(r"\b(\w+)\s+\1\b", prose, re.I), "repeated word")]:
                if condition:
                    flags.append(dict(section=i, block=j, issue=issue))
    counts = _counts(sections)
    return dict(section_count=len(sections), body_words=sum(counts), words_per_section=counts,
                issues=len(flags), findings=flags[:120], truncated=len(flags)>120,
                scope="Headings and body prose. Word counts exclude headings and fenced code.")


@tool("manuscript.schedule", "Plan consecutive reading sessions at a chosen words-per-minute pace. "
      "Keep each section intact and flag any that exceed a session alone. Excludes code and headings.",
      {**_ARGS, "minutes": 5}, {"session_count": 1, "oversize_sections": []})
def schedule(sections: list[dict], minutes: int = 15, words_per_minute: int = 200):
    _validate(sections)
    require(1 <= minutes <= 180 and 40 <= words_per_minute <= 600)
    cap = minutes*words_per_minute
    sessions, large = [], []
    for i, words in enumerate(_counts(sections), 1):
        if words > cap:
            large.append(i)
        if not sessions or (sessions[-1]["words"] and sessions[-1]["words"] + words > cap):
            sessions.append(dict(start=i, words=0))
        current = sessions[-1]
        current["end"] = i
        current["words"] += words
        current["seconds"] = math.ceil(current["words"]*60/words_per_minute)
    return dict(session_count=len(sessions), sessions=sessions, oversize_sections=large,
                total_seconds=sum(s["seconds"] for s in sessions))


def _terms(text):
    return [w for w in _WORDS.findall(text.casefold()) if 3 <= len(w) <= 64 and w not in _STOP]


@tool("manuscript.index", "Build an alphabetical back-of-book index of recurring body terms with "
      "section numbers and hit counts. Supply single words to index selected terms, ignoring case.",
      {**_ARGS, "terms": ["journal", "sky"]}, {"items": 2, "missing": []})
def index(sections: list[dict], terms: list[str] = [], limit: int = 40):
    _validate(sections)
    require(1 <= limit <= 120 and len(terms) <= limit and
            all(len(t)<=64 and _WORDS.fullmatch(t) for t in terms), "Use single-word index terms")
    rows = [Counter(_WORDS.findall(" ".join(_prose(s)).casefold())) for s in sections]
    totals = Counter()
    for row in rows:
        totals.update(row)
    choices = {w.casefold() for w in terms}
    if not choices:
        relevant = [k for k in totals if 3<=len(k)<=64 and k not in _STOP and totals[k]>=2]
        choices = sorted(relevant, key=lambda k:(-totals[k],k))[:limit]
    entries = [dict(term=w, hits=totals[w], sections=[i for i, r in enumerate(rows, 1) if r[w]])
               for w in sorted(choices) if totals[w]]
    return dict(items=len(entries), entries=entries, missing=sorted(w for w in choices if not totals[w]))


@tool("manuscript.brief", "Extract a representative sentence from each chapter using title overlap "
      "and distinct chapter terms. Includes one-based source block numbers for checking.",
      _ARGS, {"section_count": 3, "excerpts": 3})
def brief(sections: list[dict]):
    _validate(sections)
    out = []
    for i, s in enumerate(sections, 1):
        sentences = [(j, sent.strip()) for j, (kind, t) in enumerate(s["blocks"], 1) if kind != "code"
                     for sent in re.split(r"(?<=[.!?])\s+", _plain(t)) if sent.strip()]
        if not sentences:
            continue
        title = set(_terms(s["title"]))
        freq = Counter(w for _, line in sentences for w in _terms(line))
        def score(item):
            words = _terms(item[1])
            return sum(freq[w]+3*(w in title) for w in set(words))/math.sqrt(max(1,len(words)))
        j, line = max(sentences, key=score)
        out.append(dict(section=i, title=s["title"], block=j, quote=line[:400], shortened=len(line)>400))
    return dict(section_count=len(sections), excerpts=len(out), chapters=out)


@tool("manuscript.compare", "Compare two structured drafts by unique headings. Show new, deleted, shifted "
      "or edited sections and body word-count changes. Renames count as deletion and addition.",
      {"before":_SECTIONS[:2], "after":_SECTIONS}, {"added":1, "removed":0, "edited":0})
def compare(before: list[dict], after: list[dict]):
    def listing(sections):
        _validate(sections)
        data = {s["title"].strip().casefold(): (i,s,n)
                for i,(s,n) in enumerate(zip(sections,_counts(sections)),1)}
        require(len(sections) == len(data), "Use unique headings to align revisions")
        return data
    a, b = listing(before), listing(after)
    changes = []
    for key in [*b, *(k for k in a if k not in b)]:
        left,x,u = a.get(key, (None,None,0))
        right,y,v = b.get(key, (None,None,0))
        if left != right or x != y:
            changes.append(dict(title=(y or x)["title"], before=left, after=right, word_delta=v-u,
                                edited=bool(x and y and x!=y)))
    return dict(changes=changes, added=len(b.keys()-a.keys()), removed=len(a.keys()-b.keys()),
                shifted=sum(a[k][0]!=b[k][0] for k in a.keys()&b.keys()),
                edited=sum(row["edited"] for row in changes), word_delta=sum(row["word_delta"] for row in changes))


@tool("manuscript.srt", "Generate estimated narration subtitles from headings and prose. "
      "Wrap to two 40-character lines and time by word count and pauses. Skips fenced code.",
      _ARGS, {"file":{"name":"narration.srt"}, "cues":8})
def srt(sections: list[dict], words_per_minute: int = 145):
    _validate(sections)
    require(60 <= words_per_minute <= 280)
    def stamp(ms):
        minutes, millis = divmod(ms, 60000)
        h, m = divmod(minutes, 60)
        sec, fraction = divmod(millis, 1000)
        return f"{h:02}:{m:02}:{sec:02},{fraction:03}"
    cues, cursor = [], 0
    for section in sections:
        for text in [section["title"], *_prose(section)]:
            lines = wrap(" ".join(text.split()), width=40, break_on_hyphens=False)
            for k in range(0, len(lines), 2):
                body = "\n".join(lines[k:k+2])
                end = cursor + max(1000, math.ceil(60000*len(body.split())/words_per_minute))
                escaped = body.replace("<","&lt;").replace(">","&gt;")
                cues.append(f"{len(cues)+1}\n{stamp(cursor)} --> {stamp(end)}\n{escaped}\n")
                cursor = end+120
            cursor += 180
    require(1 <= len(cues) <= 512, "Use a shorter manuscript of at most 512 narration cues")
    return artifact("narration.srt", "application/x-subrip", "\n".join(cues), cues=len(cues),
                    duration_ms=end, estimated=True)


def _block_markup(blocks):
    parts, in_list = [], False
    for kind, text in blocks:
        if (kind == "li") != in_list:
            parts.append("</ul>" if in_list else "<ul>")
            in_list = not in_list
        if kind == "code":
            parts.append("<pre><code>"+_esc(text)+"</code></pre>")
        else:
            rich = "".join(f"<{style}>{_esc(run)}</{style}>" if style else _esc(run)
                           for style, run in _runs(text))
            tag = "blockquote" if kind == "quote" else kind
            parts.append(f"<{tag}>{rich}</{tag}>")
    if in_list:
        parts.append("</ul>")
    return "".join(parts)


_STYLE = """
:root{--paper:#fbf9f2;--ink:#202936;--jade:#006552;--fine:#d4d5ca;--panel:#efeee6;--scale:1;color-scheme:light}
:root.dark{--paper:#16212c;--ink:#f7eedc;--jade:#95e6cc;--fine:#42565b;--panel:#21333d;color-scheme:dark}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font-family:Georgia,serif;overflow-wrap:anywhere}
header{background:var(--paper);position:sticky;top:0;border-bottom:1px solid var(--fine);z-index:2}
.bar,main{max-width:1040px;margin:auto;display:flex;gap:12px;padding:14px 24px;align-items:center}
label,.meta,nav,button,input,small,summary,output{font:500 14px/1.45 system-ui,sans-serif}
label{color:var(--jade);font-weight:800}
input,button{color:var(--ink);background:var(--panel);border:1px solid var(--fine);padding:10px;border-radius:10px}
input{min-width:64px;flex:1}
button,summary{cursor:pointer}button:hover{border-color:var(--jade)}
progress{display:block;height:4px;width:100%;accent-color:var(--jade);border:0}
main{align-items:start;gap:48px;padding-top:44px}
details{width:23%;position:sticky;top:120px;max-height:70vh;overflow:auto}
summary{color:var(--jade);font-weight:bold;margin-bottom:10px}
nav a{display:block;padding:9px 6px;border-block-start:1px solid var(--fine);text-decoration:none;color:inherit}
nav a:hover{color:var(--jade);text-decoration:underline}
article{width:100%;min-width:0;max-width:42em;padding-bottom:12vh}
section{scroll-margin-top:160px;border-bottom:1px solid var(--fine);padding:0 0 24px;margin-bottom:36px}
.meta{color:var(--jade);font-size:12px;font-weight:700;letter-spacing:1.3px;text-transform:uppercase}
h1,h2,h3,h4,h5,h6{font-size:calc(1.7em * var(--scale));line-height:1.14;font-weight:500;letter-spacing:-.025em;margin:.4em 0}
h1{font-size:calc(clamp(2.2em,5vw,3.2em) * var(--scale))}
p,li,blockquote{font-size:calc(1.18rem * var(--scale));line-height:1.68}
li{margin-bottom:8px}li::marker{color:var(--jade)}
blockquote{margin:1.4em 0;border-left:3px solid var(--jade);padding-left:1em;color:var(--jade);font-style:italic}
code,pre{background:var(--panel);border-radius:6px;font-size:.9em;white-space:pre-wrap}
pre{padding:16px;font-size:calc(1rem * var(--scale))}
@media(max-width:720px){
 .bar{padding:10px 14px;gap:7px;flex-wrap:wrap}label{display:none}output{width:100%;font-size:12px}
 main{display:block;padding:16px}details{width:100%;position:static;overflow:visible;max-height:none;margin-bottom:20px}
}
@media print{
 header,details{display:none}main{padding:0}section[hidden]{display:block}
 :root.dark,:root{--paper:white;--ink:black;--jade:#244;--panel:#eee;--scale:1}
 h1,h2,h3,h4,h5,h6,.meta{break-after:avoid}p,li{orphans:3;widows:3}
}"""
_SCRIPT = """
const get=id=>document.getElementById(id);
const parts=Array.from(document.querySelectorAll("article section"));
const items=Array.from(document.querySelectorAll("nav a"));
const query=get("query");
let big=false;
function update(){
  let n=0;
  const term=query.value.trim().toLowerCase();
  parts.forEach((section,i)=>{
    const match=section.textContent.toLowerCase().includes(term);
    section.hidden=items[i].hidden=!match;
    if(match)n++;
  });
  get("count").textContent=n+" of "+parts.length+" sections";
  progress();
}
function progress(){
  const max=document.documentElement.scrollHeight-innerHeight;
  get("progress").value=max>0?Math.min(1,scrollY/max):1;
}
query.oninput=()=>{update();scrollTo(0,0)};
get("theme").onclick=event=>{
  const dark=document.documentElement.classList.toggle("dark");
  event.currentTarget.setAttribute("aria-pressed",String(dark));
  event.currentTarget.textContent=dark?"Light":"Dark";
};
get("size").onclick=event=>{
  big=!big;
  document.documentElement.style.setProperty("--scale",big?"1.25":"1");
  event.currentTarget.textContent=big?"A−":"A+";
  event.currentTarget.setAttribute("aria-pressed",String(big));
  progress();
};
if(innerWidth>720)get("contents").open=true;
items.forEach(link=>link.onclick=()=>{if(innerWidth<=720)get("contents").open=false});
addEventListener("scroll",progress,{passive:true});
addEventListener("resize",progress);
update();
"""


@tool("manuscript.reader", "Publish a responsive standalone HTML book with chapter navigation, section "
      "search, night mode, reading progress, larger text and print styles.",
      _ARGS, {"file":{"name":"reader.html"}, "section_count":3})
def reader(sections: list[dict]):
    _validate(sections)
    toc, body = [], []
    for i, (s, words) in enumerate(zip(sections, _counts(sections)),1):
        h = "h"+str(s["level"])
        title = _esc(s["title"])
        toc.append(f'<a href="#chapter-{i}">{i:02} · {title}</a>')
        body.append(f'<section id="chapter-{i}"><div class="meta">Section {i:02} · {words} words</div>'
                    f'<{h}>{title}</{h}>{_block_markup(s["blocks"])}</section>')
    pin = base64.b64encode(hashlib.sha256(_SCRIPT.encode()).digest()).decode()
    data = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; base-uri 'none'; form-action 'none'; style-src 'unsafe-inline'; script-src 'sha256-{pin}'">
<title>{_esc(sections[0]['title'])}</title><style>{_STYLE}
[hidden]{{display:none!important}}</style></head><body>
<header><div class="bar"><label for="query">Pocket Reader</label>
<input id="query" aria-label="Find sections" type="search" placeholder="Find sections" maxlength="120" autocomplete="off">
<button id="size" aria-label="Larger text" aria-pressed="false">A+</button>
<button id="theme" aria-pressed="false">Dark</button>
<output id="count"></output></div><progress id="progress" aria-label="Reading progress" max="1"></progress></header>
<main><details id="contents"><summary>Contents</summary><nav>{''.join(toc)}</nav></details>
<article>{''.join(body)}</article></main><script>{_SCRIPT}</script></body></html>"""
    return artifact("reader.html","text/html; charset=utf-8",data, section_count=len(sections))


@tool("manuscript.epub", "Typeset a reflowable EPUB 3 with semantic Markdown blocks, chapter-level "
      "navigation, emphasis, selectable text and deterministic chapter order.",
      _ARGS, {"file":{"name":"manuscript.epub"}, "chapters":3})
def epub(sections: list[dict], language: str = "en"):
    _validate(sections)
    require(re.fullmatch(r"[a-z]{2,3}(?:-[A-Z]{2})?", language), "Use a language code such as en, es or fr-CA")
    title = _esc(sections[0]["title"])
    def page(heading, body):
        return (_XML + '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" '
                f'lang="{language}" xml:lang="{language}"><head><title>{heading}</title>'
                '<link rel="stylesheet" href="book.css" type="text/css"/></head><body>'+body+'</body></html>')
    mime = "application/epub+zip"
    files = {"mimetype": mime, "META-INF/container.xml": _XML +
             '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles>'
             '<rootfile full-path="book.opf" media-type="application/oebps-package+xml"/></rootfiles></container>',
             "book.css": "body{line-height:1.55}pre{white-space:pre-wrap;overflow-wrap:anywhere}"
                         "blockquote{border-left:2px solid #358776;padding-left:1em;font-style:italic}"
                         "h1,h2,h3,h4,h5,h6{line-height:1.2;break-after:avoid}"}
    nav, manifest, spine = [], [], []
    for i,s in enumerate(sections,1):
        h = "h"+str(s["level"])
        path = f"chapter-{i}.xhtml"
        label = _esc(s["title"])
        files[path] = page(label,f"<{h}>{label}</{h}>"+_block_markup(s["blocks"]))
        nav.append(f'<li><a href="{path}">{label}</a></li>')
        manifest.append(f'<item id="s{i}" href="{path}" media-type="application/xhtml+xml"/>')
        spine.append(f'<itemref idref="s{i}"/>')
    files["nav.xhtml"] = page(title,'<nav epub:type="toc"><h1>Contents</h1><ol>'+''.join(nav)+'</ol></nav>')
    pin = hashlib.sha256(canonical([language,sections])).hexdigest()
    files["book.opf"] = (_XML + '<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid">'
        '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">'
        f'<dc:identifier id="uid">{pin}</dc:identifier><dc:title>{title}</dc:title>'
        f'<dc:language>{language}</dc:language><meta property="dcterms:modified">2000-01-01T00:00:00Z</meta></metadata>'
        '<manifest><item id="nav" properties="nav" href="nav.xhtml" media-type="application/xhtml+xml"/>'
        '<item id="css" href="book.css" media-type="text/css"/>'
        + ''.join(manifest) + '</manifest><spine>' + ''.join(spine) + '</spine></package>')
    return artifact("manuscript.epub",mime,_pack(files),chapters=len(sections),language=language)


@tool("manuscript.docx", "Produce an editable Word manuscript with true outline headings, "
      "separate quote and code styles, bold and italic runs, and list markers.",
      _ARGS, {"file":{"name":"manuscript.docx"}, "headings":3, "paragraphs":9})
def docx(sections: list[dict]):
    _validate(sections)
    mime = _OO+"wordprocessingml.document"
    package = "http://schemas.openxmlformats.org/package/2006/"
    def rel(kind, target):
        return (_XML + f'<Relationships xmlns="{package}relationships"><Relationship Id="rId1" '
                f'Type="{_OFFICE}/{kind}" Target="{target}"/></Relationships>')

    def fmt(name, title, size, color, level=None):
        normal = name == "Normal"
        code = name == "Code"
        font = "Courier New" if code else "Georgia"
        default = ' w:default="1"' if normal else ''
        base = '' if normal else '<w:basedOn w:val="Normal"/>'
        outline = f'<w:outlineLvl w:val="{level}"/>' if level is not None else ""
        p = '<w:keepNext/>' if outline else ""
        rp = '<w:b/>' if outline else '<w:i/>' if name == "Quote" else ""
        ind = '<w:ind w:left="320"/>' if name in ("Quote","Code","Bullet") else ""
        return (f'<w:style w:type="paragraph" w:styleId="{name}"{default}><w:name w:val="{title}"/>'
                f'{base}<w:next w:val="Normal"/><w:qFormat/><w:pPr>{p}<w:spacing w:after="150" '
                f'w:line="310" w:lineRule="auto"/>{ind}{outline}</w:pPr><w:rPr>'
                f'<w:rFonts w:ascii="{font}" w:hAnsi="{font}"/>{rp}<w:color w:val="{color}"/>'
                f'<w:sz w:val="{size}"/></w:rPr></w:style>')
    styles = [fmt("Normal","Normal",23,"223044"), fmt("Quote","Quote",24,"006552"),
              fmt("Code","Code",20,"31455B"), fmt("Bullet","Bullet",23,"223044")]
    for level, size in enumerate([44,34,29,26,24,23],1):
        styles.append(fmt("Heading"+str(level),"heading "+str(level),size,"006552",level-1))

    def para(style, runs):
        parts = [f'<w:p><w:pPr><w:pStyle w:val="{style}"/></w:pPr>']
        for kind, text in runs:
            rp = {"strong":"<w:b/>", "em":"<w:i/>",
                  "code":'<w:rFonts w:ascii="Courier New" w:hAnsi="Courier New"/>'}.get(kind,"")
            t = _esc(text.replace("\r\n","\n").replace("\r","\n"))
            t = t.replace("\n",'</w:t><w:br/><w:t xml:space="preserve">')
            t = t.replace("\t",'</w:t><w:tab/><w:t xml:space="preserve">')
            parts.append(f'<w:r><w:rPr>{rp}</w:rPr><w:t xml:space="preserve">{t}</w:t></w:r>')
        return "".join(parts)+"</w:p>"
    body = []
    for s in sections:
        body.append(para("Heading"+str(s["level"]), [("",s["title"])]))
        for k,t in s["blocks"]:
            style = {"p":"Normal","li":"Bullet","code":"Code","quote":"Quote"}[k]
            runs = [("",t)] if k=="code" else _runs(("• " if k=="li" else "")+t)
            body.append(para(style,runs))
    document = _XML + f'<w:document xmlns:w="{_WORD}"><w:body>{"".join(body)}</w:body></w:document>'
    require(len(document.encode()) <= 256*1024, "Use fewer formatted runs")
    files = {"_rels/.rels":rel("officeDocument","word/document.xml"),
             "word/_rels/document.xml.rels":rel("styles","styles.xml"),
             "word/document.xml":document,
             "word/styles.xml":_XML+f'<w:styles xmlns:w="{_WORD}">{"".join(styles)}</w:styles>',
             "[Content_Types].xml":_XML+f'<Types xmlns="{package}content-types">'
                  '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                  '<Default Extension="xml" ContentType="application/xml"/>'
                  f'<Override PartName="/word/document.xml" ContentType="{mime}.main+xml"/>'
                  f'<Override PartName="/word/styles.xml" ContentType="{_OO}wordprocessingml.styles+xml"/></Types>'}
    return artifact("manuscript.docx",mime,_pack(files),headings=len(sections),paragraphs=len(body))

