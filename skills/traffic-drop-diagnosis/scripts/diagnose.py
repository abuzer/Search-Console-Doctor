#!/usr/bin/env python3
"""Compare two English Search Console CSV exports; standard library only."""

import argparse
import csv
from dataclasses import dataclass
from datetime import date
import hashlib
import io
import json
import math
from pathlib import Path
import re
import sys

VERSION = "0.1.0"
DIMENSIONS = {
    "page": ("page", "pages", "top pages"),
    "query": ("query", "queries", "top queries"),
    "country": ("country", "countries"),
    "device": ("device", "devices"),
    "search appearance": ("search appearance",),
}


class InputError(ValueError):
    """An input cannot be safely compared."""


def number(value, field, line):
    # Only English exports: never silently interpret decimal commas as thousands.
    value = (value or "").strip()
    if not re.fullmatch(r"(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?", value):
        raise InputError(f"Row {line}: invalid {field}: {value!r}; use English numeric formatting.")
    result = float(value.replace(",", ""))
    if not math.isfinite(result):
        raise InputError(f"Row {line}: {field} must be finite.")
    return result


def iso_date(value):
    try:
        return date.fromisoformat(value)
    except (ValueError, TypeError):
        raise InputError(f"Invalid date {value!r}; use YYYY-MM-DD.") from None


@dataclass
class Metrics:
    clicks: int = 0
    impressions: int = 0
    position_sum: float = 0.0

    def add(self, clicks, impressions, position):
        self.clicks += clicks
        self.impressions += impressions
        self.position_sum += impressions * position

    def as_dict(self):
        return {
            "clicks": self.clicks,
            "impressions": self.impressions,
            "ctr": self.clicks / self.impressions if self.impressions else None,
            "position": self.position_sum / self.impressions if self.impressions else None,
        }


def load_export(path, start, end):
    raw = Path(path).read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise InputError(f"{path}: expected a UTF-8 CSV.") from None
    reader = csv.DictReader(io.StringIO(text))
    original_headers = reader.fieldnames or []
    headers = [h.strip().lower() for h in original_headers]
    if len(set(headers)) != len(headers):
        raise InputError(f"{path}: duplicate CSV headers.")
    lookup = dict(zip(headers, original_headers))
    for field in ("clicks", "impressions", "position"):
        if field not in lookup:
            raise InputError(f"{path}: missing {field!r} column. Export each period separately in English.")
    dimensions = []
    for canonical, aliases in DIMENSIONS.items():
        found = [alias for alias in aliases if alias in lookup]
        if len(found) > 1:
            raise InputError(f"{path}: ambiguous {canonical} columns.")
        if found:
            dimensions.append((canonical, lookup[found[0]]))
    date_header = lookup.get("date")
    if not dimensions and not date_header:
        raise InputError(f"{path}: expected Date, Top pages, Top queries, Country, Device, or Search appearance.")
    allowed = {"clicks", "impressions", "position", "ctr", "date"}
    allowed.update(alias for aliases in DIMENSIONS.values() for alias in aliases)
    unknown = set(headers) - allowed
    if unknown:
        raise InputError(f"{path}: unsupported columns {sorted(unknown)}. Use a single-period standard export.")
    groups, total, seen, dates = {}, Metrics(), set(), set()
    count = 0
    for line, row in enumerate(reader, 2):
        if None in row or any(value is None for value in row.values()):
            raise InputError(f"{path}, row {line}: column count does not match headers.")
        clicks = number(row[lookup["clicks"]], "clicks", line)
        impressions = number(row[lookup["impressions"]], "impressions", line)
        if not clicks.is_integer() or not impressions.is_integer():
            raise InputError(f"Row {line}: clicks and impressions must be whole numbers.")
        if clicks > impressions:
            raise InputError(f"Row {line}: clicks cannot exceed impressions.")
        pos_text = row[lookup["position"]].strip()
        position = number(pos_text, "position", line) if pos_text else 0
        if impressions and position < 1:
            raise InputError(f"Row {line}: position must be at least 1 when impressions are positive.")
        key = tuple(row[column].strip() for _, column in dimensions)
        if any(not value for value in key):
            raise InputError(f"Row {line}: dimension values cannot be empty.")
        day = None
        if date_header:
            day = iso_date(row[date_header].strip())
            if not start <= day <= end:
                raise InputError(f"Row {line}: {day} lies outside the declared period.")
            dates.add(day)
        identity = (day, key)
        if identity in seen:
            raise InputError(f"Row {line}: duplicate dimension/date key; possible overlapping exports.")
        seen.add(identity)
        groups.setdefault(key, Metrics()).add(int(clicks), int(impressions), position)
        total.add(int(clicks), int(impressions), position)
        count += 1
    if not count:
        raise InputError(f"{path}: export is empty.")
    if not total.impressions:
        raise InputError(f"{path}: export has no impressions; comparison is not informative.")
    expected = (end - start).days + 1
    warnings = []
    if date_header and len(dates) != expected:
        raise InputError(f"{path}: only {len(dates)} of {expected} declared dates are present; supply complete dated data.")
    if not date_header:
        warnings.append("No Date column: date coverage and export completeness cannot be verified; periods are user-declared.")
    if dimensions:
        warnings.append("Totals describe supplied rows, not verified property totals. Table limits, filters and omitted queries can change coverage.")
    return {
        "groups": groups, "total": total.as_dict(),
        "dimensions": [name for name, _ in dimensions],
        "source": {"file": Path(path).name, "sha256": hashlib.sha256(raw).hexdigest(),
                   "rows": count, "start": start.isoformat(), "end": end.isoformat(),
                   "days": expected, "date_coverage_verified": bool(date_header)},
        "warnings": warnings,
    }


def relative(before, after):
    return (after - before) / before if before else None


def difference(before, after):
    return {
        "clicks": after["clicks"] - before["clicks"],
        "clicks_relative": relative(before["clicks"], after["clicks"]),
        "impressions": after["impressions"] - before["impressions"],
        "impressions_relative": relative(before["impressions"], after["impressions"]),
        "ctr_percentage_points": ((after["ctr"] - before["ctr"]) * 100
                                  if before["ctr"] is not None and after["ctr"] is not None else None),
        "position": (after["position"] - before["position"]
                     if before["position"] is not None and after["position"] is not None else None),
    }


def compare(before_path, after_path, before_start, before_end, after_start, after_end, context="Not supplied"):
    bs, be, ats, ae = map(iso_date, (before_start, before_end, after_start, after_end))
    if bs > be or ats > ae:
        raise InputError("Each start date must precede or equal its end date.")
    if be >= ats:
        raise InputError("The before period must end before the after period begins.")
    if (be - bs) != (ae - ats):
        raise InputError("Use equal-length comparison periods; unequal totals would be misleading.")
    old = load_export(before_path, bs, be)
    new = load_export(after_path, ats, ae)
    if old["dimensions"] != new["dimensions"]:
        raise InputError("Both exports must use the same dimensions.")
    b, a = old["total"], new["total"]
    delta = difference(b, a)
    warnings = list(dict.fromkeys(old["warnings"] + new["warnings"]))
    warnings.extend([
        "Property, search type, filters, aggregation and data finality must match; the CSV cannot verify these settings.",
        "Weighted position is an approximation from rounded row averages; mix changes can move the average without individual ranking changes.",
        "No causal attribution: these exports alone cannot establish an algorithm update, AI Overview impact, indexing failure or seasonality.",
    ])
    if (be - bs).days + 1 < 28:
        warnings.append("Short comparison periods are noisy; consider at least 28 days and a year-over-year check.")
    if bs.weekday() != ats.weekday():
        warnings.append("Periods begin on different weekdays; check weekday composition and seasonality.")
    patterns = []
    if delta["clicks"] < 0:
        patterns.append({"observation": "Supplied rows contain fewer clicks in the after period.",
                         "next_check": "Find the losing segments below; reconcile with GSC chart totals and a dated trend export."})
        if delta["position"] >= 1:
            patterns.append({"observation": "Aggregate average position worsened by at least one position.",
                             "next_check": "Compare matched queries/pages within the same country and device; inspect deployment and indexing evidence."})
        if abs(delta["position"]) < 1 and delta["ctr_percentage_points"] < 0:
            patterns.append({"observation": "CTR fell while aggregate average position changed by less than one position.",
                             "next_check": "Check matched query mix, device/country mix, titles and historical SERP evidence. This does not establish AI impact."})
        if delta["impressions"] < 0:
            patterns.append({"observation": "Impressions also fell.",
                             "next_check": "Separate search-demand changes from visibility changes using Google Trends, matched queries and indexing data."})
    else:
        patterns.append({"observation": "No aggregate click decline in the supplied rows.",
                         "next_check": "Inspect segment losses if relevant; a net gain can hide local declines."})
    segments = []
    if old["dimensions"]:
        for key in sorted(set(old["groups"]) | set(new["groups"])):
            left = old["groups"].get(key)
            right = new["groups"].get(key)
            bm, am = (left or Metrics()).as_dict(), (right or Metrics()).as_dict()
            segments.append({"key": dict(zip(old["dimensions"], key)),
                             "presence": "both" if left and right else ("before_only" if left else "after_only"),
                             "before": bm, "after": am, "change": difference(bm, am)})
    segments.sort(key=lambda row: (row["change"]["clicks"], tuple(row["key"].values())))
    # Symmetric arithmetic attribution of C = I * CTR. Not a causal model or forecast.
    decomposition = {
        "impression_component": (a["impressions"] - b["impressions"]) * (a["ctr"] + b["ctr"]) / 2,
        "ctr_component": (a["ctr"] - b["ctr"]) * (a["impressions"] + b["impressions"]) / 2,
        "meaning": "Symmetric arithmetic decomposition of click change; not causes or recoverable clicks.",
    }
    return {
        "schema_version": 1, "tool_version": VERSION, "context": context,
        "sources": {"before": old["source"], "after": new["source"]},
        "dimensions": old["dimensions"], "before": b, "after": a, "change": delta,
        "click_change_decomposition": decomposition, "patterns": patterns,
        "segments": segments, "warnings": warnings,
        "segment_presence_note": "An absent segment is treated as zero only for export arithmetic; absence does not prove zero site traffic or deindexing.",
    }


def display(value, kind="number"):
    if value is None:
        return "n/a"
    if kind == "percent":
        return f"{value * 100:.2f}%"
    return f"{value:,.2f}" if isinstance(value, float) else f"{value:,}"


def safe_cell(value):
    return str(value).replace("\\", "\\\\").replace("|", "\\|").replace("\n", " ").replace("\r", " ").replace("<", "&lt;").replace(">", "&gt;")


def markdown(report):
    lines = ["# Search Console Doctor", "", "Evidence from supplied CSV rows. No causal diagnosis is established.", "",
             f"Context (user-declared): {safe_cell(report['context'])}", "",
             "| Metric | Before | After | Change |", "|---|---:|---:|---:|"]
    for metric in ("clicks", "impressions", "ctr", "position"):
        kind = "percent" if metric == "ctr" else "number"
        change_key = "ctr_percentage_points" if metric == "ctr" else metric
        change = display(report["change"][change_key])
        if metric == "ctr":
            change += " pp"
        lines.append(f"| {metric} | {display(report['before'][metric], kind)} | {display(report['after'][metric], kind)} | {change} |")
    lines.extend(["", "## Observations and next checks", ""])
    for pattern in report["patterns"]:
        lines.append(f"- {pattern['observation']} {pattern['next_check']}")
    if report["segments"]:
        lines.extend(["", "## Largest click losses in supplied segments", "",
                      "| Segment | Presence | Before clicks | After clicks | Change |",
                      "|---|---|---:|---:|---:|"])
        losses = [s for s in report["segments"] if s["change"]["clicks"] < 0][:10]
        for row in losses:
            key = "; ".join(f"{k}={v}" for k, v in row["key"].items())
            lines.append(f"| {safe_cell(key)} | {row['presence']} | {row['before']['clicks']} | {row['after']['clicks']} | {row['change']['clicks']} |")
        if not losses:
            lines.append("| No losing supplied segments | — | — | — | — |")
        lines.extend(["", report["segment_presence_note"]])
    lines.extend(["", "## Arithmetic, not causation", ""])
    dec = report["click_change_decomposition"]
    lines.append(f"Impression component: {dec['impression_component']:+.2f} clicks; CTR component: {dec['ctr_component']:+.2f} clicks. {dec['meaning']}")
    lines.extend(["", "## Data limitations", ""])
    lines.extend(f"- {warning}" for warning in report["warnings"])
    lines.extend(["", "## Input provenance", ""])
    for period, source in report["sources"].items():
        lines.append(f"- {period}: {safe_cell(source['file'])}; {source['start']} to {source['end']}; {source['rows']} rows; SHA-256 `{source['sha256']}`.")
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=VERSION)
    for field in ("before", "after", "before-start", "before-end", "after-start", "after-end"):
        parser.add_argument(f"--{field}", required=True)
    parser.add_argument("--context", default="Not supplied; confirm property, search type and filters before interpretation.")
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    args = parser.parse_args(argv)
    try:
        report = compare(args.before, args.after, args.before_start, args.before_end,
                         args.after_start, args.after_end, args.context)
        output = json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n" if args.format == "json" else markdown(report)
        sys.stdout.write(output)
    except (InputError, OSError, csv.Error) as error:
        parser.exit(2, f"Error: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
