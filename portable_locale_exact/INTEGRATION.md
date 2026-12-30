# Exact locale numbers
Three offline, data-only operations. Four explicitly supported ASCII-digit display conventions, no system locale, database, user location inference, or third-party package. These are intentionally limited conventions, not complete locale support. Decimal input is a string with at most 24 integral and 12 fractional digits. Round half away from zero, normalize rounded negative zero, never convert through binary floating-point. Parse exact separators, strictly validate grouping, and return a canonical decimal string. Percent format scales by 100; parse reverses that; byte size distinguishes SI and IEC with post-rounding promotion. Outputs are for presentation, not financial or other high-stakes decisions.
 
Reproduce:
```
python3 -B generate.py /tmp/locale-cases.json
python3 -B verify.py /tmp/locale-cases.json
node verify.mjs /tmp/locale-cases.json
printf '%s' '{"bytes":"1536","locale":"de-DE","system":"IEC","places":1}' | python3 -B cli.py locale.byte_size
```
The Decimal review oracle and the installed Intl compatibility checks are independent of the integer implementations. No Humanize or Babel downloaded or invoked. No claim of plugin activation in other hosts.
