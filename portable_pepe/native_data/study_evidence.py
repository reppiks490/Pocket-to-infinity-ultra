"""Check supplied excerpts against paged source text. No file or network reads."""
import hashlib
import re


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(obj, required, optional=()):
    require(type(obj) is dict and set(required) <= obj.keys() <= set(required) | set(optional),
            "Expected fields " + ", ".join(required) +
            (" and optional " + ", ".join(optional) if optional else ""))


def text(s, limit, *, multiline=False):
    require(type(s) is str and 1 <= len(s) <= limit and s.strip() and
            all((c.isprintable() and not 0xD800 <= ord(c) <= 0xDFFF) or
                c == '\u00a0' or (multiline and c in '\t\r\n') for c in s),
            f"Use nonblank printable text of at most {limit} characters")
    return s


def identifier(s):
    require(type(s) is str and re.fullmatch(r'[A-Za-z0-9_-]{1,32}',s),
            "Use an ID of at most 32 ASCII letters, numbers, underscores or hyphens")
    return s


def page_num(n):
    require(type(n) is int and 1 <= n <= 99999, "Use a positive page number up to 99999")
    return n


def digest(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def mapped(page):
    # Preserve offsets in the original string even when one space replaces many.
    chars, positions = [], []
    for i, c in enumerate(page):
        if c.isspace():
            if chars and chars[-1] == ' ':
                continue
            c = ' '
        positions.append(i)
        chars.append(c)
    return ''.join(chars), positions


def check_rate(page, start, end, claim):
    """One literal nonnegative count ratio and one percentage. Decimal half up."""
    if start is None:
        return 'unresolved'
    # Match within the page context. An excerpt may clip the first or last digit.
    ratios = re.finditer(r'(?<![\w.,/+\-−])([0-9]{1,10})(?:\s*/\s*|\s+(?:out of|of)\s+)'
                        r'([0-9]{1,10})(?![\w/]|[.,][0-9])', page)
    counts = [m.groups() for m in ratios if start <= m.start() and m.end() <= end
              and not page[:m.start()].rstrip().endswith('/')
              and not page[m.end():].lstrip().startswith('/')]
    rates = re.findall(r'(?<![\w.,/+\-−])([0-9]{1,3})(?:\.([0-9]{1,6}))?\s*%', claim)
    if len(counts) != 1 or len(rates) != 1 or claim.count('%') != 1:
        return 'unresolved'
    num, den = map(int,counts[0])
    if den == 0 or num > den:
        return 'unresolved'
    integral, decimal = rates[0]
    scale = 10**len(decimal)
    rounded = (200*num*scale + den)//(2*den)
    return 'consistent' if rounded == int(integral+decimal) else 'mismatch'


def audit(sources, claims):
    require(type(sources) is list and len(sources) <= 25, "Supply up to 25 sources")
    require(type(claims) is list and len(claims) <= 40, "Supply up to 40 citations")
    index, seen, results = {}, set(), []
    budget = 160_000
    for src in sources:
        fields(src, ('id','title','pages'))
        sid = identifier(src['id'])
        require(sid not in index, "Duplicate source ID")
        require(type(src['pages']) is list and 1 <= len(src['pages']) <= 40,
                "Supply 1 to 40 pages per source")
        pages = {}
        index[sid] = text(src['title'],100), pages
        for page in src['pages']:
            fields(page, ('page','text'))
            num, raw = page_num(page['page']), text(page['text'],16000,multiline=True)
            budget -= len(raw)
            require(budget >= 0 and num not in pages, "Page repeated or text exceeds 160000 characters")
            pages[num] = raw, *mapped(raw)

    for item in claims:
        fields(item, ('id','source_id','claim','quote'), ('page','check_rate'))
        require(type(item.get('check_rate',False)) is bool, 'check_rate must be boolean')
        cid, sid = identifier(item['id']), identifier(item['source_id'])
        require(cid not in seen, "Duplicate claim ID")
        seen.add(cid)
        p = page_num(item['page']) if 'page' in item else None
        q = text(item['quote'],500,multiline=True)
        needle = ' '.join(q.split())
        title, pages = index.get(sid, ('Unlisted source', {}))
        row = dict(id=cid, source_id=sid, title=title, page=p, quote=q, claim=text(item['claim'],300),
                   status='not_found', start=None, end=None, span_sha256=None, page_sha256=None)
        span = None
        if sid not in index:
            row['status'] = 'missing_source'
        elif p and p not in pages:
            row['status'] = 'missing_page'
        else:
            hits = []
            for num in ([p] if p else sorted(pages)):
                raw, normalized, positions = pages[num]
                at = normalized.find(needle)
                if at < 0:
                    continue
                start, end = positions[at], positions[at+len(needle)-1]+1
                hits.append((num, start, end))
                # A second possible witness suffices to rule out uniqueness.
                if len(hits) > 1 or normalized.find(needle,at+1) >= 0:
                    row['status'] = 'ambiguous'
                    break
            if hits and row['status'] != 'ambiguous':
                num, start, end = hits[0]
                raw = pages[num][0]
                span = raw[start:end]
                row.update(page=num, start=start, end=end, span_sha256=digest(span),
                           page_sha256=digest(raw), status='exact' if q == span else 'normalized')
        row['rate_status'] = ('unchecked' if not item.get('check_rate') else
                              check_rate(raw if span is not None else '', row['start'], row['end'], item['claim']))
        results.append(row)
    return results
