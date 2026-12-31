"""Produce a deterministic, editable Excel companion to a normalized study."""

from datetime import date, datetime
from io import BytesIO
from math import ceil, isfinite

from xlsxwriter import Workbook
from paired import change


_NAVY = "#152747"
_TEAL = "#00796B"
_BLUE = "#265BA8"


def _styles(book):
    def style(**options):
        return book.add_format({
            "font_name": "Calibri", "font_size": 11, "font_color": _NAVY,
            "valign": "vcenter", **options,
        })

    return {
        "brand": style(bg_color=_TEAL, font_color="white", bold=True, indent=1),
        "title": style(bg_color=_NAVY, font_color="white", bold=True, font_size=16,
                       indent=1, text_wrap=True),
        "hint": style(bg_color="#E7EFF9", font_color=_NAVY, indent=1, text_wrap=True),
        "header": style(bg_color=_NAVY, font_color="white", indent=1, bold=True),
        "label": style(indent=1, bottom=1, bottom_color="#DCE6F2"),
        "result": style(bg_color="#DCF4EB", font_color="#00584D", bold=True, indent=1,
                        align="right", bottom=1, bottom_color="white"),
        "input": style(bg_color="#E9F2FF", font_color=_BLUE, align="right", indent=1),
        "text": style(text_wrap=True, indent=1),
        "number": style(align="right", indent=1),
        "date": style(num_format="yyyy-mm-dd", align="center"),
        "warning": style(bg_color="#FFE7D7", font_color="#8B3008", bold=True),
    }


def _text(value):
    # write_string() otherwise silently truncates text too long for Excel.
    if not isinstance(value, str) or len(value.encode("utf-16-le")) > 2 * 32767:
        raise ValueError("invalid spreadsheet text")
    return value


def _height(values, widths):
    lines = max(sum(max(1, ceil(len(part) / (width - 5))) for part in str(value).split("\n"))
                for value, width in zip(values, widths))
    return min(400, max(23, 6 + 16 * lines))


def _sheet(book, name, widths):
    sheet = book.add_worksheet(name)
    sheet.hide_gridlines(2)
    sheet.set_landscape()
    sheet.set_paper(9)  # A4
    sheet.fit_to_pages(1, 1 if name == "Dashboard" else 0)
    sheet.set_margins(.3, .3, .5, .5)
    sheet.set_footer("&LPocket to Infinity   /   &A&R&P of &N")
    sheet.set_tab_color(_TEAL if name == "Dashboard" else _BLUE)
    sheet.set_default_row(23)
    for index, width in enumerate(widths):
        sheet.set_column(index, index, width)
    return sheet


def _table(book, styles, name, widths, headers, count, description, note):
    sheet = _sheet(book, name, widths)
    last = len(headers) - 1
    sheet.merge_range(0, 0, 0, last, f"POCKET TO INFINITY    /    {name.upper()}", styles["brand"])
    sheet.merge_range(1, 0, 1, last, description, styles["title"])
    sheet.set_row(1, 38)
    sheet.merge_range(2, 0, 2, last, note, styles["hint"])
    sheet.set_row(2, 34)
    sheet.write_row(3, 0, headers, styles["header"])
    sheet.set_row(3, 27)
    sheet.freeze_panes(4, 1)
    sheet.repeat_rows(0, 3)
    sheet.autofilter(3, 0, count + 3, last)
    sheet.conditional_format(4, 0, count + 3, last,
                             {"type": "formula", "criteria": "=MOD(ROW(),2)=0",
                              "format": book.add_format({"bg_color": "#F3F6FA"})})
    return sheet


def _measurements(book, styles, rows, objective):
    widths = [34, 21, 21, 21, 21]
    headers = ["Pair ID", "Before", "After", "Change", "Direction"]
    if objective:
        widths += [21, 21]
        headers += ["Gain", "Guardrail"]
    sheet = _table(book, styles, "Pairs", widths, headers, len(rows),
                   "Matched measurements",
                   "Edit the blue numbers in place. Keep both measurements for every ID. "
                   "Change = after minus before. Filters affect this sheet only.")
    last = 3 + len(rows)
    sheet.data_validation(4, 1, last, 2, {
        "validate": "decimal", "criteria": "between", "minimum": -1e9, "maximum": 1e9,
        "ignore_blank": False, "error_title": "Number required",
        "error_message": "Use a number between −1 billion and 1 billion.",
    })
    sheet.conditional_format(4, 0, last, 4, {"type": "formula", "criteria": '=$E5="Check pair"',
                                             "format": styles["warning"], "stop_if_true": True})
    sheet.conditional_format(4, 3, last, 3, {"type": "data_bar", "bar_color": "#65CDBC"})
    if objective:
        sheet.conditional_format(4, 6, last, 6, {"type": "formula", "criteria": '=$G5="Regression"',
                                                "format": styles["warning"]})
    for r, pair in enumerate(rows, 4):
        identifier = _text(pair["id"])
        sheet.set_row(r, _height([identifier], widths))
        sheet.write_string(r, 0, identifier, styles["text"])
        for column, key in enumerate(("before", "after"), 1):
            value = pair[key]
            if type(value) not in (int, float) or not -1e9 <= value <= 1e9:
                raise ValueError("invalid paired measurement")
            sheet.write_number(r, column, value, styles["input"])
        delta = change(pair["before"], pair["after"])
        direction = "Increased" if delta > 0 else "Decreased" if delta < 0 else "Tie"
        i = r + 1
        # Validation alone can be bypassed by pasting, clearing or inserting errors.
        valid = (f'AND(COUNT(B{i}:C{i})=2,MIN(B{i}:C{i})>=-1E9,MAX(B{i}:C{i})<=1E9,'
                 f'LEN(TRIM(A{i}))>0)')
        sheet.write_formula(r, 3, f'=IFERROR(IF({valid},ROUND(C{i}-B{i},14-INT(LOG10(MAX(ABS(C{i}),ABS(B{i}),1E-99)))),""),"")',
                            styles["number"], delta)
        sheet.write_formula(r, 4, f'=IF(ISNUMBER(D{i}),IF(D{i}>0,"Increased",'
                            f'IF(D{i}<0,"Decreased","Tie")),"Check pair")',
                            styles["text"], direction)
        if objective:
            gain = delta if objective["better"] == "higher" else -delta
            flag = "Regression" if gain < -objective["max_regression"] else "Within limit"
            sheet.write_formula(r, 5, f'=IF(Decision!$B$12="Ready",'
                                f'IF(Decision!$B$4="higher",D{i},-D{i}),"")',
                                styles["number"], gain)
            sheet.write_formula(r, 6, f'=IF(ISNUMBER(F{i}),IF(F{i}<-Decision!$B$6,'
                                '"Regression","Within limit"),"")', styles["text"], flag)


def _decision(book, styles, objective, n):
    """Re-evaluate the numerical goal only. Citation review is independent."""
    sheet = _sheet(book, "Decision", [25, 24, 65])
    sheet.merge_range("A1:C1", "POCKET TO INFINITY    /    DECISION", styles["brand"])
    sheet.merge_range("A2:C2", "Does the measured change meet the target?", styles["title"])
    sheet.set_row(1, 38)
    sheet.write_row("A3", ["Measure", "Value", "How to read it"], styles["header"])
    labels = [
        ("Better direction", "Select higher or lower. Gains point in the better direction."),
        ("Minimum gain", "Required improvement in the original measurement unit."),
        ("Maximum loss", "Largest acceptable loss for any one pair. See Pairs, column G."),
        ("Mean gain", "Average change with its sign reversed when lower is better."),
        ("Lower bound", "Lower end of the 95% interval for mean gain."),
        ("Upper bound", "Upper end of the 95% interval for mean gain."),
        ("Regressions", "Count of pairs that exceed the maximum loss."),
        ("Verdict", "A regression takes priority. Otherwise compare the interval with the target."),
        ("Input check", "Edit the blue cells. A blank or invalid value pauses the verdict."),
    ]
    for r, (label, note) in enumerate(labels, 3):
        sheet.set_row(r, 38)
        sheet.write_string(r, 0, label, styles["label"])
        sheet.write_string(r, 2, note, styles["hint"])
    sheet.write_string("B4", objective["better"], styles["input"])
    sheet.write_number("B5", objective["min_gain"], styles["input"])
    sheet.write_number("B6", objective["max_regression"], styles["input"])
    sheet.data_validation("B4", {"validate": "list", "source": ["higher", "lower"],
                                 "ignore_blank": False})
    sheet.data_validation("B5:B6", {"validate": "decimal", "criteria": "between",
                                    "minimum": 0, "maximum": 2e9, "ignore_blank": False})
    sheet.write_formula("B12", '=IFERROR(IF(AND(OR(B4="higher",B4="lower"),'
                        'COUNT(B5:B6)=2,MIN(B5:B6)>=0,MAX(B5:B6)<=2E9),'
                        f'IF(Dashboard!B6={n},"Ready","Check pairs"),"Check target"),'
                        '"Check target")', styles["result"], "Ready")
    low, high = objective["gain_interval"]
    formulas = [
        ('IF(B4="higher",Dashboard!B9,-Dashboard!B9)', objective["mean_gain"]),
        ('IF(B4="higher",Dashboard!B12,-Dashboard!B13)', low),
        ('IF(B4="higher",Dashboard!B13,-Dashboard!B12)', high),
        (f'COUNTIF(Pairs!G5:G{n + 4},"Regression")', len(objective["exceptions"])),
        ('IF(B10>0,"regression",IF(B8>=B5,"meets_target",'
         'IF(B9<B5,"misses_target","inconclusive")))', objective["verdict"]),
    ]
    for r, (formula, cache) in enumerate(formulas, 7):
        sheet.write_formula(f"B{r}", f'=IF($B$12="Ready",{formula},$B$12)',
                            styles["result"], cache)
    sheet.conditional_format("B11", {"type": "formula", "criteria": '=B11<>"meets_target"',
                                     "format": styles["warning"]})
    sheet.merge_range("A14:C14", "The verdict covers measurements only. Check the study "
                      "assumptions and source evidence separately before acting.", styles["hint"])
    sheet.set_row(13, 38)


def _charts(book, sheet, n):
    scatter = book.add_chart({"type": "scatter"})
    scatter.add_series({
        "name": "Matched pairs", "categories": ["Pairs", 4, 1, n + 3, 1],
        "values": ["Pairs", 4, 2, n + 3, 2],
        "marker": {"type": "circle", "size": 6, "fill": {"color": _TEAL},
                   "border": {"color": "#00594D"}},
    })
    scatter.show_hidden_data()
    scatter.set_x_axis({"name": "Before", "label_position": "low"})
    scatter.set_y_axis({"name": "After", "label_position": "low"})
    bars = book.add_chart({"type": "column"})
    bars.add_series({
        "name": "Number of pairs", "categories": ["Dashboard", 13, 0, 15, 0],
        "values": ["Dashboard", 13, 1, 15, 1], "data_labels": {"value": True},
        "points": [{"fill": {"color": color}} for color in (_TEAL, _BLUE, "#8693AE")],
    })
    bars.set_y_axis({"min": 0, "num_format": "0", "major_unit": max(1, ceil(n / 5))})
    for chart, title, position in ((scatter, "One point per pair", "D5"),
                                   (bars, "Direction of change", "D15")):
        chart.set_title({"name": title, "name_font": {"color": _NAVY, "size": 13}})
        chart.set_legend({"none": True})
        chart.set_size({"width": 475, "height": 285})
        chart.set_chartarea({"border": {"color": "#DCE6F2"}})
        sheet.insert_chart(position, chart, {"description": title})


def _dashboard(book, styles, study):
    sheet = _sheet(book, "Dashboard", [29, 24, 3, 14, 14, 14, 14, 14])
    sheet.merge_range("A1:H1", "POCKET TO INFINITY    /    MATCHED STUDY", styles["brand"])
    # Merge blank first. Auto-detection on merge treats {=...} as an array
    # formula even when strings_to_formulas is off. Use write_string for input.
    sheet.merge_range("A2:H2", "", styles["title"])
    sheet.write_string("A2", _text(study["title"]), styles["title"])
    sheet.set_row(1, 55)
    metric = _text(study["metric"])
    unit = _text(study["unit"])
    sheet.merge_range("A3:H3", "", styles["hint"])
    sheet.write_string("A3", metric + (f"  /  {unit}" if unit else ""), styles["hint"])
    sheet.set_row(3, 8)
    sheet.write_row("A5", ["Measure", "Result"], styles["header"])
    stats = study["stats"]
    n = len(study["rows"])
    changes = f"Pairs!D5:D{n + 4}"
    radius = "TINV(0.05,B6-1)*B10/SQRT(B6)"
    sign = "IF(B14+B15=0,1,MIN(1,2*BINOMDIST(MIN(B14,B15),B14+B15,0.5,TRUE)))"
    metrics = [
        ("Valid pairs", f"COUNT({changes})", n),
        ("Before mean", f"AVERAGE(Pairs!B5:B{n + 4})", stats["before_mean"]),
        ("After mean", f"AVERAGE(Pairs!C5:C{n + 4})", stats["after_mean"]),
        ("Mean change", f"AVERAGE({changes})", stats["mean_delta"]),
        ("Change sample SD", f"STDEV({changes})", stats["sd_delta"]),
        ("Median change", f"MEDIAN({changes})", stats["median_delta"]),
        ("95% lower bound", f"B9-{radius}", stats["ci95"][0]),
        ("95% upper bound", f"B9+{radius}", stats["ci95"][1]),
        ("Increased", f'COUNTIF({changes},">0")', stats["increased"]),
        ("Decreased", f'COUNTIF({changes},"<0")', stats["decreased"]),
        ("Tie", 'B6-B14-B15', stats["ties"]),
        ("Sign test p", sign, stats["sign_p"]),
    ]

    def metric_row(r, label, formula, value):
        if type(value) not in (int, float) or not isfinite(value):
            raise ValueError("invalid dashboard value")
        sheet.write_string(r - 1, 0, label, styles["label"])
        if r != 6:
            formula = f'IF($B$6={n},{formula},"Check pairs")'
        sheet.write_formula(r - 1, 1, "=" + formula, styles["result"], value)

    for row, items in enumerate(metrics, 6):
        metric_row(row, *items)
    if "leave_one_out_mean_range" in stats:
        sheet.merge_range("A18:B18", "Mean change with one pair omitted", styles["header"])
        low, high = stats["leave_one_out_mean_range"]
        # Drop the extreme before summing to preserve small remaining deltas.
        for r, label, extreme, cached in [(19,"Minimum","MAX",low),(20,"Maximum","MIN",high)]:
            index = f"MATCH({extreme}({changes}),{changes},0)"
            formula = f"SUMPRODUCT(--(ROW({changes})-4<>{index}),{changes})/(B6-1)"
            metric_row(r, label, formula, cached)
    sheet.conditional_format("B6:B20", {"type": "formula", "criteria": f"=$B$6<>{n}",
                                         "format": styles["warning"]})
    sheet.merge_range("A21:B21", "Reading the results", styles["header"])
    for row, line in enumerate([
        f"Edit the {n} rows on Pairs. Fix any ‘Check pair’ rows before interpreting charts.",
        "Change is after minus before. Positive values indicate an increase.",
        "The 95% t interval for mean change assumes independent pairs and normal differences.",
        "The two-sided sign test asks if increases and decreases are equally likely. "
        "It excludes ties and returns 1 when all pairs tie.",
    ], 22):
        sheet.merge_range(f"A{row}:B{row}", line, styles["hint"])
        sheet.set_row(row - 1, 55)
    _charts(book, sheet, n)


def _snapshot(book, styles, name, headers, widths, rows, note):
    sheet = _table(book, styles, name, widths, headers, len(rows), name + " snapshot", note)
    for r, values in enumerate(rows, 4):
        sheet.set_row(r, _height(values, widths))
        for col, value in enumerate(values):
            if value is None:
                continue
            if isinstance(value, date):
                sheet.write_datetime(r, col, value, styles["date"])
            elif type(value) is int:
                sheet.write_number(r, col, value, styles["number"])
            else:
                sheet.write_string(r, col, _text(value), styles["text"])


def _snapshots(book, styles, study):
    if study["evidence"]:
        evidence = study["evidence"]
        headers = ["Source", "Title", "Page", "Claim", "Quote", "Status", "Start", "End"]
        widths = [20, 28, 13, 40, 54, 22, 14, 14]
        rows = [(e["source_id"], e["title"], e["page"], e["claim"], e["quote"],
                 e["status"], e["start"], e["end"]) for e in evidence]
        if all("id" in e for e in evidence):
            headers += ["Claim ID", "Span SHA-256", "Page SHA-256", "Rate check"]
            widths += [20, 24, 24, 19]
            rows = [(*values, e["id"], e.get("span_sha256"), e.get("page_sha256"), e.get("rate_status","unchecked"))
                    for values, e in zip(rows, evidence)]
        _snapshot(book, styles, "Evidence", headers, widths, rows,
                  "Review quote and rate checks separately. Character offsets "
                  "start at zero and exclude the end. Regenerate after editing source material.")
    plan = study["plan"]
    if plan:
        rows = [(t["id"], t["title"], t["owner"], t["days"], date.fromisoformat(t["start"]),
                 date.fromisoformat(t["finish"]), ", ".join(t["depends"])) for t in plan["tasks"]]
        headers = ["ID", "Task", "Owner", "Workdays", "Start", "Finish", "Depends on"]
        widths = [19, 37, 23, 17, 18, 18, 30]
        if all("wait_days" in t for t in plan["tasks"]):
            rows = [(*values, task["wait_days"]) for values, task in zip(rows, plan["tasks"])]
            headers.append("Wait days")
            widths.append(17)
        _snapshot(book, styles, "Plan", headers, widths, rows,
                  "Dates include the first and last workday. Each owner handles one task "
                  "at a time. Regenerate the schedule after changing assignments or dates.")


def build(study):
    """Return XLSX bytes from validated study data and its paired analysis."""
    rows = study["rows"]
    if not 2 <= len(rows) <= 500 or len(rows) != study["stats"]["n"]:
        raise ValueError("inconsistent study size")
    data = BytesIO()
    options = {"in_memory": True, "strings_to_formulas": False, "strings_to_urls": False}
    with Workbook(data, options) as book:
        book.set_properties({"author": "Pocket to Infinity", "created": datetime(2000, 1, 1)})
        styles = _styles(book)
        _dashboard(book, styles, study)
        decision = study.get("decision", {})
        objective = decision if "better" in decision else None
        _measurements(book, styles, rows, objective)
        if objective:
            _decision(book, styles, objective, len(rows))
        _snapshots(book, styles, study)
    if data.tell() >= 3_000_000:
        raise ValueError("workbook exceeds size budget")
    return data.getvalue()
