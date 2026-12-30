"""Read actual saved example bundles. Uses stdlib for files and openpyxl to inspect editable charts."""
from pathlib import Path
import csv
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from zipfile import ZipFile
from openpyxl import load_workbook


def verify(folder):
    count, data, steps = 0, 0, 0
    for name in ("trail-to-sky", "coast-handoff", "daylight-workbook"):
        work = folder / name
        inventory = set()
        for line in (work/"SHA256SUMS.txt").read_text().splitlines():
            digest, path = line.split("  ", 1)
            assert path == Path(path).name and path not in inventory
            inventory.add(path)
            raw = (work/path).read_bytes()
            assert hashlib.sha256(raw).hexdigest()==digest
            count+=1
            data+=len(raw)
        assert {p.name for p in work.iterdir()}==inventory|{"SHA256SUMS.txt"}
        report = json.loads((work/"results.json").read_bytes())
        assert all(r["externalActions"]==0 for r in report["receipts"])
        steps+=len(report["receipts"])
    trail=folder/"trail-to-sky"
    report=json.loads((trail/"results.json").read_bytes())
    html=(trail/report["outputs"]["guide"]["filename"]).read_text()
    assert "Seattle" in html and "Sirius" in html and "<script" not in html and "<svg" in html
    schedule=next(trail.glob("*.ics")).read_bytes()
    assert b"\r\nBEGIN:VEVENT\r\n" in schedule and b"Sirius" in schedule and b"ATTENDEE" not in schedule
    coast=folder/"coast-handoff"
    assert ET.parse(coast/"map-field-route.svg").getroot().tag.endswith("}svg")
    kml=ET.parse(coast/"portable-earth.kml")
    geo=json.loads((coast/"portable-sites.geojson").read_bytes())
    assert len(geo["features"])==3
    assert len(kml.findall(".//{*}LineString"))==1
    assert [f["properties"]["name"] for f in geo["features"]]==["Seattle","Portland","San Francisco"]
    assert abs(geo["features"][0]["geometry"]["coordinates"][0]+122.33)<.02
    assert (coast/"portable-schedule.ics").read_bytes().count(b"BEGIN:VEVENT")==2
    winter=folder/"daylight-workbook"
    with (winter/"days-field-almanac.csv").open(newline="") as f:
        rows=list(csv.reader(f))
    assert len(rows)==29 and rows[0][1]=="daylightMinutes" and float(rows[1][1])<float(rows[-1][1])
    for kind in ("sheet","chart"):
        p=winter/("portable-"+kind+".xlsx")
        with ZipFile(p) as archive:
            assert archive.testzip() is None
            assert not any("vbaProject" in f or "externalLinks" in f for f in archive.namelist())
        w=load_workbook(p)
        sheet=w.active
        assert sheet.max_row==29
        assert len(sheet._charts)==int(kind=="chart")
        assert all(cell.data_type!="f" for r in sheet for cell in r)
        for index,row in enumerate(rows[1:],2):
            assert sheet.cell(index,1).value==row[0]
            assert abs(sheet.cell(index,2).value-float(row[1]))<1e-8
        w.close()
    assert steps==16
    return {"workflows":3,"steps":steps,"files_checked_including_results":count,"bytes":data,
            "checks":["SHA-256","HTML and calendar contents","SVG XML","KML geometry","GeoJSON order",
                      "CSV order","28 dates and measurements in both workbooks","editable chart","no formulas"]}


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Assertions must be enabled.")
    print(json.dumps(verify(Path(sys.argv[1])),indent=2))
