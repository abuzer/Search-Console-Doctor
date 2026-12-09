# Search Console Doctor

Evidence from supplied CSV rows. No causal diagnosis is established.

Context (user-declared): Synthetic example.com data; Web; no filters

| Metric | Before | After | Change |
|---|---:|---:|---:|
| clicks | 340 | 215 | -125 |
| impressions | 8,000 | 8,000 | 0 |
| ctr | 4.25% | 2.69% | -1.56 pp |
| position | 3.62 | 3.62 | 0.00 |

## Observations and next checks

- Supplied rows contain fewer clicks in the after period. Find the losing segments below; reconcile with GSC chart totals and a dated trend export.
- CTR fell while aggregate average position changed by less than one position. Check matched query mix, device/country mix, titles and historical SERP evidence. This does not establish AI impact.

## Largest click losses in supplied segments

| Segment | Presence | Before clicks | After clicks | Change |
|---|---|---:|---:|---:|
| page=https://example.com/docs | both | 200 | 100 | -100 |
| page=https://example.com/guides | both | 60 | 25 | -35 |

An absent segment is treated as zero only for export arithmetic; absence does not prove zero site traffic or deindexing.

## Arithmetic, not causation

Impression component: +0.00 clicks; CTR component: -125.00 clicks. Symmetric arithmetic decomposition of click change; not causes or recoverable clicks.

## Data limitations

- No Date column: date coverage and export completeness cannot be verified; periods are user-declared.
- Totals describe supplied rows, not verified property totals. Table limits, filters and omitted queries can change coverage.
- Property, search type, filters, aggregation and data finality must match; the CSV cannot verify these settings.
- Weighted position is an approximation from rounded row averages; mix changes can move the average without individual ranking changes.
- No causal attribution: these exports alone cannot establish an algorithm update, AI Overview impact, indexing failure or seasonality.

## Input provenance

- before: before.csv; 2026-10-01 to 2026-10-28; 3 rows; SHA-256 `55ad665072a7939fa9c98a4a069a86c538b9263ae7b0787ff7ee95350ff04f1c`.
- after: after.csv; 2026-10-29 to 2026-11-25; 3 rows; SHA-256 `13cbba5d1263bc0f94b82afd82afae09b7c3e99c8b3ef630e40e192ff7ddcc0b`.
