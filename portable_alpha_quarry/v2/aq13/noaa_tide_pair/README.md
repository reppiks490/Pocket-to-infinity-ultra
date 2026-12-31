# AQ13-V2 NOAA coastal tide pair — synthetic offline adapter

Run standard-library Python 3.10+:

    python3 -I -B tide_pair.py < example.json
    python3 -I -B test_tide_pair.py -v

Independent schema model for NOAA CO-OPS 6-minute water_level (observed) / predictions (predicted height). The wrapper requires caller-supplied identical 7-digit station, datum, metric or english units, GMT, explicit half-open window on six-minute clock grid, and distinct product. Only <=240 rows per response and <=24h window, <=64 KiB input. Station metadata.id if included must exactly match; omission visible and not proof of identity. Wrapper, row serialization (decimal strings and comma-delimited verified flag bits), strict fields and half-open time policy are deliberate synthetic fixture contract, not a claim of live server serialization or date query semantics. Negative heights permitted. No conversion between datum/units; metric height meters, English feet. GMT label interpreted UTC minute resolution for this limited civil-time model; no leap seconds or local timezone conversion. Explicit six-minute-grid only, not arbitrary subgrid matching.

Observed rows must have t,v,s,f,q, q=v, four binary verified flags all clear and nonnegative sample sigma. Preliminary excluded; do not interpret its different first flag as inferred bit. Verified flags screen inferred and tolerance violations conservatively. Sigma is a within-sample standard deviation, not total measurement uncertainty. Prediction rows t,v only; high/low or alternate schema refused. Duplicates within valid time window quarantine all rows at that timestamp before quality filtering. Exact Fraction residual observed minus supplied prediction, matched-only signed mean and MAE; empty pairs yield null. Unmatched accepted count and per-side rejected reason counts; no invented values, interpolation, prediction generation, time-weighted results or completeness claim.

Fixture station 0000000 and every reading deliberately fabricated, not NOAA observations/predictions or actual operational data. No requests, URLs executed, credentials, NOAA endorsement, live compatibility, navigation, safety, forecasting or governmental representation. Source docs only, not reproduced verbatim:
- NOAA CO-OPS [production API documentation](https://api.tidesandcurrents.noaa.gov/api/prod/) (products, units, datum, time zone, prediction spacing, throttling).
- NOAA CO-OPS [response help](https://api.tidesandcurrents.noaa.gov/api/prod/responseHelp.html) (observed quality/flags/sigma and tide prediction fields).
- NOAA National Ocean Service [usage FAQ](https://oceanservice.noaa.gov/about/faq.html) (US government materials generally public domain unless marked otherwise, credit NOAA, no implied endorsement or misrepresentation). No external data redistributed, no NOAA logos.
Docs checked 2026-12-31. Existing USGS agent key guidance remains respected, no USGS data calls. No NOAA data calls. Runtime no networking, third-party dependencies, registry or deployment.
