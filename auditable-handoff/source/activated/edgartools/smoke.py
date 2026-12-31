"""Offline synthetic smoke for edgartools (Pocket wave 1). No SEC live fetch, no identity."""
import socket

_real_socket = socket.socket
class _BlockedSocket(_real_socket):
    def connect(self, *a, **k):
        raise RuntimeError("network blocked in smoke test")
    def connect_ex(self, *a, **k):
        raise RuntimeError("network blocked in smoke test")
socket.socket = _BlockedSocket

import edgar
from edgar.sgml.sgml_header import FilingHeader

# Synthetic SEC SGML header fixture (invented company/accession; not a real filing).
SGML = """<SEC-DOCUMENT>synthetic.txt : 20260115
<SEC-HEADER>synthetic.hdr.sgml : 20260115
<ACCEPTANCE-DATETIME>20260115120000
ACCESSION NUMBER:\t\t0001234567-26-000001
CONFORMED SUBMISSION TYPE:\t10-K
PUBLIC DOCUMENT COUNT:\t\t1
FILED AS OF DATE:\t\t20260115

FILER:

\tCOMPANY DATA:\t
\t\tCOMPANY CONFORMED NAME:\t\t\tSYNTHETIC TEST INC
\t\tCENTRAL INDEX KEY:\t\t\t0001234567
\t\tSTANDARD INDUSTRIAL CLASSIFICATION:\tTESTING [9999]
\t\tIRS NUMBER:\t\t\t\t123456789
\t\tSTATE OF INCORPORATION:\t\t\tDE
\t\tFISCAL YEAR END:\t\t\t1231

\tFILING VALUES:
\t\tFORM TYPE:\t\t10-K
\t\tSEC ACT:\t\t1934 Act
\t\tSEC FILE NUMBER:\t001-99999
\t\tFILM NUMBER:\t\t12345678

\tBUSINESS ADDRESS:\t
\t\tSTREET 1:\t\t1 TEST WAY
\t\tCITY:\t\t\tTESTVILLE
\t\tSTATE:\t\t\tDE
\t\tZIP:\t\t\t19999

</SEC-HEADER>
<DOCUMENT>
<TYPE>10-K
<SEQUENCE>1
<DESCRIPTION>Synthetic annual report
<TEXT>Synthetic filing body for offline parser smoke only.</TEXT>
</DOCUMENT>
</SEC-DOCUMENT>"""

header = FilingHeader.parse_from_sgml_text(SGML)
print(f"edgartools_version={edgar.__version__}")
print(f"accession_number={header.accession_number}")
print(f"form={header.form}")
print(f"filing_date={header.filing_date}")
print(f"filers={len(header.filers)}")
filer = header.filers[0]
print(f"company_name={filer.company_information.name}")
print(f"company_cik={filer.company_information.cik}")
print(f"business_city={filer.business_address.city}")
print(f"business_state={filer.business_address.state_or_country}")

assert header.accession_number == "0001234567-26-000001"
assert header.form == "10-K"
assert len(header.filers) == 1
assert filer.company_information.name == "SYNTHETIC TEST INC"
assert filer.company_information.cik == "0001234567"
print("SMOKE PASS edgartools")
