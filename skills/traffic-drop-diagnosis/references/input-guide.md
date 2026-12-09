# Input guide

## Export two periods

1. In Google Search Console, open Performance → Search results for the intended property.
2. Select one completed date range, search type and any relevant filters. Record those settings. Prefer at least 28 days; align weekdays and consider a year-over-year comparison.
3. Export CSV. If the download is a ZIP, extract it and choose one table, such as Pages.csv, Queries.csv or Dates.csv. Filenames may vary by locale.
4. Set the second completed, equal-length date range with the same settings and export the same table again.
5. Supply both files and the exact inclusive dates. Native side-by-side comparison exports are not supported in v0.1. Export each period separately.

Do not rename a Queries table as Pages or concatenate tables from an export ZIP. Use English export headers and numbers. Other locales, Excel files, semicolon-delimited CSV and API JSON need an explicit conversion first.

## Supported shape

Required metric columns: `Clicks`, `Impressions`, `Position`. Optional `CTR` is ignored and recomputed from counts.

At least one supported dimension: `Date`, `Top pages`/`Page`, `Top queries`/`Query`, `Country`, `Device`, `Search appearance`. Multiple dimensions in an API-derived CSV are accepted if each full dimension tuple is unique per date and both files use the same dimensions and aggregation. Date-only data produces a total comparison without matched-date segment comparisons.

```csv
Top pages,Clicks,Impressions,CTR,Position
https://example.com/docs,200,4000,5%,3
https://example.com/pricing,80,1000,8%,2
```

UTF-8 with an optional BOM; comma separator; English numbers. Quote thousands separators, for example `"1,234"`. Decimal commas and nonnumeric placeholders are rejected. Position must be at least 1 for positive impressions. Empty position is accepted only for zero-impression rows.

## Validation and limitations

- Equal-length, ordered, non-overlapping periods are required. The script does not assess whether a user-declared date range matches a file with no Date column.
- Dated exports must contain every declared date somewhere in the file, and no rows outside the period. Presence of dates does not prove complete segment coverage on each day.
- Duplicate full dimension/date keys, missing metrics, malformed row widths, negative/nonfinite counts, fractional counts and clicks above impressions are rejected.
- Metric-only totals, comparison-column exports and unknown columns are rejected to avoid silently mixing schemas.
- Search Console UI table exports can be limited; anonymized queries and different aggregations can produce discrepancies with chart totals. An absent row is unknown outside the supplied export.
- CTR is total clicks / total impressions; position is weighted by impressions. Rounded row positions and changing query mix limit its interpretation. Do not sum rows from incompatible aggregation levels.
- Data freshness, filters, property and search type must be confirmed outside these CSVs. The tool does not fetch Search Console, Google Trends, SERPs or indexing data.
- Signals use simple, disclosed heuristics: one position is a prompt to investigate; less than one is described only as a small aggregate change. They are not statistical significance tests.

## Sources

Reviewed 2026-12-09. Source documentation can change.

- [Google: debugging Search traffic drops](https://developers.google.com/search/docs/monitor-debug/debugging-search-traffic-drops)
- [Google: Performance report overview](https://support.google.com/webmasters/answer/7576553?hl=en)
- [Google: clicks, impressions and position](https://support.google.com/webmasters/answer/7042828?hl=en)
