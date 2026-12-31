"""Portable study exports. Write only fixed bundle members to memory."""
from base64 import b64encode
from hashlib import sha256
from html import escape
from io import BytesIO
import json
from pathlib import Path
import re
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from study_model import assess
from paired import change
import roadmap


HERE = Path(__file__).resolve().parent
LABELS = {
    "regression": "Regression",
    "meets_target": "Meets target",
    "misses_target": "Misses target",
    "inconclusive": "Inconclusive",
    "descriptive": "Descriptive only",
}


def fmt(x):
    return f"{x:.6g}" if x else "0"


def signed(x):
    return ("+" if x > 0 else "") + fmt(x)


def span(pair):
    return " to ".join(fmt(x) for x in pair)


def explain(d, unit):
    if "better" not in d:
        return "No target was supplied. The change is descriptive."
    lower = d["better"] == "lower"
    n = len(d["exceptions"])
    result = (f"{n} pair{'s' if n != 1 else ''} exceeded the individual loss limit. " if n else "")
    return (result + f"{'Lower' if lower else 'Higher'} is better. "
            f"Mean gain must reach {fmt(d['min_gain'])} {unit} at the lower 95% bound. "
            f"Individual loss must stay at or below {fmt(d['max_regression'])} {unit}. "
            f"The observed gain interval is {span(d['gain_interval'])} {unit}.")


def review(study):
    """Produce a review that can be pasted into a PR. Escape Markdown metacharacters."""
    def md(s):
        return re.sub(r'([\\\x60*_{}\[\]()<>#+!\-~|@&])', r'\\\1', s)
    d, s = study["decision"], study["stats"]
    unit = md(study["unit"])
    lines = [f"## {md(study['title'])}", "", md(study["question"]), "",
             f"**{LABELS[d['verdict']]}** · {s['n']} pairs · {md(study['metric'])}", "",
             f"- Mean change (after − before) {signed(s['mean_delta'])} {unit}",
             f"- Paired 95% interval {span(s['ci95'])} {unit}",
             f"- Exact sign p = {fmt(s['sign_p'])}",
             "- " + explain(d, unit)]
    failures = set(d['exceptions'])
    if failures:
        lines += ["", "### Pairs to investigate", ""]
        for r in study['rows']:
            if r['id'] in failures:
                lines.append(f"- [ ] {md(r['id'])} · {fmt(r['before'])} → {fmt(r['after'])} {unit}")
    lines += ["", "### Review before use", ""]
    lines.extend("- " + item for item in study["caveats"])
    if study["evidence"]:
        lines.append("- [ ] Review the interpretation of the cited excerpts.")
        for e in study["evidence"]:
            if e["id"] in study["evidence_review"]:
                lines.append(f"- [ ] {md(e['id'])} · excerpt {e['status']} · rate {e['rate_status']}")
    if study["plan"]:
        for t in study["plan"]["tasks"]:
            lines.append(f"- [ ] {md(t['title'])} · {md(t['owner'])} · due {t['finish']}")
    lines.extend(["", "Calculated from supplied data. This review makes no release decision on its own."])
    return ("\n".join(lines)+"\n").encode()


def _measurements(study):
    rows = study['rows']
    exceptions = set(study['decision']['exceptions'])
    scale = max(abs(change(r['before'],r['after'])) for r in rows) or 1
    for row in rows:
        a, b = row['before'], row['after']
        delta = change(a,b)
        flag = row['id'] in exceptions
        width = abs(delta)/scale*50
        left = 50-width if delta < 0 else 50
        mark = '<em>Review</em>' if flag else ''
        yield (f'<tr class="{"flag" if flag else "normal"}">'
               f'<th scope="row">{escape(row["id"])} {mark}</th>'
               f'<td>{fmt(a)}</td><td>{fmt(b)}</td><td>{signed(delta)}</td>'
               f'<td class="plot"><div><i style="left:{left:.4f}%;width:{width:.4f}%"></i></div></td></tr>')


def _citations(study):
    for row in study['evidence']:
        bad = row['id'] in study['evidence_review']
        page = f" · p. {row['page']}" if row['page'] is not None else ""
        locator = (f" · characters [{row['start']}, {row['end']})" if row['start'] is not None else "")
        yield (f'<article class="{"flag" if bad else ""}">'
               f'<b>{escape(row["id"])} · {escape(row["claim"])}</b>'
               f'<p>Quote <strong>{row["status"]}</strong> &nbsp; Rate <strong>{row["rate_status"]}</strong></p>'
               f'<blockquote>{escape(row["quote"])}</blockquote>'
               f'<p>{escape(row["title"])} [{escape(row["source_id"])}]{page}{locator}</p></article>')


def html(study):
    s, d, plan = study["stats"], study["decision"], study['plan']
    unit = escape(study["unit"])
    chart = "".join(_measurements(study))
    evidence = "".join(_citations(study))
    checks = len(study['evidence_review'])
    status = LABELS[d["verdict"]]
    notes = "".join(f"<li>{escape(msg)}</li>" for msg in study["caveats"])
    if d['exceptions']:
        losses = set(d['exceptions'])
        flagged = [(r['id'], change(r['before'], r['after'])) for r in study['rows'] if r['id'] in losses]
        worst, amount = max(flagged, key=lambda pair:abs(pair[1]))
        alert = f'<p>Largest loss &nbsp; <b>{escape(worst)} · {fmt(abs(amount))} {unit}</b></p>'
        toggle = '<input type="checkbox" id="only"><label for="only">Show only regressions</label>'
    else:
        alert = toggle = ''
    schedule = ''
    if plan:
        graphic = b64encode(roadmap.gantt(plan)).decode("ascii")
        entries = "".join(
            f'<tr><th scope="row">{escape(t["title"])}</th><td data-label="Owner">{escape(t["owner"])}</td>'
            f'<td data-label="Start">{t["start"]}</td><td data-label="Finish">{t["finish"]}</td><td data-label="Wait days">{t["wait_days"]}</td></tr>'
            for t in plan['tasks'])
        schedule = f"""
        <section><h2>Implementation plan</h2>
        <p>{plan['workdays']} workdays · {plan['start']} through {plan['finish']} ·
        lower bound {plan['lower_bound_days']} workdays</p>
        <div class="scroll chart" tabindex="0" role="region" aria-label="Scrollable workday chart"><img src="data:image/svg+xml;base64,{graphic}" alt="Task timeline. See the schedule below."></div>
        <div class="scroll tasks"><table><thead><tr><th>Task</th><th>Owner</th><th>Start</th><th>Finish</th><th>Wait days</th></tr></thead>
        <tbody>{entries}</tbody></table></div>
        <p>Each owner handles one task at a time. Waiting days reflect owner availability after prerequisites finish.
        Weekends and listed holidays are excluded. Dates are inclusive. A shorter feasible schedule may exist.</p></section>"""
    styles = (HERE/'report.css').read_text(encoding="utf-8")
    content = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
    <title>{escape(study['title'])} · Pocket to Infinity Ultra</title><style>{styles}</style></head>
    <body><main><header><div class="brand"><span>∞</span> Pocket to Infinity Ultra</div>
    <div class="kicker">Matched study &nbsp; / &nbsp; {escape(study["metric"])}</div>
    <h1>{escape(study['title'])}</h1><p>{escape(study['question'])}</p>
    <div class="numbers"><div>Before<b>{fmt(s['before_mean'])}</b></div>
    <div>After<b>{fmt(s['after_mean'])}</b></div><div>Mean change<b>{signed(s['mean_delta'])} {unit}</b></div></div></header>
    <section><h2 class="{'warning' if study['needs_review'] else 'pass'}">{status}</h2>
    <p>{explain(d,unit)}</p>{alert}<ul>{notes}</ul></section>
    <section><h2>Change by pair</h2>
    <p>{s['n']} pairs · {s['decreased']} decreased · {s['increased']} increased · {s['ties']} tied</p>
    {toggle}<div class="scroll"><table><thead><tr><th>Pair ID</th><th>Before</th><th>After</th><th>Δ {unit}</th>
    <th class="plot">Decrease &nbsp; | &nbsp; Increase</th></tr></thead><tbody>{chart}</tbody></table></div>
    <p>Change is after minus before. Values are displayed to six significant digits. Tests use unrounded inputs.</p></section>
    <section><h2>Uncertainty</h2><p>95% interval for the mean change <b>{span(s['ci95'])} {unit}</b>.
    Median {signed(s['median_delta'])} {unit}. Sample SD {fmt(s['sd_delta'])} {unit}.</p>
    <p>Omitting each pair in turn gives mean changes from {span(s['leave_one_out_mean_range'])} {unit}.</p>
    <details open><summary>How to interpret the tests</summary>
    <p>The paired Student t interval assumes independent pairs with normally distributed differences.
    The two-sided exact sign test (p = {fmt(s['sign_p'])}) tests balanced directions, excludes ties and
    returns 1 for all ties. Neither method establishes causation.</p></details></section>
    <section><h2>Source review</h2><p>{len(study["evidence"])} citations · {checks} flagged for review</p>
    {evidence}<p>Offsets count Unicode characters from zero, excluding the end.
    Normalized matches collapse whitespace. A rate check compares one quoted count ratio to a stated percentage.
    Verify source authenticity and interpretation separately.</p></section>
    {schedule}<footer>Pocket to Infinity Ultra &nbsp; / &nbsp; Offline study</footer></main></body></html>"""
    return content.encode()


def encode(value):
    return (json.dumps(value,sort_keys=True,ensure_ascii=False,allow_nan=False,indent=2)+"\n").encode()


def pack(files):
    data = BytesIO()
    with ZipFile(data, "w") as z:
        for name, raw in sorted(files.items()):
            meta = ZipInfo(name, (2000,1,1,0,0,0))
            meta.external_attr = 0o100644 << 16
            z.writestr(meta,raw,compress_type=ZIP_DEFLATED,compresslevel=6)
    return data.getvalue()


def bundle(spec, *, office):
    study = assess(spec)
    files = {'report.html':html(study),'study.json':encode(study),'review.md':review(study)}
    if study['plan']:
        files['dependencies.drawio'] = roadmap.drawio(study['plan'])
        files['timeline.svg'] = roadmap.gantt(study['plan'])
    if office:
        import word
        import workbook
        files['study.xlsx'] = workbook.build(study)
        files['report.docx'] = word.build(study)
    manifest = {'format':'pocket-study/1', 'office':office,
                'input_sha256':sha256(encode(spec)).hexdigest(),
                'files':{k:dict(bytes=len(v),sha256=sha256(v).hexdigest()) for k,v in files.items()}}
    files['manifest.json'] = encode(manifest)
    return pack(files)
