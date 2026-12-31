"""Native, editable Word report for a validated study_model.assess() result."""

from datetime import datetime
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor

from paired import change


_NAVY = "152747"
_TEAL = "00796B"
_BLUE = "265BA8"
_RUST = "8B3008"
_PALE = "F3F6FA"
_PEACH = "FFE7D7"
_BRAND = "Pocket to Infinity"


def _paint(run, color, size=None, bold=False):
    run.font.color.rgb = RGBColor.from_string(color)
    run.bold = bold
    if size:
        run.font.size = Pt(size)


def _template(title):
    doc = Document()
    props = doc.core_properties
    props.author = props.last_modified_by = _BRAND
    props.title = title
    props.comments = ""
    props.created = props.modified = datetime(2000, 1, 1)

    page = doc.sections[0]
    page.page_width, page.page_height = Mm(210), Mm(297)
    page.left_margin = page.right_margin = Mm(19)
    page.top_margin = page.bottom_margin = Mm(20)
    page.header_distance = page.footer_distance = Mm(10)
    for name, points, color, bold, above, below in (
        ("Normal", 11, _NAVY, False, 0, 6),
        ("Heading 1", 18, _NAVY, True, 12, 6),
        ("Heading 2", 13, _TEAL, True, 9, 4),
        ("Study cell", 10, _NAVY, False, 4, 4),
        ("Study note", 10, "435873", False, 4, 4),
    ):
        style = (doc.styles[name] if name in doc.styles else
                 doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH))
        style.font.name = "Calibri"
        style.font.size, style.font.color.rgb = Pt(points), RGBColor.from_string(color)
        style.font.bold = bold
        fmt = style.paragraph_format
        fmt.space_before, fmt.space_after, fmt.line_spacing = Pt(above), Pt(below), 1.08

    _paint(page.header.paragraphs[0].add_run("POCKET TO INFINITY     /     PAIRED STUDY"),
           _TEAL, 9, True)
    footer = page.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    _paint(footer.add_run("Research brief     /     "), _NAVY, 9, True)
    number = OxmlElement("w:fldSimple")
    number.set(qn("w:instr"), "PAGE")
    footer._p.append(number)
    return doc


def _heading(doc, label, new_page=False):
    p = doc.add_heading(label, level=1)
    p.paragraph_format.page_break_before = new_page
    return p


def _table(doc, labels, widths, rows, right=()):
    """Render fixed-width columns, repeated header row and optional review highlights."""
    table = doc.add_table(rows=0, cols=len(labels))
    table.autofit = False
    cell_style = doc.styles["Study cell"].style_id
    for column, width in zip(table.columns, widths):
        column.width = Mm(width)

    def write(values, background, color, header=False, flag=False):
        row = table.add_row()
        properties = row._tr.get_or_add_trPr()
        # Very long dependency lists may need more than one page.
        if max(len(str(value)) for value in values) <= 160:
            properties.append(OxmlElement("w:cantSplit"))
        if header:
            properties.append(OxmlElement("w:tblHeader"))
        for i, (cell, value) in enumerate(zip(row.cells, values)):
            shade = OxmlElement("w:shd")
            shade.set(qn("w:fill"), background)
            cell._tc.get_or_add_tcPr().append(shade)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            p = cell.paragraphs[0]
            # Resolve once per table, not once per cell in the 500-pair appendix.
            p._p.style = cell_style
            p.paragraph_format.keep_with_next = header
            if i in right:
                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            _paint(p.add_run(str(value)), color, bold=header or flag)

    write(labels, _NAVY, "FFFFFF", header=True)
    for index, (values, warning) in enumerate(rows):
        if warning:
            write(values, _PEACH, _RUST, flag=True)
        else:
            write(values, _PALE if index % 2 else "E7EFF9", _NAVY)


def _num(value):
    return "0" if value == 0 else format(value, ".6g")


def _literal(value):
    # Preserve precise inputs, including near-threshold changes.
    return "0" if value == 0 else str(value).removesuffix(".0")


def _interval(bounds):
    return " to ".join(_num(v) for v in bounds)


def _overview(doc, study):
    d, s, unit = study["decision"], study["stats"], study["unit"]
    title = _heading(doc, study["title"])
    title.runs[0].font.size = Pt(24)
    doc.add_paragraph(study["question"])
    verdict = d["verdict"].replace("_", " ").capitalize()
    p = doc.add_paragraph()
    _paint(p.add_run(verdict), _RUST if d["exceptions"] else _BLUE, 16, True)
    if study["needs_review"]:
        _paint(p.add_run("    /    Review required"), _RUST, 11, True)
    if "better" in d:
        doc.add_paragraph(
            f'Mean gain was {_num(d["mean_gain"])} {unit} '
            f'(95% interval {_interval(d["gain_interval"])} {unit}). '
            f'The goal requires a gain of at least {_literal(d["min_gain"])} {unit} '
            f'and limits any single loss to {_literal(d["max_regression"])} {unit}. '
            f'Here, {d["better"]} values are better.')
        exceptions = d["exceptions"]
        if exceptions:
            label = "pair exceeded" if len(exceptions) == 1 else "pairs exceeded"
            ids = ", ".join(exceptions[:5])
            rest = f" and {len(exceptions) - 5} more" if len(exceptions) > 5 else ""
            p = doc.add_paragraph()
            _paint(p.add_run(f"{len(exceptions)} {label} the loss limit  /  {ids}{rest}"),
                   _RUST, 11, True)
        doc.add_paragraph(
            "Any excess loss takes priority. Otherwise the entire gain interval must reach "
            "the goal to pass. An interval entirely below it misses the target. "
            "Other results are inconclusive.", style="Study note")
    else:
        doc.add_paragraph("No target was supplied. Changes show after minus before.")

    doc.add_heading(f'{study["metric"]} ({unit})', level=2)
    rows = [
        ("Matched pairs", s["n"], f'{s["increased"]} up, {s["decreased"]} down, {s["ties"]} ties'),
        ("Mean before", _num(s["before_mean"]), "Mean after   /   " + _num(s["after_mean"])),
        ("Mean change", _num(s["mean_delta"]), "95% interval   /   " + _interval(s["ci95"])),
        ("Median change", _num(s["median_delta"]), "Sample SD   /   " + _num(s["sd_delta"])),
        ("Sign test", "p = " + _num(s["sign_p"]),
         "Omit one pair   /   " + _interval(s["leave_one_out_mean_range"])),
    ]
    _table(doc, ["Measure", "Result", "Context"], [49, 42, 81],
           [(row, False) for row in rows], right=(1,))
    doc.add_heading("Method and limitations", level=2)
    doc.add_paragraph(
        "Change is after minus before. The 95% Student t interval for the mean assumes "
        "independent pairs and normally distributed changes. SD measures variation among "
        "changes. Omitting each pair in turn gives the range of possible remaining means.")
    doc.add_paragraph(
        "The exact two-sided sign test checks equal chances of increase and decrease. "
        "It excludes ties and reports p = 1 when every pair ties. Summaries use six significant "
        "digits. Decisions use unrounded values.", style="Study note")
    for caveat in study["caveats"]:
        _paint(doc.add_paragraph().add_run(caveat), _RUST)
    if study["evidence_review"]:
        _paint(doc.add_paragraph().add_run(
            f'Citation checks needing review  /  {len(study["evidence_review"])}. See Evidence.'), _RUST)


def _evidence(doc, study):
    _heading(doc, "Evidence", new_page=True)
    doc.add_paragraph(
        "A quote match checks text alone. A normalized match allows whitespace differences. "
        "The optional rate check compares one percentage with one count ratio. "
        "Character offsets start at zero and exclude the end.", style="Study note")
    for item in study["evidence"]:
        doc.add_heading(item["id"] + "   /   " + item["claim"], level=2)
        source = f'{item["title"]} ({item["source_id"]})'
        if item["page"] is not None:
            source += f'   /   page {item["page"]}'
        if item["start"] is not None:
            source += f'   /   [{item["start"]}, {item["end"]})'
        p = doc.add_paragraph(source, style="Study note")
        p.paragraph_format.keep_with_next = True
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Mm(4)
        p.add_run(f'“{item["quote"]}”').italic = True
        p.paragraph_format.keep_with_next = True
        status = f'Quote {item["status"]}    /    Rate {item["rate_status"]}'
        review = item["id"] in study["evidence_review"]
        if review:
            status += "    /    Review required"
        _paint(doc.add_paragraph().add_run(status), _RUST if review else _TEAL, 10, True)


def _schedule(doc, plan, new_page):
    _heading(doc, "Delivery plan", new_page=new_page)
    doc.add_paragraph(
        f'{plan["start"]} through {plan["finish"]}    /    {plan["workdays"]} workdays'
        f'    /    Lower bound of {plan["lower_bound_days"]} days')
    doc.add_paragraph(
        "One task per owner at a time. Dates include both endpoints. Wait counts weekdays "
        "lost to other assignments after dependencies clear. Weekends and holidays are excluded. "
        "The schedule may have room to improve.", style="Study note")
    if plan["holidays"]:
        doc.add_paragraph("Holidays   /   " + ", ".join(plan["holidays"]), style="Study note")
    rows = [
        ((f'{task["id"]}\n{task["title"]}', task["owner"],
          task["start"] + "\n" + task["finish"], task["days"], task["wait_days"],
          ", ".join(task["depends"]) or "—"), False)
        for task in plan["tasks"]
    ]
    _table(doc, ["Task", "Owner", "Start / finish", "Days", "Wait", "After"],
           [55, 30, 29, 15, 15, 28], rows, right=(3, 4))


def _pairs(doc, study):
    _heading(doc, "Matched measurements", new_page=True)
    d = study["decision"]
    note = f'{study["metric"]} ({study["unit"]}). Change is after minus before.'
    labels = ["Pair ID", "Before", "After", "Change"]
    widths = [67, 35, 35, 35]
    if "better" in d:
        labels += ["Gain", "Guardrail"]
        widths = [42, 24, 24, 24, 24, 34]
        note += " Positive gain means improvement. Regression marks a loss above the limit."
    doc.add_paragraph(note, style="Study note")
    exceptions = set(d["exceptions"])
    rows = []
    for pair in study["rows"]:
        delta = change(pair["before"], pair["after"])
        fields = [pair["id"], _literal(pair["before"]), _literal(pair["after"]), _literal(delta)]
        flag = pair["id"] in exceptions
        if "better" in d:
            gain = delta if d["better"] == "higher" else -delta
            fields += [_literal(gain), "Regression" if flag else "Within limit"]
        rows.append((fields, flag))
    _table(doc, labels, widths, rows, right=(1, 2, 3, 4))


def build(study):
    """Return deterministic DOCX bytes from the normalized, trusted study result."""
    if not 2 <= len(study["rows"]) <= 500 or len(study["rows"]) != study["stats"]["n"]:
        raise ValueError("inconsistent study size")
    doc = _template(study["title"])
    _overview(doc, study)
    if study["evidence"]:
        _evidence(doc, study)
    if study["plan"]:
        _schedule(doc, study["plan"], new_page=not study["evidence"])
    _pairs(doc, study)

    # python-docx assigns the current time to each package member.
    raw, out = BytesIO(), BytesIO()
    doc.save(raw)
    with ZipFile(raw) as source, ZipFile(out, "w") as dest:
        for name in sorted(source.namelist()):
            member = ZipInfo(name, (2000, 1, 1, 0, 0, 0))
            member.create_system = 3
            dest.writestr(member, source.read(name), compress_type=ZIP_DEFLATED)
    return out.getvalue()
