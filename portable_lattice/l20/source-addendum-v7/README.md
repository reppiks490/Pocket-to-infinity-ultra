# Lattice L20-P · immutable source addendum v7
Claim #1 8249525565, exact #150 parent
aa1e9205cf0e3195681bd8581336c232c5df2dcb.
Only two newly published original source ZIPs are nested: L02-H
supplied custody-inventory replay and L04-D strict point-in-time retrieval.
Prior immutable L20-I/L/M/N/O archives are referenced by exact commit,
path, length, Git blob and SHA-256, with independently rechecked saved
remote original bytes and CRC. No older original ZIPs are re-embedded.

| Mission | Additional distinct methods | Fixed fixtures | Scope |
| --- | ---: | ---: | --- |
| L02-H | 4 | 1 | Fixed supplied-inventory, exact custody restore and accepted-row multiset replay; strict gate vs explicitly partial accepted-only; digest/count output, no authenticity/privacy or source completeness. |
| L04-D | 4 | 1 | Explicit UTC Gregorian bitemporal query, unique revision/coordinate checks including excluded rows, maximum effective then maximum recorded cutoff; safe typed integer lexical subset, not source truth. |

Eight distinct methods and two fixed fixtures add to prior 682/78:
**690 distinct methods and 80 fixed fixtures** across separate immutable
capsules. L02-H also verifies exact projected parity receipt with
119 paired cases (107 accepted typed oracle equality, one strict gate,
seven shared refusals, four intentional narrower supported-domain
refusals), and 15 Node-only tamper/lexical refusals. L04-D includes
118 paired valid cases, 17 paired invalid and four intentionally
unsupported real lexical inputs. These are not additional test-method
or fixture credits. No blanket transport parity or hidden numeric
normalization is claimed. No new functional source authored by L20-P.

NATIVE_V7_EVIDENCE_INDEX.json separately records four historical v7
native source-bound evidence originals: 194 grid, 174 interval, 54
linked report compositions, and 170 repeated schema cases. This is
538 fixed request labels plus 54 compositions, separate units, not
methods. The saved remote ZIP byte lengths, SHA-256, Git blobs, CRC
and prior receipts were inspected only; no native evidence is bundled,
re-executed or credited. Linked report boundary includes the known
narrower native 1 MiB cap; direct linked 1,568,039B receipt passes
where native refuses. No current-main or whole-host claim; historical
main exact 61f4d7647e95531742b02afe20cd54f161b6f595.

From fresh extraction:
```sh
cd portable_lattice/l20/source-addendum-v7
sha256sum -c SHA256SUMS
python3 -I -B verify_addendum.py
python3 -I -B verify_addendum.py --rerun > /tmp/l20-p-replay.json
cmp /tmp/l20-p-replay.json replay.expected.json
# Optional: validate independently acquired prior immutable source originals
python3 -I -B verify_addendum.py --baseline /absolute/L20-I.zip --prior-addendum /absolute/L20-L.zip --prior-m /absolute/L20-M.zip --prior-n /absolute/L20-N.zip --prior-o /absolute/L20-O.zip
```

Structural verification checks exact ZIP identity, members and CRC
before synthetic fixed literal entrypoints are invoked. Static imports
and explicit subprocess module targets reviewed, no external code or
arbitrary dispatch. Existing Python/Node only, isolated extraction.
No installs, credentials, network/provider, MCP, browser/device,
cross-OS, live integration or deployment claim.
