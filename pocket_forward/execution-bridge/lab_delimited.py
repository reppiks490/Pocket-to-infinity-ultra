"""Generate spreadsheet delimited files from literal cells, including controls on formula-like text."""
import csv
import io
import unicodedata
from lab_core import tool, require, artifact
from lab_files import _check_table


def _literal(value):
    if type(value) != str:
        return value, False
    require(not any(ord(ch)<32 and ch not in "\t\r\n" for ch in value), "Invalid control character")
    # Spreadsheet importers disagree about trimming and full-width punctuation.
    # Keep the original Unicode bytes, use normalization for detection only.
    start = unicodedata.normalize("NFKC", value)
    start = start.lstrip()
    while start and unicodedata.category(start[0]) == "Cf":
        start = start[1:].lstrip()
    if value.startswith(("\t","\r","\n")) or start.startswith(("=", "-", "+", "@")):
        return "'"+value, True
    return value, False


@tool("doc.delimited_file",
      "Create a UTF-8 CSV, semicolon file or TSV from a matrix or records. Quote all fields, use CRLF rows "
      "and prefix potentially active spreadsheet text with an apostrophe. Use XLSX to preserve literal strings exactly.",
      {"headers":["Label","Delta"],"rows":[["=10+20",3],["West",-1]]},
      {"rows":2,"columns":2,"protected":1,"delimiter":"comma","file":{"name":"table.csv"}})
def delimited_file(headers: list[str],rows: list,delimiter: str="comma",bom: bool=False):
    rows=_check_table(headers,rows)
    options={"comma":",","semicolon":";","tab":"\t"}
    require(delimiter in options,"Choose comma, semicolon or tab")
    out=io.StringIO(newline="")
    write=csv.writer(out,delimiter=options[delimiter],quoting=csv.QUOTE_ALL,lineterminator="\r\n")
    protected=0
    for row in [headers,*rows]:
        cells=[]
        for value in row:
            cell,altered=_literal(value)
            protected+=int(altered)
            cells.append(cell)
        write.writerow(cells)
    mime="text/tab-separated-values" if delimiter=="tab" else "text/csv"
    raw=out.getvalue().encode("utf-8-sig" if bom else "utf-8")
    return artifact("table.tsv" if delimiter=="tab" else "table.csv",mime,raw,
                    rows=len(rows),columns=len(headers),delimiter=delimiter,protected=protected,bom=bom)

