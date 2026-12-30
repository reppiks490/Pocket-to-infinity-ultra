# Offline facts in the Pocket solver

Five public data files were downloaded on 2026-12-30 UTC and checked as data. Their URLs, original byte counts, original SHA-256 hashes, extracted row counts and CSV hashes are in [sources.json](sources.json). The local solver uses the five CSV extracts, with 2,752 rows in total. Source line numbers are one based and include the original headers. Runtime input cannot specify a path or network location.

## Sources and interpretation

- NIST, Fundamental Physical Constants, 2018 and 2022 CODATA adjustments. The tables contain 354 and 355 quantities. Amounts and standard uncertainties use the published digits. A value shown with an ellipsis stays abbreviated. The comparison tool refuses to subtract two abbreviated displays or two different units. Parenthetical “exact” is the source's designation.
- US Census Bureau, Population Estimates Program, Vintage 2024. July 1 estimates for 2020 through 2024 cover 50 states, the District of Columbia, Puerto Rico and the US total. Puerto Rico is separate from the US total. Later vintages can revise these numbers.
- US Bureau of Labor Statistics, CPI for All Urban Consumers, all items in US city average, series CUUR0000SA0, monthly and unadjusted. The extract runs from 1913-01 to 2026-11. October 2025 is flagged X and remains missing. Equivalent dollars are the input amount multiplied by the target index and divided by the source index, rounded half up to cents. These are general price comparisons.
- NOAA Global Monitoring Laboratory, Trends in Atmospheric Carbon Dioxide, Mauna Loa monthly means. Credit NOAA GML for this record. See [the provider's citation guidance](https://gml.noaa.gov/ccgg/trends/) for scientific publications. This extract starts in 1975 and ends November 2026. The solver uses only complete years through 2025, averaging the twelve published monthly means with equal weights. It identifies interpolated values, the shift to Maunakea in December 2022 and the return in July 2023. This is a station record. The calculated annual means can differ from official averages using other weighting.

## Rights and reproduction

The included CSVs contain factual values and source identifiers from the listed public US agency tables. They exclude logos, website content, external programs and pre-1975 Scripps data. No agency endorsement is implied. Cite the providers and the edition or vintage when reusing results.

The extracts and hash manifest are included for offline use. To reproduce extraction from independently preserved originals, name the files by their keys in sources.json and run `python3 -I -B scripts/prepare_task_data.py DIRECTORY`. The command checks the original bytes, derives the CSVs again and checks every output byte. The BLS and NOAA URLs can change as new months are added. Use a new reviewed snapshot for updates. A changed source cannot silently replace a pinned edition.
