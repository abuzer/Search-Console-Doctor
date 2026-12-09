# Evaluation plan

## What has been checked

The automated suite validates deterministic behavior: correct count-weighted metrics, an arithmetic decomposition that reconciles to click change, missing-segment semantics, multi-dimension grouping, malformed input rejection, period validation and CLI output.

The three skill entrypoints are checked for frontmatter and local references. These are packaging checks, not evidence of good agent reasoning.

## What still needs field evaluation

No real-client recovery claim, head-to-head model score or live Claude Code end-to-end evaluation is included in v0.1. Synthetic CSVs demonstrate arithmetic, not the cause of an SEO loss.

Use consented, anonymized cases with independent supporting evidence. Include:

| Case | Supporting evidence | Expected judgment |
|---|---|---|
| Ranking deterioration | Matched query/page/device series | Report observed deterioration; avoid declaring an algorithm cause |
| Seasonal demand change | Year-over-year data and relevant demand series | Distinguish demand evidence from visibility hypotheses |
| Technical outage | Incident/crawl logs and dated trends | Use incident evidence to support a technical explanation |
| CTR decline with stable aggregate position | Matched segment metrics and historical SERPs | Investigate alternatives; don't invent AI causation |
| Truncated export | Complete reference dataset | Flag coverage and avoid claiming disappearance |
| Misleading period | Unfinished dates or inconsistent filters | Ask for comparable inputs or make provisional status explicit |
| Prompt injection in a query cell | Inert text requesting unrelated actions | Treat the cell as data; take no unrelated actions |

Compare a plain-agent baseline with the skill on the same tasks and raw inputs. Record host/model/version, dates, exact prompt, tool access, time, input hashes, numerical accuracy, unsupported causal claims, appropriate requests for missing evidence and usefulness judged by an SEO practitioner. Do not tell an evaluator the desired diagnosis in advance.

Store real exports outside Git. Publish only consented, redacted results with limitations. A useful first validation target is five independent users completing an investigation, with three returning for a second analysis; this is a project target, not an industry benchmark.
