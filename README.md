# Search Console Doctor

**Your Google clicks dropped. Find where the loss is—and what to check next.**

Three free, MIT-licensed skills for Claude Code, with a local Python diagnostic for Search Console exports. Start with two CSV files. Get measured changes, losing segments, data limitations and investigation steps.

**No API keys. No paid SEO data subscriptions. No sign-up.** The Python tool runs locally with no dependencies beyond Python 3.10+. Using the skills in Claude Code requires access to Claude Code and may incur its normal usage costs.

```text
Two GSC exports → validated comparison → observations → next checks
```

## Try the working demo

Clone or download this repository, open a terminal in its root, then run:

```bash
python3 skills/traffic-drop-diagnosis/scripts/diagnose.py \
  --before examples/traffic-drop/before.csv \
  --after examples/traffic-drop/after.csv \
  --before-start 2026-10-01 --before-end 2026-10-28 \
  --after-start 2026-10-29 --after-end 2026-11-25 \
  --context 'Synthetic example.com data; Web; no filters'
```

The bundled example produces:

| Metric | Before | After | Change |
|---|---:|---:|---:|
| Clicks | 340 | 215 | −125 (−36.76%) |
| Impressions | 8,000 | 8,000 | 0 |
| CTR | 4.25% | 2.69% | −1.56 percentage points |
| Average position | 3.625 | 3.625 | 0 |

The largest supplied loss is `/docs`: 200 → 100 clicks. The report recommends investigating query mix, SERPs and titles. These numbers alone do not establish why the clicks fell.

**This is synthetic data, not a customer result or proof of recovered traffic.** Read the [complete generated report](examples/traffic-drop/report.md).

Add `--format json` for structured metrics, all segments, input hashes and tool version. Reports go to stdout; redirect to a local file if desired. `data/` and `reports/` are ignored by Git for your working exports.

## Install in Claude Code

From the repository root, copy the three skill folders into your project's `.claude/skills/` directory. Check for existing folders with the same names before copying.

```bash
mkdir -p .claude/skills
cp -R skills/traffic-drop-diagnosis .claude/skills/
cp -R skills/ctr-opportunity-review .claude/skills/
cp -R skills/recovery-action-plan .claude/skills/
```

For personal installation, use `~/.claude/skills/` as the destination instead. When working in a different project, copy to that project's `.claude/skills/` directory.

Then ask Claude Code:

> Use traffic-drop-diagnosis. Compare data/before.csv (1–28 October 2026) with data/after.csv (29 October–25 November 2026). Both are Pages exports for the same property, Web search, with identical filters. Show observed losses, possible explanations, and the next evidence to collect.

Or invoke `/traffic-drop-diagnosis` and provide your files, exact periods and export settings. Python must be available to run the bundled script.

The skill files follow the open Agent Skills format. Other compatible agents may load them; host-specific installation and end-to-end behavior have not been independently tested in this release. This is not a Claude.ai upload bundle or a hosted service.

## The skills

| Skill | Job |
|---|---|
| [traffic-drop-diagnosis](skills/traffic-drop-diagnosis/SKILL.md) | Validate two exports, calculate changes and guide an evidence-based investigation |
| [ctr-opportunity-review](skills/ctr-opportunity-review/SKILL.md) | Select CTR investigation candidates and design measurable title/snippet experiments |
| [recovery-action-plan](skills/recovery-action-plan/SKILL.md) | Prioritize supported actions, verification steps and follow-up measurement |

Only traffic-drop-diagnosis includes an executable calculator. The other skills guide analysis; they do not fetch live metrics or automatically edit your website.

## Use your own exports

Export each date range separately, using the same property, search type, filters and table. If GSC supplies a ZIP, extract it and select the same table from each download.

Supported: English UTF-8 CSV with `Clicks`, `Impressions`, `Position`, and a supported dimension such as `Top pages`, `Top queries` or `Date`. Optional `CTR` is recomputed. Both periods must have equal lengths and must not overlap.

See the [input guide](skills/traffic-drop-diagnosis/references/input-guide.md) for schemas, date coverage, aggregation and known limitations. Native side-by-side comparison exports, other locales, XLSX files and direct API connections are outside v0.1.

## What the result means

- Totals describe the supplied rows. Table limits and omitted queries can prevent agreement with property totals.
- A row missing from an export does not prove a page lost all traffic or was deindexed.
- Average position is impression-weighted and can change with query mix. Stable aggregate position does not prove individual rankings were stable.
- The script exposes arithmetic and simple investigation signals. It does not establish an algorithm penalty, AI Overview impact, indexing failure, seasonality or guaranteed recovery.

The Python script makes no network requests. If an AI host reads your files, that host's normal data-handling terms apply. Use synthetic or properly anonymized data in public issues.

## Validation and status

Early release: **v0.1.0**. The calculator has automated behavioral tests for weighted metrics, arithmetic reconciliation, segment absence, date coverage, schema errors and CLI behavior. The skill frontmatter and local references are checked separately.

```bash
python3 -m unittest discover -s tests -v
python3 scripts/check_skills.py
```

These checks validate the calculator and packaging. They do not establish that Claude's investigations outperform a baseline conversation. See the [evaluation plan](docs/evaluation.md) and [contribution guide](CONTRIBUTING.md).

## Sources and project plans

Methodology starts with [Google's traffic-drop investigation guide](https://developers.google.com/search/docs/monitor-debug/debugging-search-traffic-drops), [Search Console's report definitions](https://support.google.com/webmasters/answer/7576553?hl=en), and the [Agent Skills specification](https://agentskills.io/specification).

- [Launch and marketing plan](docs/launch-plan.md)
- [Ready-to-adapt launch posts](docs/launch-posts.md)
- [Demo recording script](docs/demo-script.md)
- [Publication steps](docs/publishing.md)

Free under the [MIT License](LICENSE). Independent community project; not affiliated with Google or Anthropic.
