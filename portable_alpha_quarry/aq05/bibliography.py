"""AQ05: deterministic plain-text bibliography from a documented CSL-like subset."""
import datetime
import json
import sys

MAX_BYTES = 524288
MAX_RECORDS = 200

def need(condition, reason):
    if not condition:
        raise ValueError(reason)

def text(value, maximum):
    need(isinstance(value, str) and 1 <= len(value) <= maximum and
         value == value.strip() and all(c.isprintable() for c in value), "invalid text")
    return value

def fields(obj, required, optional=()):
    need(isinstance(obj, dict) and set(required) <= set(obj) <=
         set(required) | set(optional), "invalid fields")

def author_name(author):
    if isinstance(author, dict) and "literal" in author:
        fields(author, ("literal",))
        return text(author["literal"], 200)
    fields(author, ("family",), ("given",))
    family = text(author["family"], 100)
    return family + (", " + text(author["given"], 100) if "given" in author else "")

def date_label(issued):
    fields(issued, ("date-parts",))
    parts = issued["date-parts"]
    need(isinstance(parts, list) and len(parts) == 1 and
         isinstance(parts[0], list) and 1 <= len(parts[0]) <= 3, "invalid date precision")
    p = parts[0]
    need(all(type(n) is int for n in p), "invalid date number")
    datetime.date(p[0], p[1] if len(p)>1 else 1, p[2] if len(p)>2 else 1)
    return "-".join([f"{p[0]:04d}"] + [f"{n:02d}" for n in p[1:]])

def render(records):
    need(isinstance(records, list) and len(records) <= MAX_RECORDS, "invalid record count")
    seen, result = set(), []
    for record in records:
        fields(record, ("id", "title"), ("author", "issued", "container-title"))
        rid = text(record["id"], 128)
        need(rid not in seen, "duplicate id")
        seen.add(rid)
        title = text(record["title"], 1000)
        authors = record.get("author", [])
        need(isinstance(authors, list) and len(authors) <= 40, "invalid author count")
        names = [author_name(a) for a in authors]
        date = date_label(record["issued"]) if "issued" in record else "n.d."
        leader = "; ".join(names) if names else title
        ref = f"{leader} ({date})."
        if names:
            ref += " " + title + "."
        if "container-title" in record:
            ref += " " + text(record["container-title"], 300) + "."
        result.append(((leader.casefold(), date, title.casefold(), rid), {"id": rid, "text": ref}))
    return [entry for _, entry in sorted(result, key=lambda pair: pair[0])]

def unique(pairs):
    obj = {}
    for key, v in pairs:
        need(key not in obj, "duplicate key")
        obj[key] = v
    return obj

def constant(_):
    raise ValueError("nonfinite constant")

def main():
    raw = sys.stdin.buffer.read(MAX_BYTES + 1)
    try:
        need(len(raw) <= MAX_BYTES, "input limit")
        records = json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=constant)
        print(json.dumps({"bibliography": render(records)}, ensure_ascii=True, allow_nan=False))
        return 0
    except (ValueError, TypeError, OverflowError, RecursionError):
        print('{"error":"invalid_request"}')
        return 2

if __name__ == "__main__":
    sys.exit(main())
